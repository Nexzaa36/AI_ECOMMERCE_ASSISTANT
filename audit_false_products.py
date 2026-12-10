
import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent
INPUT = BASE / "data/processed/electronics_catalogue_final.csv"
OUTPUT = BASE / "data/processed"

df = pd.read_csv(INPUT)

ACCESSORY_TERMS = [
    "charger", "charging cable", "usb cable", "adapter",
    "phone case", "back cover", "mobile cover",
    "screen protector", "tempered glass", "warranty plan",
    "warranty", "replacement tips", "earbuds tips",
    "earpads", "headphone splitter", "audio splitter",
    "otg cable", "power bank", "phone holder"
]

def find_accessory_reason(name):
    name = str(name).lower()

    for term in ACCESSORY_TERMS:
        if term in name:
            return term

    return None

df["possible_accessory"] = df["name"].apply(
    find_accessory_reason
)

review = df[df["possible_accessory"].notna()].copy()

print("\n========== POSSIBLE ACCESSORY AUDIT ==========")
print("Total possible accessories:", len(review))

print("\nCATEGORY BREAKDOWN:")
print(review["category"].value_counts().to_string())

print("\nPRODUCT SAMPLES:")
print(
    review[
        ["name", "category", "brand", "possible_accessory"]
    ].head(100).to_string(index=False)
)

review.to_csv(
    OUTPUT / "possible_accessory_audit.csv",
    index=False
)

print("\nSaved: possible_accessory_audit.csv")
