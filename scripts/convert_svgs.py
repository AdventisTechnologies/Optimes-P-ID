import base64
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
docs_dir = os.path.join(BASE_DIR, 'docs')
assets_dir = os.path.join(BASE_DIR, 'frontend', 'assets')

# 1. Login_Page
login_src = os.path.join(docs_dir, 'Login_Page.svg')
with open(login_src, 'rb') as f:
    png_data = f.read()

b64_png = base64.b64encode(png_data).decode('ascii')
svg_login_xml = (
    '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 512 288" width="100%" height="100%">\n'
    f'  <image href="data:image/png;base64,{b64_png}" width="512" height="288" preserveAspectRatio="none"/>\n'
    '</svg>'
)

with open(os.path.join(assets_dir, 'Login_Page_valid.svg'), 'w', encoding='utf-8') as f:
    f.write(svg_login_xml)

with open(os.path.join(assets_dir, 'Login_Page.svg'), 'w', encoding='utf-8') as f:
    f.write(svg_login_xml)

with open(os.path.join(assets_dir, 'Login_Page.png'), 'wb') as f:
    f.write(png_data)

# 2. Asserts
asserts_src = os.path.join(docs_dir, 'Asserts.svg')
with open(asserts_src, 'rb') as f:
    webp_data = f.read()

b64_webp = base64.b64encode(webp_data).decode('ascii')
svg_asserts_xml = (
    '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 48 48" width="100%" height="100%">\n'
    f'  <image href="data:image/webp;base64,{b64_webp}" width="48" height="48" preserveAspectRatio="none"/>\n'
    '</svg>'
)

with open(os.path.join(assets_dir, 'Asserts_valid.svg'), 'w', encoding='utf-8') as f:
    f.write(svg_asserts_xml)

with open(os.path.join(assets_dir, 'Asserts.svg'), 'w', encoding='utf-8') as f:
    f.write(svg_asserts_xml)

with open(os.path.join(assets_dir, 'Asserts.webp'), 'wb') as f:
    f.write(webp_data)

print("Successfully converted SVG files to valid XML and standalone rasters!")

