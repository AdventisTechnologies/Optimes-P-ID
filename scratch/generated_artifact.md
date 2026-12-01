# Structured Bill of Materials: Separated YOLO vs OCR Streams

> **Document**: `Mam's_PID.pdf` | **Total Detections**: 423 | **Drawing Sheets**: 2

---

## 🔍 Visual Problem Breakdown

In the original raw inspection report table, **YOLO deep learning bounding box symbols** (physical valve/instrument symbols) and **OCR alphanumeric text tags** (tag callouts) were interleaved chronologically by balloon number:

![Original Mixed Table](/C:/Users/Admin/.gemini/antigravity/brain/db786023-4928-4515-9521-7f6454d06dbe/original_mixed_table.png)

> [!NOTE]
> Notice in the original table how **Row #11** (`VALVE` symbol) and **Row #19** (`BV 180001` tag) are separated, while **Row #20** (`PDV 180019` tag) and **Row #21** (`VALVE` symbol) are jumbled together. Below, they are separated into distinct streams and then linked together in an associated engineering BOM.

---

## 📊 Stream Separation Summary

| Stream | Detection Engine | Count | Data Type | Primary Attributes |
| :--- | :--- | :---: | :--- | :--- |
| **Stream 1: YOLO Symbols** | YOLOv11 Object Detector | **114** | Physical graphical symbols | Valves (66), Instruments (26), Equipment (22) |
| **Stream 2: OCR Tags** | PaddleOCR Engine | **78** | Alphanumeric Loop Identifiers | Control Valves (`PDV`), Ball Valves (`BV`), Check Valves (`NRV`), Relief Valves (`PSV`) |
| **Stream 3: Process Lines** | OCR Text & Specs | **59** | Pipe Size & Material Specs | Diameter (`25 NB`), Schedule, Material (`UPVC`, `CS`) |
| **Stream 4: Fused BOM** | Bipartite Spatial Matcher | **52** | Associated Engineering Units | Physical Symbol ⟷ Verified Tag Code |

---

## 1️⃣ Stream 1: YOLO Detected Components & Instruments (Physical Symbols)

These entries represent physical engineering symbols detected graphically on the blueprint drawings by the YOLO deep learning model. They are arranged by **Sheet Number ➔ Component Category ➔ Y/X Coordinates**.

### Sheet 1: Physical YOLO Symbols (62 Detections)

| Balloon # | Category | Component Class | Coordinates (X, Y) | Bounding Box (W × H) | YOLO Confidence |
| :---: | :--- | :--- | :---: | :---: | :---: |
| **#71** | `EQUIPMENT` | MOTOR | `(898, 729)` | 30 × 30 px | **85.0%** |
| **#72** | `EQUIPMENT` | MOTOR | `(1113, 729)` | 30 × 30 px | **82.9%** |
| **#70** | `EQUIPMENT` | TANK | `(815, 776)` | 151 × 166 px | **73.0%** |
| **#76** | `EQUIPMENT` | MOTOR | `(1790, 798)` | 30 × 30 px | **84.9%** |
| **#80** | `EQUIPMENT` | TANK | `(1054, 896)` | 149 × 96 px | **91.8%** |
| **#85** | `EQUIPMENT` | TANK | `(1274, 916)` | 116 × 108 px | **19.7%** |
| **#88** | `EQUIPMENT` | MOTOR | `(2089, 945)` | 30 × 30 px | **77.7%** |
| **#96** | `EQUIPMENT` | MOTOR | `(1486, 971)` | 24 × 22 px | **29.1%** |
| **#99** | `EQUIPMENT` | TANK | `(2078, 1002)` | 54 × 22 px | **45.7%** |
| **#156** | `EQUIPMENT` | TANK | `(2648, 1698)` | 168 × 728 px | **35.6%** |
| **#159** | `EQUIPMENT` | TANK | `(1166, 1788)` | 246 × 132 px | **49.9%** |
| **#158** | `EQUIPMENT` | TANK | `(343, 1791)` | 256 × 320 px | **81.5%** |
| **#160** | `EQUIPMENT` | TANK | `(1967, 1791)` | 255 × 320 px | **58.6%** |
| **#12** | `INSTRUMENT` | INSTRUMENT | `(1642, 313)` | 44 × 43 px | **82.0%** |
| **#14** | `INSTRUMENT` | INSTRUMENT | `(2159, 320)` | 52 × 54 px | **87.6%** |
| **#15** | `INSTRUMENT` | INSTRUMENT | `(2211, 321)` | 52 × 52 px | **89.5%** |
| **#75** | `INSTRUMENT` | INSTRUMENT | `(1308, 816)` | 48 × 48 px | **83.2%** |
| **#82** | `INSTRUMENT` | INSTRUMENT | `(1809, 896)` | 56 × 15 px | **41.9%** |
| **#89** | `INSTRUMENT` | INSTRUMENT | `(2278, 917)` | 49 × 48 px | **90.2%** |
| **#146** | `INSTRUMENT` | INSTRUMENT | `(427, 1694)` | 48 × 48 px | **88.6%** |
| **#150** | `INSTRUMENT` | INSTRUMENT | `(1266, 1694)` | 48 × 48 px | **88.9%** |
| **#154** | `INSTRUMENT` | INSTRUMENT | `(2072, 1694)` | 48 × 48 px | **85.1%** |
| **#168** | `INSTRUMENT` | INSTRUMENT | `(775, 1899)` | 54 × 53 px | **88.4%** |
| **#170** | `INSTRUMENT` | INSTRUMENT | `(1588, 1899)` | 54 × 53 px | **89.3%** |
| **#172** | `INSTRUMENT` | INSTRUMENT | `(2397, 1899)` | 54 × 53 px | **89.5%** |
| **#11** | `VALVE` | VALVE | `(672, 351)` | 28 × 19 px | **73.6%** |
| **#24** | `VALVE` | VALVE | `(1651, 370)` | 25 × 22 px | **84.4%** |
| **#30** | `VALVE` | VALVE | `(2229, 379)` | 23 × 32 px | **79.2%** |
| **#21** | `VALVE` | VALVE | `(1567, 411)` | 18 × 26 px | **83.5%** |
| **#35** | `VALVE` | VALVE | `(2158, 420)` | 28 × 19 px | **78.8%** |
| **#31** | `VALVE` | VALVE | `(1643, 458)` | 18 × 26 px | **82.6%** |
| **#39** | `VALVE` | VALVE | `(1740, 481)` | 28 × 20 px | **83.0%** |
| **#37** | `VALVE` | VALVE | `(1567, 482)` | 18 × 26 px | **72.2%** |
| **#41** | `VALVE` | VALVE | `(1784, 482)` | 28 × 20 px | **35.4%** |
| **#45** | `VALVE` | VALVE | `(2108, 482)` | 28 × 19 px | **67.4%** |
| **#46** | `VALVE` | VALVE | `(2158, 482)` | 29 × 19 px | **81.6%** |
| **#42** | `VALVE` | VALVE | `(1996, 511)` | 19 × 27 px | **82.2%** |
| **#50** | `VALVE` | VALVE | `(1565, 544)` | 20 × 26 px | **79.6%** |
| **#58** | `VALVE` | VALVE | `(828, 691)` | 18 × 27 px | **86.3%** |
| **#61** | `VALVE` | VALVE | `(1077, 691)` | 19 × 28 px | **70.4%** |
| **#66** | `VALVE` | VALVE | `(441, 753)` | 19 × 26 px | **81.7%** |
| **#69** | `VALVE` | VALVE | `(745, 753)` | 19 × 26 px | **88.0%** |
| **#103** | `VALVE` | VALVE | `(2293, 978)` | 18 × 26 px | **85.4%** |
| **#93** | `VALVE` | VALVE | `(877, 992)` | 20 × 28 px | **82.1%** |
| **#95** | `VALVE` | VALVE | `(1468, 1008)` | 62 × 16 px | **47.3%** |
| **#100** | `VALVE` | VALVE | `(2200, 1016)` | 29 × 20 px | **80.3%** |
| **#98** | `VALVE` | VALVE | `(1999, 1018)` | 26 × 19 px | **81.3%** |
| **#102** | `VALVE` | VALVE | `(2257, 1018)` | 27 × 18 px | **74.6%** |
| **#106** | `VALVE` | VALVE | `(1154, 1065)` | 20 × 27 px | **84.7%** |
| **#116** | `VALVE` | VALVE | `(1612, 1084)` | 18 × 27 px | **83.6%** |
| **#176** | `VALVE` | VALVE | `(792, 1967)` | 19 × 25 px | **85.7%** |
| **#181** | `VALVE` | VALVE | `(1606, 1967)` | 18 × 25 px | **86.0%** |
| **#185** | `VALVE` | VALVE | `(2415, 1967)` | 18 × 25 px | **84.0%** |
| **#188** | `VALVE` | VALVE | `(852, 1999)` | 28 × 21 px | **85.5%** |
| **#193** | `VALVE` | VALVE | `(1665, 1999)` | 28 × 21 px | **80.6%** |
| **#198** | `VALVE` | VALVE | `(2474, 1999)` | 29 × 21 px | **78.0%** |
| **#190** | `VALVE` | VALVE | `(909, 2001)` | 27 × 18 px | **83.7%** |
| **#195** | `VALVE` | VALVE | `(1722, 2001)` | 28 × 19 px | **86.3%** |
| **#199** | `VALVE` | VALVE | `(2532, 2002)` | 27 × 18 px | **84.9%** |
| **#205** | `VALVE` | VALVE | `(280, 2049)` | 25 × 18 px | **71.7%** |
| **#208** | `VALVE` | VALVE | `(1097, 2049)` | 25 × 17 px | **69.1%** |
| **#211** | `VALVE` | VALVE | `(1902, 2049)` | 18 × 18 px | **80.6%** |

### Sheet 2: Physical YOLO Symbols (52 Detections)

| Balloon # | Category | Component Class | Coordinates (X, Y) | Bounding Box (W × H) | YOLO Confidence |
| :---: | :--- | :--- | :---: | :---: | :---: |
| **#250** | `EQUIPMENT` | MOTOR | `(1814, 353)` | 25 × 24 px | **46.1%** |
| **#255** | `EQUIPMENT` | PUMP | `(1795, 397)` | 63 × 69 px | **34.7%** |
| **#274** | `EQUIPMENT` | MOTOR | `(626, 632)` | 24 × 22 px | **49.6%** |
| **#286** | `EQUIPMENT` | TANK | `(896, 786)` | 222 × 238 px | **67.2%** |
| **#289** | `EQUIPMENT` | TANK | `(1394, 896)` | 415 × 230 px | **63.2%** |
| **#301** | `EQUIPMENT` | MOTOR | `(1954, 972)` | 30 × 30 px | **58.9%** |
| **#302** | `EQUIPMENT` | TANK | `(2276, 1002)` | 117 × 193 px | **61.5%** |
| **#310** | `EQUIPMENT` | TANK | `(1943, 1029)` | 51 × 51 px | **31.6%** |
| **#371** | `EQUIPMENT` | TANK | `(1279, 1789)` | 248 × 131 px | **77.0%** |
| **#248** | `INSTRUMENT` | INSTRUMENT | `(1570, 315)` | 44 × 45 px | **89.8%** |
| **#249** | `INSTRUMENT` | INSTRUMENT | `(1617, 315)` | 44 × 44 px | **89.2%** |
| **#247** | `INSTRUMENT` | INSTRUMENT | `(1405, 322)` | 45 × 45 px | **88.4%** |
| **#257** | `INSTRUMENT` | INSTRUMENT | `(457, 476)` | 48 × 48 px | **84.8%** |
| **#264** | `INSTRUMENT` | INSTRUMENT | `(953, 571)` | 49 × 48 px | **83.1%** |
| **#275** | `INSTRUMENT` | INSTRUMENT | `(1403, 636)` | 54 × 53 px | **78.5%** |
| **#292** | `INSTRUMENT` | INSTRUMENT | `(2386, 860)` | 46 × 48 px | **65.7%** |
| **#290** | `INSTRUMENT` | INSTRUMENT | `(2337, 896)` | 51 × 11 px | **74.5%** |
| **#318** | `INSTRUMENT` | INSTRUMENT | `(2105, 1097)` | 49 × 49 px | **90.2%** |
| **#313** | `INSTRUMENT` | INSTRUMENT | `(1266, 1129)` | 49 × 48 px | **88.2%** |
| **#317** | `INSTRUMENT` | INSTRUMENT | `(1954, 1132)` | 30 × 31 px | **78.7%** |
| **#342** | `INSTRUMENT` | INSTRUMENT | `(2340, 1335)` | 48 × 49 px | **90.6%** |
| **#367** | `INSTRUMENT` | INSTRUMENT | `(1358, 1694)` | 48 × 47 px | **83.9%** |
| **#379** | `INSTRUMENT` | INSTRUMENT | `(1706, 1899)` | 53 × 53 px | **89.3%** |
| **#246** | `VALVE` | VALVE | `(1368, 340)` | 19 × 27 px | **81.6%** |
| **#254** | `VALVE` | VALVE | `(1626, 373)` | 18 × 19 px | **56.0%** |
| **#252** | `VALVE` | VALVE | `(1418, 386)` | 20 × 27 px | **81.5%** |
| **#253** | `VALVE` | VALVE | `(1508, 419)` | 27 × 18 px | **81.9%** |
| **#262** | `VALVE` | VALVE | `(1454, 420)` | 28 × 19 px | **74.8%** |
| **#259** | `VALVE` | VALVE | `(1324, 458)` | 19 × 27 px | **85.2%** |
| **#268** | `VALVE` | VALVE | `(1650, 573)` | 26 × 18 px | **79.0%** |
| **#279** | `VALVE` | VALVE | `(773, 717)` | 28 × 19 px | **84.1%** |
| **#285** | `VALVE` | VALVE | `(1419, 735)` | 22 × 34 px | **34.2%** |
| **#288** | `VALVE` | VALVE | `(1192, 896)` | 25 × 18 px | **88.7%** |
| **#296** | `VALVE` | VALVE | `(2349, 916)` | 22 × 25 px | **67.2%** |
| **#293** | `VALVE` | VALVE | `(1128, 951)` | 18 × 26 px | **89.5%** |
| **#303** | `VALVE` | VALVE | `(2354, 964)` | 16 × 23 px | **85.3%** |
| **#309** | `VALVE` | VALVE | `(1867, 1045)` | 26 × 18 px | **89.8%** |
| **#312** | `VALVE` | VALVE | `(2009, 1045)` | 28 × 18 px | **84.0%** |
| **#305** | `VALVE` | VALVE | `(1115, 1052)` | 27 × 19 px | **85.4%** |
| **#314** | `VALVE` | VALVE | `(1281, 1087)` | 20 × 28 px | **78.5%** |
| **#323** | `VALVE` | VALVE | `(2120, 1157)` | 18 × 27 px | **85.1%** |
| **#327** | `VALVE` | VALVE | `(2020, 1204)` | 29 × 21 px | **76.5%** |
| **#330** | `VALVE` | VALVE | `(2080, 1205)` | 27 × 20 px | **78.8%** |
| **#325** | `VALVE` | VALVE | `(1867, 1206)` | 26 × 19 px | **87.5%** |
| **#332** | `VALVE` | VALVE | `(2201, 1222)` | 20 × 29 px | **86.0%** |
| **#335** | `VALVE` | VALVE | `(2276, 1222)` | 11 × 26 px | **84.4%** |
| **#341** | `VALVE` | VALVE | `(2276, 1284)` | 7 × 25 px | **35.2%** |
| **#345** | `VALVE` | VALVE | `(2354, 1395)` | 18 × 26 px | **82.0%** |
| **#382** | `VALVE` | VALVE | `(1724, 1967)` | 18 × 25 px | **82.7%** |
| **#388** | `VALVE` | VALVE | `(1782, 1999)` | 29 × 21 px | **79.7%** |
| **#390** | `VALVE` | VALVE | `(1841, 2002)` | 26 × 18 px | **81.0%** |
| **#397** | `VALVE` | VALVE | `(1210, 2049)` | 26 × 18 px | **80.4%** |

---

## 2️⃣ Stream 2: OCR Extracted Instrument & Valve Tags (Alphanumeric Identifiers)

These entries represent alphanumeric instrument and valve tags extracted from the drawing text layer by the high-precision OCR engine. They are arranged by **Functional Tag Prefix ➔ Tag Number**.

| Balloon # | Sheet | Tag Code | Functional Family | Canonical Description | Coordinates (X, Y) | OCR Confidence |
| :---: | :---: | :--- | :--- | :--- | :---: | :---: |
| **#32** | Sheet 1 | **`180018`** | Other Valve / Tag | Engineering Tag | `(1674, 456)` | **100.0%** |
| **#19** | Sheet 1 | **`BV 180001`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180001) | `(666, 369)` | **100.0%** |
| **#22** | Sheet 1 | **`BV 180001`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180001) | `(1644, 405)` | **99.9%** |
| **#68** | Sheet 1 | **`BV 180004`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180004) | `(709, 742)` | **100.0%** |
| **#65** | Sheet 1 | **`BV 180004`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180004) | `(407, 744)` | **100.0%** |
| **#57** | Sheet 1 | **`BV 180007`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180007) | `(792, 681)` | **100.0%** |
| **#94** | Sheet 1 | **`BV 180008`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180008) | `(895, 987)` | **100.0%** |
| **#107** | Sheet 1 | **`BV 180010`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180010) | `(1174, 1054)` | **99.9%** |
| **#110** | Sheet 1 | **`BV 180011`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180011) | `(1576, 1077)` | **99.9%** |
| **#97** | Sheet 1 | **`BV 180012`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180012) | `(1987, 986)` | **100.0%** |
| **#101** | Sheet 1 | **`BV 180013`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180013) | `(2247, 986)` | **99.9%** |
| **#43** | Sheet 1 | **`BV 180014`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180014) | `(2014, 504)` | **99.9%** |
| **#44** | Sheet 1 | **`BV 180015`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180015) | `(2100, 496)` | **100.0%** |
| **#104** | Sheet 1 | **`BV 180021`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180021) | `(2306, 968)` | **100.0%** |
| **#207** | Sheet 1 | **`BV 180066`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180066) | `(1092, 2066)` | **100.0%** |
| **#182** | Sheet 1 | **`BV 180067`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180067) | `(1621, 1957)` | **100.0%** |
| **#194** | Sheet 1 | **`BV 180068`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180068) | `(1713, 2019)` | **100.0%** |
| **#204** | Sheet 1 | **`BV 180076`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180076) | `(273, 2065)` | **100.0%** |
| **#210** | Sheet 1 | **`BV 180076`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180076) | `(1898, 2066)` | **100.0%** |
| **#186** | Sheet 1 | **`BV 180077`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180077) | `(2430, 1956)` | **100.0%** |
| **#126** | Sheet 1 | **`DAF FLOCCULATION`** | Temperature Indicator / Transmitter | Temperature Sensor Loop (DAF FLOCCULATION) | `(1024, 1281)` | **99.8%** |
| **#118** | Sheet 1 | **`DAF RECIRCULATION`** | Temperature Indicator / Transmitter | Temperature Sensor Loop (DAF RECIRCULATION) | `(2031, 1082)` | **99.9%** |
| **#140** | Sheet 1 | **`DESCRIPTION`** | Pressure Indicator / Transmitter | Pressure Sensor Loop (DESCRIPTION) | `(2881, 1567)` | **99.9%** |
| **#142** | Sheet 1 | **`DOHASWRODESALINATIONPLANT`** | Level Indicator / Transmitter | Level Sensor Loop (DOHASWRODESALINATIONPLANT) | `(2799, 1624)` | **99.4%** |
| **#36** | Sheet 1 | **`DV 180001`** | Diaphragm / Drain Valve | Drain Valve (DV 180001) | `(1519, 534)` | **99.9%** |
| **#218** | Sheet 1 | **`FLOWDIAGRAMFOR50KLDPILOTPLANT`** | Pressure Indicator / Transmitter | Pressure Sensor Loop (FLOWDIAGRAMFOR50KLDPILOTPLANT) | `(2811, 2219)` | **99.6%** |
| **#153** | Sheet 1 | **`MANIUAL FILLING`** | Flow Indicator / Transmitter | Flow Sensor Loop (MANIUAL FILLING) | `(1838, 1702)` | **97.5%** |
| **#149** | Sheet 1 | **`MANUAL FILLING`** | Flow Indicator / Transmitter | Flow Sensor Loop (MANUAL FILLING) | `(1033, 1699)` | **99.9%** |
| **#145** | Sheet 1 | **`MANUAL FILLING`** | Flow Indicator / Transmitter | Flow Sensor Loop (MANUAL FILLING) | `(215, 1701)` | **99.9%** |
| **#112** | Sheet 1 | **`NRV 180001`** | Non-Return / Check Valve | One-Way Flow Check Valve (NRV 180001) | `(2193, 1032)` | **100.0%** |
| **#34** | Sheet 1 | **`NRV 180002`** | Non-Return / Check Valve | One-Way Flow Check Valve (NRV 180002) | `(2152, 451)` | **100.0%** |
| **#38** | Sheet 1 | **`NRV 180003`** | Non-Return / Check Valve | One-Way Flow Check Valve (NRV 180003) | `(1731, 501)` | **100.0%** |
| **#33** | Sheet 1 | **`NRV 180017`** | Non-Return / Check Valve | One-Way Flow Check Valve (NRV 180017) | `(1736, 463)` | **100.0%** |
| **#178** | Sheet 1 | **`NRV 180077`** | Non-Return / Check Valve | One-Way Flow Check Valve (NRV 180077) | `(824, 1956)` | **100.0%** |
| **#20** | Sheet 1 | **`PDV 180019`** | Pressure Differential Control Valve | Automated Control Valve (PDV 180019) | `(1513, 400)` | **100.0%** |
| **#167** | Sheet 1 | **`THIS DRAWING IS THE PROPERTY OF VATECH WABAG AND MUST NOT BE COPIED IN WHOLE`** | Pressure Indicator / Transmitter | Pressure Sensor Loop (THIS DRAWING IS THE PROPERTY OF VATECH WABAG AND MUST NOT BE COPIED IN WHOLE) | `(97, 1867)` | **97.6%** |
| **#143** | Sheet 1 | **`WITHRECARBONATIONSYSTEM`** | Temperature Indicator / Transmitter | Temperature Sensor Loop (WITHRECARBONATIONSYSTEM) | `(2819, 1648)` | **99.4%** |
| **#329** | Sheet 2 | **`180002`** | Other Valve / Tag | Engineering Tag | `(2074, 1243)` | **98.5%** |
| **#287** | Sheet 2 | **`AT SAFE LOCATION`** | Temperature Indicator / Transmitter | Temperature Sensor Loop (AT SAFE LOCATION) | `(2265, 838)` | **98.6%** |
| **#300** | Sheet 2 | **`BV 180012`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180012) | `(1858, 1013)` | **100.0%** |
| **#322** | Sheet 2 | **`BV 180012`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180012) | `(1859, 1174)` | **100.0%** |
| **#284** | Sheet 2 | **`BV 180026`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180026) | `(760, 735)` | **100.0%** |
| **#294** | Sheet 2 | **`BV 180028`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180028) | `(1144, 939)` | **99.9%** |
| **#304** | Sheet 2 | **`BV 180029`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180029) | `(1104, 1071)` | **100.0%** |
| **#295** | Sheet 2 | **`BV 180030`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180030) | `(1183, 913)` | **100.0%** |
| **#261** | Sheet 2 | **`BV 180031`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180031) | `(1451, 441)` | **100.0%** |
| **#251** | Sheet 2 | **`BV 180032`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180032) | `(1388, 379)` | **100.0%** |
| **#245** | Sheet 2 | **`BV 180033`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180033) | `(1334, 332)` | **99.9%** |
| **#258** | Sheet 2 | **`BV 180034`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180034) | `(1290, 448)` | **100.0%** |
| **#267** | Sheet 2 | **`BV 180036`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180036) | `(1643, 589)` | **100.0%** |
| **#324** | Sheet 2 | **`BV 180040`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180040) | `(2134, 1146)` | **100.0%** |
| **#297** | Sheet 2 | **`BV 180041`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180041) | `(2370, 956)` | **99.8%** |
| **#333** | Sheet 2 | **`BV 180042`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180042) | `(2221, 1212)` | **100.0%** |
| **#336** | Sheet 2 | **`BV 180043`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180043) | `(2283, 1209)` | **100.0%** |
| **#346** | Sheet 2 | **`BV 180044`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180044) | `(2371, 1386)` | **100.0%** |
| **#308** | Sheet 2 | **`BV 180055`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180055) | `(1296, 1078)` | **100.0%** |
| **#396** | Sheet 2 | **`BV 180076`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180076) | `(1204, 2066)` | **99.9%** |
| **#389** | Sheet 2 | **`BV 180078`** | Ball Valve (Isolation) | Quarter-Turn Ball Valve (BV 180078) | `(1832, 2019)` | **99.9%** |
| **#361** | Sheet 2 | **`DESCRIPTION`** | Pressure Indicator / Transmitter | Pressure Sensor Loop (DESCRIPTION) | `(2881, 1567)` | **99.9%** |
| **#363** | Sheet 2 | **`DOHASWRODESALINATIONPLANT`** | Level Indicator / Transmitter | Level Sensor Loop (DOHASWRODESALINATIONPLANT) | `(2799, 1624)` | **99.5%** |
| **#339** | Sheet 2 | **`FILTER`** | Flow Indicator / Transmitter | Flow Sensor Loop (FILTER) | `(2387, 1243)` | **99.8%** |
| **#263** | Sheet 2 | **`FILTER AIR SCOURING`** | Flow Indicator / Transmitter | Flow Sensor Loop (FILTER AIR SCOURING) | `(1748, 474)` | **99.3%** |
| **#277** | Sheet 2 | **`FILTER FEED`** | Flow Indicator / Transmitter | Flow Sensor Loop (FILTER FEED) | `(704, 682)` | **99.9%** |
| **#307** | Sheet 2 | **`FILTERED WATER`** | Flow Indicator / Transmitter | Flow Sensor Loop (FILTERED WATER) | `(1149, 1062)` | **99.8%** |
| **#321** | Sheet 2 | **`FILTERED WATER STORAGE TANK`** | Flow Indicator / Transmitter | Flow Sensor Loop (FILTERED WATER STORAGE TANK) | `(1479, 1140)` | **98.6%** |
| **#242** | Sheet 2 | **`LOCATION`** | Temperature Indicator / Transmitter | Temperature Sensor Loop (LOCATION) | `(1339, 283)` | **99.8%** |
| **#244** | Sheet 2 | **`LOCATION`** | Temperature Indicator / Transmitter | Temperature Sensor Loop (LOCATION) | `(1513, 284)` | **99.9%** |
| **#365** | Sheet 2 | **`MANUAL FILLING`** | Flow Indicator / Transmitter | Flow Sensor Loop (MANUAL FILLING) | `(1143, 1701)` | **99.8%** |
| **#311** | Sheet 2 | **`NRV 180001`** | Non-Return / Check Valve | One-Way Flow Check Valve (NRV 180001) | `(2002, 1062)` | **99.9%** |
| **#326** | Sheet 2 | **`NRV 180001`** | Non-Return / Check Valve | One-Way Flow Check Valve (NRV 180001) | `(2012, 1222)` | **100.0%** |
| **#387** | Sheet 2 | **`NRV 180009`** | Non-Return / Check Valve | One-Way Flow Check Valve (NRV 180009) | `(1777, 2019)` | **100.0%** |
| **#384** | Sheet 2 | **`NRV 180077`** | Non-Return / Check Valve | One-Way Flow Check Valve (NRV 180077) | `(1751, 1956)` | **99.7%** |
| **#405** | Sheet 2 | **`PROCESSFLOWDIAGRAMFOR50KLDPILOTPLANT`** | Pressure Indicator / Transmitter | Pressure Sensor Loop (PROCESSFLOWDIAGRAMFOR50KLDPILOTPLANT) | `(2706, 2221)` | **99.5%** |
| **#291** | Sheet 2 | **`PSV 180002`** | Pressure Safety Valve | Safety Relief Valve (PSV 180002) | `(2341, 857)` | **99.9%** |
| **#378** | Sheet 2 | **`THIS DRAWING IS THE PROPERTY OF VATECH WABAG AND MUST NOT BE COPIED IN WHOLE`** | Pressure Indicator / Transmitter | Pressure Sensor Loop (THIS DRAWING IS THE PROPERTY OF VATECH WABAG AND MUST NOT BE COPIED IN WHOLE) | `(95, 1867)` | **98.1%** |
| **#404** | Sheet 2 | **`TITLE:`** | Temperature Indicator / Transmitter | Temperature Sensor Loop (TITLE:) | `(2660, 2196)` | **99.6%** |
| **#348** | Sheet 2 | **`TO TREATED FILTERATE`** | Flow Indicator / Transmitter | Flow Sensor Loop (TO TREATED FILTERATE) | `(2421, 1462)` | **99.3%** |
| **#364** | Sheet 2 | **`WITHRECARBONATIONSYSTEM`** | Temperature Indicator / Transmitter | Temperature Sensor Loop (WITHRECARBONATIONSYSTEM) | `(2819, 1648)` | **99.4%** |

---

## 3️⃣ Stream 3: Fused Engineering Bill of Materials (Component ⟷ Tag Spatial Associations)

This is the optimal engineering synthesis where each **physical symbol from Stream 1 (YOLO)** is paired with its **adjacent alphanumeric identifier from Stream 2 (OCR)** using bipartite spatial optimization.

| Assoc # | Sheet | Physical Symbol (YOLO) | Alphanumeric Tag (OCR) | Canonical ISA Description | Location (X, Y) | Combined Confidence |
| :---: | :---: | :--- | :--- | :--- | :---: | :---: |
| **01** | Sheet 1 | YOLO #11 (`VALVE`) | OCR #19 (`BV 180001`) | **Ball Valve #180001** | `(672, 351)` | **73.6%** |
| **02** | Sheet 1 | YOLO #24 (`VALVE`) | OCR #22 (`BV 180001`) | **Ball Valve #180001** | `(1651, 370)` | **84.4%** |
| **03** | Sheet 1 | YOLO #66 (`VALVE`) | OCR #65 (`BV 180004`) | **Ball Valve #180004** | `(441, 753)` | **81.7%** |
| **04** | Sheet 1 | YOLO #69 (`VALVE`) | OCR #68 (`BV 180004`) | **Ball Valve #180004** | `(745, 753)` | **88.0%** |
| **05** | Sheet 1 | YOLO #58 (`VALVE`) | OCR #57 (`BV 180007`) | **Ball Valve #180007** | `(828, 691)` | **86.3%** |
| **06** | Sheet 1 | YOLO #93 (`VALVE`) | OCR #94 (`BV 180008`) | **Ball Valve #180008** | `(877, 992)` | **82.1%** |
| **07** | Sheet 1 | YOLO #106 (`VALVE`) | OCR #107 (`BV 180010`) | **Ball Valve #180010** | `(1154, 1065)` | **84.7%** |
| **08** | Sheet 1 | YOLO #116 (`VALVE`) | OCR #110 (`BV 180011`) | **Ball Valve #180011** | `(1612, 1084)` | **83.6%** |
| **09** | Sheet 1 | YOLO #98 (`VALVE`) | OCR #97 (`BV 180012`) | **Ball Valve #180012** | `(1999, 1018)` | **81.3%** |
| **10** | Sheet 1 | YOLO #102 (`VALVE`) | OCR #101 (`BV 180013`) | **Ball Valve #180013** | `(2257, 1018)` | **74.6%** |
| **11** | Sheet 1 | YOLO #42 (`VALVE`) | OCR #43 (`BV 180014`) | **Ball Valve #180014** | `(1996, 511)` | **82.2%** |
| **12** | Sheet 1 | YOLO #45 (`VALVE`) | OCR #44 (`BV 180015`) | **Ball Valve #180015** | `(2108, 482)` | **67.4%** |
| **13** | Sheet 1 | YOLO #103 (`VALVE`) | OCR #104 (`BV 180021`) | **Ball Valve #180021** | `(2293, 978)` | **85.4%** |
| **14** | Sheet 1 | YOLO #208 (`VALVE`) | OCR #207 (`BV 180066`) | **Ball Valve #180066** | `(1097, 2049)` | **69.1%** |
| **15** | Sheet 1 | YOLO #181 (`VALVE`) | OCR #182 (`BV 180067`) | **Ball Valve #180067** | `(1606, 1967)` | **86.0%** |
| **16** | Sheet 1 | YOLO #195 (`VALVE`) | OCR #194 (`BV 180068`) | **Ball Valve #180068** | `(1722, 2001)` | **86.3%** |
| **17** | Sheet 1 | YOLO #205 (`VALVE`) | OCR #204 (`BV 180076`) | **Ball Valve #180076** | `(280, 2049)` | **71.7%** |
| **18** | Sheet 1 | YOLO #211 (`VALVE`) | OCR #210 (`BV 180076`) | **Ball Valve #180076** | `(1902, 2049)` | **80.6%** |
| **19** | Sheet 1 | YOLO #185 (`VALVE`) | OCR #186 (`BV 180077`) | **Ball Valve #180077** | `(2415, 1967)` | **84.0%** |
| **20** | Sheet 1 | YOLO #50 (`VALVE`) | OCR #36 (`DV 180001`) | **Diaphragm Valve #180001** | `(1565, 544)` | **79.6%** |
| **21** | Sheet 1 | YOLO #100 (`VALVE`) | OCR #112 (`NRV 180001`) | **Non-Return / Check Valve #180001** | `(2200, 1016)` | **80.3%** |
| **22** | Sheet 1 | YOLO #46 (`VALVE`) | OCR #34 (`NRV 180002`) | **Non-Return / Check Valve #180002** | `(2158, 482)` | **81.6%** |
| **23** | Sheet 1 | YOLO #39 (`VALVE`) | OCR #38 (`NRV 180003`) | **Non-Return / Check Valve #180003** | `(1740, 481)` | **83.0%** |
| **24** | Sheet 1 | YOLO #41 (`VALVE`) | OCR #33 (`NRV 180017`) | **Non-Return / Check Valve #180017** | `(1784, 482)` | **35.4%** |
| **25** | Sheet 1 | YOLO #188 (`VALVE`) | OCR #178 (`NRV 180077`) | **Non-Return / Check Valve #180077** | `(852, 1999)` | **85.5%** |
| **26** | Sheet 1 | YOLO #21 (`VALVE`) | OCR #20 (`PDV 180019`) | **Pressure Differential Control Valve #180019** | `(1567, 411)` | **83.5%** |
| **27** | Sheet 1 | YOLO #31 (`VALVE`) | OCR #32 (`180018`) | **Item Tag #180018** | `(1643, 458)` | **82.6%** |
| **28** | Sheet 2 | YOLO #309 (`VALVE`) | OCR #300 (`BV 180012`) | **Ball Valve #180012** | `(1867, 1045)` | **89.8%** |
| **29** | Sheet 2 | YOLO #325 (`VALVE`) | OCR #322 (`BV 180012`) | **Ball Valve #180012** | `(1867, 1206)` | **87.5%** |
| **30** | Sheet 2 | YOLO #279 (`VALVE`) | OCR #284 (`BV 180026`) | **Ball Valve #180026** | `(773, 717)` | **84.1%** |
| **31** | Sheet 2 | YOLO #293 (`VALVE`) | OCR #294 (`BV 180028`) | **Ball Valve #180028** | `(1128, 951)` | **89.5%** |
| **32** | Sheet 2 | YOLO #305 (`VALVE`) | OCR #304 (`BV 180029`) | **Ball Valve #180029** | `(1115, 1052)` | **85.4%** |
| **33** | Sheet 2 | YOLO #288 (`VALVE`) | OCR #295 (`BV 180030`) | **Ball Valve #180030** | `(1192, 896)` | **88.7%** |
| **34** | Sheet 2 | YOLO #262 (`VALVE`) | OCR #261 (`BV 180031`) | **Ball Valve #180031** | `(1454, 420)` | **74.8%** |
| **35** | Sheet 2 | YOLO #252 (`VALVE`) | OCR #251 (`BV 180032`) | **Ball Valve #180032** | `(1418, 386)` | **81.5%** |
| **36** | Sheet 2 | YOLO #246 (`VALVE`) | OCR #245 (`BV 180033`) | **Ball Valve #180033** | `(1368, 340)` | **81.6%** |
| **37** | Sheet 2 | YOLO #259 (`VALVE`) | OCR #258 (`BV 180034`) | **Ball Valve #180034** | `(1324, 458)` | **85.2%** |
| **38** | Sheet 2 | YOLO #268 (`VALVE`) | OCR #267 (`BV 180036`) | **Ball Valve #180036** | `(1650, 573)` | **79.0%** |
| **39** | Sheet 2 | YOLO #318 (`INSTRUMENT`) | OCR #324 (`BV 180040`) | **Ball Valve #180040** | `(2105, 1097)` | **90.2%** |
| **40** | Sheet 2 | YOLO #303 (`VALVE`) | OCR #297 (`BV 180041`) | **Ball Valve #180041** | `(2354, 964)` | **85.3%** |
| **41** | Sheet 2 | YOLO #332 (`VALVE`) | OCR #333 (`BV 180042`) | **Ball Valve #180042** | `(2201, 1222)` | **86.0%** |
| **42** | Sheet 2 | YOLO #335 (`VALVE`) | OCR #336 (`BV 180043`) | **Ball Valve #180043** | `(2276, 1222)` | **84.4%** |
| **43** | Sheet 2 | YOLO #345 (`VALVE`) | OCR #346 (`BV 180044`) | **Ball Valve #180044** | `(2354, 1395)` | **82.0%** |
| **44** | Sheet 2 | YOLO #314 (`VALVE`) | OCR #308 (`BV 180055`) | **Ball Valve #180055** | `(1281, 1087)` | **78.5%** |
| **45** | Sheet 2 | YOLO #397 (`VALVE`) | OCR #396 (`BV 180076`) | **Ball Valve #180076** | `(1210, 2049)` | **80.4%** |
| **46** | Sheet 2 | YOLO #390 (`VALVE`) | OCR #389 (`BV 180078`) | **Ball Valve #180078** | `(1841, 2002)` | **81.0%** |
| **47** | Sheet 2 | YOLO #312 (`VALVE`) | OCR #311 (`NRV 180001`) | **Non-Return / Check Valve #180001** | `(2009, 1045)` | **84.0%** |
| **48** | Sheet 2 | YOLO #327 (`VALVE`) | OCR #326 (`NRV 180001`) | **Non-Return / Check Valve #180001** | `(2020, 1204)` | **76.5%** |
| **49** | Sheet 2 | YOLO #388 (`VALVE`) | OCR #387 (`NRV 180009`) | **Non-Return / Check Valve #180009** | `(1782, 1999)` | **79.7%** |
| **50** | Sheet 2 | YOLO #379 (`INSTRUMENT`) | OCR #384 (`NRV 180077`) | **Non-Return / Check Valve #180077** | `(1706, 1899)` | **89.3%** |
| **51** | Sheet 2 | YOLO #290 (`INSTRUMENT`) | OCR #291 (`PSV 180002`) | **Pressure Safety Valve #180002** | `(2337, 896)` | **74.5%** |
| **52** | Sheet 2 | YOLO #330 (`VALVE`) | OCR #329 (`180002`) | **Item Tag #180002** | `(2080, 1205)` | **78.8%** |

---

## 4️⃣ Stream 4: Piping Line Specifications (Process Lines)

Extracted pipeline tags specifying nominal pipe size (NB), pressure schedule, and piping metallurgy:

| Balloon # | Sheet | Line Specification | Nominal Bore | Metallurgy / Schedule | Coordinates (X, Y) | Confidence |
| :---: | :---: | :--- | :---: | :--- | :---: | :---: |
| **#9** | Sheet 1 | **`25 NB-UPVC`** | 25 NB | -UPVC | `(1679, 282)` | **99.0%** |
| **#10** | Sheet 1 | **`15 NB-SS316`** | 15 NB | -SS316 | `(383, 339)` | **99.5%** |
| **#13** | Sheet 1 | **`LPRESSURE 15 NB`** | LPRESSURE 15 NB |  | `(1658, 346)` | **93.7%** |
| **#29** | Sheet 1 | **`15 NB 180016`** | 15 NB | 180016 | `(2097, 395)` | **95.3%** |
| **#16** | Sheet 1 | **`AIR COMPRESSOR`** | Standard | Piping Spec | `(187, 396)` | **99.6%** |
| **#47** | Sheet 1 | **`15 NB-SS316`** | 15 NB | -SS316 | `(2196, 521)` | **99.5%** |
| **#40** | Sheet 1 | **`15 NB-UPVC`** | 15 NB | -UPVC | `(1770, 536)` | **99.6%** |
| **#51** | Sheet 1 | **`15NB-SS316`** | 15 NB | -SS316 | `(1705, 540)` | **99.4%** |
| **#52** | Sheet 1 | **`15 NB-UPVC`** | 15 NB | -UPVC | `(2019, 559)` | **99.7%** |
| **#54** | Sheet 1 | **`15 NB-UPVC`** | 15 NB | -UPVC | `(553, 641)` | **99.9%** |
| **#59** | Sheet 1 | **`50NB-UPVC`** | 50 NB | -UPVC | `(958, 689)` | **96.4%** |
| **#60** | Sheet 1 | **`50 NB-UPVC 日`** | 50 NB | -UPVC 日 | `(965, 700)` | **99.7%** |
| **#73** | Sheet 1 | **`50 NB-UPVC`** | 50 NB | -UPVC | `(653, 806)` | **99.3%** |
| **#77** | Sheet 1 | **`25 NB-UPVC`** | 25 NB | -UPVC | `(2043, 806)` | **99.1%** |
| **#83** | Sheet 1 | **`100NB-UPVC`** | 100 NB | -UPVC | `(2042, 850)` | **98.8%** |
| **#81** | Sheet 1 | **`50 NB-UPVC`** | 50 NB | -UPVC | `(1210, 883)` | **99.4%** |
| **#86** | Sheet 1 | **`100 NB-UPVC 80 NB-UPVC`** | 100 NB | -UPVC 80 | `(1401, 934)` | **99.5%** |
| **#87** | Sheet 1 | **`40 NB-UPVC`** | 40 NB | -UPVC | `(1955, 939)` | **99.8%** |
| **#91** | Sheet 1 | **`40 NB-UPVC`** | 40 NB | -UPVC | `(764, 992)` | **98.6%** |
| **#105** | Sheet 1 | **`25NB-UPVC`** | 25 NB | -UPVC | `(871, 1042)` | **99.6%** |
| **#111** | Sheet 1 | **`50 NB-UPVC`** | 50 NB | -UPVC | `(1828, 1060)` | **99.1%** |
| **#113** | Sheet 1 | **`25 NB-UPVC`** | 25 NB | -UPVC | `(1071, 1094)` | **99.7%** |
| **#115** | Sheet 1 | **`80 NB-UPVC`** | 80 NB | -UPVC | `(1530, 1112)` | **99.3%** |
| **#120** | Sheet 1 | **`80 NB-UPVC`** | 80 NB | -UPVC | `(2061, 1165)` | **99.1%** |
| **#122** | Sheet 1 | **`50 NB-UPVC`** | 50 NB | -UPVC | `(1693, 1243)` | **99.6%** |
| **#133** | Sheet 1 | **`ISSUED FOR APPROVAL`** | Standard | Piping Spec | `(2863, 1540)` | **99.9%** |
| **#155** | Sheet 1 | **`25NB-CPVC`** | 25 NB | -CPVC | `(2168, 1698)` | **99.6%** |
| **#151** | Sheet 1 | **`25NB-UPVC`** | 25 NB | -UPVC | `(1368, 1701)` | **99.6%** |
| **#147** | Sheet 1 | **`25NB-UPVC`** | 25 NB | -UPVC | `(550, 1702)` | **99.2%** |
| **#173** | Sheet 1 | **`15NB-UPVC`** | 15 NB | -UPVC | `(2574, 1895)` | **99.9%** |