from app.analytics import SignalConfig, assess_signal, wilson_interval, year_over_year


def test_wilson_interval_requires_valid_counts():
    interval = wilson_interval(50, 100)
    assert interval is not None and interval[0] < 50 < interval[1]
    assert wilson_interval(101, 100) is None
    assert wilson_interval(0, 0) is None


def test_missing_year_is_not_interpolated():
    changes = year_over_year([
        {"year": 2019, "resistance_percentage": 20, "tested_count": 40},
        {"year": 2020, "resistance_percentage": None, "tested_count": None},
        {"year": 2021, "resistance_percentage": 25, "tested_count": 45},
    ])
    assert changes[1]["resistance_percentage"] is None
    assert changes[2]["change_pp"] == 5


def test_short_series_returns_insufficient_data():
    rows = [{"year": year, "resistance_percentage": 20, "tested_count": 80} for year in range(2020, 2023)]
    result = assess_signal(rows)
    assert not result["eligible"]
    assert "Insufficient" in result["reason"]


def test_large_step_is_candidate_signal_with_sufficient_counts():
    values = [20, 21, 20, 22, 21, 55]
    rows = [{"year": 2018 + i, "resistance_percentage": value, "tested_count": 80} for i, value in enumerate(values)]
    result = assess_signal(rows, SignalConfig(minimum_sample_size=30, minimum_years=5))
    assert result["eligible"] and result["flagged"]
    assert result["change_pp"] == 34
