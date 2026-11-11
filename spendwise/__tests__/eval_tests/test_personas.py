from pathlib import Path

import yaml

catalog = yaml.safe_load(Path("eval/data/catalog.yaml").read_text())
personas = yaml.safe_load(Path("eval/data/personas.yaml").read_text())

catalog_categories = {c["name"] for c in catalog["categories"]}
catalog_merchants = {m["name"] for c in catalog["categories"] for m in c["merchants"]}

assert len(personas["personas"]) == 3

for persona in personas["personas"]:
    assert persona["email"].endswith("@example.test")
    assert set(persona["categories"]) <= catalog_categories

    spend = persona["monthly_spend"]
    assert spend["min_rupees"] <= spend["median_rupees"] <= spend["max_rupees"]

    assert set(persona["category_weights"]) == set(persona["categories"])
    assert all(weight > 0 for weight in persona["category_weights"].values())

    assert 0 < persona["catalog_share"] <= 1

    for item in persona["recurring_items"]:
        assert item["merchant"] in catalog_merchants, item["merchant"]
        assert item["category"] in persona["categories"]
        assert item["amount_rupees"] > 0

student = next(p for p in personas["personas"] if p["id"] == "student")
assert "Rent" not in student["categories"]

freelancer = next(p for p in personas["personas"] if p["id"] == "freelancer")
assert freelancer["empty_months"] == ["2026-08"]
