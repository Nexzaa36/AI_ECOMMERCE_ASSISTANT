import pandas as pd
import pytest

from product_service import ProductService


@pytest.fixture
def sample_catalogue(tmp_path):
    """Create a controlled catalogue with different price statuses."""

    products = pd.DataFrame([
        {
            "product_id": "LAP001",
            "name": "Lenovo Gaming Laptop",
            "brand": "Lenovo",
            "category": "Laptop",
            "processor": "Intel Core i5 1135G7",
            "ram": "8GB DDR4",
            "storage": "512GB SSD",
            "graphics": "NVIDIA RTX 3050",
            "price_inr": 45000,
            "historical_price_inr": None,
            "verification_status": "verified_current",
            "use_cases": "gaming programming",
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
            "price_inr": 30000,
            "historical_price_inr": None,
            "verification_status": "unverified",
            "use_cases": "gaming multitasking",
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
            "price_inr": None,
            "historical_price_inr": None,
            "verification_status": "unverified",
            "source_price_raw": 700,
            "use_cases": "programming multitasking",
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
            "price_inr": None,
            "historical_price_inr": 15000,
            "verification_status": "historical_only",
            "use_cases": "photography gaming",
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
            "price_inr": None,
            "historical_price_inr": 5000,
            "verification_status": "historical_only",
            "use_cases": "music entertainment",
        },
        {
            "product_id": "AUD002",
            "name": "JBL Bluetooth Speaker",
            "brand": "JBL",
            "category": "Audio",
            "processor": None,
            "ram": None,
            "storage": None,
            "graphics": None,
            "price_inr": None,
            "historical_price_inr": None,
            "verification_status": "unavailable",
            "use_cases": "music entertainment",
        },
    ])

    catalogue_path = tmp_path / "products.csv"
    products.to_csv(catalogue_path, index=False)

    return catalogue_path


@pytest.fixture
def service(sample_catalogue):
    return ProductService(catalogue_path=sample_catalogue)


def test_service_loads_catalogue(service):
    assert service.products is not None
    assert len(service.products) == 6
    assert service.recommender.is_fitted


def test_catalogue_summary_returns_correct_counts(service):
    summary = service.get_catalogue_summary()

    assert summary["total_products"] == 6
    assert summary["categories"] == {
        "Laptop": 3,
        "Audio": 2,
        "Smartphone": 1,
    }
    assert "product_id" in summary["columns"]


def test_get_products_returns_limited_results(service):
    results = service.get_products(limit=2)

    assert len(results) == 2


def test_get_products_filters_category_case_insensitively(service):
    results = service.get_products(category="laptop")

    assert len(results) == 3
    assert results["category"].str.lower().eq("laptop").all()


def test_get_products_filters_brand_case_insensitively(service):
    results = service.get_products(brand="sOnY")

    assert len(results) == 1
    assert results.iloc[0]["product_id"] == "AUD001"


def test_get_products_supports_combined_filters(service):
    results = service.get_products(
        category="audio",
        brand="Sony",
    )

    assert len(results) == 1
    assert results.iloc[0]["product_id"] == "AUD001"


def test_get_products_returns_empty_for_unknown_category(service):
    results = service.get_products(category="Television")

    assert results.empty


def test_get_products_rejects_non_positive_limit(service):
    with pytest.raises(ValueError, match="limit"):
        service.get_products(limit=0)


def test_get_product_by_id_returns_product(service):
    product = service.get_product_by_id("LAP001")

    assert product is not None
    assert product["name"] == "Lenovo Gaming Laptop"


def test_get_product_by_id_returns_none_for_unknown_id(service):
    assert service.get_product_by_id("UNKNOWN") is None


def test_get_product_by_id_returns_none_for_empty_id(service):
    assert service.get_product_by_id("") is None


def test_verified_current_inr_price_is_accepted(service):
    prices = service._get_effective_inr_prices()

    laptop = prices.loc[
        prices["product_id"] == "LAP001"
    ].iloc[0]

    assert laptop["matched_price_inr"] == 45000
    assert laptop["price_type"] == "verified_current"


def test_unverified_current_price_is_rejected(service):
    prices = service._get_effective_inr_prices()

    laptop = prices.loc[
        prices["product_id"] == "LAP002"
    ].iloc[0]

    assert pd.isna(laptop["matched_price_inr"])
    assert laptop["price_type"] == "unavailable"


def test_unknown_currency_laptop_price_is_not_used(service):
    prices = service._get_effective_inr_prices()

    laptop = prices.loc[
        prices["product_id"] == "LAP003"
    ].iloc[0]

    assert pd.isna(laptop["matched_price_inr"])
    assert laptop["price_type"] == "unavailable"


def test_historical_inr_price_is_allowed_for_smartphones(service):
    prices = service._get_effective_inr_prices()

    phone = prices.loc[
        prices["product_id"] == "PHN001"
    ].iloc[0]

    assert phone["matched_price_inr"] == 15000
    assert phone["price_type"] == "historical"


def test_historical_inr_price_is_allowed_for_audio(service):
    prices = service._get_effective_inr_prices()

    audio = prices.loc[
        prices["product_id"] == "AUD001"
    ].iloc[0]

    assert audio["matched_price_inr"] == 5000
    assert audio["price_type"] == "historical"


def test_unavailable_historical_price_stays_unavailable(service):
    prices = service._get_effective_inr_prices()

    audio = prices.loc[
        prices["product_id"] == "AUD002"
    ].iloc[0]

    assert pd.isna(audio["matched_price_inr"])
    assert audio["price_type"] == "unavailable"


def test_recommendations_filter_by_category(service):
    results = service.get_recommendations(
        query="gaming laptop",
        category="laptop",
        top_k=5,
    )

    assert not results.empty
    assert results["category"].str.lower().eq("laptop").all()


def test_recommendations_filter_by_brand(service):
    results = service.get_recommendations(
        query="gaming laptop",
        brand="Lenovo",
        top_k=5,
    )

    assert not results.empty
    assert results["brand"].str.contains(
        "Lenovo",
        case=False,
        regex=False,
    ).all()


def test_recommendations_filter_by_budget(service):
    results = service.get_recommendations(
        query="smartphone",
        category="smartphone",
        budget_inr=20000,
        top_k=5,
    )

    assert not results.empty
    assert (results["matched_price_inr"] <= 20000).all()


def test_budget_filter_excludes_unverified_laptop_prices(service):
    results = service.get_recommendations(
        query="laptop",
        category="laptop",
        budget_inr=50000,
        top_k=5,
    )

    assert not results.empty
    assert set(results["product_id"]) == {"LAP001"}


def test_recommendations_include_price_metadata_without_budget(service):
    results = service.get_recommendations(
        query="wireless headphones",
        category="audio",
        top_k=5,
    )

    assert not results.empty
    assert "matched_price_inr" in results.columns
    assert "price_type" in results.columns


def test_recommendations_respect_top_k(service):
    results = service.get_recommendations(
        query="laptop",
        top_k=1,
    )

    assert len(results) <= 1


def test_recommendations_return_empty_for_no_matching_category(service):
    results = service.get_recommendations(
        query="television",
        category="television",
    )

    assert results.empty


def test_recommendations_reject_empty_query(service):
    with pytest.raises(ValueError, match="query"):
        service.get_recommendations(query="   ")


def test_recommendations_reject_non_positive_top_k(service):
    with pytest.raises(ValueError, match="top_k"):
        service.get_recommendations(
            query="laptop",
            top_k=0,
        )


def test_recommendations_reject_non_positive_budget(service):
    with pytest.raises(ValueError, match="Budget"):
        service.get_recommendations(
            query="laptop",
            budget_inr=0,
        )


def test_service_rejects_missing_catalogue(tmp_path):
    missing_path = tmp_path / "missing.csv"

    with pytest.raises(FileNotFoundError, match="Catalogue not found"):
        ProductService(catalogue_path=missing_path)


def test_service_rejects_empty_catalogue(tmp_path):
    empty_path = tmp_path / "empty.csv"
    pd.DataFrame(columns=["product_id", "name", "category"]).to_csv(
        empty_path,
        index=False,
    )

    with pytest.raises(ValueError, match="no records"):
        ProductService(catalogue_path=empty_path)


def test_service_rejects_missing_required_columns(tmp_path):
    invalid_path = tmp_path / "invalid.csv"
    pd.DataFrame({
        "product_id": ["P001"],
        "name": ["Test Product"],
    }).to_csv(invalid_path, index=False)

    with pytest.raises(ValueError, match="Missing required catalogue columns"):
        ProductService(catalogue_path=invalid_path)
