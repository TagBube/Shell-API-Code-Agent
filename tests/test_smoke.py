import saca
from saca import config


def test_version():
    assert saca.__version__


def test_defaults():
    assert config.DEFAULT_MODEL in config.MODELS
    assert config.DEFAULT_BUDGET_USD == 2.0
