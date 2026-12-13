"""Conversión de los valores mostrados por cada fuente a números."""
import math

import pytest

from financial_scraper.processing.values import parse_google_value, parse_macrotrends_value, parse_yahoo_value


@pytest.mark.parametrize("text, expected", [
    ("478,83 mil M", 478.83e9),
    ("-8.905,00 M", -8905e6),
    ("1.400,00 M", 1400e6),
    ("27,60 %", 27.6),
    ("7,46", 7.46),
    ("N/A", 0.0),
    ("—", 0.0),
    ("texto", 0.0),
])
def test_parse_google_value(text, expected):
    assert math.isclose(parse_google_value(text), expected)


@pytest.mark.parametrize("text, expected", [
    ("$391,035", 391035e6),
    ("$7.46", 7.46e6),
    ("-1,234.5", -1234.5e6),
    ("N/A", 0.0),
])
def test_parse_macrotrends_value(text, expected):
    assert math.isclose(parse_macrotrends_value(text), expected)


def test_parse_yahoo_value():
    assert parse_yahoo_value(391035000000.0) == 391035000000.0
    assert parse_yahoo_value("1,234.5") == 1234.5
    assert parse_yahoo_value(float("nan")) == 0.0
