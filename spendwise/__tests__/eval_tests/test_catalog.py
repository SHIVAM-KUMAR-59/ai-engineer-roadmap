from pathlib import Path

import yaml

CATALOG_PATH = Path("eval/data/catalog.yaml")
ALLOWED_PAYMENT_METHODS = {
    "upi",
    "card",
    "cash",
    "netbanking",
    "other",
}


def load_catalog() -> dict:
    return yaml.safe_load(CATALOG_PATH.read_text())


def test_catalog_has_12_categories():
    catalog = load_catalog()
    assert len(catalog["categories"]) == 12


def test_category_names_are_unique():
    catalog = load_catalog()
    names = [category["name"] for category in catalog["categories"]]
    assert len(names) == len(set(names))


def test_merchants_have_valid_amount_ranges():
    catalog = load_catalog()

    for category in catalog["categories"]:
        for merchant in category["merchants"]:
            amount = merchant["amount"]

            assert amount["min"] > 0
            assert amount["min"] <= amount["median"] <= amount["max"]
            assert all(type(value) is int for value in amount.values())


def test_merchants_have_aliases_and_weights():
    catalog = load_catalog()

    for category in catalog["categories"]:
        for merchant in category["merchants"]:
            assert merchant["aliases"]
            assert merchant["weight"] > 0


def test_payment_methods_are_valid():
    catalog = load_catalog()

    for category in catalog["categories"]:
        for merchant in category["merchants"]:
            assert set(merchant["payment_methods"]) <= ALLOWED_PAYMENT_METHODS


def test_description_styles_are_unique_and_sufficient():
    catalog = load_catalog()
    styles = catalog["description_styles"]

    style_ids = [style["id"] for style in styles]

    assert len(styles) >= 40
    assert len(style_ids) == len(set(style_ids))


def test_catalog_has_no_duplicate_canonical_merchants():
    catalog = load_catalog()

    names = [
        merchant["name"].casefold()
        for category in catalog["categories"]
        for merchant in category["merchants"]
    ]

    assert len(names) == len(set(names))
