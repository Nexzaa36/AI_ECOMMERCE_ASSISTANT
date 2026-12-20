
import csv
from pathlib import Path
from collections import Counter
from datetime import date
from urllib.parse import urlparse

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = PROJECT_ROOT / "data" / "processed" / "products.csv"

EXPECTED_COLUMNS = [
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
]

ALLOWED_CATEGORIES = {
    "Laptop",
    "Smartphone",
    "Audio",
}

# --------------------------------------------------
# VALIDATION
# --------------------------------------------------

def validate_products():

    errors = []
    warnings = []

    if not CSV_PATH.exists():
        print(f"ERROR: CSV file not found: {CSV_PATH}")
        return

    with CSV_PATH.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        # Check CSV columns
        if reader.fieldnames != EXPECTED_COLUMNS:
            print("ERROR: CSV column structure is incorrect.")
            print("Expected columns:", EXPECTED_COLUMNS)
            print("Found columns:", reader.fieldnames)
            return

        products = list(reader)

    # --------------------------------------------------
    # 1. PRODUCT COUNT
    # --------------------------------------------------

    if len(products) != 30:
        errors.append(
            f"Expected 30 products, found {len(products)}."
        )

    # --------------------------------------------------
    # 2. DUPLICATE PRODUCT IDs
    # --------------------------------------------------

    product_ids = [
        p["product_id"].strip()
        for p in products
    ]

    duplicates = [
        product_id
        for product_id, count in Counter(product_ids).items()
        if count > 1
    ]

    if duplicates:
        errors.append(
            f"Duplicate product IDs: {duplicates}"
        )

    # --------------------------------------------------
    # 3. REQUIRED FIELDS
    # --------------------------------------------------

    required_fields = [
        "product_id",
        "name",
        "category",
        "brand",
        "model",
        "description",
        "product_url",
        "availability",
        "price_checked_at",
        "verification_status",
    ]

    for index, product in enumerate(products, start=2):

        for field in required_fields:

            if not product[field].strip():
                errors.append(
                    f"Row {index}: Missing {field}."
                )

    # --------------------------------------------------
    # 4. CATEGORY VALIDATION
    # --------------------------------------------------

    category_counts = Counter(
        p["category"].strip()
        for p in products
    )

    for product in products:

        category = product["category"].strip()

        if category not in ALLOWED_CATEGORIES:
            errors.append(
                f"{product['product_id']}: Invalid category "
                f"'{category}'."
            )

    # --------------------------------------------------
    # 5. PRICE VALIDATION
    # --------------------------------------------------

    for product in products:

        product_id = product["product_id"]
        price = product["price_inr"].strip()
        mrp = product["mrp_inr"].strip()
        status = product["verification_status"].strip()

        if not price:

            if status != "needs_price_check":
                errors.append(
                    f"{product_id}: Missing price but status "
                    f"is '{status}'."
                )

            else:
                warnings.append(
                    f"{product_id}: Price is missing and needs "
                    "rechecking."
                )

        else:

            try:
                price_value = float(price)

                if price_value <= 0:
                    errors.append(
                        f"{product_id}: Price must be positive."
                    )

            except ValueError:
                errors.append(
                    f"{product_id}: Invalid price '{price}'."
                )
                continue

        if mrp:

            try:
                mrp_value = float(mrp)

                if mrp_value <= 0:
                    errors.append(
                        f"{product_id}: MRP must be positive."
                    )

                if price and mrp_value < float(price):
                    errors.append(
                        f"{product_id}: MRP is lower than selling price."
                    )

            except ValueError:
                errors.append(
                    f"{product_id}: Invalid MRP '{mrp}'."
                )

        if status == "needs_price_check" and price:
            warnings.append(
                f"{product_id}: Price exists but requires "
                "reconfirmation."
            )

    # --------------------------------------------------
    # 6. URL VALIDATION
    # --------------------------------------------------

    for product in products:

        product_id = product["product_id"]

        for field in ["product_url", "specs_source_url"]:

            url = product[field].strip()

            if not url:
                warnings.append(
                    f"{product_id}: Missing {field}."
                )
                continue

            parsed_url = urlparse(url)

            if parsed_url.scheme not in ("http", "https"):
                errors.append(
                    f"{product_id}: Invalid {field}."
                )

            elif not parsed_url.netloc:
                errors.append(
                    f"{product_id}: Invalid URL domain in {field}."
                )

    # --------------------------------------------------
    # 7. DUPLICATE PRODUCT URLS
    # --------------------------------------------------

    url_groups = {}

    for product in products:

        url = product["product_url"].strip()

        if url:
            url_groups.setdefault(url, []).append(
                product["product_id"]
            )

    for url, ids in url_groups.items():

        if len(ids) > 1:
            warnings.append(
                f"Shared product URL: {', '.join(ids)}"
            )

    # --------------------------------------------------
    # 8. DATE VALIDATION
    # --------------------------------------------------

    for product in products:

        product_id = product["product_id"]
        checked_date = product["price_checked_at"].strip()

        try:
            date.fromisoformat(checked_date)

        except ValueError:
            errors.append(
                f"{product_id}: Invalid price_checked_at date."
            )

    # --------------------------------------------------
    # 9. REPORT
    # --------------------------------------------------

    print("\n========== SHOPMATE AI DATA QUALITY REPORT ==========\n")

    print(f"Total products: {len(products)}")
    print(f"Total columns: {len(EXPECTED_COLUMNS)}")

    print("\nCATEGORY DISTRIBUTION")

    for category, count in sorted(category_counts.items()):
        print(f"{category}: {count}")

    print("\nVALIDATION RESULTS")

    print(f"Errors: {len(errors)}")
    print(f"Warnings: {len(warnings)}")

    if errors:

        print("\nERROR DETAILS")

        for error in errors:
            print("[ERROR]", error)

    if warnings:

        print("\nWARNING DETAILS")

        for warning in warnings:
            print("[WARNING]", warning)

    print("\n=====================================================")

    if errors:
        print("RESULT: FAILED - Fix errors before proceeding.")

    else:
        print("RESULT: PASSED - No critical data errors found.")


if __name__ == "__main__":
    validate_products()
