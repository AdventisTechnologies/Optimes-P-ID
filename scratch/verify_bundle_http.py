import urllib.request

js = urllib.request.urlopen("http://127.0.0.1:7500/assets/index-BjpYy6M3.js").read().decode()
print("Has piping in BOM_CATEGORY_INFO:", '"piping": { title:' in js)
print("Has control-valve in BOM_CATEGORY_INFO:", '"control-valve": { title:' in js)
print("Has Equipment / Motor in JS:", "Equipment / Motor" in js)
