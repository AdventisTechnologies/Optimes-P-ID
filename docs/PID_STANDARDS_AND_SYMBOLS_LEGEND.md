# Project P&ID Tagging and Symbol Profile: Valves, Instruments, Equipment & Piping

> **Non-normative project reference.** The mappings and examples below are project conventions and require approval against the applicable drawing legend and licensed standards editions. They are not an official ISA, ISO, ASME, DIN, UNI, KKS, or ESAIN standard, and do not establish compliance. See [Standards Alignment and Compliance Plan](STANDARDS_COMPLIANCE.md).

---

## 1. P&ID Tagging Architecture & Syntax Rules

Where a project requires identification, a P&ID component or line may carry a unique project tag. Tag presence, syntax, and uniqueness requirements are defined by the approved project specification and drawing legend; this guide does not imply that every symbol or line must have an alphanumeric tag. A project tag can be used to link a drawing item to the plant database, 3D model, line list, valve schedule, or instrument index.

### 1.1 Hierarchical Tag Syntax Structure

Industrial plants utilize standard hierarchical naming schemes:

```
+---------------+     +---------------+     +--------------------+     +------------------+
| Plant / Unit  |  -  | Type Code /   |  -  | Loop / Sequence    |  -  | Suffix           |
| (Optional)    |     | Variable Code |     | Number             |     | (Train / State)  |
+---------------+     +---------------+     +--------------------+     +------------------+
     [27]        -         [BAV]       -            [0001]        -           [A]
    [TAN-01]     -         [PIT]       -            [105]         -           [B]
```

### 1.2 Master Tagging Components Breakdown

| Field | Example | Description & Engineering Rule |
| :--- | :---: | :--- |
| **Plant / Unit Prefix** | `27-` or `TAN-01-` | Identifies the physical process unit, battery limit, or tank farm area. |
| **Component / Variable Code** | `BAV`, `PIT`, `P`, `SDV` | Identifies the mechanical equipment type or ISA-5.1 instrument function. |
| **Loop / Serial Number** | `105`, `0001`, `180019` | Unique 3- to 6-digit identification number for the specific loop or asset. |
| **Suffix / Parallel Identifier**| `A`, `B`, `H`, `L` | Denotes parallel/redundant equipment (e.g. `P-101A/B` duty/standby), or high/low thresholds (`PSH-105H`). |

---

## 2. Valve Tagging Standard & Symbols Legend

Valves on a P&ID are tagged either by **Functional Role** (assigned to an automated control loop), **Physical Valve Type** (standard mechanical isolation), or **Safety / Emergency Interlock Function**.

![Valve Symbols Legend](images/pid_standards/Valve-symbols.jpg)

### 2.1 Control & Regulating Valve Tags (Process Control Loops)

In an automated control loop, the valve is designated by the process variable it controls followed by the letter **`V`** (Valve) or **`CV`** (Control Valve):

| Tag Code | Canonical Description | Actuator / Trim Type | Process Function | Typical Example |
| :--- | :--- | :--- | :--- | :--- |
| **`PV` / `PCV`** | **Pressure Control Valve** | Pneumatic Diaphragm / Globe | Modulates opening to maintain upstream or downstream line pressure. | `PV-101`, `PCV-2004` |
| **`LV` / `LCV`** | **Level Control Valve** | Pneumatic Diaphragm / Globe | Throttles liquid outflow or feed to maintain vessel liquid level. | `LV-102`, `LCV-1102` |
| **`FV` / `FCV`** | **Flow Control Valve** | Pneumatic / Globe / V-Ball | Regulates mass or volumetric flow rate to meet setpoint. | `FV-103`, `FCV-4015` |
| **`TV` / `TCV`** | **Temperature Control Valve** | Motor or Pneumatic 3-Way/Globe | Diverts hot/cold utility stream to maintain process temperature. | `TV-104`, `TCV-3001` |
| **`PDV` / `PDCV`**| **Pressure Differential Control Valve** | Diaphragm / Balanced Plug | Maintains a precise differential pressure ($\Delta P$) across equipment. | `PDV-180001` |
| **`CV`** | **Generic Control Valve** | Pneumatic / Electro-hydraulic | General modulating control valve without dedicated variable prefix. | `CV-050` |
| **`HCV` / `HV`** | **Hand Control Valve** | Manual Handwheel with positioner | Manually adjusted throttling valve set from field or console. | `HCV-109`, `HV-201` |

---

### 2.2 Mechanical & Manual Valve Type Tags (Physical Classification)

When specifying manual isolation, drain, or check valves on piping classes and valve lists:

| Tag Code | Valve Type | Graphic Symbol | Common Service & Flow Characteristics |
| :--- | :--- | :---: | :--- |
| **`BAV` / `BV`** | **Ball Valve** | `▷◯◁` | Quarter-turn on/off isolation; tight shutoff, low pressure drop. |
| **`GAV` / `GV`** | **Gate Valve** | `▷◁` | Multi-turn linear isolation; full-bore low flow resistance. Not for throttling. |
| **`GLV`** | **Globe Valve** | `▷●◁` | Linear motion throttling and tight regulation; higher head loss. |
| **`BFV`** | **Butterfly Valve** | `▷/◁` | Quarter-turn rotating disc; compact face-to-face for large pipe diameters. |
| **`NRV` / `CKV`** | **Non-Return / Check Valve** | `▷/` | Autonomous one-way valve preventing fluid backflow (swing, lift, wafer). |
| **`SCV`** | **Stop Check Valve** | `▷/◁` + Stem | Combined non-return check valve with manual screw-down positive block. |
| **`PLV`** | **Plug Valve** | `▷⨉◁` | Cylindrical/conical quarter-turn plug; viscous slurries and chemical shutoff. |
| **`DV`** | **Diaphragm Valve** | `▷⌒◁` | Isolated elastomeric membrane; zero dead-leg for corrosive or sanitary fluids. |
| **`NV`** | **Needle Valve** | `▷⏊◁` | Fine tapered needle stem; high-precision micro-throttling & gauge isolation. |
| **`AGV`** | **Angle Valve** | `90°` Body | Right-angle body combining an elbow with globe throttling. |
| **`KGV`** | **Knife Gate Valve** | Extended bonnet blade | Sharp gate blade shearing through paper pulp, slurries, and solid powders. |
| **`PIN`** | **Pinch Valve** | Squeezed sleeve | Flexible elastomer sleeve pinched closed; abrasive mining tailings. |
| **`3WV`** | **Three-Way Valve** | 3-Port T | Diverting (1 inlet $\rightarrow$ 2 outlets) or mixing (2 inlets $\rightarrow$ 1 outlet). |
| **`4WV`** | **Four-Way Valve** | 4-Port Cross | Multi-port switching for dual filter backwash and hydraulic cycling. |
| **`DBV`** | **Double Block & Bleed** | Integral DBB symbol | Two isolation valves and one center bleed valve housed in a single body. |

---

### 2.3 Actuated, Shutdown & Safety Interlock Valve Tags

| Tag Code | Canonical Name | Typical Actuator | SIL / Safety Description |
| :--- | :--- | :---: | :--- |
| **`SDV`** | **Shutdown Valve** | Fail-safe Spring Cylinder / SOV | Rapid emergency isolation valve triggered by Safety Instrumented System (SIS). |
| **`ESV` / `XV`** | **Emergency Shutdown Valve** | Pneumatic / Hydraulic Spring Return| Automated trip valve isolating flammable/toxic units during plant trips. |
| **`BDV`** | **Blowdown Valve** | Pneumatic Spring Open (FO) | Rapidly depressurizes process vessels to flare during emergencies. |
| **`MOV`** | **Motor Operated Valve** | Electric Multiturn Actuator (400V/230V)| Remote-controlled motorized gate/ball valve on large pipelines. |
| **`SOV`** | **Solenoid Operated Valve**| Electromechanical Solenoid Coil | Fast on/off valve used for pneumatic pilot circuits or utility control. |
| **`ROV`** | **Remote Operated Valve** | Remote Electric or Pneumatic | Any valve actuated from the DCS console without automatic loop feedback. |
| **`GOV`** | **Gas Operated Valve** | Direct pipeline gas pressure | Actuated using pressurized transmission gas as the motive power. |

---

### 2.4 Overpressure Relief & Safety Devices

| Tag Code | Full Name | Fluid Phase | Operating Mechanism |
| :--- | :--- | :---: | :--- |
| **`PSV`** | **Pressure Safety Valve** | Gas / Vapor / Steam | Rapid "pop-action" full opening at setpoint with angled discharge to flare. |
| **`PRV`** | **Pressure Relief Valve** | Liquid | Proportional opening proportional to fluid overpressure above setpoint. |
| **`TSV`** | **Thermal Safety Valve** | Liquid | Small relief valve protecting trapped piping sections from solar thermal expansion. |
| **`VRV`** | **Vacuum Relief Valve** | Air / Inert Gas | Inward-opening valve preventing vessel collapse during vacuum conditions. |
| **`PSE` / `RD`**| **Rupture Disc / Safety Head**| Gas or Liquid | Non-reclosing calibrated metal disc designed to burst instantly at burst pressure. |

---

### 2.5 Actuator Symbols & Fail-Safe Modes

$$\begin{array}{ccc}
\mathbf{FO} & \mathbf{FC} & \mathbf{FL} \\
\text{Fail Open} & \text{Fail Closed} & \text{Fail Locked / Last} \\
\text{(Loss of air } \rightarrow \text{ Valve opens)} & \text{(Loss of air } \rightarrow \text{ Valve closes)} & \text{(Loss of air } \rightarrow \text{ Retains stroke)}
\end{array}$$

- **Actuator Letters in Box**:
  - `[ M ]` = Electric Motor Actuator
  - `[ H ]` = Hydraulic Actuator
  - `[ S ]` = Solenoid Coil Actuator
  - `⌒` (Dome) = Pneumatic Diaphragm Actuator
  - `▭` (Box with piston) = Pneumatic Piston / Cylinder Actuator
- **Fail Direction Graphic**:
  - Upward Arrow ($\uparrow$) = Fail Open (FO)
  - Downward Arrow ($\downarrow$) = Fail Closed (FC)
  - Fully Shaded Valve Body (`▶◀`) = Fail Closed (FC)

---

## 3. Project Instrument-Code Examples (verify against applicable ISA-5.1 edition)

Instruments on a P&ID are represented by **Balloons (Bubbles)** enclosing standard ISA alphanumeric codes.

![Instrument Symbols](images/pid_standards/Instrument-symbols.jpg)
![Full Flow Diagram Legend](images/pid_standards/Symbols-of-flow-diagram-symbols-in-PID-scheme.jpg)

### 3.1 Instrument Balloon Geometry & Location Standards

```
      Field Mounted                  Control Room Board Mounted             Auxiliary Local Panel
     (Direct in Plant)                 (Accessible to Operator)           (Accessible at Skid Console)
         ╭───────╮                             ╭───────╮                            ╭───────╮
         │  PT   │                             │  PIC  │                            │  FIC  │
         │  101  │                             ├───────┤                            ╞═══════╡
         ╰───────╯                             │  101  │                            │  204  │
                                               ╰───────╯                            ╰───────╯

   Behind Panel / Rack                DCS Shared Display / Control               PLC / SIS Interlock
  (Inaccessible to Operator)            (Software Faceplate)                  (Direct Digital Logic)
         ╭───────╮                            ┌─────────┐                          ┌─────────┐
         │  TT   │                            │ ╭─────╮ │                          │ ╭─────╮ │
         │ - - - │                            │ │ LIC │ │                          │ │ ZSC │ │
         │  302  │                            │ ╰─────╯ │                          │ ╰─────╯ │
         ╰───────╯                            └─────────┘                          └────◇────┘
```

---

### 3.2 Project Letter-Code Reference Matrix

$$\mathbf{\text{P}\;\text{I}\;\text{C}\;-\;105}$$
$$\underbrace{\mathbf{P}}_{\text{1st: Measured Variable}}\quad\underbrace{\mathbf{I}}_{\text{2nd: Readout/Passive}}\quad\underbrace{\mathbf{C}}_{\text{3rd: Output/Active}}\quad-\quad\underbrace{\mathbf{105}}_{\text{Loop Number}}$$

| Letter | 1st Letter: Measured Variable | Modifier (Variable) | Succeeding: Readout / Passive | Succeeding: Output / Active | Modifier (Function) |
| :---: | :--- | :--- | :--- | :--- | :--- |
| **A** | **Analysis** (pH, O2, GC) | — | — | Alarm (`LA`, `PAH`) | — |
| **B** | **Burner / Combustion** | — | — | — | — |
| **C** | **Conductivity / User Choice**| — | — | **Controller** (`PC`, `LC`) | — |
| **D** | **Density** | **Differential** (`PD`, `TD`)| — | — | — |
| **E** | **Voltage** (EMF) | — | **Sensor / Element** (`TE`, `FE`)| — | — |
| **F** | **Flow Rate** | **Ratio / Fraction** (`FF`)| — | — | — |
| **G** | **Gauging / User Choice** | — | **Glass / Gauge** (`LG`, `PG`)| — | — |
| **H** | **Hand / Manual** | — | — | — | **High** (`PAH`, `LSH`) |
| **I** | **Current (Electric)** | — | **Indicator** (`PI`, `TI`, `FI`)| — | — |
| **J** | **Power** (Watts, kW) | **Scan** | — | — | — |
| **K** | **Time / Schedule** | **Time Rate of Change** | — | — | — |
| **L** | **Level** | — | — | — | **Low** (`PAL`, `LSL`) |
| **M** | **Moisture / Humidity** | — | — | — | **Middle / Intermediate** |
| **N** | **User's Choice** | — | — | — | — |
| **O** | **User's Choice** | — | **Orifice** | — | — |
| **P** | **Pressure / Vacuum** | — | — | — | — |
| **Q** | **Quantity / Totalizer** | **Integrate / Total** (`FQ`)| — | — | — |
| **R** | **Radiation** | — | **Recorder** (`PR`, `TR`, `FR`)| — | — |
| **S** | **Speed / Frequency** | — | — | **Switch** (`PSH`, `LSL`) | — |
| **T** | **Temperature** | — | — | **Transmitter** (`PT`, `TT`)| — |
| **U** | **Multivariable** | — | Multi-function | Multi-function | — |
| **V** | **Vibration** | — | — | **Valve / Damper** (`PV`, `LV`)| — |
| **W** | **Weight / Force** | — | **Well (Thermowell)** (`TW`)| — | — |
| **X** | **Unclassified** | — | Unclassified | Unclassified | — |
| **Y** | **Event / State** | — | — | **Relay / Compute** (`TY`, `SDY`)| — |
| **Z** | **Position / Dimension** | — | — | **Driver / Actuator** (`ZSC`)| — |

---

### 3.3 Exhaustive Instrument Tag Reference by Process Discipline

#### Pressure Loop Tags:
| Tag | Meaning | Mounting / Physical Device | Function |
| :--- | :--- | :--- | :--- |
| **`PG`** | Pressure Gauge | Field Pipe Mounted | Local analog Bourdon dial gauge. |
| **`PI`** | Pressure Indicator | Field / Local Console | Local electronic or mechanical pressure reading. |
| **`PT`** | Pressure Transmitter | Direct Process Tap | Converts pressure into 4-20mA / HART signal. |
| **`PIT`**| Pressure Indicating Transmitter | Process Tap + LCD | Transmits 4-20mA while showing digital pressure on local screen. |
| **`PC`** | Pressure Controller | DCS / PLC Algorithm | Compares process pressure to setpoint and generates output. |
| **`PIC`**| Pressure Indicating Controller | Main Control Room Faceplate | Displays pressure and automatically positions control valve. |
| **`PR`** | Pressure Recorder | DCS Historical Database | Continuous trend logging of line pressure. |
| **`PRC`**| Pressure Recording Controller | DCS Control Block | Historian logging combined with closed-loop pressure regulation. |
| **`PDT`**| Pressure Differential Transmitter | High/Low impulse lines across filter/meter | Measures differential pressure ($\Delta P = P_1 - P_2$). |
| **`PDIT`**| Pressure Differential Indicating Transmitter | Across strainer/orifice | Digital display + electronic transmission of $\Delta P$. |
| **`PDIC`**| Differential Pressure Indicating Controller | Control Room | Regulates bypass or flow based on differential pressure. |
| **`PSH`**| Pressure Switch High | Process Tap | Contacts close/open when pressure exceeds safety setpoint. |
| **`PSL`**| Pressure Switch Low | Process Tap | Contacts trigger when pressure drops below threshold. |
| **`PSHH`**| Pressure Switch High-High | Dedicated SIS Tap | Initiates automatic plant emergency trip (ESD). |
| **`PSLL`**| Pressure Switch Low-Low | Dedicated SIS Tap | Initiates automated pump dry-run trip or boiler trip. |
| **`PAH`**| Pressure Alarm High | DCS Software Alarm | Audio/visual alarm to console operator for high pressure. |
| **`PAL`**| Pressure Alarm Low | DCS Software Alarm | Audio/visual alarm to console operator for low pressure. |

---

#### Level Loop Tags:
| Tag | Meaning | Mounting / Physical Device | Function |
| :--- | :--- | :--- | :--- |
| **`LG`** | Level Glass / Sight Gauge | Vessel Nozzle Flanges | Armored reflex/transparent direct-view liquid glass. |
| **`LI`** | Level Indicator | Field Gauge / Local Dial | Magnetic level indicator (flapper column). |
| **`LT`** | Level Transmitter | Flanged to Vessel | Guided wave radar, ultrasonic, or DP level sensor. |
| **`LIT`**| Level Indicating Transmitter | Vessel Tap + LCD | Digital display of vessel liquid percentage + 4-20mA output. |
| **`LC`** | Level Controller | DCS Loop | Computes valve output to maintain vessel inventory. |
| **`LIC`**| Level Indicating Controller | DCS Console | Real-time level display with automatic drain valve positioning. |
| **`LR`** | Level Recorder | Historian | Historical vessel inventory logging. |
| **`LRC`**| Level Recording Controller | DCS Faceplate | Historical tracking + automatic level regulation. |
| **`LSH`**| Level Switch High | Side Nozzle | High level interlock switch. |
| **`LSL`**| Level Switch Low | Side Nozzle | Low level interlock switch. |
| **`LSHH`**| Level Switch High-High | Dedicated Vessel Nozzle | Independent trip switch to prevent tank overfilling. |
| **`LSLL`**| Level Switch Low-Low | Dedicated Vessel Nozzle | Independent trip switch to prevent pump vortex/cavitation. |
| **`LAH`**| Level Alarm High | DCS Annunciator | Warns operator of rising liquid level. |
| **`LAL`**| Level Alarm Low | DCS Annunciator | Warns operator of falling liquid level. |

---

#### Flow Loop Tags:
| Tag | Meaning | Mounting / Physical Device | Function |
| :--- | :--- | :--- | :--- |
| **`FE`** | Flow Element | In-line Pipe Fitting | Primary sensor (orifice plate, venturi tube, vortex shedder). |
| **`FI`** | Flow Indicator | In-line / Field Dial | Variable area rotameter or local flow dial. |
| **`FT`** | Flow Transmitter | Flanged / DP Impulses | Converts volumetric/mass flow into electrical signal. |
| **`FIT`**| Flow Indicating Transmitter | In-line Meter + Screen | Coriolis, magnetic, or vortex meter with integrated screen. |
| **`FC`** | Flow Controller | DCS Software Block | Adjusts control valve position to match flow setpoint. |
| **`FIC`**| Flow Indicating Controller | Control Room Console | Faceplate showing flow rate in m³/h or GPM with valve control. |
| **`FR`** | Flow Recorder | DCS Historian | Logs process flow trends over time. |
| **`FRC`**| Flow Recording Controller | DCS Faceplate | Historian logging combined with closed-loop flow control. |
| **`FQ`** | Flow Totalizer / Quantity | Software / Field Counter | Integrates flow rate over time ($\int Q \, dt$) for batching. |
| **`FQI`**| Flow Quantity Indicator | Meter Face | Displays cumulative total volume passed through line. |
| **`FQIT`**| Flow Quantity Indicating Transmitter | Custody Transfer Meter | High-accuracy cumulative fiscal transfer transmitter. |
| **`FSH`**| Flow Switch High | In-line Paddle | Trips on surge flow rate. |
| **`FSL`**| Flow Switch Low | In-line Paddle | Trips when cooling water or purge gas flow ceases. |
| **`FA`** | Flow Alarm | DCS Software Alarm | Volumetric flow rate deviation alarm. |

---

#### Temperature Loop Tags:
| Tag | Meaning | Mounting / Physical Device | Function |
| :--- | :--- | :--- | :--- |
| **`TE`** | Temperature Element | Thermowell Sheath | Pt100 RTD resistance sensor or Type K/J thermocouple. |
| **`TW`** | Temperature Well (Thermowell) | Welded/Flanged to Pipe | Pressure-retaining protective barstock sheath inserted in pipe. |
| **`TG`** | Temperature Gauge | Inserted in Thermowell | Local bimetallic dial thermometer. |
| **`TI`** | Temperature Indicator | Field Console / Dial | Local temperature indicator. |
| **`TT`** | Temperature Transmitter | Head-mounted on TW | Converts millivolt/ohm resistance to 4-20mA signal. |
| **`TIT`**| Temperature Indicating Transmitter | Field TW + Local LCD | Local digital temperature readout + 4-20mA HART output. |
| **`TC`** | Temperature Controller | DCS Control Loop | Modulates fuel or cooling utility to maintain temperature. |
| **`TIC`**| Temperature Indicating Controller | Control Room Console | Real-time temperature display and control valve positioning. |
| **`TR`** | Temperature Recorder | DCS Historian | Thermal gradient logging across reactors and exchangers. |
| **`TRC`**| Temperature Recording Controller | DCS Faceplate | Thermal profile recording combined with active temperature loop. |
| **`TSH`**| Temperature Switch High | Thermal Well | Closes contacts on overheating. |
| **`TSL`**| Temperature Switch Low | Thermal Well | Closes contacts on freezing/solidification risk. |
| **`TSHH`**| Temperature Switch High-High | Dedicated SIS Well | Hardwired thermal shutdown trip to cut off reactor heating. |
| **`TAH`**| Temperature Alarm High | DCS Annunciator | High temperature alert to board operator. |
| **`TAL`**| Temperature Alarm Low | DCS Annunciator | Low temperature alert to board operator. |

---

#### Analytical, Position, Speed, Vibration & Interlock Tags:
| Tag | Meaning | Process Application |
| :--- | :--- | :--- |
| **`AT` / `AIT`** | Analytical Indicating Transmitter | Analyzers for pH, conductivity, dissolved $O_2$, turbidity, gas chromatographs. |
| **`ZT` / `ZIT`** | Position Transmitter | Continuously measures valve stem opening percentage ($0–100\%$). |
| **`ZSC`** | Position Switch Closed | Proximity limit switch confirming valve is mechanically fully closed ($0\%$). |
| **`ZSO`** | Position Switch Open | Proximity limit switch confirming valve is mechanically fully open ($100\%$). |
| **`ZIO`** | Position Indicator Open | Optical flag or pilot light confirming valve is open. |
| **`ZIC`** | Position Indicator Closed | Optical flag or pilot light confirming valve is closed. |
| **`ST` / `SIT`** | Speed Indicating Transmitter | Turbine and compressor shaft RPM monitoring. |
| **`VT` / `VIT`** | Vibration Indicating Transmitter | Accelerometer measuring shaft displacement and bearing vibration ($mm/s$). |
| **`VSHH`** | Vibration Switch High-High | Emergency trip initiator protecting rotating machinery against catastrophic failure. |
| **`WT` / `WIT`** | Weight Indicating Transmitter | Load cells measuring silo, hopper, or tank batch weight. |
| **`I/P`** | Current-to-Pneumatic Transducer | Converts 4–20 mA electrical DCS control signal into 3–15 psi instrument air signal. |
| **`P/I`** | Pneumatic-to-Current Transducer | Converts 3–15 psi pneumatic signal to 4–20 mA electrical signal. |
| **`TY`** | Temperature Computing Relay | Microprocessor calculating temperature compensation or average $\Delta T$. |
| **`SDY`** | Shutdown Valve Relay | Solenoid de-energizing pilot valve that vents air to trip an `SDV`. |
| **`USD`** | Unit Shut Down | Emergency stop pushbutton or automated ESD master trip command. |

---

## 4. Mechanical Equipment Tagging Standards

All major machinery and process vessels follow standard alphanumeric equipment designations:

$$\mathbf{[Unit\text{ }Prefix]\text{ }-\text{ }[Equipment\text{ }Code]\text{ }-\text{ }[Sequence\text{ }Number][Train\text{ }Suffix]}$$
$$\text{Example: }\mathbf{27-P-101A}\quad(\text{Unit 27, Pump 101, Train A})$$

![Equipment Symbols](images/pid_standards/Equipmment-symbols.jpg)

### 4.1 Master Equipment Tag Reference Matrix

| Equipment Category | Standard Tag Codes | Equipment Types Covered | Typical Examples |
| :--- | :---: | :--- | :--- |
| **Pumps** | **`P` / `PMP`** | Centrifugal, In-line, Sump, Positive Displacement, Screw, Reciprocating, Gear, Submersible | `P-101A/B`, `PMP-204` |
| **Compressors** | **`C` / `CMP` / `K`** | Centrifugal, Axial, Reciprocating, Rotary Screw gas compressors | `C-101`, `K-201A`, `CMP-301` |
| **Blowers & Fans** | **`BLW` / `FN` / `B`** | Air blowers, fin-fan coolers, induced/forced draft boiler fans | `BLW-101`, `FN-202`, `B-401` |
| **Storage Tanks** | **`TK` / `T`** | Atmospheric cone roof, dome roof, floating roof, open top, cryogenic double wall | `TK-101`, `T-305`, `TK-5001` |
| **Pressure Vessels & Drums**| **`V` / `D`** | Horizontal separators, reflux drums, flash drums, knockout pots | `V-101`, `D-201`, `V-305` |
| **Columns & Towers** | **`C` / `COL` / `T`** | Distillation columns, fractionators, absorption scrubbers, stripping towers | `C-201`, `COL-101`, `T-102` |
| **Heat Exchangers** | **`E` / `HEX`** | Shell & tube, plate & frame, air-cooled, double pipe, spiral, hairpin | `E-101A/B`, `HEX-204` |
| **Reboilers** | **`RBL` / `E`** | Kettle reboilers, thermosiphon reboilers, falling film evaporators | `E-105`, `RBL-201` |
| **Furnaces & Fired Heaters**| **`H` / `F`** | Crude preheat furnaces, steam cracking reformers, thermal oxidizers | `H-101`, `F-201` |
| **Boilers & Generators** | **`B` / `BLR` / `SG`** | Water tube boilers, fire tube package boilers, Heat Recovery Steam Generators (HRSG)| `B-101`, `BLR-200`, `SG-301` |
| **Chemical Reactors** | **`R` / `RCT`** | Continuous Stirred Tank (CSTR), Tubular, Fixed-bed catalytic, Fluidized-bed | `R-101`, `RCT-202` |
| **Mixers & Agitators** | **`AG` / `M` / `MX`** | Impeller agitators, top-entry mixers, in-line homogenizers, paddle blenders | `AG-101`, `M-201`, `MX-301` |
| **Filters & Strainers** | **`F` / `FLT` / `STR`**| Cartridge filters, bag filters, dual basket strainers, sand filters | `F-101A/B`, `STR-204` |
| **Conveyors & Solids Feeders**| **`CV` / `FD` / `HPR`**| Screw conveyors, belt conveyors, bucket elevators, vibrating hoppers, feed bins | `CV-101`, `HPR-201` |
| **Prime Movers & Motors** | **`M` / `MT` / `DRV`** | 3-Phase Induction motors, steam turbines, gas turbine drivers | `M-101A`, `MT-201`, `DRV-301` |

---

## 5. Piping Lines & In-Line Specialty Item Tagging

![Process Line Tagging & Piping Class Table](images/pid_standards/Symbols-for-process-lines.jpg)

### 5.1 Process & Utility Line Tagging Syntax

The line tag specifies size, fluid service, piping class rating/metallurgy, unique loop number, and insulation:

$$\mathbf{3\text{''}-PG-A01-XXXX-H2\text{''}}$$

| Field | Example | Engineering Meaning |
| :--- | :---: | :--- |
| **Line Size** | `3"` (or `DN 80`) | Nominal Pipe Size (NPS) in inches or millimeters. |
| **Fluid Service Code** | `PG` | Process Gas service. |
| **Piping Specification** | `A01` | Class `A` (150# rating) + Material `01` (Carbon Steel). |
| **Line Sequence Number** | `XXXX` | Unique 4-digit line sequence number. |
| **Insulation & Tracing** | `H2"` | `H` = Heat Conservation duty, `2"` thick insulation jacket. |

#### Common Fluid Service Codes:
- `PG` = Process Gas | `PL` = Process Liquid | `HC` = Hydrocarbon | `FG` = Fuel Gas
- `CW` = Cooling Water Supply | `CWR` = Cooling Water Return | `BW` = Boiler Feed Water
- `IA` = Instrument Air | `PA` = Plant / Utility Air | `N2` = Nitrogen Purge
- `MS` = Medium Pressure Steam | `LS` = Low Pressure Steam | `SC` = Steam Condensate
- `DR` = Closed Drain | `VENT` = Atmospheric Vent | `FLR` = High Pressure Flare

#### Piping Specification Material & Rating Codes:
- **Flange Rating Letters**: `A` = 150# | `B` = 300# | `D` = 600# | `E` = 900# | `F` = 1500# | `G` = 2500#
- **Material Numbers**:
  - `01` = Carbon Steel | `01N` = CS + NACE Sour Service | `03` = Low-Temp CS ($-46^\circ C$)
  - `02` = Stainless Steel 304/304L | `04` = Stainless Steel 316/316L | `06` = Duplex (2205)
  - `08` = Super Duplex (2507) | `10` = Titanium | `11`/`12` = FRP / GRP Composite
  - `13` = PVC | `14` = Polypropylene (PP) | `15` = HDPE

---

### 5.2 Piping Specialty Items Tagging Matrix

In-line fittings that are neither standard valves nor simple pipe spools receive dedicated **Piping Specialty (SP)** tags:

| Tag Code | Specialty Item Name | Graphic Appearance | Technical Purpose & Location |
| :--- | :--- | :---: | :--- |
| **`SP`** | **Piping Specialty** | Box with diagonal `SP` | Non-standard proprietary inline component. |
| **`SB`** | **Spectacle Blind** | Figure-8 ring/disc (`8`) | Clamped between flanges for positive, visible open/closed physical isolation. |
| **`RO`** | **Restriction Orifice** | Parallel thick lines with hole | Uncalibrated thick plate bored to generate fixed pressure drop ($\Delta P$). |
| **`FO`** | **Flow Orifice Plate** | Flanged orifice assembly | Precision-machined sharp-edge plate paired with differential DP transmitters. |
| **`ST`** | **Steam Trap** | Enclosed bucket/float | Discharges condensed liquid water while preventing live steam escape. |
| **`FA`** | **Flame Arrestor** | Hexagonal mesh symbol | Crimped ribbon metal matrix quenching flames on tank vents. |
| **`MX`** | **Static Mixer** | Baffle tube | Fixed spiral baffles in pipe providing turbulent inline chemical blending. |
| **`TS`** | **Temporary Strainer** | Conical witch's hat | Installed upstream of pumps during plant commissioning to catch construction debris. |
| **`STR`** | **Permanent Strainer** | Y-body or basket (`Y`) | Continuous debris strainer protecting pump impellers and control valve trims. |
| **`SC`** | **Sample Cooler** | Coiled jacketed tube | Mini heat exchanger cooling process grab samples down to ambient temperature. |
| **`EJ`** | **Expansion Joint** | Bellows convolution (`〰〰`) | Absorbs thermal piping expansion and isolates pump vibrations. |
| **`FH`** | **Flexible Hose** | Braided hose line | Stainless steel braided hose for utility stations (nitrogen/air/steam). |
| **`TP`** | **Tie-in Point** | Diamond or flag with `TP` | Battery limit boundary interface connecting new expansion spools to existing plant. |

---

## 6. Complete Subsystem Walkthrough: Three-Phase Separator

![Three-Phase Separator Exemplification Scheme](images/pid_standards/PID-exemplification-scheme.jpg)

The diagram above models a complete **Three-Phase Production Separator System** with all standard valves, instrument loops, safety devices, and piping tags:

```mermaid
flowchart LR
    A["3-Phase Well Fluid Inlet"] --> B["Horizontal Separator Drum (V-101)"]
    
    subgraph Separator Internals
        B --> C["Demister Pad (Top Mist Eliminator)"]
        B --> D["Internal Vertical Weir Plate"]
        B --> E["Cruciform Vortex Breakers"]
    end
    
    C --> F["PT-101 -> PC-101 -> PV-101 (Gas Pressure Control)"]
    D --> G["Water Boot: LT-102 -> LC-102 -> LV-102 (Water Drain)"]
    D --> H["Oil Chamber: LT-103 -> LC-103 -> LV-103 (Oil Outlet)"]
    
    F --> I["Vapor Gas Header"]
    G --> J["Produced Water Disposal"]
    H --> K["Crude Oil Storage Tank"]
```

### 6.1 Subsystem Functional & Tagging Analysis

1. **Inlet Multiphase Header**:
   - Wellhead stream enters top inlet flanged nozzle with isolation valves.
   - Fluid hits the internal inlet momentum diverter: gas flashes into upper headspace, liquid drops to bottom reservoir.
2. **Vapor Head Pressure Control Loop**:
   - **`PT-101`** (Pressure Transmitter) senses vessel dome pressure.
   - Transmits 4-20mA signal to **`PC-101`** (Pressure Controller in DCS).
   - **`PC-101`** modulates **`PV-101`** (Pneumatic Control Valve, Fail-Closed) on vapor outlet to maintain constant backpressure.
   - An independent top flanged nozzle is connected to **`PSV-101`** (Pressure Safety Valve) routed directly to the high-pressure flare line.
3. **Internal Demister & Vortex Suppression**:
   - Gas passes through a wire-mesh **Demister Pad** that coalesces micro-droplets, preventing liquid carryover into the vapor line.
   - Bottom liquid discharge nozzles are equipped with cross-type **Vortex Breakers** to prevent fluid swirl and gas suction into transfer pumps.
4. **Water Compartment Interface Level Loop**:
   - Water settles in the upstream chamber before the vertical **Weir Plate**.
   - **`LT-102`** measures water-oil interface level and signals **`LC-102`**.
   - **`LC-102`** modulates water drain valve **`LV-102`** (equipped with dual block valves and manual throttling globe bypass).
5. **Oil Compartment Level Control Loop**:
   - Oil spills over the internal weir into the clean oil chamber.
   - **`LT-103`** measures oil level, signaling **`LC-103`** to throttle oil outlet control valve **`LV-103`**.
6. **Safety Interlocks & Isolation**:
   - High-integrity shutdown valve **`SDV-230`** with solenoid pilot **`SDY-230`** and position switches **`ZSC-230`** / **`ZSO-230`**.
   - Flanged **`SB`** (Spectacle Blinds) and double block-and-bleeders ensure zero-leakage isolation during turnaround inspections.

---

## 7. Machine Learning & Parser Integration Rules (OptiMES P&ID)

To bridge the gap between human drawings and automated CAD/P&ID extraction engines (such as the YOLO detector and `engineering_parser.py` / `pid_association.py` in OptiMES P&ID):

### 7.1 Regular Expression Extraction Engine

```python
# 1. Standard ISA Instrument Loops (e.g., PIC-105, TIT-8101, LIT-002, PAH-101)
INSTRUMENT_TAG_REGEX = re.compile(
    r'\b([A-Z]{1,2})([A-Z]{1,3})[- _]?(\d{2,5}[A-Z]?)\b'
)

# 2. Automated & Physical Valve Tags (e.g., BAV-0001, SDV-230, PCV-101, PSV-180001)
VALVE_TAG_REGEX = re.compile(
    r'\b(BAV|BFV|NRV|CKV|PSV|PRV|GLV|GAV|MOV|SOV|CV|FCV|PCV|TCV|LCV|XV|SDV|BDV|DBV|BV|PDV|DV|HCV|HV)[- _]?(\d{2,6}[A-Z]?)\b',
    re.IGNORECASE
)

# 3. Mechanical Equipment Tags (e.g., P-101A, TK-205, E-101B, V-101, K-201)
EQUIPMENT_TAG_REGEX = re.compile(
    r'\b(PMP|P|TK|T|V|D|HEX|E|BLW|CMP|K|R|COL|C|H|F|M|AG)[- _]?(\d{2,5}[A-Z]?)\b',
    re.IGNORECASE
)

# 4. Process Piping Line Callouts (e.g., 3"-PG-A01-1002-H2", 2"-CW-B04-0501)
LINE_CALLOUT_REGEX = re.compile(
    r'\b(\d+(?:\.\d+)?(?:\"|DN|MM)?)-([A-Z]{1,4})-([A-G]\d{2}[A-Z]?)-(\d{3,5}|[A-Z0-9]+)(?:-([A-Z]\d+(?:\"|MM)?))?\b',
    re.IGNORECASE
)
```

---

## 8. P&ID Verification & QA Checklist

When performing quality assurance or automated validation on P&IDs:
- [ ] **Valve Tags**: Are all automated valves assigned loop tags (`PV`, `LV`, `FV`, `TV`) and all manual valves assigned type tags (`BAV`, `GLV`, `GAV`)?
- [ ] **Fail-Safe Designation**: Does every pneumatic/hydraulic actuator indicate its fail-safe state (**FO**, **FC**, **FL**)?
- [ ] **Instrument Bubble Mounting**: Are locally mounted instruments shown with plain circles and control room DCS blocks enclosed in squares with horizontal lines?
- [ ] **Safety Overpressure Protection**: Does every pressure vessel have an independent **`PSV`** or **`PSE`** routed to flare/vent?
- [ ] **Independent Alarms & Trips**: Are emergency trips (`PSHH`, `LSLL`) physically separate from modulating control transmitters (`PT`, `LT`)?
- [ ] **Equipment Nomenclature**: Are parallel rotating machines differentiated with suffix letters (e.g. `P-101A` and `P-101B`)?
- [ ] **Piping Class Verification**: Do line callouts follow the `[Size]-[Service]-[Spec]-[Sequence]-[Insulation]` convention?
