
import pandas as pd
import re
import unicodedata

INPUT_FILE = "data/processed/electronics_cleaning_review.csv"
OUTPUT_FILE = "data/processed/electronics_brand_audit.csv"


# =========================================================
# 1. BRAND ALIASES
# Only match brands at the beginning of product titles.
# =========================================================

BRAND_ALIASES = {
    "Amazon Brand - Solimo": "Solimo",
    "Amazon Basics": "Amazon Basics",
    "Solimo": "Solimo",

    "Fire-Boltt": "Fire-Boltt",
    "Skullcandy": "Skullcandy",
    "Sennheiser": "Sennheiser",
    "Cosmic Byte": "Cosmic Byte",
    "Crossvolt": "Crossvolt",
    "Zebronics": "Zebronics",
    "Portronics": "Portronics",
    "Logitech": "Logitech",
    "Redgear": "Redgear",
    "Digitek": "Digitek",
    "HP": "HP",

    "Samsung": "Samsung",
    "OnePlus": "OnePlus",
    "Motorola": "Motorola",
    "Realme": "Realme",
    "Xiaomi": "Xiaomi",
    "Redmi": "Redmi",
    "MI XIAOMI": "Xiaomi",
    "MI REDMI": "Xiaomi",
    "Nothing": "Nothing",
    "Nokia": "Nokia",
    "Apple": "Apple",
    "Google": "Google",

    "Infinity": "Infinity",
    "JBL": "JBL",
    "Sony": "Sony",
    "Philips": "Philips",
    "Blaupunkt": "Blaupunkt",
    "Noise": "Noise",
    "Boult": "Boult",
    "boAt": "boAt",
    "Boat": "boAt",

    "Ambrane": "Ambrane",
    "Mivi": "Mivi",
    "truke": "truke",
    "Aroma": "Aroma",
    "WeCool": "WeCool",
    "Wings": "Wings",
    "Boya": "Boya",
    "DJI": "DJI",
    "GOVO": "GOVO",
    "pTron": "pTron",

    "OPPO": "OPPO",
    "Vivo": "Vivo",
    "Honor": "Honor",
    "iQOO": "iQOO",
    "Infinix": "Infinix",
    "Tecno": "Tecno",
    "Lava": "Lava",
    "Amazfit": "Amazfit",

    "Tizum": "Tizum",
    "EESOME": "EESOME",
    "Clavier": "Clavier",
    "Mobilife": "Mobilife",
    "BOBO": "BOBO",
    "Osaka": "Osaka",
    "SupCares": "SupCares",
    "Sounce": "Sounce",
    "Gizga": "Gizga",
    "TheGiftKart": "TheGiftKart",
    "Spigen": "Spigen",
    "Tygot": "Tygot",
    "Amozo": "Amozo",
    "GIZGA": "Gizga",
    "COSTAR": "COSTAR",
    "Xtore": "Xtore",
    "Syncwire": "Syncwire",
    "Zapcase": "Zapcase",
    "Alboss": "Alboss",
    "OneAssist": "OneAssist",
    "ELV": "ELV",
    "Syvo": "Syvo",

    "EDYELL": "EDYELL",
    "INSTAPLAY": "INSTAPLAY",
    "UBON": "UBON",
    "Celly": "Celly",
    "Careflection": "Careflection",
}


# =========================================================
# 2. NORMALIZE TITLES
# =========================================================

def normalize_title(value):

    if pd.isna(value):
        return ""

    title = str(value)

    title = unicodedata.normalize("NFKC", title)

    title = title.replace("\ufeff", "")
    title = title.replace("\u200e", "")
    title = title.replace("\u200f", "")
    title = title.replace("\u200b", "")

    return title.strip()


# =========================================================
# 3. EXTRACT BRAND FROM TITLE PREFIX
# =========================================================

def extract_brand(product_name):

    title = normalize_title(product_name)

    if not title:
        return None, "Missing title"

    # Longer aliases are checked first.
    sorted_brands = sorted(
        BRAND_ALIASES.keys(),
        key=len,
        reverse=True
    )

    for alias in sorted_brands:

        pattern = (
            r"^\s*"
            + re.escape(alias)
            + r"(?![A-Za-z0-9])"
        )

        if re.match(pattern, title, re.IGNORECASE):

            return (
                BRAND_ALIASES[alias],
                "Matched title prefix"
            )

    return None, "Unknown brand"


# =========================================================
# 4. REPORTING FUNCTION
# =========================================================

def print_brand_report(data, heading):

    print(f"\n========== {heading} ==========")

    total = len(data)

    if total == 0:
        print("No products found.")
        return

    identified = data["brand"].notna().sum()
    unidentified = total - identified

    rate = identified / total * 100

    print("Total products:", total)
    print("Identified:", identified)
    print("Unidentified:", unidentified)
    print(f"Identification rate: {rate:.2f}%")

    print("\nBrand distribution:")

    print(
        data["brand"]
        .value_counts()
        .head(25)
        .to_string()
    )

    print("\nUnidentified product examples:")

    missing = data[data["brand"].isna()]

    if len(missing) > 0:

        print(
            missing["name"]
            .head(20)
            .to_string(index=False)
        )

    else:
        print("All products identified.")


# =========================================================
# 5. MAIN
# =========================================================

def main():

    print("\n========== BRAND EXTRACTION ==========")

    df = pd.read_csv(INPUT_FILE)

    required_columns = [
        "product_id",
        "name",
        "cleaning_decision"
    ]

    for column in required_columns:

        if column not in df.columns:

            raise ValueError(
                f"Missing required column: {column}"
            )

    electronics_mask = (
        df["product_id"]
        .astype(str)
        .str.startswith("ELE-")
    )

    electronics = df.loc[electronics_mask].copy()

    print("Total electronics:", len(electronics))

    # Preserve the original extracted brand for comparison.
    electronics["previous_brand"] = (
        electronics["brand"]
        if "brand" in electronics.columns
        else None
    )

    # Extract new brands.
    results = electronics["name"].apply(extract_brand)

    electronics["brand"] = results.apply(
        lambda result: result[0]
    )

    electronics["brand_match_status"] = results.apply(
        lambda result: result[1]
    )

    # =====================================================
    # REPORT ALL PRODUCTS
    # =====================================================

    print_brand_report(
        electronics,
        "ALL ELECTRONICS"
    )

    # =====================================================
    # REPORT KEPT PRODUCTS ONLY
    # =====================================================

    kept = electronics[
        electronics["cleaning_decision"] == "Keep"
    ].copy()

    print_brand_report(
        kept,
        "KEPT PRODUCTS ONLY"
    )

    # =====================================================
    # REPORT EXCLUDED PRODUCTS
    # =====================================================

    excluded = electronics[
        electronics["cleaning_decision"] == "Exclude"
    ].copy()

    print_brand_report(
        excluded,
        "EXCLUDED PRODUCTS"
    )

    # =====================================================
    # SAVE OUTPUT
    # =====================================================

    electronics.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print("\n========== COMPLETE ==========")
    print("Saved:", OUTPUT_FILE)
    print("Original input file was not modified.")


if __name__ == "__main__":
    main()
