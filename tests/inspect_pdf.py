import fitz
import numpy as np
import cv2

doc = fitz.open("document.pdf")
page = doc.load_page(0)

# Check drawings/vector elements in the PDF
drawings = page.get_drawings()
print(f"Total drawings (vector paths): {len(drawings)}")
if drawings:
    for i in range(min(15, len(drawings))):
        d = drawings[i]
        print(f"Drawing {i}: color={d.get('color')}, fill={d.get('fill')}, width={d.get('width')}, lineCap={d.get('lineCap')}")

# Check fonts / text
text_page = page.get_text("blocks")
print(f"Total text blocks: {len(text_page)}")

# Let's inspect raw pixel values of the rendered pixmap
pix = page.get_pixmap(dpi=150)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
if pix.n == 4:
    img = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
elif pix.n == 3:
    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)

print(f"Image shape: {img.shape}")
print(f"Min RGB: {img.min(axis=(0,1))}")
print(f"Max RGB: {img.max(axis=(0,1))}")

# Check non-white pixels
diff_from_white = 255 - img
print("Max difference from white (255,255,255):", diff_from_white.max(axis=(0,1)))
print("Number of pixels with diff > 10:", (diff_from_white > 10).sum())
print("Number of pixels with diff > 30:", (diff_from_white > 30).sum())
print("Number of pixels with diff > 100:", (diff_from_white > 100).sum())

