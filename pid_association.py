"""
P&ID Component-Tag Spatial Association, Taxonomy & OCR Organizing Engine
========================================================================
Fuses YOLO detected symbols (valves, instruments, pumps, tanks, etc.)
with OCR text extractions using Hungarian Bipartite Matching (with fallback),
a project-configured tag taxonomy, and orientation-aware Euclidean distance.

Key Capabilities:
1. P&ID Tag Validation: Assigns canonical component names only when a tag matches
   the configured project taxonomy. This is not, by itself, standards conformance.
2. OCR Text Organization: Automatically categorizes all OCR extractions into
   Tags, Instruments, Valves, Equipment, Piping Lines, and Drawing Notes.
3. 1-to-1 Component-Tag Associations with canonical nomenclature.
4. Aggregated Bill of Materials (BOM) inventory.
5. QA Diagnostics: Orphan Tags and Untagged Symbols.
"""

import os
import re
import math
import json
import csv
from typing import Dict, Any, List, Tuple, Optional
import numpy as np

try:
    from scipy.optimize import linear_sum_assignment
except ImportError:
    # Graceful fallback greedy bipartite matching when scipy is not available
    def linear_sum_assignment(cost_matrix: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        matrix = np.array(cost_matrix, copy=True)
        num_rows, num_cols = matrix.shape
        row_ind, col_ind = [], []
        used_cols = set()
        for r in range(num_rows):
            best_c = -1
            best_val = float('inf')
            for c in range(num_cols):
                if c not in used_cols and matrix[r, c] < best_val:
                    best_val = matrix[r, c]
                    best_c = c
            if best_c != -1 and best_val < 1e8:
                row_ind.append(r)
                col_ind.append(best_c)
                used_cols.add(best_c)
        return np.array(row_ind, dtype=int), np.array(col_ind, dtype=int)


# ==============================================================================
# 1. Project tag taxonomy. The legacy name below is retained for compatibility;
# entries combine instrument codes with project-specific valve/equipment aliases.
# ==============================================================================
ISA_TAXONOMY: Dict[str, Dict[str, str]] = {
    # --- Control & Regulating Valves ---
    "PV": {"canonical": "Pressure Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Process line pressure regulating valve"},
    "PCV": {"canonical": "Pressure Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Process line pressure regulating valve"},
    "LV": {"canonical": "Level Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Vessel liquid level modulating drain/feed valve"},
    "LCV": {"canonical": "Level Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Vessel liquid level modulating drain/feed valve"},
    "FV": {"canonical": "Flow Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Automated volumetric/mass flow rate regulating valve"},
    "FCV": {"canonical": "Flow Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Automated volumetric/mass flow rate regulating valve"},
    "TV": {"canonical": "Temperature Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Thermal utility modulating valve"},
    "TCV": {"canonical": "Temperature Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Thermal utility modulating valve"},
    "PDV": {"canonical": "Pressure Differential Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Differential pressure regulating valve"},
    "PDCV": {"canonical": "Pressure Differential Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Differential pressure regulating valve"},
    "CV": {"canonical": "Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Process modulating control valve"},
    "HCV": {"canonical": "Hand Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Manual throttling control valve with positioner"},
    "HV": {"canonical": "Hand Control Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Manual hand control valve"},

    # --- Mechanical & Manual Isolation Valves ---
    "BAV": {"canonical": "Ball Valve", "category": "VALVE", "sub_type": "BALL_VALVE", "desc": "Quarter-turn rotational ball shut-off valve"},
    "BV": {"canonical": "Ball Valve", "category": "VALVE", "sub_type": "BALL_VALVE", "desc": "Quarter-turn ball valve"},
    "GAV": {"canonical": "Gate Valve", "category": "VALVE", "sub_type": "GATE_VALVE", "desc": "Full-bore linear wedge gate isolation valve"},
    "GTV": {"canonical": "Gate Valve", "category": "VALVE", "sub_type": "GATE_VALVE", "desc": "Gate valve"},
    "GV": {"canonical": "Gate Valve", "category": "VALVE", "sub_type": "GATE_VALVE", "desc": "Linear gate isolation valve"},
    "GLV": {"canonical": "Globe Valve", "category": "VALVE", "sub_type": "GLOBE_VALVE", "desc": "Linear motion throttling & regulation valve"},
    "BFV": {"canonical": "Butterfly Valve", "category": "VALVE", "sub_type": "BUTTERFLY_VALVE", "desc": "Quarter-turn rotating disc butterfly valve"},
    "NRV": {"canonical": "Non-Return / Check Valve", "category": "VALVE", "sub_type": "CHECK_VALVE", "desc": "Automatic one-way non-return check valve"},
    "CKV": {"canonical": "Check Valve", "category": "VALVE", "sub_type": "CHECK_VALVE", "desc": "One-way check valve"},
    "SCV": {"canonical": "Stop Check Valve", "category": "VALVE", "sub_type": "CHECK_VALVE", "desc": "Combined check valve and manual screw-down block valve"},
    "PLV": {"canonical": "Plug Valve", "category": "VALVE", "sub_type": "PLUG_VALVE", "desc": "Quarter-turn cylindrical/conical plug valve"},
    "DV": {"canonical": "Diaphragm Valve", "category": "VALVE", "sub_type": "DIAPHRAGM_VALVE", "desc": "Isolated elastomeric diaphragm valve"},
    "NV": {"canonical": "Needle Valve", "category": "VALVE", "sub_type": "NEEDLE_VALVE", "desc": "Fine micro-metering & gauge isolation needle valve"},
    "AGV": {"canonical": "Angle Valve", "category": "VALVE", "sub_type": "ANGLE_VALVE", "desc": "Right-angle body globe throttling valve"},
    "KGV": {"canonical": "Knife Gate Valve", "category": "VALVE", "sub_type": "KNIFE_GATE_VALVE", "desc": "Sharp blade knife gate valve for slurries"},
    "PIN": {"canonical": "Pinch Valve", "category": "VALVE", "sub_type": "PINCH_VALVE", "desc": "Flexible sleeve pinch valve for abrasive media"},
    "3WV": {"canonical": "Three-Way Valve", "category": "VALVE", "sub_type": "MULTIWAY_VALVE", "desc": "Three-port diverting/mixing valve"},
    "4WV": {"canonical": "Four-Way Valve", "category": "VALVE", "sub_type": "MULTIWAY_VALVE", "desc": "Four-port cross directional valve"},
    "DBV": {"canonical": "Double Block & Bleed Valve", "category": "VALVE", "sub_type": "BALL_VALVE", "desc": "Dual isolation barriers with central bleed"},

    # --- Actuated, Shutdown & Safety Valves ---
    "SDV": {"canonical": "Shutdown Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Safety Instrumented System (SIS) fail-safe shutdown valve"},
    "ESV": {"canonical": "Emergency Shutdown Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Automated plant emergency trip isolation valve"},
    "XV": {"canonical": "Shutdown Valve (ESV)", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Emergency trip isolation valve"},
    "BDV": {"canonical": "Blowdown Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Emergency rapid depressurizing blowdown valve to flare"},
    "MOV": {"canonical": "Motor Operated Valve", "category": "VALVE", "sub_type": "MOTOR_VALVE", "desc": "Electric actuator motorized pipeline valve"},
    "SOV": {"canonical": "Solenoid Operated Valve", "category": "VALVE", "sub_type": "MOTOR_VALVE", "desc": "Electromechanical solenoid pilot valve"},
    "ROV": {"canonical": "Remote Operated Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Console remote-operated valve"},
    "GOV": {"canonical": "Gas Operated Valve", "category": "VALVE", "sub_type": "CONTROL_VALVE", "desc": "Gas-pipeline pressure actuated valve"},
    "PSV": {"canonical": "Pressure Safety Valve", "category": "VALVE", "sub_type": "RELIEF_VALVE", "desc": "Autonomous pop-action overpressure relief valve for gas/vapor"},
    "PRV": {"canonical": "Pressure Relief Valve", "category": "VALVE", "sub_type": "RELIEF_VALVE", "desc": "Proportional liquid overpressure relief valve"},
    "TSV": {"canonical": "Thermal Safety Valve", "category": "VALVE", "sub_type": "RELIEF_VALVE", "desc": "Liquid thermal expansion relief valve"},
    "VRV": {"canonical": "Vacuum Relief Valve", "category": "VALVE", "sub_type": "RELIEF_VALVE", "desc": "Vessel vacuum prevention relief valve"},
    "PSE": {"canonical": "Rupture Disc / Safety Head", "category": "VALVE", "sub_type": "RELIEF_VALVE", "desc": "Non-reclosing bursting disc safety head"},
    "RD": {"canonical": "Rupture Disc", "category": "VALVE", "sub_type": "RELIEF_VALVE", "desc": "Calibrated pressure bursting rupture disc"},

    # --- Instruments: Pressure ---
    "PG": {"canonical": "Pressure Gauge", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Local analog Bourdon dial pressure gauge"},
    "PI": {"canonical": "Pressure Indicator", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Local direct-reading pressure indicator"},
    "PT": {"canonical": "Pressure Transmitter", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "In-line electronic pressure transmitter (4-20mA)"},
    "PIT": {"canonical": "Pressure Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Pressure transmitter with integrated digital display"},
    "PC": {"canonical": "Pressure Controller", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Automated loop pressure controller"},
    "PIC": {"canonical": "Pressure Indicating Controller", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "DCS/Panel pressure indicating controller"},
    "PR": {"canonical": "Pressure Recorder", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Continuous pressure trend recorder"},
    "PRC": {"canonical": "Pressure Recording Controller", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Combined trend logging and pressure controller"},
    "PDT": {"canonical": "Pressure Differential Transmitter", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Differential pressure transmitter (dP)"},
    "PDIT": {"canonical": "Pressure Differential Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "dP transmitter with digital display"},
    "PDIC": {"canonical": "Differential Pressure Indicating Controller", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "dP loop indicating controller"},
    "PDI": {"canonical": "Pressure Differential Indicator", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Differential pressure local indicator"},
    "PSH": {"canonical": "Pressure Switch High", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "High pressure alarm/trip switch"},
    "PSL": {"canonical": "Pressure Switch Low", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Low pressure alarm/interlock switch"},
    "PSHH": {"canonical": "Pressure Switch High-High", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Emergency high-high pressure shutdown trip switch"},
    "PSLL": {"canonical": "Pressure Switch Low-Low", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Emergency low-low pressure trip switch"},
    "PAH": {"canonical": "Pressure Alarm High", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "High pressure annunciator alarm"},
    "PAL": {"canonical": "Pressure Alarm Low", "category": "INSTRUMENT", "sub_type": "PRESSURE_INST", "desc": "Low pressure annunciator alarm"},

    # --- Instruments: Level ---
    "LG": {"canonical": "Level Glass / Sight Gauge", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Direct-view armored transparent/reflex level glass"},
    "LI": {"canonical": "Level Indicator", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Local magnetic/dial level indicator"},
    "LT": {"canonical": "Level Transmitter", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Electronic vessel level sensor (Radar/DP/Ultrasonic)"},
    "LIT": {"canonical": "Level Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Level transmitter with integrated digital display"},
    "LC": {"canonical": "Level Controller", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Vessel liquid level loop controller"},
    "LIC": {"canonical": "Level Indicating Controller", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "DCS level indicating controller"},
    "LR": {"canonical": "Level Recorder", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Vessel inventory trend recorder"},
    "LRC": {"canonical": "Level Recording Controller", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Combined trend recorder and level controller"},
    "LDT": {"canonical": "Level Differential Transmitter", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Differential interface level transmitter"},
    "LSH": {"canonical": "Level Switch High", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "High level alarm/interlock switch"},
    "LSL": {"canonical": "Level Switch Low", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Low level alarm/pump cutoff switch"},
    "LSHH": {"canonical": "Level Switch High-High", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Overfill prevention emergency trip switch"},
    "LSLL": {"canonical": "Level Switch Low-Low", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Pump dry-run prevention emergency trip switch"},
    "LA": {"canonical": "Level Alarm", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Liquid level deviation alarm"},
    "LAH": {"canonical": "Level Alarm High", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "High level annunciator alarm"},
    "LAL": {"canonical": "Level Alarm Low", "category": "INSTRUMENT", "sub_type": "LEVEL_INST", "desc": "Low level annunciator alarm"},

    # --- Instruments: Flow ---
    "FE": {"canonical": "Flow Element", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Primary differential flow element (orifice plate/venturi)"},
    "FI": {"canonical": "Flow Indicator", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Local variable-area rotameter or flow dial indicator"},
    "FT": {"canonical": "Flow Transmitter", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "In-line electronic flow transmitter (Coriolis/Mag/DP)"},
    "FIT": {"canonical": "Flow Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Flow transmitter with integrated digital readout"},
    "FC": {"canonical": "Flow Controller", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Process flow rate loop controller"},
    "FIC": {"canonical": "Flow Indicating Controller", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "DCS flow indicating controller"},
    "FR": {"canonical": "Flow Recorder", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Volumetric/mass flow rate trend recorder"},
    "FRC": {"canonical": "Flow Recording Controller", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Flow trend recording and control block"},
    "FDT": {"canonical": "Flow Differential Transmitter", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Differential flow transmitter across meter run"},
    "FQ": {"canonical": "Flow Totalizer", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Flow integrator/batch totalizer"},
    "FQI": {"canonical": "Flow Quantity Indicator", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Cumulative total flow volume indicator"},
    "FQIT": {"canonical": "Flow Quantity Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Fiscal custody transfer totalizing flow transmitter"},
    "FSH": {"canonical": "Flow Switch High", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "High flow rate interlock switch"},
    "FSL": {"canonical": "Flow Switch Low", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Low flow / loss-of-coolant trip switch"},
    "FA": {"canonical": "Flow Alarm", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Flow deviation alarm"},
    "FAH": {"canonical": "Flow Alarm High", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "High flow rate alert"},
    "FAL": {"canonical": "Flow Alarm Low", "category": "INSTRUMENT", "sub_type": "FLOW_INST", "desc": "Low flow rate alert"},

    # --- Instruments: Temperature ---
    "TE": {"canonical": "Temperature Element", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Primary thermal sensor (RTD Pt100 / Thermocouple)"},
    "TW": {"canonical": "Temperature Well (Thermowell)", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Pressure-tight thermowell pocket in pipe"},
    "TG": {"canonical": "Temperature Gauge", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Local bimetallic dial thermometer"},
    "TI": {"canonical": "Temperature Indicator", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Local temperature reading instrument"},
    "TT": {"canonical": "Temperature Transmitter", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Head-mounted electronic 4-20mA temperature transmitter"},
    "TIT": {"canonical": "Temperature Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Thermowell transmitter with local LCD readout"},
    "TC": {"canonical": "Temperature Controller", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Process temperature loop controller"},
    "TIC": {"canonical": "Temperature Indicating Controller", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "DCS temperature indicating controller"},
    "TR": {"canonical": "Temperature Recorder", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Continuous thermal profile recorder"},
    "TRC": {"canonical": "Temperature Recording Controller", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Combined temperature recorder and controller"},
    "TDT": {"canonical": "Temperature Differential Transmitter", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Differential temperature transmitter (dT)"},
    "TSH": {"canonical": "Temperature Switch High", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "High temperature protective switch"},
    "TSL": {"canonical": "Temperature Switch Low", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Low temperature anti-freeze switch"},
    "TSHH": {"canonical": "Temperature Switch High-High", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Emergency high-high thermal shutdown trip switch"},
    "TA": {"canonical": "Temperature Alarm", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Thermal deviation alarm"},
    "TAH": {"canonical": "Temperature Alarm High", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "High temperature alert"},
    "TAL": {"canonical": "Temperature Alarm Low", "category": "INSTRUMENT", "sub_type": "TEMP_INST", "desc": "Low temperature alert"},

    # --- Analytical, Position, Vibration & Interlocks ---
    "AT": {"canonical": "Analyzer Transmitter", "category": "INSTRUMENT", "sub_type": "ANALYZER_INST", "desc": "Analytical transmitter (pH/conductivity/O2/gas)"},
    "AIT": {"canonical": "Analytical Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "ANALYZER_INST", "desc": "Process stream analytical transmitter with display"},
    "AI": {"canonical": "Analytical Indicator", "category": "INSTRUMENT", "sub_type": "ANALYZER_INST", "desc": "Local stream analytical reading"},
    "AC": {"canonical": "Analytical Controller", "category": "INSTRUMENT", "sub_type": "ANALYZER_INST", "desc": "Analytical concentration feedback controller"},
    "AIC": {"canonical": "Analytical Indicating Controller", "category": "INSTRUMENT", "sub_type": "ANALYZER_INST", "desc": "DCS analytical loop controller"},
    "ZT": {"canonical": "Position Transmitter", "category": "INSTRUMENT", "sub_type": "POSITION_INST", "desc": "Continuous valve stem position transmitter (0-100%)"},
    "ZIT": {"canonical": "Position Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "POSITION_INST", "desc": "Valve position transmitter with digital display"},
    "ZI": {"canonical": "Position Indicator", "category": "INSTRUMENT", "sub_type": "POSITION_INST", "desc": "Continuous position readout"},
    "ZSC": {"canonical": "Position Switch Closed", "category": "INSTRUMENT", "sub_type": "POSITION_INST", "desc": "Proximity limit switch confirming fully closed state"},
    "ZSO": {"canonical": "Position Switch Open", "category": "INSTRUMENT", "sub_type": "POSITION_INST", "desc": "Proximity limit switch confirming fully open state"},
    "ZIO": {"canonical": "Position Indicator Open", "category": "INSTRUMENT", "sub_type": "POSITION_INST", "desc": "Open position visual/optical confirmation"},
    "ZIC": {"canonical": "Position Indicator Closed", "category": "INSTRUMENT", "sub_type": "POSITION_INST", "desc": "Closed position visual/optical confirmation"},
    "ST": {"canonical": "Speed Transmitter", "category": "INSTRUMENT", "sub_type": "SPEED_INST", "desc": "Shaft RPM rotation transmitter"},
    "SIT": {"canonical": "Speed Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "SPEED_INST", "desc": "Turbine/compressor speed transmitter with readout"},
    "VT": {"canonical": "Vibration Transmitter", "category": "INSTRUMENT", "sub_type": "VIBRATION_INST", "desc": "Bearing/shaft vibration acceleration transmitter"},
    "VIT": {"canonical": "Vibration Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "VIBRATION_INST", "desc": "Machinery vibration transmitter with display"},
    "VSHH": {"canonical": "Vibration Switch High-High", "category": "INSTRUMENT", "sub_type": "VIBRATION_INST", "desc": "Emergency trip switch on severe machinery vibration"},
    "WT": {"canonical": "Weight Transmitter", "category": "INSTRUMENT", "sub_type": "WEIGHT_INST", "desc": "Load cell weight/mass transmitter"},
    "WIT": {"canonical": "Weight Indicating Transmitter", "category": "INSTRUMENT", "sub_type": "WEIGHT_INST", "desc": "Hopper/vessel weight transmitter with local display"},
    "I/P": {"canonical": "Current-to-Pneumatic Transducer", "category": "INSTRUMENT", "sub_type": "TRANSDUCER", "desc": "Converts 4-20mA electrical signal to 3-15 psi air pressure"},
    "P/I": {"canonical": "Pneumatic-to-Current Transducer", "category": "INSTRUMENT", "sub_type": "TRANSDUCER", "desc": "Converts 3-15 psi pneumatic signal to 4-20mA electrical"},
    "TY": {"canonical": "Temperature Computing Relay", "category": "INSTRUMENT", "sub_type": "COMPUTE_RELAY", "desc": "Thermal signal computing relay/converter"},
    "SDY": {"canonical": "Shutdown Valve Relay", "category": "INSTRUMENT", "sub_type": "INTERLOCK", "desc": "Emergency shutdown solenoid air-venting pilot relay"},
    "USD": {"canonical": "Unit Shut Down", "category": "INSTRUMENT", "sub_type": "INTERLOCK", "desc": "Master unit emergency shutdown trip initiator"},

    # --- Equipment ---
    "PMP": {"canonical": "Process Pump", "category": "EQUIPMENT", "sub_type": "PUMP", "desc": "Centrifugal / positive displacement process pump"},
    "P": {"canonical": "Process Pump", "category": "EQUIPMENT", "sub_type": "PUMP", "desc": "Fluid transfer process pump"},
    "CMP": {"canonical": "Gas Compressor", "category": "EQUIPMENT", "sub_type": "COMPRESSOR", "desc": "Gas compression machinery"},
    "C": {"canonical": "Gas Compressor", "category": "EQUIPMENT", "sub_type": "COMPRESSOR", "desc": "Gas compressor"},
    "K": {"canonical": "Gas Compressor", "category": "EQUIPMENT", "sub_type": "COMPRESSOR", "desc": "Process gas compressor"},
    "BLW": {"canonical": "Air / Gas Blower", "category": "EQUIPMENT", "sub_type": "BLOWER", "desc": "High volume low pressure gas blower"},
    "FN": {"canonical": "Cooling Fan / Blower", "category": "EQUIPMENT", "sub_type": "BLOWER", "desc": "Induced/forced draft cooling fan"},
    "TK": {"canonical": "Storage Tank", "category": "EQUIPMENT", "sub_type": "TANK", "desc": "Atmospheric / low pressure liquid storage tank"},
    "T": {"canonical": "Process Tank", "category": "EQUIPMENT", "sub_type": "TANK", "desc": "Process liquid storage reservoir"},
    "V": {"canonical": "Pressure Vessel / Drum", "category": "EQUIPMENT", "sub_type": "VESSEL", "desc": "ASME pressure vessel or horizontal separator drum"},
    "D": {"canonical": "Vessel Drum / Knockout Pot", "category": "EQUIPMENT", "sub_type": "VESSEL", "desc": "Liquid knockout drum or reflux vessel"},
    "COL": {"canonical": "Distillation Column", "category": "EQUIPMENT", "sub_type": "COLUMN", "desc": "Fractionation / distillation tray/packed column"},
    "HEX": {"canonical": "Heat Exchanger", "category": "EQUIPMENT", "sub_type": "HEAT_EXCHANGER", "desc": "Shell & tube / plate heat exchanger"},
    "E": {"canonical": "Heat Exchanger", "category": "EQUIPMENT", "sub_type": "HEAT_EXCHANGER", "desc": "Process thermal heat exchanger"},
    "RBL": {"canonical": "Reboiler", "category": "EQUIPMENT", "sub_type": "HEAT_EXCHANGER", "desc": "Column reboiler heat exchanger"},
    "H": {"canonical": "Fired Heater / Furnace", "category": "EQUIPMENT", "sub_type": "HEATER", "desc": "Direct fired process heater or furnace"},
    "F": {"canonical": "Furnace / Fired Heater", "category": "EQUIPMENT", "sub_type": "HEATER", "desc": "Process furnace"},
    "BLR": {"canonical": "Boiler / Steam Generator", "category": "EQUIPMENT", "sub_type": "BOILER", "desc": "Industrial steam boiler package"},
    "RCT": {"canonical": "Chemical Reactor", "category": "EQUIPMENT", "sub_type": "REACTOR", "desc": "Catalytic or stirred chemical reaction vessel"},
    "R": {"canonical": "Chemical Reactor", "category": "EQUIPMENT", "sub_type": "REACTOR", "desc": "Process reaction vessel"},
    "AG": {"canonical": "Agitator / Mixer", "category": "EQUIPMENT", "sub_type": "MIXER", "desc": "Mechanical impeller vessel agitator"},
    "MX": {"canonical": "Static Mixer", "category": "EQUIPMENT", "sub_type": "MIXER", "desc": "In-line turbulent static mixer"},
    "STR": {"canonical": "Strainer / Filter", "category": "EQUIPMENT", "sub_type": "FILTER", "desc": "Permanent Y-strainer or basket filter"},
    "FLT": {"canonical": "Process Filter", "category": "EQUIPMENT", "sub_type": "FILTER", "desc": "Cartridge or bag process filter"},
    "M": {"canonical": "Electric Motor / Drive", "category": "MOTOR", "sub_type": "MOTOR", "desc": "3-Phase electric induction motor driver"},
    "B": {"canonical": "Boiler / Blower", "category": "EQUIPMENT", "sub_type": "BOILER", "desc": "Industrial boiler package or combustion blower"},
    "SG": {"canonical": "Steam Generator (HRSG)", "category": "EQUIPMENT", "sub_type": "BOILER", "desc": "Heat recovery steam generator / boiler"},
    "FD": {"canonical": "Solids Feeder", "category": "EQUIPMENT", "sub_type": "FEEDER", "desc": "Solids screw or rotary feeder"},
    "HPR": {"canonical": "Feed Hopper / Bin", "category": "EQUIPMENT", "sub_type": "HOPPER", "desc": "Solids storage hopper or feed bin"},
    "MT": {"canonical": "Prime Mover / Motor", "category": "MOTOR", "sub_type": "MOTOR", "desc": "3-Phase electric motor driver"},
    "DRV": {"canonical": "Equipment Drive", "category": "MOTOR", "sub_type": "MOTOR", "desc": "Variable speed drive or prime mover"},

    # --- Piping Specialties ---
    "SP": {"canonical": "Piping Specialty Item", "category": "SPECIALTY", "sub_type": "SPECIALTY", "desc": "Non-standard inline piping specialty item"},
    "SB": {"canonical": "Spectacle Blind", "category": "SPECIALTY", "sub_type": "SPECTACLE_BLIND", "desc": "Figure-8 open/closed positive isolation blind"},
    "RO": {"canonical": "Restriction Orifice", "category": "SPECIALTY", "sub_type": "ORIFICE", "desc": "Thick plate fixed pressure drop restriction orifice"},
    "FO": {"canonical": "Flow Orifice Plate", "category": "SPECIALTY", "sub_type": "ORIFICE", "desc": "Calibrated flow measurement orifice plate assembly"},
    "ST": {"canonical": "Steam Trap", "category": "SPECIALTY", "sub_type": "STEAM_TRAP", "desc": "Mechanical/thermodynamic condensate drain steam trap"},
    "FA": {"canonical": "Flame Arrestor", "category": "SPECIALTY", "sub_type": "FLAME_ARRESTOR", "desc": "Tank vent crimped ribbon flame barrier"},
    "TS": {"canonical": "Temporary Strainer", "category": "SPECIALTY", "sub_type": "FILTER", "desc": "Commissioning start-up cone strainer"},
    "SC": {"canonical": "Sample Cooler", "category": "SPECIALTY", "sub_type": "COOLER", "desc": "Process grab sample heat exchange cooler"},
    "EJ": {"canonical": "Expansion Joint", "category": "SPECIALTY", "sub_type": "BELLOWS", "desc": "Bellows expansion joint for thermal absorption"},
    "FH": {"canonical": "Flexible Hose", "category": "SPECIALTY", "sub_type": "HOSE", "desc": "Braided metallic or elastomer utility connection hose"},
    "TP": {"canonical": "Tie-in Point", "category": "SPECIALTY", "sub_type": "TIE_IN", "desc": "Battery limit existing plant tie-in interface"}
}

# Drawing note trigger keywords for immediate note categorization
DRAWING_NOTE_KEYWORDS = {
    "NOTE", "NOTES", "SEE", "SHEET", "DWG", "DRAWING", "REV", "REVISION",
    "TOLERANCE", "TOLERANCES", "MATERIAL", "SPEC", "SPECIFICATION",
    "INSTALL", "INSTALLATION", "WELD", "WELDING", "TEST", "TESTING",
    "APPROVED", "CHECKED", "DESIGNED", "DATE", "SCALE", "TITLE",
    "PROJECT", "CLIENT", "CONTRACT", "GENERAL", "REFERENCE", "DETAIL",
    "SECTION", "UNLESS", "OTHERWISE", "SPECIFIED", "ALL", "DIMENSIONS"
}


# ==============================================================================
# 2. Strict OCR Cleaning & Tag Parser
# ==============================================================================
def clean_ocr_text(raw_text: str) -> str:
    """Normalize common OCR misreadings while preserving engineering identifiers."""
    if not raw_text:
        return ""
    text = raw_text.strip()
    # Normalize unicode hyphens & dashes
    text = re.sub(r'[\u2010\u2011\u2012\u2013\u2014\u2015\u2212]', '-', text)
    # Normalize accidental spaces around hyphens between identifiers
    text = re.sub(r'([A-Za-z0-9])\s*-\s*([A-Za-z0-9])', r'\1-\2', text)
    # Remove leading/trailing non-alphanumerics
    text = re.sub(r'^[^A-Za-z0-9\"\'\-]+|[^A-Za-z0-9\"\'\-]+$', '', text)
    return text


DRAWING_NUMBER_PATTERN = re.compile(
    r'^\d{3,}-[A-Z]{1,6}-PID-\d{2,}(?:-[A-Z0-9]+)*$', re.IGNORECASE
)


def is_drawing_number_reference(text: str) -> bool:
    """Recognize the project's numeric-unit-PID-sequence drawing number form."""
    return bool(DRAWING_NUMBER_PATTERN.fullmatch(clean_ocr_text(text)))


def is_drawing_note_text(text: str) -> bool:
    """Detects multi-word sentences, title blocks, and drawing instruction notes."""
    cleaned = clean_ocr_text(text).upper()
    if is_drawing_number_reference(cleaned):
        return True
    words = re.findall(r'[A-Za-z0-9]+', cleaned)
    if not words:
        return False
    # If 3 or more words and any word is a drawing note keyword
    if len(words) >= 3 and any(w in DRAWING_NOTE_KEYWORDS for w in words):
        return True
    # If starts with explicit note or drawing markers
    if words[0] in {"NOTE", "NOTES", "REF", "REV", "DWG", "DETAIL", "SECTION", "GENERAL"}:
        return True
    return False


def parse_functional_tag(text: str) -> Optional[Dict[str, Any]]:
    """
    Project-profile P&ID tag parser.
    Extracts functional tag code and sequence number ONLY when matching exact
    configured conventions from the project taxonomy and drawing documentation.

    Rules:
    - Sentences, instructions, and notes return None.
    - Process line callouts (e.g. 3"-PG-A01-1002-H2") return LINE category.
    - Component codes must exist in the configured taxonomy; otherwise returns None.
    - Pure numeric callouts (e.g. 180019) return Item Tag with category TAG.
    """
    cleaned = clean_ocr_text(text)
    if not cleaned or len(cleaned) < 2:
        return None

    # 1. Filter out prose sentences & drawing notes
    if is_drawing_note_text(cleaned):
        return None

    upper_clean = cleaned.upper()

    # 2. Process Line Callout syntax (e.g. 3"-PG-A01-1002-H2", 2"-CW-B04-0501, 250-WP-02-0014-B89)
    line_m = re.match(
        r'^(\d+(?:\.\d+)?(?:\"|DN|MM|NB)?)-([A-Z]{1,4})-([A-Z0-9]{2,5})-(\d{3,5}|[A-Z0-9]+)(?:-([A-Z0-9]+(?:\"|MM)?))?$',
        cleaned,
        re.IGNORECASE
    )
    if line_m:
        return {
            "full_tag": cleaned,
            "isa_code": "LINE",
            "canonical_name": f"Process Line {cleaned}",
            "category": "LINE",
            "sub_type": "PIPE_LINE",
            "description": f"Process Piping Line {cleaned} (Size {line_m.group(1)}, Service {line_m.group(2)}, Spec {line_m.group(3)})"
        }

    # Short-bore piping callouts (e.g. 15 NB, 50NB, 80DN)
    if re.match(r'^(?:\d+\s*NB|\d+\s*DN|DN\s*\d+|NB\s*\d+)$', cleaned, re.IGNORECASE):
        return {
            "full_tag": cleaned,
            "isa_code": "LINE",
            "canonical_name": f"Piping Line {cleaned}",
            "category": "LINE",
            "sub_type": "PIPE_LINE",
            "description": f"Nominal Bore Piping {cleaned}"
        }

    # 3. Special Transducer & Relay tags (e.g. I/P, P/I, USD)
    if re.match(r'^(I/P|P/I|USD)$', upper_clean):
        info = ISA_TAXONOMY[upper_clean]
        return {
            "full_tag": upper_clean,
            "isa_code": upper_clean,
            "canonical_name": info["canonical"],
            "category": info["category"],
            "sub_type": info["sub_type"],
            "description": info["desc"]
        }

    # 4. Strict Tag Patterns
    code_cand = None
    num_cand = None

    # Pattern A: Hierarchical P&ID Tag Syntax matching Section 1 & ESAIN Guidelines
    # Supports:
    # 1. Multi-segment plant/unit prefixes: TAN-01-PIT-105-B, 27-BAV-0001-A
    # 2. Code-first multi-segment tags: BFV-01-1001, BAV-01-1026, CV-01-1006, FCV-01-1001, NRV-01-1007
    # 3. Standard tag codes including alphanumeric codes: 3WV-1401, 4WV-1501, SDV-230, P-101A
    # 4. Train/parallel suffixes and threshold modifiers: P-101A/B, PSH-105H, LSL-102L

    # Sub-pattern A1: Code-first hierarchical e.g. BFV-01-1001, BAV-01-1026, CV-01-1006, NRV-01-1007
    m_code_first = re.match(r'^([A-Z0-9]{2,6})-+(\d{1,4})-+(\d{1,6}[A-Z]?(?:/[A-Z])?)(?:-+([A-Z0-9]{1,4}))?$', cleaned, re.IGNORECASE)
    if m_code_first and m_code_first.group(1).upper() in ISA_TAXONOMY:
        code_cand = m_code_first.group(1).upper()
        unit = m_code_first.group(2)
        num = m_code_first.group(3)
        suff = m_code_first.group(4)
        num_cand = f"{unit}-{num}" if not suff else f"{unit}-{num}-{suff.upper()}"

    if not code_cand:
        m_hierarchical = re.match(
            r'^(?:([A-Z0-9]{1,8}(?:-[A-Z0-9]{1,8})*)-+)?([A-Z0-9]{1,6})-+(\d{1,6}[A-Z]?(?:/[A-Z])?)(?:-+([A-Z0-9]{1,4}))?$',
            cleaned,
            re.IGNORECASE
        )

        if m_hierarchical:
            candidate_code = m_hierarchical.group(2).upper()
            if candidate_code in ISA_TAXONOMY:
                code_cand = candidate_code
                num_cand = m_hierarchical.group(3).upper()
                suffix = m_hierarchical.group(4)
                if suffix:
                    num_cand = f"{num_cand}-{suffix.upper()}"
                prefix = m_hierarchical.group(1)
                if prefix:
                    num_cand = f"{prefix.upper()}-{num_cand}"

    if not code_cand:
        # Pattern B: Space / Underscore separated (e.g. PIT 105, BV 180019, PSV 180001, LT 102)
        m_space = re.match(r'^([A-Z0-9]{1,6})[\s_]+(\d{1,6}[A-Z]?(?:/[A-Z])?)(?:[\s_\-]+([A-Z0-9]{1,4}))?$', cleaned, re.IGNORECASE)
        if m_space:
            candidate_code = m_space.group(1).upper()
            if candidate_code in ISA_TAXONOMY:
                code_cand = candidate_code
                num_cand = m_space.group(2).upper()
                if m_space.group(3):
                    num_cand = f"{num_cand}-{m_space.group(3).upper()}"
        else:
            # Pattern C: Compound tag without separator (e.g. BV221, PIT105, BAV0001, SDV230, 3WV1401)
            m_comp = re.match(r'^([A-Z]{2,5})(\d{1,6}[A-Z]?(?:/[A-Z])?)$', cleaned, re.IGNORECASE)
            if not m_comp:
                m_comp = re.match(r'^([0-9][A-Z]{1,4})(\d{1,6}[A-Z]?(?:/[A-Z])?)$', cleaned, re.IGNORECASE)
            if not m_comp:
                m_comp = re.match(r'^([A-Z0-9]{2,5})(\d{2,6}[A-Z]?(?:/[A-Z])?)$', cleaned, re.IGNORECASE)
            if m_comp:
                candidate_code = m_comp.group(1).upper()
                if candidate_code in ISA_TAXONOMY:
                    code_cand = candidate_code
                    num_cand = m_comp.group(2).upper()

    # 5. Validate Candidate Code against ISA_TAXONOMY
    if code_cand:
        if code_cand in ISA_TAXONOMY:
            # For single-letter equipment codes (P, T, V, E, M, C, R, F, H, B), require a valid equipment loop number
            if len(code_cand) == 1 and (len(num_cand) < 2 or not num_cand[0].isdigit()):
                return None
            info = ISA_TAXONOMY[code_cand]
            return {
                "full_tag": cleaned,
                "isa_code": code_cand,
                "canonical_name": f"{info['canonical']} #{num_cand}",
                "category": info["category"],
                "sub_type": info.get("sub_type", info["category"]),
                "description": f"{info['desc']} (Tag {num_cand})"
            }
        else:
            # Unknown letter prefix: DO NOT invent fake names! Return None so it is treated as a NOTE
            return None

    # 6. Pattern D: Pure numeric serial tag (e.g. 180019, 180001, 105)
    if re.match(r'^\d{4,6}[A-Z]?$', cleaned):
        return {
            "full_tag": cleaned,
            "isa_code": "TAG",
            "canonical_name": f"Item Tag #{cleaned}",
            "category": "TAG",
            "sub_type": "TAG",
            "description": f"P&ID Tag Number {cleaned}"
        }

    return None


# ==============================================================================
# 3. OCR Text Classification & Organization Engine
# ==============================================================================
def classify_ocr_item(item: Dict[str, Any]) -> Dict[str, Any]:
    """
    Classifies an individual OCR detection item into:
    TAG, INSTRUMENT, VALVE, EQUIPMENT, LINE, NOTE, or DIMENSION.
    Attaches standardized metadata and canonical naming.
    """
    raw_txt = item.get("cleaned_text") or item.get("text") or item.get("raw_ocr_text") or ""
    parsed = parse_functional_tag(raw_txt)

    enriched = dict(item)

    if parsed:
        cat = parsed["category"]
        enriched["is_exact_tag"] = True
        enriched["isa_code"] = parsed["isa_code"]
        enriched["canonical_name"] = parsed["canonical_name"]
        enriched["classification"] = cat
        enriched["sub_type"] = parsed.get("sub_type", cat)
        enriched["description"] = parsed["description"]
        enriched["notes"] = f"{parsed['canonical_name']} ({parsed['isa_code']})"
    else:
        enriched["is_exact_tag"] = False
        enriched["isa_code"] = None
        enriched["canonical_name"] = None

        # Check if it represents a dimension / tolerance
        norm = clean_ocr_text(raw_txt)
        if re.search(r'([0-9]+\.?[0-9]*)\s*(?:±|\+/-|\+|-)', norm) or re.search(r'\b(DIA|R|deg)\b', norm, re.I):
            enriched["classification"] = "DIMENSION"
            enriched["sub_type"] = "DIMENSION"
        else:
            enriched["classification"] = "NOTE"
            enriched["sub_type"] = "DRAWING_NOTE"

        enriched["description"] = "Drawing note / unclassified text"
        enriched["notes"] = norm

    try:
        from pid_standards_validation import validate_pid_classification
        validation = validate_pid_classification(raw_txt, {"type": enriched.get("classification", "NOTE")})
        enriched["standards_validation"] = validation
        enriched["classification_lineage"] = {
            "page_number": item.get("page_number") or item.get("sheet"),
            "detection_source": item.get("detection_source") or item.get("source") or "OCR",
            "raw_ocr_text": raw_txt,
            "bounding_box": item.get("bounding_box") or item.get("bbox"),
            "classification_rule": validation.get("rule_id"),
        }
    except Exception:
        pass

    return enriched


def organize_ocr_elements(ocr_texts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Organizes a list of OCR detections into structured, easy-to-browse categories:
    - tags: All verified exact tags
    - instruments: Instrument loop tags (PIT, LIT, FIT, TIT, etc.)
    - valves: All control, manual, and safety valve tags (BAV, SDV, PV, PSV, etc.)
    - equipment: Pumps, vessels, tanks, heat exchangers, compressors
    - lines: Process & utility piping line callouts
    - notes: Drawing notes, title blocks, tolerances, dimensions
    """
    tags_list = []
    instruments_list = []
    valves_list = []
    equipment_list = []
    lines_list = []
    notes_list = []
    all_categorized = []

    for item in ocr_texts:
        classified = classify_ocr_item(item)
        all_categorized.append(classified)

        cls_type = classified["classification"]
        if classified.get("is_exact_tag"):
            tags_list.append(classified)

        if cls_type == "INSTRUMENT":
            instruments_list.append(classified)
        elif cls_type == "VALVE":
            valves_list.append(classified)
        elif cls_type in ["EQUIPMENT", "MOTOR"]:
            equipment_list.append(classified)
        elif cls_type == "LINE":
            lines_list.append(classified)
        elif cls_type in ["NOTE", "DIMENSION"]:
            notes_list.append(classified)
        else:
            notes_list.append(classified)

    return {
        "tags": tags_list,
        "instruments": instruments_list,
        "valves": valves_list,
        "equipment": equipment_list,
        "lines": lines_list,
        "notes": notes_list,
        "all_items": all_categorized,
        "summary": {
            "total_ocr_items": len(ocr_texts),
            "exact_tags_count": len(tags_list),
            "instruments_count": len(instruments_list),
            "valves_count": len(valves_list),
            "equipment_count": len(equipment_list),
            "lines_count": len(lines_list),
            "notes_count": len(notes_list)
        }
    }


# ==============================================================================
# 4. Spatial Distance Metric (Orientation-Aware Euclidean Edge Distance)
# ==============================================================================
def bbox_center(bbox: List[float]) -> Tuple[float, float]:
    x, y, w, h = bbox
    return (x + w / 2.0, y + h / 2.0)


def edge_to_edge_distance(box1: List[float], box2: List[float]) -> float:
    """
    Computes minimum Euclidean distance between the edges of two axis-aligned bounding boxes.
    If boxes overlap, distance is 0.0.
    """
    x1, y1, w1, h1 = box1
    x2, y2, w2, h2 = box2

    r1_x1, r1_y1, r1_x2, r1_y2 = x1, y1, x1 + w1, y1 + h1
    r2_x1, r2_y1, r2_x2, r2_y2 = x2, y2, x2 + w2, y2 + h2

    # Horizontal gap
    if r1_x2 < r2_x1:
        dx = r2_x1 - r1_x2
    elif r2_x2 < r1_x1:
        dx = r1_x1 - r2_x2
    else:
        dx = 0.0

    # Vertical gap
    if r1_y2 < r2_y1:
        dy = r2_y1 - r1_y2
    elif r2_y2 < r1_y1:
        dy = r1_y1 - r2_y2
    else:
        dy = 0.0

    return math.hypot(dx * 1.1, dy * 0.95)


# ==============================================================================
# 5. Hungarian Bipartite Matching Engine
# ==============================================================================
class PIDAssociationEngine:
    """
    Solves optimal bipartite matching between detected P&ID symbols and OCR tag texts
    using strict validation criteria.
    """

    def __init__(self, max_association_distance: float = 350.0):
        self.max_distance = max_association_distance

    def associate(
        self,
        symbols: List[Dict[str, Any]],
        ocr_texts: List[Dict[str, Any]],
        max_distance: Optional[float] = None,
        filter_mode: str = "standard",
        custom_mappings: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Executes strict bipartite matching between symbols and OCR text items.

        In 'standard' mode (Strict): Only exact tags recognized by the P&ID standard
        can be associated and assigned canonical component names.
        """
        threshold = max_distance if max_distance is not None else self.max_distance

        # 1. Filter valid symbol candidates
        valid_symbols = []
        for s in symbols:
            bbox = s.get("bounding_box") or s.get("bbox")
            if not bbox or len(bbox) != 4:
                continue
            cat = (s.get("characteristic_type") or s.get("category") or s.get("class_name") or "VALVE").upper()
            # Explicitly exclude non-valve components (Motors, Equipment, Pumps, Tanks, Instruments)
            if any(ex in cat for ex in ["EQUIPMENT", "MOTOR", "PUMP", "TANK", "INSTRUMENT"]):
                continue
            if cat in ["VALVE", "OBJECT", "COMPONENT"] or "VALVE" in cat or "GTV" in cat:
                valid_symbols.append({
                    "id": s.get("id") or s.get("balloon_number") or len(valid_symbols) + 1,
                    "symbol_type": "VALVE",
                    "confidence": s.get("confidence", 1.0),
                    "sheet": s.get("sheet") or s.get("page_number") or 1,
                    "bbox": bbox,
                    "center": bbox_center(bbox),
                    "raw_symbol": s
                })

        # 2. Organize & Filter OCR text candidates strictly
        organized = organize_ocr_elements(ocr_texts)

        valid_tags = []
        for idx, t in enumerate(ocr_texts):
            bbox = t.get("bounding_box") or t.get("bbox")
            if not bbox or len(bbox) != 4:
                continue
            raw_txt = t.get("cleaned_text") or t.get("text") or t.get("raw_ocr_text") or ""
            cleaned = clean_ocr_text(raw_txt)

            # Check if text contains multiple functional tags (e.g. BFV-01-1003 BFV-01-1005 BFV-01-1007)
            tokens = cleaned.split()
            cand_tokens = []
            for w in tokens:
                p_tok = parse_functional_tag(w)
                # Strictly VALVES only: no Motors, Equipment, or Instruments in Fused Pairs
                if p_tok and p_tok.get("category") == "VALVE":
                    cand_tokens.append(p_tok)

            if cand_tokens and len(cand_tokens) > 1:
                bx, by, bw, bh = bbox
                sub_w = bw / len(cand_tokens)
                for t_i, p_tok in enumerate(cand_tokens):
                    sub_box = [int(bx + t_i * sub_w), by, max(10, int(sub_w)), bh]
                    valid_tags.append({
                        "id": t.get("balloon_number") or idx + 1,
                        "text": p_tok["full_tag"],
                        "isa_code": p_tok["isa_code"],
                        "canonical_name": p_tok["canonical_name"],
                        "category": "VALVE",
                        "description": p_tok["description"],
                        "confidence": t.get("confidence", 1.0),
                        "sheet": t.get("sheet") or t.get("page_number") or 1,
                        "bbox": sub_box,
                        "center": bbox_center(sub_box),
                        "raw_tag": t
                    })
                continue

            parsed = parse_functional_tag(cleaned)

            # In standard (strict) mode, require an exact valid tag
            if filter_mode == "standard":
                if not parsed:
                    # Check if there is a single valid token inside the string (e.g. 'L NRV-01-1007')
                    if len(cand_tokens) == 1:
                        parsed = cand_tokens[0]
                    else:
                        continue
            else:
                if not parsed:
                    continue

            # CRITICAL USER DIRECTIVE: Fused Pairs / Tagged Together must ONLY contain VALVES!
            # Instruments, Motors, Equipment, Lines, Notes, Dimensions, Specialty must NEVER be in Fused Pairs!
            if not parsed or parsed.get("category") != "VALVE":
                continue

            valid_tags.append({
                "id": t.get("balloon_number") or idx + 1,
                "text": parsed["full_tag"],
                "isa_code": parsed["isa_code"],
                "canonical_name": parsed["canonical_name"],
                "category": parsed["category"],
                "description": parsed["description"],
                "confidence": t.get("confidence", 1.0),
                "sheet": t.get("sheet") or t.get("page_number") or 1,
                "bbox": bbox,
                "center": bbox_center(bbox),
                "raw_tag": t
            })

        num_symbols = len(valid_symbols)
        num_tags = len(valid_tags)

        # Early exit if both sets are empty
        if num_symbols == 0 and num_tags == 0:
            return {
                "associations": [],
                "orphan_tags": [],
                "untagged_symbols": [],
                "bom_inventory": {},
                "organized_ocr": organized,
                "metrics": {
                    "total_symbols": 0,
                    "total_tags": 0,
                    "matched_count": 0,
                    "association_rate_pct": 0.0,
                    "orphan_tag_count": 0,
                    "untagged_symbol_count": 0
                }
            }

        # 3. Apply custom user-assigned mappings first
        associations = []
        matched_symbol_indices = set()
        matched_tag_indices = set()

        if custom_mappings:
            for s_idx, sym in enumerate(valid_symbols):
                s_id = str(sym["id"])
                if s_id in custom_mappings:
                    m_data = custom_mappings[s_id]
                    if not m_data or not isinstance(m_data, dict):
                        continue
                    m_tag_text = m_data.get("tag_text") or ""
                    m_tag_id = m_data.get("tag_id")
                    if not m_tag_text and m_tag_id is None:
                        continue

                    found_tag = None
                    found_t_idx = None
                    for t_idx, tag in enumerate(valid_tags):
                        if (m_tag_id is not None and str(tag["id"]) == str(m_tag_id)) or \
                           (m_tag_text and tag["text"].strip().lower() == m_tag_text.strip().lower()):
                            found_tag = tag
                            found_t_idx = t_idx
                            break

                    sx, sy = sym["center"]
                    if found_tag:
                        tx, ty = found_tag["center"]
                        t_bbox = found_tag["bbox"]
                        t_code = found_tag["isa_code"]
                        t_canon = m_data.get("canonical_name") or found_tag["canonical_name"]
                        t_cat = found_tag["category"]
                        t_desc = found_tag["description"]
                        t_conf = found_tag["confidence"]
                        t_dist = edge_to_edge_distance(sym["bbox"], found_tag["bbox"])
                        matched_tag_indices.add(found_t_idx)
                    else:
                        parsed = parse_functional_tag(m_tag_text)
                        if parsed and parsed.get("category") in ["LINE", "NOTE", "DIMENSION", "SPECIALTY", "OTHER"]:
                            continue  # Cannot manually tag with a line or drawing note
                        parsed = parsed or {
                            "isa_code": "CUSTOM",
                            "canonical_name": f"{sym['symbol_type'].title()} ({m_tag_text})",
                            "category": sym["symbol_type"],
                            "description": "User-assigned custom tag"
                        }
                        tx, ty = sx + 25, sy - 25
                        t_bbox = [tx - 15, ty - 10, 30, 20]
                        t_code = parsed.get("isa_code", "CUSTOM")
                        t_canon = m_data.get("canonical_name") or parsed.get("canonical_name", m_tag_text)
                        t_cat = parsed.get("category", sym["symbol_type"])
                        t_desc = parsed.get("description", "User-assigned tag")
                        t_conf = 1.0
                        t_dist = 0.0

                    associations.append({
                        "association_id": len(associations) + 1,
                        "sheet": sym.get("sheet") or (found_tag.get("sheet") if found_tag else 1),
                        "symbol_id": sym["id"],
                        "symbol_type": sym["symbol_type"],
                        "symbol_bbox": sym["bbox"],
                        "symbol_center": {"x": round(sx, 1), "y": round(sy, 1)},
                        "tag_id": found_tag["id"] if found_tag else (99000 + len(associations)),
                        "tag_text": m_tag_text or (found_tag["text"] if found_tag else ""),
                        "isa_code": t_code,
                        "canonical_name": t_canon,
                        "component_category": t_cat,
                        "description": t_desc,
                        "tag_bbox": t_bbox,
                        "tag_center": {"x": round(tx, 1), "y": round(ty, 1)},
                        "spatial_distance": round(t_dist, 1),
                        "confidence": round(min(sym["confidence"], t_conf), 3),
                        "symbol_confidence": round(float(sym.get("confidence", 1.0)), 4),
                        "tag_confidence": round(float(t_conf), 4),
                        "manual": True,
                        "connector_vector": {
                            "from": {"x": round(sx, 1), "y": round(sy, 1)},
                            "to": {"x": round(tx, 1), "y": round(ty, 1)}
                        }
                    })
                    matched_symbol_indices.add(s_idx)

        # 4. Build Cost Matrix for remaining unmatched items
        if num_symbols > 0 and num_tags > 0:
            cost_matrix = np.full((num_symbols, num_tags), fill_value=1e9, dtype=np.float64)
            for i, sym in enumerate(valid_symbols):
                if i in matched_symbol_indices:
                    continue
                for j, tag in enumerate(valid_tags):
                    if j in matched_tag_indices:
                        continue

                    s_cat = sym["symbol_type"]
                    t_cat = tag["category"]

                    # Category compatibility check:
                    # - VALVE symbols only pair with VALVE tags (or generic TAG)
                    # - INSTRUMENT symbols only pair with INSTRUMENT tags (or generic TAG)
                    # - EQUIPMENT/MOTOR/PUMP/TANK symbols only pair with EQUIPMENT or MOTOR tags (or generic TAG)
                    compatible = False
                    if s_cat == "VALVE" and t_cat in ["VALVE", "VALVE_TAG", "TAG"]:
                        compatible = True
                    elif s_cat == "INSTRUMENT" and t_cat in ["INSTRUMENT", "INSTRUMENT_TAG", "TAG"]:
                        compatible = True
                    elif s_cat in ["EQUIPMENT", "PUMP", "TANK", "MOTOR", "REACTOR", "HEAT_EXCHANGER"] and t_cat in ["EQUIPMENT", "MOTOR", "EQUIPMENT_TAG", "TAG"]:
                        compatible = True

                    if not compatible:
                        cost_matrix[i, j] = 1e9
                        continue

                    dist = edge_to_edge_distance(sym["bbox"], tag["bbox"])
                    if dist > threshold:
                        cost_matrix[i, j] = 1e9
                        continue

                    # Compatibility bonus: reward matching identical domain categories
                    if (s_cat == "VALVE" and t_cat == "VALVE") or \
                       (s_cat == "INSTRUMENT" and t_cat == "INSTRUMENT") or \
                       (s_cat in ["EQUIPMENT", "PUMP", "TANK", "MOTOR"] and t_cat in ["EQUIPMENT", "MOTOR"]):
                        dist *= 0.85

                    cost_matrix[i, j] = dist

            # 5. Solve Optimal Bipartite Assignment
            row_ind, col_ind = linear_sum_assignment(cost_matrix)

            for r, c in zip(row_ind, col_ind):
                if r in matched_symbol_indices or c in matched_tag_indices:
                    continue
                dist = cost_matrix[r, c]
                if dist <= threshold:
                    sym = valid_symbols[r]
                    tag = valid_tags[c]

                    sx, sy = sym["center"]
                    tx, ty = tag["center"]

                    associations.append({
                        "association_id": len(associations) + 1,
                        "sheet": sym.get("sheet") or tag.get("sheet") or 1,
                        "symbol_id": sym["id"],
                        "symbol_type": sym["symbol_type"],
                        "symbol_bbox": sym["bbox"],
                        "symbol_center": {"x": round(sx, 1), "y": round(sy, 1)},
                        "tag_id": tag["id"],
                        "tag_text": tag["text"],
                        "isa_code": tag["isa_code"],
                        "canonical_name": tag["canonical_name"],
                        "component_category": tag["category"],
                        "description": tag["description"],
                        "tag_bbox": tag["bbox"],
                        "tag_center": {"x": round(tx, 1), "y": round(ty, 1)},
                        "spatial_distance": round(dist, 1),
                        "confidence": round(min(sym["confidence"], tag["confidence"]), 3),
                        "symbol_confidence": round(float(sym.get("confidence", 1.0)), 4),
                        "tag_confidence": round(float(tag.get("confidence", 1.0)), 4),
                        "connector_vector": {
                            "from": {"x": round(sx, 1), "y": round(sy, 1)},
                            "to": {"x": round(tx, 1), "y": round(ty, 1)}
                        }
                    })
                    matched_symbol_indices.add(r)
                    matched_tag_indices.add(c)

        # 6. Extract Unmatched Orphans and Untagged Components
        untagged_symbols = [
            valid_symbols[i] for i in range(num_symbols) if i not in matched_symbol_indices
        ]
        orphan_tags = [
            valid_tags[j] for j in range(num_tags) if j not in matched_tag_indices
        ]

        # 7. Aggregate Bill of Materials (BOM) Inventory
        bom_inventory = self._compile_bom_inventory(associations, untagged_symbols)

        # 8. Compute Association Performance Metrics
        metrics = {
            "total_symbols": num_symbols,
            "total_tags": num_tags,
            "matched_count": len(associations),
            "association_rate_pct": round((len(associations) / max(num_symbols, 1)) * 100.0, 1),
            "orphan_tag_count": len(orphan_tags),
            "untagged_symbol_count": len(untagged_symbols),
            "mean_association_distance": round(
                float(np.mean([a["spatial_distance"] for a in associations])) if associations else 0.0, 1
            )
        }

        return {
            "associations": associations,
            "orphan_tags": orphan_tags,
            "untagged_symbols": untagged_symbols,
            "bom_inventory": bom_inventory,
            "organized_ocr": organized,
            "metrics": metrics
        }

    @staticmethod
    def _compile_bom_inventory(
        associations: List[Dict[str, Any]],
        untagged_symbols: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Compiles hierarchical Bill of Materials count dictionary."""
        inventory: Dict[str, Dict[str, Any]] = {}

        for a in associations:
            canonical = a["canonical_name"]
            isa_code = a["isa_code"]
            cat = a["component_category"]

            key = f"{canonical} ({isa_code})" if isa_code != "CUSTOM" else canonical
            if key not in inventory:
                inventory[key] = {
                    "canonical_name": canonical,
                    "isa_code": isa_code,
                    "category": cat,
                    "count": 0,
                    "tags": [],
                    "description": a["description"]
                }
            inventory[key]["count"] += 1
            inventory[key]["tags"].append(a["tag_text"])

        # Include untagged symbols grouped by symbol category
        for u in untagged_symbols:
            stype = u["symbol_type"].title()
            key = f"Untagged {stype}"
            if key not in inventory:
                inventory[key] = {
                    "canonical_name": f"Unidentified {stype}",
                    "isa_code": "N/A",
                    "category": u["symbol_type"],
                    "count": 0,
                    "tags": [],
                    "description": f"Detected {u['symbol_type']} without associated tag callout"
                }
            inventory[key]["count"] += 1

        return inventory


# ==============================================================================
# 6. Export Utilities (BOM to CSV & JSON)
# ==============================================================================
def export_bom_csv(bom_inventory: Dict[str, Any], filepath: str) -> str:
    """Exports Bill of Materials inventory to CSV."""
    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Item #", "Canonical Component Name", "ISA Code", "Category", "Quantity (Count)", "Associated Tag Numbers", "Engineering Description"])
        for idx, (name, item) in enumerate(sorted(bom_inventory.items(), key=lambda x: x[1]["count"], reverse=True), start=1):
            tag_str = "; ".join(item["tags"][:25])
            if len(item["tags"]) > 25:
                tag_str += f" (+{len(item['tags']) - 25} more)"
            writer.writerow([
                idx,
                item["canonical_name"],
                item["isa_code"],
                item["category"],
                item["count"],
                tag_str,
                item["description"]
            ])
    return filepath
