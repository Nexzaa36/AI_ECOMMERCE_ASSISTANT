
import re
from typing import Optional, Sequence

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


TEXT_FIELDS = [
    "name",
    "brand",
    "category",
    "subcategory",
    "model",
    "processor",
    "ram",
    "storage",
    "display",
    "graphics",
    "operating_system",
    "description",
    "use_cases",
]


class ProductRecommender:
    """Hardware-aware content-based product recommendation engine."""

    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            strip_accents="unicode",
            ngram_range=(1, 2),
            max_features=50000,
            sublinear_tf=True,
            token_pattern=r"(?u)\b[\w.+-]+\b",
        )

        self.products = None
        self.product_vectors = None
        self.is_fitted = False

    @staticmethod
    def _clean_value(value) -> str:
        if pd.isna(value):
            return ""

        return str(value).strip()

    @classmethod
    def _build_product_text(cls, product: pd.Series) -> str:
        parts = []

        for field in TEXT_FIELDS:
            if field in product.index:
                value = cls._clean_value(product[field])

                if value:
                    parts.append(
                        f"{field.replace('_', ' ')} {value}"
                    )

        return " ".join(parts)

    def fit(self, products: pd.DataFrame):
        """Build the TF-IDF matrix from the product catalogue."""

        if products is None or products.empty:
            raise ValueError("Product catalogue is empty.")

        if "name" not in products.columns:
            raise ValueError("Product catalogue must contain name.")

        self.products = products.reset_index(drop=True).copy()

        product_texts = self.products.apply(
            self._build_product_text,
            axis=1
        )

        if not product_texts.str.strip().any():
            raise ValueError("No usable product text was found.")

        self.product_vectors = self.vectorizer.fit_transform(
            product_texts
        )

        self.is_fitted = True

        return self

    @staticmethod
    def _extract_requirements(query: str) -> dict:
        """Extract explicit hardware requirements from a query."""

        text = query.lower()

        requirements = {
            "processor_family": None,
            "ram": None,
            "storage": None,
            "gpu_model": None,
            "gaming": bool(
                re.search(r"\b(gaming|game|gamer)\b", text)
            ),
        }

        # ----------------------------------------------------
        # PROCESSOR REQUIREMENTS
        # ----------------------------------------------------

        # AMD Ryzen processor family.
        ryzen_match = re.search(
            r"\bryzen\s*([3579])\b",
            text
        )

        if ryzen_match:
            requirements["processor_family"] = (
                f"ryzen {ryzen_match.group(1)}"
            )

        # Intel Core processor family.
        if requirements["processor_family"] is None:

            intel_match = re.search(
                r"\bcore\s*(i[3579]|[3579])\b",
                text
            )

            if intel_match:
                level = intel_match.group(1).replace("i", "")

                requirements["processor_family"] = (
                    f"core i{level}"
                )

        # ----------------------------------------------------
        # RAM REQUIREMENTS
        # ----------------------------------------------------

        ram_match = re.search(
            r"\b(\d{1,3})\s*gb"
            r"(?:\s*ddr[345])?\s*ram\b"
            r"|\b(\d{1,3})\s*gb\s+ram\b",
            text
        )

        if ram_match:
            requirements["ram"] = int(
                ram_match.group(1) or ram_match.group(2)
            )

        # ----------------------------------------------------
        # GPU REQUIREMENTS
        # ----------------------------------------------------

        gpu_match = re.search(
            r"\b(?:nvidia\s+)?"
            r"(rtx|gtx)\s*[- ]?(\d{3,4})\b",
            text
        )

        if gpu_match:
            requirements["gpu_model"] = (
                f"{gpu_match.group(1)} "
                f"{gpu_match.group(2)}"
            )

        # ----------------------------------------------------
        # STORAGE REQUIREMENTS
        # ----------------------------------------------------

        # Supported examples:
        # 512GB SSD
        # 1TB SSD
        # 1TB HDD
        # 128GB storage
        # SSD 1TB
        # HDD 512GB

        storage_match = re.search(
            r"\b(\d+(?:\.\d+)?)\s*(tb|gb)\s*"
            r"(ssd|hdd|storage)\b"
            r"|\b(ssd|hdd)\s*"
            r"(\d+(?:\.\d+)?)\s*(tb|gb)\b",
            text
        )

        if storage_match:

            if storage_match.group(1):
                amount = float(storage_match.group(1))
                unit = storage_match.group(2)
                storage_type = storage_match.group(3)

            else:
                storage_type = storage_match.group(4)
                amount = float(storage_match.group(5))
                unit = storage_match.group(6)

            capacity_gb = (
                amount * 1024 if unit == "tb" else amount
            )

            requirements["storage"] = {
                "capacity_gb": int(capacity_gb),
                "type": (
                    storage_type
                    if storage_type in ("ssd", "hdd")
                    else None
                ),
            }

        return requirements

    # ========================================================
    # RAM PARSING
    # ========================================================

    @staticmethod
    def _get_ram_amount(value) -> Optional[int]:
        """Extract numeric RAM capacity from product specifications."""

        if pd.isna(value):
            return None

        match = re.search(
            r"\b(\d{1,3})\s*gb\b",
            str(value).lower()
        )

        if match:
            return int(match.group(1))

        return None

    # ========================================================
    # STORAGE PARSING
    # ========================================================

    @staticmethod
    def _parse_storage_components(value) -> list:
        """Extract individual storage capacities and drive types."""

        if pd.isna(value):
            return []

        text = str(value).lower()

        pattern = re.compile(
            r"(?<![\w.])(\d+(?:\.\d+)?)\s*(tb|gb)\s*(ssd|hdd)?\b"
            r"|\b(ssd|hdd)\s*(\d+(?:\.\d+)?)\s*(tb|gb)\b"
        )

        components = []

        for match in pattern.finditer(text):

            if match.group(1):
                amount = float(match.group(1))
                unit = match.group(2)
                storage_type = match.group(3)

            else:
                storage_type = match.group(4)
                amount = float(match.group(5))
                unit = match.group(6)

            capacity_gb = (
                amount * 1024 if unit == "tb" else amount
            )

            components.append({
                "capacity_gb": int(capacity_gb),
                "type": storage_type,
            })

        return components

    @classmethod
    def _matches_storage(
        cls,
        value,
        requirement: dict
    ) -> bool:
        """Match exact storage capacity and optional drive type."""

        components = cls._parse_storage_components(value)

        if not components:
            return False

        requested_capacity = requirement["capacity_gb"]
        requested_type = requirement["type"]

        # Exact SSD or HDD component matching.
        if requested_type:

            return any(
                component["capacity_gb"] == requested_capacity
                and component["type"] == requested_type
                for component in components
            )

        # Generic storage request:
        # Match the exact total capacity.
        total_capacity = sum(
            component["capacity_gb"]
            for component in components
        )

        return total_capacity == requested_capacity

    # ========================================================
    # GPU MATCHING
    # ========================================================

    @staticmethod
    def _has_dedicated_graphics(value) -> bool:
        """Identify dedicated graphics."""

        if pd.isna(value):
            return False

        text = str(value).lower()

        dedicated_keywords = [
            "geforce",
            "rtx",
            "gtx",
            "radeon rx",
            "arc",
            "quadro",
            "radeon pro",
        ]

        return any(
            keyword in text
            for keyword in dedicated_keywords
        )

    @staticmethod
    def _matches_gpu(value, requested_gpu: str) -> bool:
        """Check whether a product contains the exact requested GPU model."""

        if pd.isna(value):
            return False

        text = str(value).lower()

        match = re.search(
            r"\b(rtx|gtx)\s*[- ]?(\d{3,4})\b",
            text
        )

        if not match:
            return False

        actual_gpu = (
            f"{match.group(1)} {match.group(2)}"
        )

        return actual_gpu == requested_gpu

    # ========================================================
    # HARDWARE FILTERING
    # ========================================================

    def _filter_hardware_requirements(
        self,
        candidate_indices: list,
        requirements: dict,
    ) -> list:
        """Apply hard filters for explicitly requested specifications."""

        candidates = self.products.loc[
            candidate_indices
        ]

        # ----------------------------------------------------
        # PROCESSOR FILTER
        # ----------------------------------------------------

        processor_family = requirements["processor_family"]

        if processor_family:

            if "processor" not in candidates.columns:
                return []

            candidates = candidates[
                candidates["processor"]
                .fillna("")
                .astype(str)
                .str.lower()
                .str.contains(
                    processor_family,
                    regex=False
                )
            ]

        # ----------------------------------------------------
        # RAM FILTER
        # ----------------------------------------------------

        requested_ram = requirements["ram"]

        if requested_ram is not None:

            if "ram" not in candidates.columns:
                return []

            ram_values = candidates["ram"].apply(
                self._get_ram_amount
            )

            candidates = candidates[
                ram_values.notna()
                & (ram_values == requested_ram)
            ]

        # ----------------------------------------------------
        # GPU FILTER
        # ----------------------------------------------------

        requested_gpu = requirements["gpu_model"]

        if requested_gpu:

            if "graphics" not in candidates.columns:
                return []

            candidates = candidates[
                candidates["graphics"].apply(
                    lambda value: self._matches_gpu(
                        value,
                        requested_gpu
                    )
                )
            ]

        # ----------------------------------------------------
        # STORAGE FILTER
        # ----------------------------------------------------

        requested_storage = requirements["storage"]

        if requested_storage:

            if "storage" not in candidates.columns:
                return []

            candidates = candidates[
                candidates["storage"].apply(
                    lambda value: self._matches_storage(
                        value,
                        requested_storage
                    )
                )
            ]

        return candidates.index.tolist()

    # ========================================================
    # RECOMMENDATION ENGINE
    # ========================================================

    def recommend(
        self,
        query: str,
        top_k: int = 10,
        candidate_indices: Optional[Sequence[int]] = None,
        min_similarity: float = 0.0,
    ) -> pd.DataFrame:
        """Return ranked recommendations with hardware-aware matching."""

        if not self.is_fitted:
            raise RuntimeError(
                "Call fit() before requesting recommendations."
            )

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        if not 0 <= min_similarity <= 1:
            raise ValueError(
                "min_similarity must be between 0 and 1."
            )

        query = query.strip()

        requirements = self._extract_requirements(query)

        # ----------------------------------------------------
        # CANDIDATE INDICES
        # ----------------------------------------------------

        if candidate_indices is None:

            indices = list(range(len(self.products)))

        else:

            indices = list(dict.fromkeys(
                int(index)
                for index in candidate_indices
                if 0 <= int(index) < len(self.products)
            ))

        if not indices:
            return pd.DataFrame()

        # ----------------------------------------------------
        # HARDWARE FILTERING
        # ----------------------------------------------------

        indices = self._filter_hardware_requirements(
            indices,
            requirements
        )

        if not indices:
            return pd.DataFrame()

        # ----------------------------------------------------
        # TF-IDF COSINE SIMILARITY
        # ----------------------------------------------------

        query_vector = self.vectorizer.transform([query])

        similarities = cosine_similarity(
            query_vector,
            self.product_vectors
        ).flatten()

        ranked = pd.DataFrame({
            "catalogue_index": indices,
            "similarity_score": similarities[indices],
        })

        ranked = ranked[
            ranked["similarity_score"] >= min_similarity
        ]

        # Do not return products with zero textual similarity.
        ranked = ranked[
            ranked["similarity_score"] > 0
        ]

        if ranked.empty:
            return pd.DataFrame()

        # ----------------------------------------------------
        # GAMING GRAPHICS BONUS
        # ----------------------------------------------------

        if requirements["gaming"]:

            graphics_bonus = {}

            for index in ranked["catalogue_index"]:

                product = self.products.iloc[index]

                dedicated = self._has_dedicated_graphics(
                    product.get("graphics", "")
                )

                graphics_bonus[index] = (
                    0.15 if dedicated else 0.0
                )

            ranked["graphics_bonus"] = ranked[
                "catalogue_index"
            ].map(graphics_bonus)

            ranked["recommendation_score"] = (
                ranked["similarity_score"]
                + ranked["graphics_bonus"]
            )

        else:

            ranked["graphics_bonus"] = 0.0

            ranked["recommendation_score"] = (
                ranked["similarity_score"]
            )

        # ----------------------------------------------------
        # FINAL RANKING
        # ----------------------------------------------------

        ranked = ranked.sort_values(
            by="recommendation_score",
            ascending=False
        ).head(top_k)

        result = self.products.iloc[
            ranked["catalogue_index"].tolist()
        ].copy()

        result["similarity_score"] = (
            ranked["similarity_score"].to_numpy()
        )

        result["recommendation_score"] = (
            ranked["recommendation_score"].to_numpy()
        )

        result["graphics_bonus"] = (
            ranked["graphics_bonus"].to_numpy()
        )

        return result.reset_index(drop=True)
