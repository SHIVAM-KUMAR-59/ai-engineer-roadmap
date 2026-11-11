from datetime import date

import pytest

from eval.data.generator import END_DATE, START_DATE, iter_dates


def test_default_date_range_covers_six_months():
    dates = list(iter_dates(START_DATE, END_DATE))

    assert dates[0] == date(2026, 5, 1)
    assert dates[-1] == date(2026, 10, 31)
    assert len(dates) == 184


def test_date_iterator_includes_both_boundaries():
    dates = list(iter_dates(date(2026, 9, 30), date(2026, 10, 1)))

    assert dates == [
        date(2026, 9, 30),
        date(2026, 10, 1),
    ]


def test_rejects_invalid_date_range():
    with pytest.raises(ValueError):
        list(iter_dates(date(2026, 10, 1), date(2026, 9, 30)))
