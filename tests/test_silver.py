from health_insurance_medal.silver import (
    to_snake_case,
    parse_holding_policy_duration,
    normalize_is_spouse,
)


def test_to_snake_case_basic():
    assert to_snake_case("Health Indicator") == "health_indicator"
    assert to_snake_case("City_Code") == "city_code"
    assert to_snake_case("  Holding_Policy_Duration  ") == "holding_policy_duration"


def test_to_snake_case_symbols():
    assert to_snake_case("A  B") == "a_b"
    assert to_snake_case("A---B") == "a_b"
    assert to_snake_case("__A__B__") == "a_b"


def test_parse_holding_policy_duration():
    assert parse_holding_policy_duration(None) is None
    assert parse_holding_policy_duration("") is None
    assert parse_holding_policy_duration("14+") == 14
    assert parse_holding_policy_duration("1.0") == 1
    assert parse_holding_policy_duration("14.0") == 14
    assert parse_holding_policy_duration("abc") is None


def test_normalize_is_spouse():
    assert normalize_is_spouse(None) is None
    assert normalize_is_spouse("Yes") is True
    assert normalize_is_spouse(" yes ") is True
    assert normalize_is_spouse("No") is False
    assert normalize_is_spouse(" no ") is False
    assert normalize_is_spouse("maybe") is None
