import json
from pathlib import Path
import pytest

from project import calculate_metrics,load_trades,format_summary

def test_load_trades(tmp_path: Path)->None:
    file = tmp_path / "trades.csv"
    file.write_text("date,symbol,pnl,risk\n2026-12-01,NQ,600,300\n", encoding="utf-8")

    trades = load_trades(str(file))
    assert trades[0]["symbol"] =="NQ"
    assert trades[0]["r_multiple"] == 2.0

    with pytest.raises(FileNotFoundError):
        load_trades(str(tmp_path/ "missing.csv"))


def test_calculate_metrics()->None:
    trades=[
        {"date": "2026-12-01", "symbol": "NQ", "pnl": 1000.0, "r_multiple": 2.0},
        {"date": "2026-12-02", "symbol": "ES", "pnl": -400.0, "r_multiple": -1.0},
    ]
    metrics=calculate_metrics(trades,starting_balance=50000.0)
    assert metrics["ending_balance"] == 50600.0
    assert metrics["max_trailing_drawdown"] == 400.0
    assert metrics["consistency_breached"] is True

def test_format_summary()-> None:
    metrics = calculate_metrics(
        [{"date": "2026-12-01", "symbol": "NQ", "pnl": 500.0, "r_multiple": 1.0}],
        starting_balance=50000.0,
    )
    report = format_summary(metrics)
    assert"# Futures Risk & Drawdown Summary" in report
    assert "$50,500.00" in report 
