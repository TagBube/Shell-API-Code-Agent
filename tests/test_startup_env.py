from saca.config import DEFAULT_BUDGET_USD, DEFAULT_MODEL, start_budget, start_model


def test_start_model_defaults_and_overrides():
    assert start_model({}) == DEFAULT_MODEL
    assert start_model({"SACA_MODEL": "opus"}) == "claude-opus-5-5"
    assert start_model({"SACA_MODEL": "claude-haiku-5-5"}) == "claude-haiku-5-5"
    assert start_model({"SACA_MODEL": "gibtsnicht"}) == DEFAULT_MODEL
    assert start_model({"SACA_MODEL": ""}) == DEFAULT_MODEL


def test_start_budget_defaults_and_overrides():
    assert start_budget({}) == DEFAULT_BUDGET_USD
    assert start_budget({"SACA_BUDGET_USD": "5"}) == 5.0
    assert start_budget({"SACA_BUDGET_USD": "0,75"}) == 0.75
    for bad in ("abc", "0", "-3", ""):
        assert start_budget({"SACA_BUDGET_USD": bad}) == DEFAULT_BUDGET_USD
