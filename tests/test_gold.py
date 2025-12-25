from health_insurance_medal.gold import (
    compute_response_rate,
    compute_opportunity_score,
    validate_gold_columns,
)


def test_compute_response_rate():
    assert compute_response_rate(0, 0) == 0.0
    assert compute_response_rate(1, 2) == 0.5
    assert compute_response_rate(10, 10) == 1.0


def test_compute_opportunity_score():
    # response_rate * lead_count * avg_premium
    assert compute_opportunity_score(0.5, 100, 200.0) == 10000.0

    # non-negative guardrails
    assert compute_opportunity_score(-0.1, 100, 200.0) == 0.0
    assert compute_opportunity_score(0.5, -1, 200.0) == 0.0
    assert compute_opportunity_score(0.5, 100, -1.0) == 0.0


def test_validate_gold_columns():
    cols_ok = ["lead_count", "response_count", "response_rate", "avg_reco_policy_premium"]
    assert validate_gold_columns(cols_ok) is True

    cols_missing = ["lead_count", "response_count", "response_rate"]
    assert validate_gold_columns(cols_missing) is False
