
import re
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "data" / "processed" / "electronics_catalogue_final.csv"
OUTPUT_DIR = BASE_DIR / "data" / "processed"

df = pd.read_csv(INPUT_FILE)

print("\n========== SHOPMATE AI CATALOGUE AUDIT ==========\n")

# 1. Basic information
print("TOTAL PRODUCTS:", len(df))
print("\nCATEGORY DISTRIBUTION:")
print(df["category"].value_counts().to_string())

# 2. Duplicate ASIN audit
def extract_asin(url):
    if pd.isna(url):
        return None
    match = re.search(r"/dp/([A-Z0-9]{10})", str(url), re.I)
    return match.group(1).upper() if match else None

df["asin"] = df["product_url"].apply(extract_asin)

duplicate_asins = df[
    df["asin"].notna() & df["asin"].duplicated(keep=False)
].sort_values("asin")

print("\nDUPLICATE ASIN PRODUCTS:", len(duplicate_asins))
print("UNIQUE DUPLICATE ASINS:", duplicate_asins["asin"].nunique())

if not duplicate_asins.empty:
    print(duplicate_asins[
        ["name", "category", "brand", "asin"]
    ].head(30).to_string(index=False))

# 3. Duplicate names
normalized_names = (
    df["name"].fillna("").str.lower().str.strip()
)

duplicate_names = df[
    normalized_names.duplicated(keep=False)
].copy()

print("\nDUPLICATE NAME RECORDS:", len(duplicate_names))

# 4. Unidentified brands
unknown_brands = df[
    df["brand"].isna() | df["brand"].astype(str).str.strip().eq("")
]

print("\nUNIDENTIFIED BRANDS:", len(unknown_brands))
print("\nUNIDENTIFIED BRAND SAMPLES:")
print(
    unknown_brands[["name", "category"]]
    .head(40)
    .to_string(index=False)
)

print("\nUNIDENTIFIED BRAND CATEGORY COUNTS:")
print(unknown_brands["category"].value_counts().to_string())

# 5. Historical price audit
df["historical_price_inr"] = pd.to_numeric(
    df["historical_price_inr"], errors="coerce"
)

print("\nHISTORICAL PRICE SUMMARY:")
print(
    df.groupby("category")["historical_price_inr"]
    .describe()
    .round(2)
    .to_string()
)

# 6. Suspicious prices for manual inspection
suspicious = df[
    (df["historical_price_inr"] <= 0)
    | (df["historical_price_inr"] > 200000)
]

print("\nSUSPICIOUS PRICE RECORDS:", len(suspicious))

if not suspicious.empty:
    print(suspicious[
        ["name", "category", "brand", "historical_price_inr"]
    ].to_string(index=False))

# 7. Save audit files
duplicate_asins.to_csv(
    OUTPUT_DIR / "duplicate_asin_audit.csv", index=False
)

unknown_brands.to_csv(
    OUTPUT_DIR / "unidentified_brand_audit.csv", index=False
)

duplicate_names.to_csv(
    OUTPUT_DIR / "duplicate_name_audit.csv", index=False
)

print("\nAUDIT FILES GENERATED:")
print("duplicate_asin_audit.csv")
print("unidentified_brand_audit.csv")
print("duplicate_name_audit.csv")

print("\n========== AUDIT COMPLETE ==========\n")
