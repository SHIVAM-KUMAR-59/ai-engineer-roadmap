from datetime import date

from eval.data.generator import (
    load_catalog,
    make_rng,
    render_description,
)


def test_all_description_styles_render():
    catalog = load_catalog()
    merchant = catalog.categories[0].merchants[0]

    for index, style in enumerate(catalog.description_styles):
        result = render_description(
            merchant=merchant,
            style=style,
            rng=make_rng(1337, f"description-style:{index}"),
            amount_rupees=500,
            payment_method="upi",
            spent_on=date(2026, 8, 15),
        )

        assert isinstance(result, str)
        assert result.strip()


def test_description_rendering_is_deterministic():
    catalog = load_catalog()
    merchant = catalog.categories[0].merchants[0]
    style = catalog.description_styles[0]

    first = render_description(
        merchant,
        style,
        make_rng(1337, "description-test"),
        500,
        "upi",
        date(2026, 8, 15),
    )

    second = render_description(
        merchant,
        style,
        make_rng(1337, "description-test"),
        500,
        "upi",
        date(2026, 8, 15),
    )

    assert first == second


def test_description_contains_no_unresolved_placeholders():
    catalog = load_catalog()
    merchant = catalog.categories[0].merchants[0]

    for index, style in enumerate(catalog.description_styles):
        result = render_description(
            merchant,
            style,
            make_rng(1337, f"placeholder-test:{index}"),
            500,
            "upi",
            date(2026, 8, 15),
        )

        assert "{" not in result
        assert "}" not in result
