import sys
sys.stdout.reconfigure(encoding='utf-8')

with open('frontend/assets/index-BjpYy6M3.js', 'r', encoding='utf-8') as f:
    text = f.read()

idx_B = text.find('function B(')
idx_V = text.find('function V(', idx_B)
print("=== FULL FUNCTION B(e) ===")
print(text[idx_B:idx_V])

idx_R = text.find('function R(){')
idx_z = text.find('function z(){', idx_R)
print("\n=== FULL FUNCTION R() ===")
print(text[idx_R:idx_z])
