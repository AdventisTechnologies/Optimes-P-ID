import cv2, pymupdf, numpy as np

doc = pymupdf.open("Mam's_PID.pdf")
pix = doc[0].get_pixmap(dpi=300)
img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
gray = cv2.cvtColor(img, cv2.COLOR_RGBA2GRAY) if pix.n == 4 else cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

c_pdv = gray[515:565, 1640:1700]
cv2.imwrite("scratch/crop_pdv_raw.png", c_pdv)

# Rotate 90 CW
c_pdv_rot270 = cv2.rotate(c_pdv, cv2.ROTATE_90_CLOCKWISE)
cv2.imwrite("scratch/crop_pdv_rot270.png", c_pdv_rot270)

# Rotate 90 CCW
c_pdv_rot90 = cv2.rotate(c_pdv, cv2.ROTATE_90_COUNTERCLOCKWISE)
cv2.imwrite("scratch/crop_pdv_rot90.png", c_pdv_rot90)

# Valve 3 (DV / LS)
c_dv = gray[575:635, 1640:1700]
cv2.imwrite("scratch/crop_dv_raw.png", c_dv)
cv2.imwrite("scratch/crop_dv_rot270.png", cv2.rotate(c_dv, cv2.ROTATE_90_CLOCKWISE))
cv2.imwrite("scratch/crop_dv_rot90.png", cv2.rotate(c_dv, cv2.ROTATE_90_COUNTERCLOCKWISE))

print("Saved raw and rotated crops of PDV and DV.")
