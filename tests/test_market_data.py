"""
tests/test_market_data.py
Unit tests for market data helpers.
"""

import pytest
from src.market_data import _pct_change, _bp_change, get_sector_performance, SECTOR_NAMES


def test_pct_change_positive():
    assert _pct_change(110, 100) == pytest.approx(10.0)


def test_pct_change_negative():
    assert _pct_change(90, 100) == pytest.approx(-10.0)


def test_pct_change_zero_prev():
    assert _pct_change(100, 0) is None


def test_bp_change():
    assert _bp_change(4.50, 4.25) == pytest.approx(25.0)


def test_bp_change_negative():
    assert _bp_change(4.00, 4.25) == pytest.approx(-25.0)


def test_sector_names_count():
    assert len(SECTOR_NAMES) == 11


def test_get_sector_performance_sorted():
    mock_data = {
        etf: {"change_pct": float(i)} for i, etf in enumerate(SECTOR_NAMES.keys())
    }
    sectors = get_sector_performance(mock_data)
    pcts = [s["change_pct"] for s in sectors]
    assert pcts == sorted(pcts, reverse=True)
