import pytest

from data_loader import normalize_dataframe, load_journal_text
from schemas import Insight, ReflectionReport
from reflection_engine import validate_evidence
import pandas as pd


def test_normalizes_journal_entries():
    records = load_journal_text(
        "Completed a milestone.\nFelt tired after meetings.",
        "test_journal",
    )
    assert len(records) == 2
    assert records[0]["text"] == "Completed a milestone."
    assert records[0]["private"] is False
    assert records[0]["id"] != records[1]["id"]


def test_private_flag_is_recognized():
    df = pd.DataFrame({
        "date": ["2026-01-01"],
        "text": ["Private entry"],
        "private": ["yes"],
    })
    records = normalize_dataframe(df)
    assert records[0]["private"] is True


def test_missing_text_column_is_rejected():
    df = pd.DataFrame({"date": ["2026-01-01"]})
    with pytest.raises(ValueError, match="text"):
        normalize_dataframe(df)


def test_rejects_unknown_evidence_id():
    insight = Insight(
        title="Example",
        explanation="Example explanation",
        category="recurring_theme",
        evidence_ids=["not_a_real_record"],
        confidence="low",
        uncertainty="Only a test.",
    )
    report = ReflectionReport(
        overview="Test",
        themes=[insight],
        important_events=[],
        workload_patterns=[],
        positive_periods=[],
        potential_turning_points=[],
        blind_spots=[],
        limitations=[],
    )

    with pytest.raises(ValueError, match="ineligible IDs"):
        validate_evidence(report, {"real_record_1"})


def test_accepts_valid_evidence_id():
    insight = Insight(
        title="Example",
        explanation="Example explanation",
        category="positive_period",
        evidence_ids=["real_record_1"],
        confidence="moderate",
        uncertainty="Limited evidence.",
    )
    report = ReflectionReport(
        overview="Test",
        themes=[],
        important_events=[],
        workload_patterns=[],
        positive_periods=[insight],
        potential_turning_points=[],
        blind_spots=[],
        limitations=[],
    )

    result = validate_evidence(report, {"real_record_1"})
    assert result.positive_periods[0].evidence_ids == ["real_record_1"]


def test_empty_evidence_is_rejected():
    insight = Insight(
        title="Unsupported claim",
        explanation="No records.",
        category="blind_spot",
        evidence_ids=[],
        confidence="low",
        uncertainty="No evidence provided.",
    )
    report = ReflectionReport(
        overview="Test",
        themes=[],
        important_events=[],
        workload_patterns=[],
        positive_periods=[],
        potential_turning_points=[],
        blind_spots=[insight],
        limitations=[],
    )

    with pytest.raises(ValueError, match="no evidence"):
        validate_evidence(report, set())