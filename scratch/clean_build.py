with open('Optimes-P-ID/scripts/build_index_html.py', 'r', encoding='utf-8') as f:
    content = f.read()

idx1 = content.find('  <!-- ================= VIEW 2')
idx2 = content.find("'''\n\nbase_html", idx1)

if idx1 != -1 and idx2 != -1:
    new_content = content[:idx1] + content[idx2:]
    with open('Optimes-P-ID/scripts/build_index_html.py', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("Cleaned build_index_html.py successfully")
else:
    print(f"Indices not found: {idx1}, {idx2}")
