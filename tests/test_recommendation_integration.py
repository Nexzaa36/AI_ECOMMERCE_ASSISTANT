
import numpy as np
import pytest

from product_service import ProductService
from recommendation import ProductRecommender


@pytest.fixture(scope="module")
def real_catalogue():
    service = ProductService()
    products = service.products.copy()

    assert not products.empty
    assert "category" in products.columns
    assert "product_id" in products.columns

    return products.reset_index(drop=True)


@pytest.fixture(scope="module")
def real_recommender(real_catalogue):
    engine = ProductRecommender()
    engine.fit(real_catalogue)
    return engine


@pytest.mark.parametrize(
    ("category", "query"),
    [
        ("Laptop", "Laptop for programming"),
        ("Smartphone", "Smartphone with good camera"),
        ("Headphones", "Wireless noise cancelling headphones"),
        ("Earbuds", "Wireless earbuds with good sound"),
    ],
)
def test_real_catalogue_category_recommendations(
    real_catalogue,
    real_recommender,
    category,
    query,
):
    candidate_indices = real_catalogue.index[
        real_catalogue["category"].astype(str).str.lower()
        == category.lower()
    ].tolist()

    assert candidate_indices, f"No products found for {category}"

    results = real_recommender.recommend(
        query=query,
        candidate_indices=candidate_indices,
        top_k=5,
    )

    assert not results.empty
    assert len(results) <= 5

    assert (
        results["category"].astype(str).str.lower()
        == category.lower()
    ).all()

    assert results["product_id"].notna().all()
    assert results["product_id"].is_unique


def test_real_catalogue_recommendation_scores_are_valid(
    real_catalogue,
    real_recommender,
):
    laptop_indices = real_catalogue.index[
        real_catalogue["category"].astype(str).str.lower()
        == "laptop"
    ].tolist()

    results = real_recommender.recommend(
        "Laptop for programming and multitasking",
        candidate_indices=laptop_indices,
        top_k=10,
    )

    assert not results.empty

    score_columns = [
        "similarity_score",
        "use_case_score",
        "hardware_suitability_score",
        "preference_score",
        "recommendation_score",
    ]

    for column in score_columns:
        scores = results[column].to_numpy(dtype=float)

        assert np.isfinite(scores).all(), (
            f"Invalid values found in {column}"
        )
        assert ((scores >= 0) & (scores <= 1)).all(), (
            f"Scores outside the 0–1 range in {column}"
        )


def test_real_catalogue_recommendations_include_explanations(
    real_catalogue,
    real_recommender,
):
    laptop_indices = real_catalogue.index[
        real_catalogue["category"].astype(str).str.lower()
        == "laptop"
    ].tolist()

    results = real_recommender.recommend(
        "Laptop for gaming",
        candidate_indices=laptop_indices,
        top_k=5,
    )

    assert not results.empty
    assert results["recommendation_reason"].notna().all()
    assert results["recommendation_reason"].str.strip().ne("").all()
    assert results["recommendation_strength"].notna().all()


def test_real_catalogue_respects_top_k(
    real_catalogue,
    real_recommender,
):
    results = real_recommender.recommend(
        "Laptop",
        top_k=7,
    )

    assert len(results) <= 7
