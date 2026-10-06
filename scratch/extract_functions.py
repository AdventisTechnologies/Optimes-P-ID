with open('frontend/assets/index-BjpYy6M3.js', 'r', encoding='utf-8') as f:
    text = f.read()

# Find B(e) spotlight/hover function
idx_B = text.find('function B(')
print("=== FUNCTION B(e) ===")
print(text[idx_B:idx_B + 2000])

# Find function Z(e=`all`) BOM function
idx_Z = text.find('function Z(e=`all`)')
print("\n=== FUNCTION Z(e='all') ===")
print(text[idx_Z:idx_Z + 2500])
