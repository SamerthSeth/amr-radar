import pandas as pd
import pytest

from app.ingestion import normalize_frame, profile_file, suggest_mapping


def test_mapping_suggestions_are_case_and_separator_insensitive():
    mapping = suggest_mapping(["Country Code", "Reporting_Year", "Pathogen", "Antibiotic", "Infection Type", "Resistance (%)"])
    assert mapping["country_code"] == "Country Code"
    assert mapping["reporting_year"] == "Reporting_Year"
    assert mapping["resistance_percentage"] == "Resistance (%)"


def test_invalid_percentage_is_rejected_and_missing_percentage_remains_nullable():
    frame = pd.DataFrame([
        {"cc": "ARD", "cn": "Ardinia", "yr": 2023, "pa": "E. coli", "ab": "Ciprofloxacin", "it": "Bloodstream", "pct": 120},
        {"cc": "ARD", "cn": "Ardinia", "yr": 2024, "pa": "E. coli", "ab": "Ciprofloxacin", "it": "Bloodstream", "pct": None},
    ])
    mapping = {"country_code": "cc", "country_name": "cn", "reporting_year": "yr", "pathogen": "pa", "antibiotic": "ab", "infection_type": "it", "resistance_percentage": "pct"}
    valid, rejected = normalize_frame(frame, mapping)
    assert len(rejected) == 1
    assert "outside 0..100" in rejected[0]["issues"][0]
    assert len(valid) == 1 and valid[0]["resistance_percentage"] is None


def test_duplicate_dimension_rows_are_kept_and_flagged_for_review():
    row = {"cc": "ARD", "cn": "Ardinia", "yr": 2024, "pa": "E. coli", "ab": "Ciprofloxacin", "it": "Bloodstream", "pct": 27}
    conflicting_duplicate = {**row, "pct": 29}
    frame = pd.DataFrame([row, conflicting_duplicate])
    mapping = {"country_code": "cc", "country_name": "cn", "reporting_year": "yr", "pathogen": "pa", "antibiotic": "ab", "infection_type": "it", "resistance_percentage": "pct"}
    valid, rejected = normalize_frame(frame, mapping)
    assert len(valid) == 2 and rejected == []
    assert valid[1]["quality_warnings"]


def test_explicit_zero_denominator_is_not_replaced_by_tested_count():
    frame = pd.DataFrame([{"cc": "ARD", "cn": "Ardinia", "yr": 2024, "pa": "E. coli", "ab": "Ciprofloxacin", "it": "Bloodstream", "pct": 20, "n": 10, "r": 1, "d": 0}])
    mapping = {"country_code": "cc", "country_name": "cn", "reporting_year": "yr", "pathogen": "pa", "antibiotic": "ab", "infection_type": "it", "resistance_percentage": "pct", "tested_count": "n", "resistant_count": "r", "denominator": "d"}
    valid, rejected = normalize_frame(frame, mapping)
    assert not valid
    assert any("exceeds the denominator" in issue for issue in rejected[0]["issues"])


def test_invalid_counts_are_rejected():
    frame = pd.DataFrame([{"cc": "ARD", "cn": "Ardinia", "yr": 2024, "pa": "E. coli", "ab": "Ciprofloxacin", "it": "Bloodstream", "pct": 20, "n": 10, "r": 12}])
    mapping = {"country_code": "cc", "country_name": "cn", "reporting_year": "yr", "pathogen": "pa", "antibiotic": "ab", "infection_type": "it", "resistance_percentage": "pct", "tested_count": "n", "resistant_count": "r"}
    valid, rejected = normalize_frame(frame, mapping)
    assert not valid
    assert any("exceeds the denominator" in issue for issue in rejected[0]["issues"])


def test_required_columns_need_explicit_mapping():
    with pytest.raises(ValueError, match="Explicit mapping required"):
        normalize_frame(pd.DataFrame({"Country": ["A"]}), {"country_name": "Country"})


def test_mapping_to_missing_source_column_returns_validation_error():
    frame = pd.DataFrame({"Country": ["Ardinia"]})
    mapping = {"country_code": "cc", "country_name": "Country", "reporting_year": "yr", "pathogen": "pa", "antibiotic": "ab", "infection_type": "it"}
    with pytest.raises(ValueError, match="mapped source columns are missing"):
        normalize_frame(frame, mapping)


def test_xlsx_inspection_reports_sheets(tmp_path):
    path = tmp_path / "sample.xlsx"
    with pd.ExcelWriter(path) as writer:
        pd.DataFrame({"Country": ["Ardinia"], "Year": [2024]}).to_excel(writer, sheet_name="AMR", index=False)
        pd.DataFrame({"note": ["fixture"]}).to_excel(writer, sheet_name="Notes", index=False)
    report = profile_file(path)
    assert [sheet["name"] for sheet in report["sheets"]] == ["AMR", "Notes"]


def test_csv_inspection_profiles_rows(tmp_path):
    path = tmp_path / "sample.csv"
    path.write_text("Country,Year\nArdinia,2024\n", encoding="utf-8")
    report = profile_file(path)
    assert report["sheets"][0]["rows"] == 1
    assert report["sheets"][0]["columns"] == ["Country", "Year"]
