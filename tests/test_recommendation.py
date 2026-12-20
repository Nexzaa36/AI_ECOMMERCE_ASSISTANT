
import pandas as pd

import pandas as pd

import pytest

from recommendation import ProductRecommender


@pytest.fixture
def sample_products():
    """Small, deterministic catalogue for recommendation unit tests."""

    return pd.DataFrame([
        {
            "product_id": "LAP001",
            "name": "Lenovo Gaming Laptop",
            "brand": "Lenovo",
            "category": "Laptop",
            "processor": "Intel Core i5 1135G7",
            "ram": "8GB DDR4",
            "storage": "512GB SSD",
            "graphics": "NVIDIA RTX 3050",
            "use_cases": "gaming programming",
            "description": "Entry level gaming and programming laptop",
            "model": "IdeaPad Gaming",
        },
        {
            "product_id": "LAP002",
            "name": "ASUS Performance Laptop",
            "brand": "ASUS",
            "category": "Laptop",
            "processor": "Intel Core i7 12700H",
            "ram": "16GB DDR5",
            "storage": "1TB SSD",
            "graphics": "NVIDIA RTX 4060",
            "use_cases": "gaming multitasking",
            "description": "High performance laptop for gaming and multitasking",
            "model": "TUF Performance",
        },
        {
            "product_id": "LAP003",
            "name": "Dell Professional Laptop",
            "brand": "Dell",
            "category": "Laptop",
            "processor": "AMD Ryzen 7 7840HS",
            "ram": "32GB DDR5",
            "storage": "1TB SSD",
            "graphics": "NVIDIA RTX 4070",
            "use_cases": "programming multitasking gaming",
            "description": "Professional workstation for development",
            "model": "Precision Workstation",
        },
        {
            "product_id": "LAP004",
            "name": "HP Everyday Laptop",
            "brand": "HP",
            "category": "Laptop",
            "processor": "Intel Core i3 1215U",
            "ram": "8GB DDR4",
            "storage": "256GB SSD",
            "graphics": "Integrated Graphics",
            "use_cases": "office browsing",
            "description": "Everyday laptop for office and browsing",
            "model": "Pavilion Everyday",
        },
        {
            "product_id": "PHN001",
            "name": "Samsung Galaxy Smartphone",
            "brand": "Samsung",
            "category": "Smartphone",
            "processor": "Snapdragon 8 Gen 3",
            "ram": "12GB",
            "storage": "256GB",
            "graphics": None,
            "use_cases": "photography gaming",
            "description": "Premium Android smartphone",
            "model": "Galaxy S",
        },
        {
            "product_id": "AUD001",
            "name": "Sony Wireless Headphones",
            "brand": "Sony",
            "category": "Audio",
            "processor": None,
            "ram": None,
            "storage": None,
            "graphics": None,
            "use_cases": "music entertainment",
            "description": "Wireless noise cancelling headphones",
            "model": "WH Series",
        },
    ])


@pytest.fixture
def recommender(sample_products):
    engine = ProductRecommender()
    engine.fit(sample_products)
    return engine


def test_fit_builds_product_vectors(sample_products):
    engine = ProductRecommender()

    returned = engine.fit(sample_products)

    assert returned is engine
    assert engine.is_fitted
    assert engine.products is not None
    assert engine.product_vectors.shape[0] == len(sample_products)


def test_fit_rejects_empty_catalogue():
    engine = ProductRecommender()

    with pytest.raises(ValueError, match="empty"):
        engine.fit(pd.DataFrame())


def test_fit_requires_product_name():
    engine = ProductRecommender()

    with pytest.raises(ValueError, match="name"):
        engine.fit(pd.DataFrame({"brand": ["Lenovo"]}))


def test_fit_rejects_catalogue_without_usable_text():
    engine = ProductRecommender()

    products = pd.DataFrame({
        "name": [None, None],
        "brand": [None, None],
        "category": [None, None],
    })

    with pytest.raises(ValueError, match="usable product text"):
        engine.fit(products)


def test_recommend_requires_fit():
    engine = ProductRecommender()

    with pytest.raises(RuntimeError, match="fit"):
        engine.recommend("gaming laptop")


def test_recommend_returns_expected_columns(recommender):
    results = recommender.recommend("gaming laptop", top_k=3)

    expected_columns = {
        "product_id",
        "similarity_score",
        "use_case_score",
        "hardware_suitability_score",
        "preference_score",
        "recommendation_score",
        "recommendation_strength",
        "recommendation_reason",
    }

    assert not results.empty
    assert expected_columns.issubset(results.columns)


def test_recommend_respects_top_k(recommender):
    results = recommender.recommend("gaming laptop", top_k=2)

    assert len(results) <= 2


def test_recommend_respects_candidate_indices(recommender):
    allowed_ids = {"LAP001", "LAP002"}

    results = recommender.recommend(
        "gaming laptop",
        top_k=5,
        candidate_indices=[0, 1],
    )

    assert not results.empty
    assert set(results["product_id"]).issubset(allowed_ids)


def test_recommend_removes_duplicate_candidate_indices(recommender):
    results = recommender.recommend(
        "gaming laptop",
        candidate_indices=[0, 0, 1, 1, 2],
        top_k=5,
    )

    assert results["product_id"].is_unique
    assert len(results) <= 3


def test_exact_ram_requirement(recommender):
    results = recommender.recommend(
        "Laptop with exactly 16GB RAM",
        candidate_indices=[0, 1, 2, 3],
        top_k=5,
    )

    assert not results.empty
    assert set(results["product_id"]) == {"LAP002"}


def test_minimum_ram_requirement(recommender):
    results = recommender.recommend(
        "Laptop with at least 16GB RAM",
        candidate_indices=[0, 1, 2, 3],
        top_k=5,
    )

    assert not results.empty
    assert set(results["product_id"]) == {"LAP002", "LAP003"}


def test_gpu_requirement(recommender):
    results = recommender.recommend(
        "Laptop with RTX 4060",
        candidate_indices=[0, 1, 2, 3],
        top_k=5,
    )

    assert not results.empty
    assert set(results["product_id"]) == {"LAP002"}


def test_storage_requirement(recommender):
    results = recommender.recommend(
        "Laptop with 1TB SSD",
        candidate_indices=[0, 1, 2, 3],
        top_k=5,
    )

    assert not results.empty
    assert set(results["product_id"]) == {"LAP002", "LAP003"}


def test_returns_empty_when_hardware_requirement_has_no_match(recommender):
    results = recommender.recommend(
        "Laptop with RTX 5090",
        candidate_indices=[0, 1, 2, 3],
        top_k=5,
    )

    assert results.empty


def test_missing_hardware_specifications_do_not_crash(recommender):
    results = recommender.recommend(
        "wireless headphones",
        candidate_indices=[5],
        top_k=5,
    )

    assert not results.empty
    assert results.iloc[0]["product_id"] == "AUD001"


def test_recommendation_scores_are_valid(recommender):
    results = recommender.recommend(
        "laptop for programming and multitasking",
        candidate_indices=[0, 1, 2, 3],
        top_k=4,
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
        assert results[column].notna().all()
        assert results[column].between(0, 1).all()


def test_use_case_preferences_are_detected():
    preferences = ProductRecommender._extract_use_case_preferences(
        "Laptop for programming and multitasking"
    )

    assert preferences["programming"] is True
    assert preferences["multitasking"] is True


def test_recommendation_explanations_are_present(recommender):
    results = recommender.recommend(
        "Laptop with at least 16GB RAM",
        candidate_indices=[0, 1, 2, 3],
        top_k=5,
    )

    assert not results.empty
    assert results["recommendation_reason"].notna().all()
    assert results["recommendation_reason"].str.strip().ne("").all()


def test_recommendation_strength_empty():
    result = ProductRecommender._get_recommendation_strength(
        pd.Series(dtype=float)
    )

    assert result == []


def test_recommendation_strength_single_result():
    result = ProductRecommender._get_recommendation_strength(
        pd.Series([0.75])
    )

    assert result == ["Only result"]


def test_recommendation_strength_identical_scores():
    result = ProductRecommender._get_recommendation_strength(
        pd.Series([0.5, 0.5, 0.5])
    )

    assert result == ["Similar match"] * 3


def test_recommendation_strength_varied_scores():
    result = ProductRecommender._get_recommendation_strength(
        pd.Series([0.1, 0.2, 0.3, 0.4, 0.5])
    )

    assert result == [
        "Moderate match",
        "Moderate match",
        "Good match",
        "Strong match",
        "Strong match",
    ]


def test_recommendation_strength_matches_result_count(recommender):
    results = recommender.recommend("gaming laptop", top_k=4)

    assert len(results["recommendation_strength"]) == len(results)


def test_empty_candidates_return_empty_dataframe(recommender):
    results = recommender.recommend(
        "gaming laptop",
        candidate_indices=[],
    )

    assert results.empty


def test_invalid_query_is_rejected(recommender):
    with pytest.raises(ValueError, match="query"):
        recommender.recommend("   ")


def test_invalid_top_k_is_rejected(recommender):
    with pytest.raises(ValueError, match="top_k"):
        recommender.recommend("gaming laptop", top_k=0)


def test_invalid_min_similarity_is_rejected(recommender):
    with pytest.raises(ValueError, match="min_similarity"):
        recommender.recommend("gaming laptop", min_similarity=1.5)


def test_min_similarity_filters_results(recommender):
    results = recommender.recommend(
        "gaming laptop",
        top_k=5,
        min_similarity=0.99,
    )

    if not results.empty:
        assert (results["similarity_score"] >= 0.99).all()
from recommendation import ProductRecommender


def test_programming_storage_score_prefers_nvme_over_hdd():
    nvme_score = ProductRecommender._get_programming_storage_score(
        "1TB NVMe SSD"
    )
    hdd_score = ProductRecommender._get_programming_storage_score(
        "1TB HDD"
    )

    assert nvme_score > hdd_score


def test_programming_storage_score_rewards_capacity():
    small_score = ProductRecommender._get_programming_storage_score(
        "256GB SSD"
    )
    large_score = ProductRecommender._get_programming_storage_score(
        "1TB SSD"
    )

    assert large_score > small_score


def test_programming_suitability_uses_storage():
    weak_storage = ProductRecommender._get_programming_suitability_score(
        0.80, 0.80, 0.30
    )
    strong_storage = ProductRecommender._get_programming_suitability_score(
        0.80, 0.80, 1.00
    )


    assert strong_storage > weak_storage

    assert strong_storage > weak_storage

