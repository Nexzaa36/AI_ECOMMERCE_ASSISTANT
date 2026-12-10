
import hashlib
import re
from pathlib import Path

import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

ELECTRONICS_FILE = (
    BASE_DIR / "data" / "processed" / "electronics_catalogue_final.csv"
)

LAPTOP_FILE = BASE_DIR / "data" / "raw" / "laptops.csv"

OUTPUT_DIR = BASE_DIR / "data" / "processed"

OUTPUT_FILE = OUTPUT_DIR / "products_staging.csv"
AUDIT_FILE = OUTPUT_DIR / "catalogue_source_audit.csv"


# Unified catalogue schema.
# Original fields are retained, with additional historical
# price and source-provenance fields.

OUTPUT_COLUMNS = [
    "product_id",
    "name",
    "category",
    "subcategory",
    "brand",
    "model",
    "processor",
    "ram",
    "storage",
    "display",
    "graphics",
    "operating_system",
    "description",
    "use_cases",
    "specs_source_url",
    "retailer",
    "seller",
    "price_inr",
    "mrp_inr",
    "product_url",
    "availability",
    "price_checked_at",
    "verification_status",
    "historical_price_inr",
    "historical_mrp_inr",
    "source_price_raw",
    "source_mrp_raw",
    "image_url",
    "source_dataset",
    "source_row",
]


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def clean_text(value):
    """Convert missing values to empty strings and clean text."""

    if pd.isna(value):
        return ""

    return str(value).strip()


def clean_number(value):
    """Convert a value to a numeric value, or None."""

    if pd.isna(value):
        return None

    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def normalize_name(value):
    """Normalize product names for duplicate checking."""

    text = clean_text(value).lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)

    return re.sub(r"\s+", " ", text).strip()


def generate_laptop_id(name, source_row):
    """Generate a stable laptop product ID."""

    identity = f"{normalize_name(name)}|{source_row}"

    digest = hashlib.md5(
        identity.encode("utf-8")
    ).hexdigest()[:12].upper()

    return f"LAP-{digest}"


def format_capacity(value, unit="GB"):
    """Format numeric storage or RAM capacity."""

    number = clean_number(value)

    if number is None or number <= 0:
        return ""

    if unit == "GB" and number >= 1024 and number % 1024 == 0:
        return f"{int(number / 1024)} TB"

    return f"{number:g} {unit}"


def format_laptop_ram(row):
    """Combine laptop RAM capacity and DDR type."""

    capacity = format_capacity(row.get("ram_capacity"))

    ddr_type = clean_text(row.get("ram_ddr_type"))

    if capacity and ddr_type:
        return f"{capacity} {ddr_type.upper()}"

    return capacity


def format_laptop_storage(row):
    """Combine laptop HDD and SSD capacity."""

    parts = []

    hdd = format_capacity(row.get("hdd"))
    ssd = format_capacity(row.get("ssd"))

    if hdd:
        parts.append(f"{hdd} HDD")

    if ssd:
        parts.append(f"{ssd} SSD")

    return " + ".join(parts)


def format_laptop_display(row):
    """Combine laptop screen size and resolution."""

    size = clean_text(row.get("screen_size"))
    resolution = clean_text(row.get("screen_res"))

    if size and resolution:
        return f"{size}-inch, {resolution}"

    if size:
        return f"{size}-inch"

    return resolution


def format_laptop_graphics(row):
    """Combine GPU name and VRAM."""

    gpu = clean_text(row.get("gpu_name"))
    vram = clean_number(row.get("gpu_vram"))

    if not gpu:
        return ""

    if vram is not None and vram > 0:
        return f"{gpu}, {vram:g} GB VRAM"

    return gpu


def build_laptop_description(row):
    """Build a readable laptop specification summary."""

    details = []

    fields = [
        ("Processor", clean_text(row.get("cpu_name"))),
        ("RAM", format_laptop_ram(row)),
        ("Storage", format_laptop_storage(row)),
        ("Graphics", format_laptop_graphics(row)),
        ("Operating system", clean_text(row.get("os"))),
        ("Display", format_laptop_display(row)),
    ]

    for label, value in fields:
        if value:
            details.append(f"{label}: {value}")

    return " | ".join(details)


def build_laptop_use_cases(row):
    """Assign broad laptop use cases from available specifications."""

    use_cases = []

    gpu = clean_text(row.get("gpu_name")).lower()
    name = clean_text(row.get("name")).lower()

    if "rtx" in gpu or "gaming" in name:
        use_cases.append("Gaming")

    if "integrated" in gpu or "iris" in gpu or "uhd" in gpu:
        use_cases.append("Everyday use")

    if not use_cases:
        use_cases.append("General computing")

    if clean_number(row.get("ram_capacity")):
        if clean_number(row.get("ram_capacity")) >= 16:
            use_cases.append("Multitasking")

    return ", ".join(dict.fromkeys(use_cases))


# ============================================================
# LOAD ELECTRONICS CATALOGUE
# ============================================================

def load_electronics():

    print("\nLoading cleaned electronics catalogue...")

    if not ELECTRONICS_FILE.exists():
        raise FileNotFoundError(
            f"Electronics catalogue not found: {ELECTRONICS_FILE}"
        )

    electronics = pd.read_csv(ELECTRONICS_FILE)

    required_columns = {
        "product_id",
        "name",
        "category",
        "historical_price_inr",
        "historical_mrp_inr",
    }

    missing = required_columns - set(electronics.columns)

    if missing:
        raise ValueError(
            f"Electronics catalogue is missing columns: {sorted(missing)}"
        )

    records = []

    for source_row, row in electronics.iterrows():

        record = {
            "product_id": clean_text(row.get("product_id")),
            "name": clean_text(row.get("name")),
            "category": clean_text(row.get("category")),
            "subcategory": clean_text(row.get("subcategory")),
            "brand": clean_text(row.get("brand")),
            "model": clean_text(row.get("model")),
            "processor": clean_text(row.get("processor")),
            "ram": clean_text(row.get("ram")),
            "storage": clean_text(row.get("storage")),
            "display": clean_text(row.get("display")),
            "graphics": clean_text(row.get("graphics")),
            "operating_system": clean_text(
                row.get("operating_system")
            ),
            "description": clean_text(row.get("description")),
            "use_cases": clean_text(row.get("use_cases")),
            "specs_source_url": clean_text(
                row.get("specs_source_url")
            ),
            "retailer": clean_text(row.get("retailer")),
            "seller": clean_text(row.get("seller")),

            # Current prices remain unverified.
            "price_inr": None,
            "mrp_inr": None,

            "product_url": clean_text(row.get("product_url")),
            "availability": clean_text(row.get("availability")),
            "price_checked_at": None,
            "verification_status": clean_text(
                row.get("verification_status")
            ),

            # Preserve historical dataset prices.
            "historical_price_inr": clean_number(
                row.get("historical_price_inr")
            ),
            "historical_mrp_inr": clean_number(
                row.get("historical_mrp_inr")
            ),

            "source_price_raw": clean_text(
                row.get("source_price_raw")
            ),
            "source_mrp_raw": clean_text(
                row.get("source_mrp_raw")
            ),
            "image_url": clean_text(row.get("image_url")),
            "source_dataset": "electronics_catalogue_final.csv",
            "source_row": clean_number(row.get("source_row")),
        }

        records.append(record)

    result = pd.DataFrame(records)

    print(f"Electronics records loaded: {len(result)}")

    return result


# ============================================================
# LOAD AND STANDARDIZE LAPTOPS
# ============================================================

def load_laptops():

    print("\nLoading laptop dataset...")

    if not LAPTOP_FILE.exists():
        raise FileNotFoundError(
            f"Laptop dataset not found: {LAPTOP_FILE}"
        )

    laptops = pd.read_csv(LAPTOP_FILE)

    required_columns = {
        "name",
        "brand",
        "cpu_name",
        "ram_capacity",
        "ssd",
        "hdd",
        "price",
    }

    missing = required_columns - set(laptops.columns)

    if missing:
        raise ValueError(
            f"Laptop dataset is missing columns: {sorted(missing)}"
        )

    original_count = len(laptops)

    # Remove only fully identical source rows.
    laptops = laptops.drop_duplicates().copy()

    duplicates_removed = original_count - len(laptops)

    records = []

    for source_row, row in laptops.iterrows():

        name = clean_text(row.get("name"))

        if not name:
            continue

        record = {
            "product_id": generate_laptop_id(name, source_row),
            "name": name,
            "category": "Laptop",
            "subcategory": "Laptop",
            "brand": clean_text(row.get("brand")).title(),
            "model": "",

            "processor": clean_text(row.get("cpu_name")),
            "ram": format_laptop_ram(row),
            "storage": format_laptop_storage(row),
            "display": format_laptop_display(row),
            "graphics": format_laptop_graphics(row),
            "operating_system": clean_text(row.get("os")),

            "description": build_laptop_description(row),
            "use_cases": build_laptop_use_cases(row),

            "specs_source_url": "",
            "retailer": "Laptop dataset",
            "seller": "",

            # Currency is not confirmed for this source.
            # Do not incorrectly classify these values as INR.
            "price_inr": None,
            "mrp_inr": None,

            "product_url": "",
            "availability": "unknown",
            "price_checked_at": None,
            "verification_status": (
                "historical_source_price_currency_unconfirmed"
            ),

            "historical_price_inr": None,
            "historical_mrp_inr": None,

            # Preserve the original numeric source price.
            "source_price_raw": clean_text(row.get("price")),
            "source_mrp_raw": "",

            "image_url": "",
            "source_dataset": "laptops.csv",
            "source_row": source_row,
        }

        records.append(record)

    result = pd.DataFrame(records)

    print(f"Original laptop records: {original_count}")
    print(f"Exact duplicate rows removed: {duplicates_removed}")
    print(f"Laptop records retained: {len(result)}")

    return result


# ============================================================
# BUILD FINAL STAGING CATALOGUE
# ============================================================

def build_catalogue():

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    electronics = load_electronics()
    laptops = load_laptops()

    print("\nCombining datasets...")

    catalogue = pd.concat(
        [electronics, laptops],
        ignore_index=True
    )

    catalogue = catalogue.reindex(columns=OUTPUT_COLUMNS)

    # Remove records without product names.
    catalogue["name"] = catalogue["name"].fillna("").astype(str)

    catalogue = catalogue[
        catalogue["name"].str.strip() != ""
    ].copy()

    # Check product ID integrity.
    duplicate_ids = catalogue[
        catalogue["product_id"].duplicated(keep=False)
    ]

    if not duplicate_ids.empty:
        raise ValueError(
            "Duplicate product IDs found. "
            "Catalogue was not saved."
        )

    # Save staging catalogue.
    catalogue.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    # Build source audit.
    source_audit = (
        catalogue.groupby(
            ["source_dataset", "category"],
            dropna=False
        )
        .agg(
            total_products=("product_id", "count"),
            missing_brand=("brand", lambda x: (x == "").sum()),
            missing_product_url=(
                "product_url",
                lambda x: (x == "").sum()
            ),
            missing_price_inr=(
                "price_inr",
                lambda x: x.isna().sum()
            ),
        )
        .reset_index()
    )

    source_audit.to_csv(
        AUDIT_FILE,
        index=False,
        encoding="utf-8-sig"
    )

    # ========================================================
    # RESULTS
    # ========================================================

    print("\n" + "=" * 50)
    print("       SHOPMATE AI - FINAL CATALOGUE")
    print("=" * 50)

    print(f"\nTotal products: {len(catalogue)}")

    print("\nCategory distribution:")
    print(catalogue["category"].value_counts().to_string())

    print("\nSource distribution:")
    print(catalogue["source_dataset"].value_counts().to_string())

    print("\nDuplicate product IDs:")
    print(catalogue["product_id"].duplicated().sum())

    print("\nMissing product names:")
    print((catalogue["name"].str.strip() == "").sum())

    print("\nProducts with unconfirmed INR prices:")
    print(
        (
            catalogue["price_inr"].isna()
            & catalogue["source_price_raw"].ne("")
        ).sum()
    )

    print("\nGenerated files:")
    print(OUTPUT_FILE)
    print(AUDIT_FILE)

    print("\nExisting products.csv was not modified.")

    print("\n" + "=" * 50)
    print("             BUILD COMPLETE")
    print("=" * 50)


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":
    build_catalogue()
