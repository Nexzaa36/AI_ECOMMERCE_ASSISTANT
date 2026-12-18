
import pandas as pd
import re

INPUT_FILE = "data/processed/products_staging.csv"
OUTPUT_FILE = "data/processed/electronics_cleaning_review.csv"

# ---------------------------------------------------------
# 1. LOAD DATA
# ---------------------------------------------------------

df = pd.read_csv(INPUT_FILE)

mask = df["product_id"].astype(str).str.startswith("ELE-")
electronics = df[mask].copy()

electronics["name"] = electronics["name"].fillna("").astype(str)

# ---------------------------------------------------------
# 2. ACCESSORY AND UNSUPPORTED DEVICE PATTERNS
# ---------------------------------------------------------

EXCLUDE_PATTERNS = [

    # Phone cases and covers
    r"\bphone case\b",
    r"\bmobile case\b",
    r"\bback cover\b",
    r"\bcover case\b",
    r"\bflip cover\b",
    r"\bprotective cover\b",
    r"\bphone cover\b",
    r"\btablet cover\b",
    r"\bback\s+case\s+cover\b",
    r"\bcase\s+cover\b",
    r"\bcase\s+compatible\s+with\b",
    r"\bcase\s+for\s+(?:iphone|ipad|airpods|airpods pro)\b",
    r"\bcompatible\s+(?:with|for)\s+(?:the\s+)?google\s+pixel\b",

    # Screen and camera protectors
    r"\btempered glass\b",
    r"\bscreen protector\b",
    r"\bscreen guard\b",
    r"\bcamera lens protector\b",

    # Phone and tablet holders
    r"\bphone holder\b",
    r"\bmobile holder\b",
    r"\btablet holder\b",
    r"\bphone mount\b",
    r"\bmobile mount\b",
    r"\btripod\b",
    r"\bselfie stick\b",
    r"\bphone stand\b",
    r"\btablet stand\b",
    r"\bcharging stand\b",
    r"\bmobile phone stand\b",

    # Cleaning accessories
    r"\bcleaning kit\b",
    r"\bcleaning pen\b",
    r"\bearphone cleaning pen\b",
    r"\bearpod cleaning pen\b",

    # Replacement audio accessories
    r"\bearbud tips\b",
    r"\bearphone tips\b",
    r"\breplacement ear pads\b",
    r"\bear pads replacement\b",
    r"\bear cushion replacement\b",
    r"\breplacement ear cushions\b",
    r"\bear hooks replacement\b",

    # Audio carrying cases ONLY when the case itself is the product.
    # Do not use a broad "carrying case" pattern.
    r"\b(?:earphone|earbud|headphone|headset) carrying case\b",
    r"\b(?:earphone|earbud|headphone|headset) case\b",

    # Audio cases and covers sold separately
    r"\bcase cover compatible with\b",
    r"\bprotective case cover\b",
    r"\bsilicone protective case\b",

    # Warranty and services
    r"\bwarranty plan\b",
    r"\bextended warranty\b",

    # Camera and stabilizer accessories
    r"\bphone gimbal\b",
    r"\bgimbal stabilizer\b",

    # Audio equipment outside our scope
    r"\baudio interface\b",
    r"\bwireless microphone system\b",
    r"\blavalier microphone\b",
    r"\bshotgun microphone\b",

    # Unsupported devices
    r"\bsmartwatch\b",
    r"\bsmart watch\b",
    r"\bwatch strap\b",
    r"\bsmart band\b",
    r"\bsecurity camera\b",
    r"\bsmart tv stick\b",
    r"\btv stick\b",
    r"\btablet\b(?!\s+compatible)",
    r"\bipad\b",
    r"\bkindle\b",
]

# ---------------------------------------------------------
# 3. AUDIO PRODUCT PATTERN
# ---------------------------------------------------------

AUDIO_PATTERN = (
    r"\bearphones?\b|"
    r"\bearbuds?\b|"
    r"\bheadphones?\b|"
    r"\bheadsets?\b|"
    r"\bneckband\b|"
    r"\bairpods\b"
)

# ---------------------------------------------------------
# 4. SMARTPHONE PATTERN
# ---------------------------------------------------------

SMARTPHONE_PATTERN = (
    r"\bsmartphone\b|"
    r"\bmobile phone\b|"
    r"\bkeypad mobile\b|"
    r"\biphone\b|"
    r"\bgalaxy\b|"
    r"\bredmi\b|"
    r"\bnokia\b|"
    r"\boneplus\b|"
    r"\bpoco\b|"
    r"\boppo\b|"
    r"\bmotorola\b|"
    r"\brealme\b|"
    r"\biqoo\b|"
    r"\bvivo\b|"
    r"\binfinix\b|"
    r"\btecno\b|"
    r"\bhonor\b|"
    r"\blava\b|"
    r"\bgoogle\s+pixel\b"
)

# ---------------------------------------------------------
# 5. CHARGING ACCESSORY PATTERNS
# ---------------------------------------------------------

CHARGING_ACCESSORY_PATTERNS = [
    r"\bpower\s*banks?\b",
    r"\bcharger\b",
    r"\bcharging cable\b",
    r"\bdata cable\b",
    r"\busb cable\b",
    r"\bwall adapter\b",
    r"\bpower adapter\b",
    r"\bconnector\b",
    r"\bconverter\b",
]

# ---------------------------------------------------------
# 6. CLASSIFICATION FUNCTION
# ---------------------------------------------------------

def classify_product(row):

    name = row["name"].lower()

    # Step 1: Identify genuine audio products.
    is_audio = bool(
        re.search(AUDIO_PATTERN, name, re.IGNORECASE)
    )

    # Step 2: Exclude clearly identifiable accessories.
    for pattern in EXCLUDE_PATTERNS:

        if re.search(pattern, name, re.IGNORECASE):
            return "Exclude", "Accessory or unsupported device"

    # Step 3: Exclude charging products only when they
    # are not genuine audio products.
    if not is_audio:

        for pattern in CHARGING_ACCESSORY_PATTERNS:

            if re.search(pattern, name, re.IGNORECASE):
                return "Exclude", "Accessory or unsupported device"

    # Step 4: Keep genuine audio products.
    if is_audio:
        return "Keep", "Audio product"

    # Step 5: Keep smartphones.
    if re.search(SMARTPHONE_PATTERN, name, re.IGNORECASE):
        return "Keep", "Smartphone"

    # Step 6: Anything uncertain needs manual review.
    return "Review", "Uncertain product type"


# ---------------------------------------------------------
# 7. APPLY CLASSIFICATION
# ---------------------------------------------------------

results = electronics.apply(classify_product, axis=1)

electronics["cleaning_decision"] = results.apply(
    lambda result: result[0]
)

electronics["cleaning_reason"] = results.apply(
    lambda result: result[1]
)

# ---------------------------------------------------------
# 8. CLEANING REPORT
# ---------------------------------------------------------

print("\n========== CLEANING REPORT ==========")

print("Total products:", len(electronics))

print("\nDecisions:")
print(electronics["cleaning_decision"].value_counts())

print("\nReasons:")
print(electronics["cleaning_reason"].value_counts())

# ---------------------------------------------------------
# 9. AUDIO PRODUCTS
# ---------------------------------------------------------

print("\n========== AUDIO PRODUCTS KEPT ==========")

audio = electronics[
    (electronics["cleaning_decision"] == "Keep")
    & (electronics["cleaning_reason"] == "Audio product")
]

print("Audio products:", len(audio))
print(audio["name"].head(20).to_string(index=False))

# ---------------------------------------------------------
# 10. SMARTPHONES
# ---------------------------------------------------------

print("\n========== SMARTPHONES KEPT ==========")

phones = electronics[
    (electronics["cleaning_decision"] == "Keep")
    & (electronics["cleaning_reason"] == "Smartphone")
]

print("Smartphones:", len(phones))
print(phones["name"].head(20).to_string(index=False))

# ---------------------------------------------------------
# 11. PRODUCTS NEEDING REVIEW
# ---------------------------------------------------------

print("\n========== PRODUCTS TO REVIEW ==========")

review = electronics[
    electronics["cleaning_decision"] == "Review"
]

print("Review count:", len(review))

if len(review) > 0:
    print(
        review[["name", "brand"]]
        .head(100)
        .to_string(index=False)
    )
else:
    print("No products need review.")

# ---------------------------------------------------------
# 12. EXCLUDED PRODUCTS
# ---------------------------------------------------------

print("\n========== EXCLUDED PRODUCTS SAMPLE ==========")

excluded = electronics[
    electronics["cleaning_decision"] == "Exclude"
]

print("Excluded count:", len(excluded))

print(
    excluded[["name", "brand"]]
    .head(25)
    .to_string(index=False)
)

# ---------------------------------------------------------
# 13. SAVE OUTPUT
# ---------------------------------------------------------

electronics.to_csv(OUTPUT_FILE, index=False)

print("\n========== FILE SAVED ==========")
print("Saved:", OUTPUT_FILE)
print("Original products_staging.csv was not modified.")
