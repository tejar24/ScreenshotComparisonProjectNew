import cv2
import numpy as np
from skimage.metrics import structural_similarity as ssim
import pytesseract
from PIL import Image
import os
from datetime import datetime
import webbrowser

# ----------------------------
# BASE PATH
# ----------------------------
BASE_PATH = r'D:\Playwright_Homepage_Screenshotcomparator\playwright-image-compare\tests'

# TEST = baseline
TEST_FOLDER = os.path.join(BASE_PATH, 'screenshots', 'test')

# UAT = actual
UAT_FOLDER = os.path.join(BASE_PATH, 'screenshots', 'uat')

# Ensure folders exist
os.makedirs(TEST_FOLDER, exist_ok=True)
os.makedirs(UAT_FOLDER, exist_ok=True)

# Output diff & report
OUTPUT_DIFF_IMAGE = os.path.join(
    r'D:\Playwright_Homepage_Screenshotcomparator\playwright-image-compare',
    'diff_highlighted.png'
)

OUTPUT_REPORT_HTML = os.path.join(
    r'D:\Playwright_Homepage_Screenshotcomparator\playwright-image-compare',
    'comparison_report.html'
)

TEMPLATE_PATH = os.path.join(BASE_PATH, 'templates')
TEMPLATE_HTML = os.path.join(TEMPLATE_PATH, "report_template.html")

pytesseract.pytesseract.tesseract_cmd = r"C:\Users\tejar\tesseract.exe"

# ----------------------------
# HELPER: get latest screenshot
# ----------------------------
def get_latest_file(folder):
    files = [f for f in os.listdir(folder) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    if not files:
        raise FileNotFoundError(f"No images found in folder: {folder}")
    files = [os.path.join(folder, f) for f in files]
    latest_file = max(files, key=os.path.getctime)
    return latest_file

BASELINE_IMAGE = get_latest_file(TEST_FOLDER)
CURRENT_IMAGE = get_latest_file(UAT_FOLDER)

print(f"Using baseline image: {BASELINE_IMAGE}")
print(f"Using current image: {CURRENT_IMAGE}")

# ----------------------------
# LOAD IMAGES
# ----------------------------
img1 = cv2.imread(BASELINE_IMAGE)
img2 = cv2.imread(CURRENT_IMAGE)

if img1 is None or img2 is None:
    raise FileNotFoundError("Check the screenshot paths. Images not found!")

gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)

# ----------------------------
# SSIM DIFF
# ----------------------------
score, diff = ssim(gray1, gray2, full=True)
diff = (diff * 255).astype("uint8")

_, mask = cv2.threshold(diff, 200, 255, cv2.THRESH_BINARY_INV)
kernel = np.ones((3, 3), np.uint8)
mask = cv2.dilate(mask, kernel, iterations=1)

highlighted = img2.copy()
mismatch_count = 0
visual_diffs = []

contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
for i, contour in enumerate(contours):
    x, y, w, h = cv2.boundingRect(contour)
    if w < 10 or h < 10:
        continue

    mismatch_count += 1
    visual_diffs.append(f"Region {mismatch_count}: Position ({x},{y}), Size ({w}x{h})")
    cv2.rectangle(highlighted, (x, y), (x + w, y + h), (0, 0, 255), 2)
    cv2.putText(highlighted, f"Visual Diff {mismatch_count}", (x, y - 5),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)

# ----------------------------
# OCR TEXT DIFF
# ----------------------------
text1 = pytesseract.image_to_data(Image.open(BASELINE_IMAGE), output_type=pytesseract.Output.DICT)
text2 = pytesseract.image_to_data(Image.open(CURRENT_IMAGE), output_type=pytesseract.Output.DICT)

ocr_mismatch_count = 0
text_diffs = []

for i, word in enumerate(text2['text']):
    if word.strip() == "":
        continue

    if word not in text1['text']:
        x, y, w, h = text2['left'][i], text2['top'][i], text2['width'][i], text2['height'][i]
        ocr_mismatch_count += 1
        text_diffs.append(f"OCR Diff {ocr_mismatch_count}: '{word}' at ({x},{y})")
        cv2.rectangle(highlighted, (x, y), (x + w, y + h), (0, 165, 255), 2)
        cv2.putText(highlighted, f"OCR {ocr_mismatch_count}", (x, y - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 165, 255), 1)

cv2.imwrite(OUTPUT_DIFF_IMAGE, highlighted)

total_pixels = mask.size
mismatch_pixels = np.count_nonzero(mask)
match_percentage = ((total_pixels - mismatch_pixels) / total_pixels) * 100

# ----------------------------
# HTML REPORT (FROM TEMPLATE)
# ----------------------------
with open(TEMPLATE_HTML, "r", encoding="utf-8") as tpl_file:
    template_html = tpl_file.read()

visual_diffs_html = "".join(f"<li>{v}</li>" for v in visual_diffs)
text_diffs_html = "".join(f"<li>{t}</li>" for t in text_diffs)

html_output = template_html \
    .replace("{{generated}}", str(datetime.now())) \
    .replace("{{ssim}}", f"{score:.4f}") \
    .replace("{{match_percent}}", f"{match_percentage:.2f}%") \
    .replace("{{visual_mismatch}}", str(mismatch_count)) \
    .replace("{{ocr_mismatch}}", str(ocr_mismatch_count)) \
    .replace("{{diff_image}}", OUTPUT_DIFF_IMAGE.replace("\\", "/")) \
    .replace("{{visual_diffs}}", visual_diffs_html) \
    .replace("{{text_diffs}}", text_diffs_html) \
    .replace("{{logo_rows}}", "") \
    .replace("{{logo_diffs}}", "")

with open(OUTPUT_REPORT_HTML, "w", encoding="utf-8") as f:
    f.write(html_output)

print(f"\nHTML report saved at: {OUTPUT_REPORT_HTML}")
print(f"\nHighlighted diff image saved at: {OUTPUT_DIFF_IMAGE}")

if mismatch_count > 0 or ocr_mismatch_count > 0:
    print(f"⚠️ Differences found! Check the HTML report for details.")
else:
    print("✅ No mismatches detected. TEST and UAT screenshots look similar!")

# ----------------------------
# OPEN REPORT IN CHROME
# ----------------------------
chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome_proxy.exe"
webbrowser.register('chrome', None, webbrowser.BackgroundBrowser(chrome_path))
webbrowser.get('chrome').open(OUTPUT_REPORT_HTML)
