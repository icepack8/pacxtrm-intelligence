"""
tests/test_formatter.py
Unit tests for brief formatter helpers.
"""

from src.brief_formatter import _fmt_price, _fmt_pct, _fmt_bp, _arrow, _headline_block


def test_fmt_price_normal():
    assert _fmt_price(5123.45) == "5,123.45"


def test_fmt_price_none():
    assert _fmt_price(None) == "N/A"


def test_fmt_pct_positive():
    assert _fmt_pct(1.23) == "+1.23%"


def test_fmt_pct_negative():
    assert _fmt_pct(-0.75) == "-0.75%"


def test_fmt_pct_none():
    assert _fmt_pct(None) == "N/A"


def test_fmt_bp_positive():
    assert _fmt_bp(12.5) == "+12.5 bp"


def test_fmt_bp_negative():
    assert _fmt_bp(-5.0) == "-5.0 bp"


def test_arrow_positive():
    assert _arrow(1.0) == "▲"


def test_arrow_negative():
    assert _arrow(-1.0) == "▼"


def test_arrow_zero():
    assert _arrow(0) == "▲"


def test_headline_block_empty():
    assert "No headlines" in _headline_block([])


def test_headline_block_with_url():
    articles = [{"title": "Test headline", "url": "https://example.com", "source": "Reuters"}]
    result = _headline_block(articles)
    assert "Test headline" in result
    assert "Reuters" in result
    assert "https://example.com" in result
