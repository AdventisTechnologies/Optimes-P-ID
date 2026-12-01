# P&ID Tag-to-Symbol Mapping Guide

This guide explains how to connect P&ID symbols (Valves, Instruments, Pumps, Tanks, Equipment) with their corresponding functional tags (e.g., `BV 180019`, `PSV 180001`, `FIT 101`), assign custom tag values, and use the high-contrast readability features.

---

## 1. Opening the Tag Mapping Section

1. Open your browser and navigate to the P&ID site:
   - **Primary URL**: [http://127.0.0.1:5500/](http://127.0.0.1:5500/)
   - **Alternative Port**: [http://127.0.0.1:7500/](http://127.0.0.1:7500/)
2. Ensure your document is selected in the top navigation bar (e.g., `Mam's_PID`).
3. In the right panel, click the **Tag Mapping** tab (indicated by the 🔗 link icon and count badge).

```
+-------------------------------------------------------------------------+
| [ P&ID Tag Table ]  [ Bill of Materials ]  [ 🔗 Tag Mapping ]  [ QA ]   |
+-------------------------------------------------------------------------+
```

---

## 2. Method A: Interactive Connector Mode on Canvas (Two-Step Mapping)

The interactive **Connector** toggle provides a focused, high-precision two-step process to manually connect an instrument to its tag callout. While the toggle is active, **only tags and instruments can be interacted with**, eliminating accidental clicks on lines, grid borders, or background geometry.

### Step-by-Step Workflow:
1. **Enable Connector Mode**:
   - In the **Tag Mapping** panel header, click the **`🔗 Connector: OFF`** toggle button.
   - It illuminates in luminous cyan: **`🔗 Connector: ON`**, and the helper banner appears:
     > `● Step 1: Click any Tag containing the serial number on canvas.`
   - Notice that the canvas restricts interactions strictly to valid **Tags** in this step.

2. **Step 1: Select the Tag (Serial Number)**:
   - Hover over the target tag callout or serial number text (e.g., `BV 180019`, `PDV 180001`, `180076`, `PIT 101`).
   - The tag lights up in **Luminous Electric Gold (`#FFE600`)** with the badge: `🏷️ Step 1: Click to select Tag`.
   - Click the tag. It locks into selected state with a glowing halo and updates the banner:
     > `🏷️ Step 1 Selected: Tag "180019" (#42). Step 2: Now click the target Instrument symbol to map...`
   - An elastic vector guideline dynamically follows your cursor from the selected Tag toward your target!

3. **Step 2: Select the Instrument Symbol**:
   - Move your cursor toward the target instrument (transmitter bubble, gauge, valve, pump, or equipment).
   - The canvas now restricts interactions strictly to valid **Instruments**.
   - Hovering over the instrument highlights it in emerald green with the badge: `⚙️ Click to map Instrument #7 to Tag "180019"`.
   - Click the instrument to complete the connection!
   - **Immediate Result**:
     - A permanent connector vector line is drawn between the tag and the instrument.
     - The instrument's card in the sidebar updates to **`● Mapped: 180019 (Manual)`**.
     - The mapping is instantly persisted to the backend server.
     - Connector mode smoothly resets back to Step 1 so you can immediately map the next tag and instrument!

4. **Changing Tag Selection or Exiting**:
   - If you clicked the wrong tag in Step 1, simply click another tag in Step 2; it will smoothly switch your selection.
   - Click **`Cancel`** in the banner or click **`Connector: ON`** again to toggle off and return to regular pan/zoom navigation.

---

## 3. Method B: Assigning Tags from the Sidebar Cards

If you prefer typing a tag name or choosing from the list of OCR detections detected on that sheet:

1. In the **Tag Mapping** list, find the component card you want to map (e.g., `#7 Ball Valve`).
2. **Assign a Value**:
   - **Option 1: Type a Custom Tag Name**:
     - Click the tag input box (`Tag name...`).
     - Type the exact tag string (e.g. `BV 180019`, `CUSTOM-VALVE-01`).
   - **Option 2: Select an Extracted OCR Tag**:
     - Click the dropdown menu next to the input (`Select OCR Tag...`).
     - Select from detected text labels extracted by OCR on that sheet.
3. **Click the Green `Assign` Button**:
   - The tag is immediately assigned to the symbol.
   - The canvas updates and draws the connector line linking the symbol and tag.
   - The AS9102 inspection table updates the item description to reflect the assigned tag.

---

## 4. High-Readability Hover Feature ("Gold Spotlight")

Technical P&ID diagrams are dense with text, lines, and symbols. To make reading tags effortless:

- **Move your mouse cursor over any tag or symbol on the canvas**:
  - The hovered element instantly illuminates in **Luminous Electric Gold (`#FFE600`)**.
  - Outer glow / soft shadow expands by **16px** for instant contrast against blueprint backgrounds.
  - The bounding box border thickens to **3.8px** with a warm gold fill (`rgba(255, 230, 0, 0.42)`).
  - A **High-Contrast Floating Badge** appears directly above the item:
    - **Background**: Solid jet-black (`#05070F`)
    - **Border**: 2px `#FFE600` gold
    - **Text**: Bold `#FFE600` text in larger typography
  - Connected vector lines light up in solid **#FFE600** with glowing circle endpoints.

- **Bidirectional Hover Sync**:
  - **Canvas to Sidebar**: Hovering over any element on the canvas automatically scrolls to and highlights the corresponding card in the Tag Mapping section and the row in the table.
  - **Sidebar to Canvas**: Hovering your mouse over any card in the Tag Mapping list or row in the FAI table instantly spotlights the symbol on the drawing canvas in luminous gold!

---

## 5. Locating Symbols Quickly on the Drawing

Each card has a blue **`Locate`** button:
- Click **`Locate`** on any card.
- The viewer smoothly pans and zooms directly to that component on the blueprint at 2.2× magnification and highlights it.

---

## 6. Unlinking and Reassigning Tags

- **To remove a tag connection**:
  - Find the mapped card and click the red **`✕`** (Unlink) button.
  - The connection line disappears, and the component returns to **Unconnected** status.
- **To change a tag**:
  - Simply type the new tag name in the input box and click **`Assign`**. It will overwrite the previous mapping.

---

## 7. Filtering and Searching Components

Use the filter bar at the top of the Tag Mapping panel:
- **`All (X)`**: Displays every detected valve, instrument, and equipment component.
- **`Mapped (X)`**: Displays only symbols that currently have an assigned tag.
- **`Unmapped (X)`**: Displays only symbols that are still waiting for a tag connection.
- **Search Bar**:
  - Type any tag name (e.g. `BV`, `180019`), symbol type, or balloon number (e.g. `7`) to filter in real time.

---

## 8. Saving and Persisting Mappings

Custom mappings are saved directly to the backend database / JSON storage:
1. Click the blue **`💾 Save Mappings`** button at the top of the Tag Mapping panel.
2. The mappings are written to `downloads/{document_id}_mappings.json`.
3. The AS9102 inspection report (`downloads/{document_id}_inspection_report.json`) is automatically updated so your assigned tags appear in exported CSV, Excel, and PDF reports.
4. Next time you open the document, your custom mappings are reloaded automatically!

---

## Summary of Controls & Shortcuts

| Action | Control / Method | Description |
|---|---|---|
| **Toggle Connect Mode** | `🔗 Connect Mode` Button | Switches on crosshair cursor for canvas click-to-connect |
| **Connect Symbol to Tag** | Click Symbol ➔ Click Tag | Directly links two items on the canvas |
| **Assign Tag via Sidebar** | Input + `Assign` Button | Type any custom tag or select from OCR tags |
| **Spotlight Tag for Readability** | Move mouse cursor over tag | Illuminates in `#FFE600` gold with black floating badge |
| **Locate Symbol on Canvas** | Blue `Locate` Button | Centers and zooms to the component on the drawing |
| **Unlink Tag** | Red `✕` Button | Clears the assigned tag from the component |
| **Save to Disk** | Blue `💾 Save Mappings` Button | Permanently saves mappings to the report |
