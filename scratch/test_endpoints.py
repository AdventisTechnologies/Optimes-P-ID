import os, glob

print("In root:", [f for f in os.listdir(".") if "mam" in f.lower() or f.endswith(".pdf")])
if os.path.exists("samples"):
    print("In samples:", [f for f in os.listdir("samples") if f.endswith(".pdf") or "mam" in f.lower()])
if os.path.exists("downloads"):
    print("In downloads (reports):", [f for f in os.listdir("downloads") if f.endswith(".json")])

