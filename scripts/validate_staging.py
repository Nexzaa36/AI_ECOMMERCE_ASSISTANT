
import pandas as pd
import re

INPUT_FILE = "data/processed/products_staging.csv"
OUTPUT_FILE = "data/processed/products_staging.csv"

df = pd.read_csv(INPUT_FILE)


BRANDS = [
    "Amazon Basics",
    "Fire-Boltt",
    "Skullcandy",
    "Sennheiser",
    "Cosmic Byte",
    "Crossvolt",
    "Zebronics",
    "Portronics",
    "Logitech",
    "Redgear",
    "Digitek",
    "Samsung",
    "OnePlus",
    "Motorola",
    "Realme",
    "Xiaomi",
    "Redmi",
    "Nothing",
    "Nokia",
    "Apple",
    "Google",
    "JBL",
    "Sony",
    "Philips",
    "Noise",
    "Boult",
    "boAt",
    "Boat",
    "Ambrane",
    "Mivi",
    "truke",
    "Aroma",
    "WeCool",
    "Wings",
    "Portronics",
    "Spigen",
    "Tygot",
    "Boya",
    "DJI",
    "GOVO",
    "pTron",
    "OPPO",
    "Vivo",
    "Honor",
    "iQOO",
    "Infinix",
    "Tecno",
    "Lava",
    "Amazfit",
    "Tizum",
    "EESOME",
    "Clavier",
    "Mobilife",
    "BOBO",
    "Osaka",
    "SupCares",
    "Sounce",
    "Gizga",
    "TheGiftKart",
    "Amozo",
    "EGOTUDE",
    "COSTAR",
    "Xtore",
    "Syncwire",
    "Zapcase",
    "Alboss",
    "OneAssist",
    "ELV",
    "Syvo",
    "Digitek",
    "CROSSVOLT",
]


def extract_brand(name):
    if not isinstance(name, str):
        return None

    for brand in sorted(set(BRANDS), key=len, reverse=True):
        pattern = r"\b" + re.escape(brand) + r"\b"

        if re.search(pattern, name, re.IGNORECASE):
            return brand

    return None


electronics_mask = df["product_id"].astype(str).str.startswith("ELE-")

df.loc[electronics_mask, "brand"] = (
    df.loc[electronics_mask, "name"].apply(extract_brand)
)

print("Brand extraction completed.")

print("\nExtracted brands:")
print(
    df.loc[electronics_mask, "brand"]
    .value_counts(dropna=False)
    .to_string()
)

print(
    "\nStill missing brands:",
    df.loc[electronics_mask, "brand"].isna().sum()
)

df.to_csv(OUTPUT_FILE, index=False)

print("\nUpdated staging catalogue:", OUTPUT_FILE)
