import urllib.request
import urllib.error

urls = [
    '/',
    '/assets/index-BjpYy6M3.js',
    '/assets/index-D1NQNVm0.css',
    '/assets/common_top_nav/OptiMES Logo.svg',
    '/assets/common_top_nav/Import Icon.svg',
    '/assets/common_top_nav/Export Icon.svg',
    '/assets/common_top_nav/Export Dropdown.svg',
    '/assets/common_top_nav/Export Dropdown PDF Icon.svg',
    '/assets/common_top_nav/Export Dropdown JSON Icon.svg',
    '/assets/common_top_nav/Export Dropdown CSV Icon.svg',
    '/assets/mapping/Search Icon.svg',
    '/assets/viewing_window/Change View Icon.svg',
    '/assets/viewing_window/Change View Icon - Active.svg',
    '/assets/viewing_window/Previous Page Navigation.svg',
    '/assets/viewing_window/Next Page Navigation.svg',
    '/assets/pid_diagram_clean.png',
    '/assets/viewing_window/Cursor Icon.svg',
    '/assets/viewing_window/Hand Icon.svg',
    '/assets/viewing_window/Fit Screen Icon.svg',
    '/assets/viewing_window/Bottom left Menu Divider.svg',
    '/assets/minimap_sheet.png',
    '/assets/module_window/Instrumentation Chevron Dropdown Icon.svg',
    '/assets/module_window/Instrumentation Top Section Minimize Icon.svg',
    '/assets/module_window/Instrumentation Top Section Maximize Icon.svg',
    '/assets/module_window/Instrument Checkbox Active.svg',
    '/assets/module_window/Instrument Checkbox Inactive.svg',
    '/assets/module_window/Valve Instrument Diagram.svg',
    '/assets/module_window/Motor Instrument Diagram.svg',
    '/assets/module_window/Instrument Diagram.svg',
    '/assets/module_window/Piping Instrument Diagram.svg',
    '/assets/module_window/Overall View Toggle Active.svg',
    '/assets/module_window/Overall View Toggle Inactive.svg',
    '/assets/mapping/Map Mode Inactive Mode Icon.svg',
    '/assets/mapping/Map Mode Active Mode Icon.svg',
    '/assets/mapping/Link Icon Black.svg',
    '/assets/mapping/Link Icon White.svg',
    '/assets/mapping/Linked Validation Inactive Icon.svg',
    '/assets/mapping/Linked Validation Active Icon.svg',
    '/assets/mapping/Update Icon.svg',
    '/assets/mapping/Unlink Icon.svg',
    '/assets/import_popup/Import Icon.svg',
    '/assets/import_popup/Import Pages Selection Active Icon.svg',
    '/assets/import_popup/Import Pages Selection Inactive Icon.svg',
    # Backend endpoints
    '/api/health',
    '/api/documents',
    '/api/document/Mam\'s_PID?page=1',
    '/api/pid/association/Mam\'s_PID?page=1&max_distance=350&filter_mode=standard',
    '/api/pid/mapping/Mam\'s_PID',
    '/api/layer/Mam\'s_PID/auto_ballooned?page=1',
    '/api/layer/Mam\'s_PID/grayscale?page=1',
    '/api/layer/Mam\'s_PID/black_and_white?page=1',
    '/api/layer/Mam\'s_PID/branch_1_text?page=1',
    '/api/layer/Mam\'s_PID/branch_2_lines?page=1',
    '/api/layer/Mam\'s_PID/branch_3_arrows?page=1',
    '/api/layer/Mam\'s_PID/branch_4_contours?page=1',
    '/api/layer/Mam\'s_PID/ocr_annotated?page=1',
    '/api/layer/Mam\'s_PID/yolo_annotated?page=1',
    '/api/thumbnail/Mam\'s_PID/1',
    '/api/import/inspect/Mam\'s_PID',
]

for u in urls:
    full_url = f"http://localhost:8008{urllib.parse.quote(u, safe='/?&=:')}"
    try:
        req = urllib.request.Request(full_url, method='HEAD')
        with urllib.request.urlopen(req, timeout=3) as response:
            print(f"200 OK  : {u}", flush=True)
    except urllib.error.HTTPError as e:
        print(f"{e.code} ERR : {u}", flush=True)
    except Exception as e:
        print(f"FAIL    : {u} ({e})", flush=True)

