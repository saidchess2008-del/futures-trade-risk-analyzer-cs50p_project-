import csv
import json
from pathlib import Path
import argparse



def main():
    parser = argparse.ArgumentParser(
        description="Analyze futures trades for PnL , drawdown and risk rule compliance"
    )
    parser.add_argument("filepath" , help ="Path to a .csv or .json trade log")
    parser.add_argument("--balance",
                        type=float,
                        default=50000.0,
                        help="starting account balance"
                        )
    parser.add_argument("--daily-loss-limit",
                        type=float,
                        default=1000.0,
                        help="Maximum allowed daily loss"
                        )
    parser.add_argument("--trailing-drawdown-limit",
                        type=float,
                        default=2500.0,
                        help="Maximum allowed trailing drawdown from peak equity"
                        )
    parser.add_argument("--consistency-limit",
                        type=float,
                        default=40.0,
                        help="Max allowed share(%) of total pnl from a single day"
                        )
    parser.add_argument("--output",
                        help=""
    )

    args = parser.parse_args()

    try:
        trades = load_trades(args.filepath)
        metrics = calculate_metrics(
            trades,
            starting_balance=args.balance,
            daily_loss_limit=args.daily_loss_limit,
            trailing_drawdown_limit=args.trailing_drawdown_limit,
            consistency_limit_pct=args.consistency_limit,
        )
        report = format_summary(metrics)
    except (FileNotFoundError,ValueError, json.JSONDecoderError,csv.Error) as exc:
        raise SystemExit(f"Error: {exc}") from exc

    if args.output:
        Path(args.output).write_text(report)
        print(f"Report written to {args.output}")
    else:
        print(report)


def load_trades(filepath: str)->list[dict]:
    """--------Load and validate futures trade records from a csv or json file-----"""

    path = Path(filepath)
    if not path.is_file():
        raise FileNotFoundError(f"Trade file not found: {filepath}")

    suffix = path.suffix.lower()
    if suffix == ".json":
        raw_data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw_data, list):
            raise ValueError("Json trade log must contain a list of trade objects.")
        raw_rows = raw_data
    elif suffix ==".csv":
        with path.open(mode="r", encoding="utf-8",newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise ValueError("CSV file log is missing a header row.")
            raw_rows = list(reader)
    else:
        raise ValueError(f"Unsupported file format {suffix}. Use .csv or .json")

    required_fields = {"date","symbol","pnl"}
    normalized: list[dict] = []

    for index, row in enumerate(raw_rows,start = 1):
        if not isinstance(row,dict):
            raise ValueError(f"Row {index} is not a valid record.")

        missing = required_fields - set(row.keys())
        if missing:
            raise ValueError(f"Row {index} missing")

        date_str = str(row["date"]).strip()
        symbol = str(row["symbol"]).strip().upper()
        if not date_str or not symbol:
            raise ValueError(f"Row {index} must have non-empty 'date' and 'symbol',")

        try:
            pnl = float(row["pnl"])
        except(TypeError,ValueError) as exc:
            raise ValueError(f"Row {index} has invalid 'pnl' value.") from exc

        risk_raw = row.get("risk","")
        risk = None
        if risk_raw not in(None,""):
            try:
                risk = float(risk_raw)
            except(TypeError,ValueError) as exc:
                raise ValueError(f"Row {index} has invalid 'risk' value: {risk_raw}") from exc
            if risk <=0:
                raise ValueError(f"Row {index} ;'risk' must be greater than 0.")

        r_multiple = round(pnl/risk,2) if risk else None
        normalized.append(
            {
                "date": date_str,
                "symbol": symbol,
                "pnl": pnl,
                "risk": risk,
                "r_multiple": r_multiple,
            }
            )
        return normalized


def calculate_metrics(
    trades: list[dict],
    starting_balance: float=50000.0,
    daily_loss_limit: float=1000.0,
    trailing_drawdown_limit: float=2500.0,
    consistency_limit_pct: float = 30.0,
    )->dict:

    """-------------Computing PnL, trailing drawdown,daily loss breaches , and consistency rule metrics------------"""

    if starting_balance <= 0:
        raise ValueError("Starting balance must be greater than 0.")
    if daily_loss_limit < 0:
        raise ValueError("Daily loss limit cannot be negative.")
    if trailing_drawdown_limit < 0:
        raise ValueError("Trailing drawdown limit cannot be negative.")
    if not (0 < consistency_limit_pct <= 100):
        raise ValueError("Consistency limit percentage must be between 0 and 100.")

    daily_pnl: dict[str,float] = {}
    equity = starting_balance
    peak_equity = starting_balance
    max_trailing_drawdown = 0.0
    wins=0
    losses=0
    r_multiples: list[float] = []

    for trade in trades:
        pnl = float(trade["pnl"])
        date_str = str(trade["date"])
        daily_pnl[date_str] = round(daily_pnl.get(date_str, 0.0)+pnl,2)

        equity = round(equity + pnl, 2)
        if equity>peak_equity:
            peak_equity=equity

        trailing_dd = round(peak_equity - equity,2)
        if trailing_dd >max_trailing_drawdown:
            max_trailing_drawdown = trailing_dd

        if pnl>0:
            wins+=1
        elif pnl<0:
            losses+=1

        if trade.get("r_muptiple") is not None:
            r_multiples.append(float(trade["r_multiple"]))

    total_trades = len(trades)
    net_pnl = round(equity-starting_balance, 2)
    win_rate = round((wins/total_trades)*100,1) if total_trades else 0.0
    avg_r = round(sum(r_multiples) / len(r_multiples),2) if r_multiples else None

    breached_daily_loss_days = [
        day for day , day_total in sorted(daily_pnl.items()) if day_total< -abs(daily_loss_limit)
    ]
    trailing_drawdown_breached = max_trailing_drawdown > trailing_drawdown_limit

    positive_days = {day: total for day, total in daily_pnl.items() if total>0}
    total_positive_day_pnl = round(sum(positive_days.values()), 2)
    best_day_pnl = max(positive_days.values(), default = 0.0)

    day_shares_pct: dict[str,float] = {}
    over_consistent_days:list[str]=[]
    max_day_profit_share_pct=0.0

    if total_positive_day_pnl>0:
        for day , day_profit in sorted(positive_days.items()):
            share_pct = round((day_profit/total_positive_day_pnl)*100,1)
            day_shares_pct[day] = share_pct
            if share_pct > max_day_profit_share_pct:
                max_day_profit_share_pct = share_pct
            if share_pct > consistency_limit_pct:
                over_consistent_days.append(day)

    consistency_breached = len(over_consistent_days) > 0


    return {
        "starting_balance": round(starting_balance, 2),
        "ending_balance": equity,
        "peak_equity": peak_equity,
        "net_pnl": net_pnl,
        "total_trades": total_trades,
        "wins": wins,
        "losses": losses,
        "win_rate": win_rate,
        "avg_r_multiple": avg_r,
        "max_trailing_drawdown": max_trailing_drawdown,
        "trailing_drawdown_limit": round(trailing_drawdown_limit, 2),
        "trailing_drawdown_breached": trailing_drawdown_breached,
        "daily_loss_limit": round(daily_loss_limit, 2),
        "breached_daily_loss_days": breached_daily_loss_days,
        "consistency_limit_pct": round(consistency_limit_pct, 1),
        "best_day_pnl": round(best_day_pnl, 2),
        "max_day_profit_share_pct": max_day_profit_share_pct,
        "over_consistent_days": over_consistent_days,
        "consistency_breached": consistency_breached,
        "daily_pnl": daily_pnl,
    }


def format_summary(metrics: dict)->str:
    """-----------Formated,calculated performance,dd,consistency-------------"""
    avg_r_display = (
        f"{metrics['avg_r_multiple']:+.2f}R"
        if metrics["avg_r_multiple"] is not None
        else "N/A"
    )

    daily_loss_breach_display = (
        ", ".join(metrics["breached_daily_loss_days"])
        if metrics["breached_daily_loss_days"]
        else "None"
    )

    trailing_status = "Breached" if metrics["trailing_drawdown_breached"] else "OK"
    consistency_status = "Breached" if metrics["consistency_breached"] else "OK"
    over_consistent_display = (
        ", ".join(metrics["over_consistent_days"])
        if metrics["over_consistent_days"]
        else "None"
    )

    lines = [
        "# Futures Risk & Drawdown Summary",
        "",
        f"- **Starting Balance:** ${metrics['starting_balance']:,.2f}",
        f"- **Peak Equity:** ${metrics['peak_equity']:,.2f}",
        f"- **Ending Balance:** ${metrics['ending_balance']:,.2f}",
        f"- **Net P&L:** ${metrics['net_pnl']:+,.2f}",
        f"- **Trades / Win Rate:** {metrics['total_trades']} ({metrics['win_rate']:.1f}%)",
        f"- **Average R-Multiple:** {avg_r_display}",
        f"- **Max Trailing Drawdown:** ${metrics['max_trailing_drawdown']:,.2f} (Limit: ${metrics['trailing_drawdown_limit']:,.2f} — {trailing_status})",
        f"- **Daily Loss Limit:** ${metrics['daily_loss_limit']:,.2f} (Breaches: {daily_loss_breach_display})",
        f"- **Best Day Profit:** ${metrics['best_day_pnl']:+,.2f} ({metrics['max_day_profit_share_pct']:.1f}% of positive days)",
        f"- **Consistency Rule (Max {metrics['consistency_limit_pct']:.1f}%/day):** {consistency_status} (Over cap: {over_consistent_display})",
    ]

    return "\n".join(lines)


if __name__ == "__main__":
    main()
