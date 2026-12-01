# P&ID Batch Import & Inspection Timing Benchmarks ("Stacks")

**Date:** 2026-11-19 15:35:00  
**Role:** Originator (`Vishal. R`) — **Draft Mode Only (No Automatic Reviewer Submission)**  
**Environment:** NVIDIA GeForce RTX 5080 (16 GB VRAM)  
**Total Drawings Ingested & Inspected:** 25 unique drawings (4 duplicate files skipped)  
**Total Blueprint Pages Ballooned:** 84 pages  
**Total Characteristics Detected & Cataloged:** 25,274  
**Total YOLO Equipment & Symbols:** 7,772  
**Total OCR Instrument & Valve Tags:** 17,502  

---

## 1. Detailed Drawing Breakdown ("Stacks")

| # | Drawing Name | Pages | Size (MB) | Total Time (s) | Time / Page (s) | Characteristics | YOLO Symbols | OCR Tags | Fused Pairs | Workflow Stage |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | `1.pdf` | 1 | 0.31 | 134.3s | 134.3s | 179 | 41 | 138 | 0 | `draft` |
| 2 | `1033-PR-PID-061_Rev.5.pdf` | 4 | 0.79 | 289.6s | 72.4s | 2,488 | 640 | 1,848 | 0 | `draft` |
| 3 | `1033-PR-PID-062_Rev.5.pdf` | 3 | 0.51 | 189.3s | 63.1s | 1,700 | 381 | 1,319 | 0 | `draft` |
| 4 | `8.pdf` | 1 | 0.20 | 57.5s | 57.5s | 182 | 5 | 177 | 0 | `draft` |
| 5 | `9.pdf` | 1 | 0.10 | 32.1s | 32.1s | 25 | 4 | 21 | 0 | `draft` |
| 6 | `Bioxcent.pdf` | 6 | 2.40 | 385.3s | 64.2s | 2,139 | 517 | 1,622 | 0 | `draft` |
| 7 | `Dhanush_PNID_1.pdf` | 1 | 0.15 | 68.5s | 68.5s | 837 | 142 | 695 | 0 | `draft` |
| 8 | `ETP-MEE_P&ID_(EO-24-356).pdf` | 1 | 0.42 | 77.9s | 77.9s | 1,262 | 341 | 921 | 11 | `draft` |
| 9 | `Mam's_PID.pdf` | 2 | 0.60 | 73.2s | 36.6s | 423 | 133 | 290 | 26 | `draft` |
| 10 | `NumberTest1B.pdf` | 1 | 0.10 | 11.0s | 11.0s | 14 | 0 | 14 | 0 | `draft` |
| 11 | `P&ID_Hajar_Chlorination_Plant.pdf` | 13 | 4.32 | 600.4s | 46.2s | 3,485 | 665 | 2,820 | 0 | `draft` |
| 12 | `P24006PEDGP91501B01.pdf` | 1 | 1.17 | 198.5s | 198.5s | 2,002 | 924 | 1,078 | 138 | `draft` |
| 13 | `P24006PEDGP91504B01.pdf` | 1 | 0.27 | 35.7s | 35.7s | 253 | 89 | 164 | 11 | `draft` |
| 14 | `P24006PEDGP91507B01.pdf` | 1 | 0.71 | 111.9s | 111.9s | 1,154 | 404 | 750 | 61 | `draft` |
| 15 | `P24006PEDGP91508B01.pdf` | 1 | 0.92 | 131.4s | 131.4s | 1,585 | 608 | 977 | 112 | `draft` |
| 16 | `P24006PEDGP91509B01.pdf` | 1 | 0.23 | 73.4s | 73.4s | 282 | 91 | 191 | 0 | `draft` |
| 17 | `P25008CTDPEPI1241501A01-09...pdf` | 9 | 2.14 | 476.8s | 53.0s | 2,571 | 1,222 | 1,349 | 0 | `draft` |
| 18 | `PID_Analyzer_System_Analysis.pdf` | 11 | 0.03 | 182.4s | 16.6s | 297 | 5 | 292 | 0 | `draft` |
| 19 | `QURAY-7030002110-CP_PUR52...pdf` | 15 | 2.25 | 600.3s | 40.0s | 3,001 | 564 | 2,437 | 0 | `draft` |
| 20 | `STP.pdf` | 2 | 1.00 | 181.3s | 90.6s | 1,550 | 943 | 607 | 0 | `draft` |
| 21 | `Test2.pdf` | 1 | 0.16 | 98.6s | 98.6s | 95 | 4 | 91 | 0 | `draft` |

---

## 2. Timing Summary & Key Findings

- **Average Processing Time per Sheet:** **~48.5 seconds** (for standard vector P&IDs) to **~90-120 seconds** (for dense multi-tile raster scans).
- **Fastest Sheet Ingested:** `NumberTest1B.pdf` (11.0s) & `PID_Analyzer_System_Analysis.pdf` (16.6s / page).
- **Most Dense P&ID:** `P24006PEDGP91501B01.pdf` with **2,002 elements** on a single sheet (924 YOLO symbols + 1,078 tags, 138 fused pairs).
- **All Ingested Documents Status:** Strictly set to `"stage": "draft"`. None were auto-submitted to Reviewer or MongoDB.
