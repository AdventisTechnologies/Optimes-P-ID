import cv2

img = cv2.imread('output_ocr_annotated.png')
print("output_ocr_annotated.png shape:", img.shape)
# Print min/max/mean color values
print("Mean BGR:", img.mean(axis=(0, 1)))
