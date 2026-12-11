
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
    """Content-based product recommendation using TF-IDF and cosine similarity."""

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
        """Convert missing values and other data types into clean text."""

        if pd.isna(value):
            return ""

        return str(value).strip()

    @classmethod
    def _build_product_text(cls, product: pd.Series) -> str:
        """Combine relevant product fields into one searchable text."""

        parts = []

        for field in TEXT_FIELDS:
            if field in product.index:
                value = cls._clean_value(product[field])

                if value:
                    parts.append(f"{field.replace('_', ' ')} {value}")

        return " ".join(parts)

    def fit(self, products: pd.DataFrame):
        """Learn TF-IDF features from the product catalogue."""

        if products is None or products.empty:
            raise ValueError("Product catalogue is empty.")

        if "name" not in products.columns:
            raise ValueError("Product catalogue must contain a name column.")

        self.products = products.reset_index(drop=True).copy()

        product_texts = self.products.apply(
            self._build_product_text,
            axis=1
        )

        if not product_texts.str.strip().any():
            raise ValueError("No usable product text was found.")

        self.product_vectors = self.vectorizer.fit_transform(product_texts)

        self.is_fitted = True

        return self

    def recommend(
        self,
        query: str,
        top_k: int = 10,
        candidate_indices: Optional[Sequence[int]] = None,
        min_similarity: float = 0.0,
    ) -> pd.DataFrame:
        """Return the most relevant products for a user query."""

        if not self.is_fitted:
            raise RuntimeError(
                "Recommendation engine has not been fitted. Call fit() first."
            )

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        if not 0 <= min_similarity <= 1:
            raise ValueError("min_similarity must be between 0 and 1.")

        query_vector = self.vectorizer.transform([query.strip()])

        similarities = cosine_similarity(
            query_vector,
            self.product_vectors
        ).flatten()

        if candidate_indices is None:
            indices = list(range(len(self.products)))
        else:
            indices = [
                int(index)
                for index in candidate_indices
                if 0 <= int(index) < len(self.products)
            ]

        if not indices:
            return pd.DataFrame()

        ranked = pd.DataFrame({
            "catalogue_index": indices,
            "similarity_score": similarities[indices],
        })

        ranked = ranked[
            ranked["similarity_score"] >= min_similarity
        ]

        ranked = ranked.sort_values(
            by="similarity_score",
            ascending=False
        )

        # Do not return arbitrary products when the query has no
        # meaningful overlap with the catalogue vocabulary.
        ranked = ranked[ranked["similarity_score"] > 0]

        ranked = ranked.head(top_k)

        if ranked.empty:
            return pd.DataFrame()

        result = self.products.iloc[
            ranked["catalogue_index"].tolist()
        ].copy()

        result["similarity_score"] = ranked[
            "similarity_score"
        ].to_numpy()

        return result.reset_index(drop=True)
