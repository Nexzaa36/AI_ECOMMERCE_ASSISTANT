
from pathlib import Path
from typing import Optional

import pandas as pd

from recommendation import ProductRecommender


BASE_DIR = Path(__file__).resolve().parent

CATALOGUE_PATH = (
    BASE_DIR
    / "data"
    / "raw"
    / "products.csv"
)

SUPPORTED_CATEGORIES = {
    "laptop": "Laptop",
    "laptops": "Laptop",
    "smartphone": "Smartphone",
    "smartphones": "Smartphone",
    "phone": "Smartphone",
    "phones": "Smartphone",
    "mobile": "Smartphone",
    "headphone": "Headphones",
    "headphones": "Headphones",
    "earbud": "Earbuds",
    "earbuds": "Earbuds",
    "audio": "Audio",
}


class ProductService:
    """Loads, filters and recommends products from the catalogue."""

    def __init__(self, catalogue_path: Path = CATALOGUE_PATH):

        self.catalogue_path = Path(catalogue_path)

        self.products = None
        self.recommender = ProductRecommender()

        self._load_catalogue()
        self.recommender.fit(self.products)

    @staticmethod
    def _normalise_text(value) -> str:

        if pd.isna(value):
            return ""

        return str(value).strip()

    @staticmethod
    def _numeric_price(series: pd.Series) -> pd.Series:

        return pd.to_numeric(series, errors="coerce")

    @staticmethod
    def _normalise_category(value: str) -> str:

        category = str(value).strip().lower()

        return SUPPORTED_CATEGORIES.get(
            category,
            str(value).strip()
        )

    def _load_catalogue(self):

        if not self.catalogue_path.exists():
            raise FileNotFoundError(
                f"Catalogue not found: {self.catalogue_path}"
            )

        products = pd.read_csv(
            self.catalogue_path,
            low_memory=False
        )

        if products.empty:
            raise ValueError("The product catalogue contains no records.")

        # Support both the new dataset and the older catalogue format.
        if "product_id" not in products.columns and "id" in products.columns:
            products = products.rename(
                columns={"id": "product_id"}
            )

        required_columns = ["product_id", "name", "category"]

        missing_columns = [
            column
            for column in required_columns
            if column not in products.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Missing required catalogue columns: {missing_columns}"
            )

        products = products.dropna(subset=["name"]).copy()

        products["name"] = (
            products["name"]
            .astype(str)
            .str.strip()
        )

        products = products[
            products["name"] != ""
        ].reset_index(drop=True)

        products["product_id"] = (
            products["product_id"]
            .astype(str)
            .str.strip()
        )

        products["category"] = (
            products["category"]
            .fillna("")
            .apply(self._normalise_category)
        )

        # Preserve the original specifications and feature columns.
        # These will be used by the recommendation engine.
        self.products = products

        print(
            f"Product catalogue loaded successfully: "
            f"{len(self.products)} products"
        )

        print(
            "Categories:",
            self.products["category"].value_counts().to_dict()
        )

    def _get_effective_inr_prices(self) -> pd.DataFrame:
        """
        Determine usable INR prices.

        New dataset:
        Accept price_inr as a catalogue price.

        Older dataset:
        Accept current prices only when explicitly verified.
        Historical INR prices retain their previous restrictions.
        """

        products = self.products.copy()

        current_prices = pd.Series(
            float("nan"),
            index=products.index
        )

        historical_prices = pd.Series(
            float("nan"),
            index=products.index
        )

        if "price_inr" in products.columns:
            current_prices = self._numeric_price(
                products["price_inr"]
            )

        if "historical_price_inr" in products.columns:
            historical_prices = self._numeric_price(
                products["historical_price_inr"]
            )

        has_verification_column = (
            "verification_status" in products.columns
        )

        if has_verification_column:

            verification = (
                products["verification_status"]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.lower()
            )

            current_is_verified = verification.eq(
                "verified_current"
            )

        else:
            # The new dataset has catalogue prices but no
            # verification metadata.
            current_is_verified = pd.Series(
                False,
                index=products.index
            )

        if has_verification_column:

            effective_prices = current_prices.where(
                current_is_verified
            )

        else:

            effective_prices = current_prices.copy()

        category = products["category"].str.lower()

        historical_is_allowed = category.isin(
            ["audio", "headphones", "earbuds", "smartphone"]
        )

        use_historical = (
            effective_prices.isna()
            & historical_is_allowed
        )

        effective_prices = effective_prices.where(
            ~use_historical,
            historical_prices
        )

        products["matched_price_inr"] = effective_prices

        products["price_type"] = "unavailable"

        products.loc[
            effective_prices.notna() & current_is_verified,
            "price_type"
        ] = "verified_current"

        if not has_verification_column:

            products.loc[
                current_prices.notna(),
                "price_type"
            ] = "catalogue"

        products.loc[
            use_historical & historical_prices.notna(),
            "price_type"
        ] = "historical"

        return products

    def get_catalogue_summary(self) -> dict:

        category_counts = (
            self.products["category"]
            .value_counts()
            .to_dict()
        )

        return {
            "total_products": len(self.products),
            "categories": category_counts,
            "columns": list(self.products.columns),
        }

    def get_products(
        self,
        category: Optional[str] = None,
        brand: Optional[str] = None,
        limit: int = 100,
    ) -> pd.DataFrame:

        if limit <= 0:
            raise ValueError("limit must be greater than zero.")

        products = self.products.copy()

        if category:

            category_value = self._normalise_category(category)

            products = products[
                products["category"].str.lower()
                == category_value.lower()
            ]

        if brand:

            if "brand" not in products.columns:
                return pd.DataFrame()

            products = products[
                products["brand"]
                .fillna("")
                .astype(str)
                .str.contains(
                    brand.strip(),
                    case=False,
                    regex=False
                )
            ]

        return products.head(limit).reset_index(drop=True)

    def get_product_by_id(self, product_id: str):

        if not product_id:
            return None

        matches = self.products[
            self.products["product_id"].astype(str)
            == str(product_id)
        ]

        if matches.empty:
            return None

        return matches.iloc[0].to_dict()

    def get_recommendations(
        self,
        query: str,
        category: Optional[str] = None,
        brand: Optional[str] = None,
        budget_inr: Optional[float] = None,
        top_k: int = 10,
        min_similarity: float = 0.0,
    ) -> pd.DataFrame:

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Please provide a product search query.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        if budget_inr is not None and budget_inr <= 0:
            raise ValueError("Budget must be greater than zero.")

        candidates = self.products.copy()

        if category:

            category_value = self._normalise_category(category)

            candidates = candidates[
                candidates["category"].str.lower()
                == category_value.lower()
            ]

        if brand:

            if "brand" not in candidates.columns:
                return pd.DataFrame()

            candidates = candidates[
                candidates["brand"]
                .fillna("")
                .astype(str)
                .str.contains(
                    brand.strip(),
                    case=False,
                    regex=False
                )
            ]

        # Apply budget filtering.
        if budget_inr is not None:

            priced_products = self._get_effective_inr_prices()

            price_lookup = priced_products.set_index("product_id")

            candidate_prices = candidates["product_id"].map(
                price_lookup["matched_price_inr"]
            )

            candidates = candidates[
                candidate_prices.notna()
                & (candidate_prices <= budget_inr)
            ]

        if candidates.empty:
            return pd.DataFrame()

        results = self.recommender.recommend(
            query=query,
            top_k=top_k,
            candidate_indices=candidates.index.tolist(),
            min_similarity=min_similarity,
        )

        if results.empty:
            return results

        price_data = self._get_effective_inr_prices()[
            ["product_id", "matched_price_inr", "price_type"]
        ]

        results = results.merge(
            price_data,
            on="product_id",
            how="left"
        )

        return results.reset_index(drop=True)


# Convenient application-level functions

_default_service = None


def get_product_service() -> ProductService:

    global _default_service

    if _default_service is None:
        _default_service = ProductService()

    return _default_service


def get_recommendations(
    query: str,
    category: Optional[str] = None,
    brand: Optional[str] = None,
    budget_inr: Optional[float] = None,
    top_k: int = 10,
) -> pd.DataFrame:

    return get_product_service().get_recommendations(
        query=query,
        category=category,
        brand=brand,
        budget_inr=budget_inr,
        top_k=top_k,
    )
