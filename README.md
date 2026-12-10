# Futures Trade Risk & Drawdown Analyzer CLI
#### Video Demo: <https://youtu.be/FC0qvF4s2RQ>
#### Description:
Futures Trade Risk & Drawdown Analyzer CLI is a Python command-line application developed as my final project for CS50P. It reads futures trade logs from `.csv` or `.json` files, validates each trade record, calculates account equity progression, per-trade R-multiples, trailing drawdown from peak equity, daily P&L totals, and daily profit consistency ratios, and outputs a clean Markdown summary report either to the terminal or to a file.

When trading futures contracts such as NQ, ES, and CL across multiple sessions, traders often evaluate their performance against strict risk rules rather than raw profit alone. A single large winning day can make a strategy look balanced while actually violating a daily profit consistency cap, and back-to-back losing trades can push trailing drawdown past acceptable limits even when overall account equity remains positive. This tool automates those checks into a repeatable command-line workflow so trade logs can be reviewed consistently after each session.

## Project Files

- **`project.py`**: The main application file containing `main()` and three top-level custom functions (`load_trades`, `calculate_metrics`, and `format_summary`). `main()` parses command-line flags with `argparse`, runs the pipeline, handles expected input or file errors cleanly via `SystemExit`, and prints or saves the Markdown report. `load_trades` handles `.csv` and `.json` loading, field validation, symbol normalization, and R-multiple calculation. `calculate_metrics` computes equity high-water marks, maximum trailing drawdown, daily loss limit breaches, and daily profit consistency percentages. `format_summary` converts the computed metrics dictionary into a formatted Markdown report.
- **`test_project.py`**: Contains unit tests (`test_load_trades`, `test_calculate_metrics`, and `test_format_summary`) designed to run with `pytest`, testing CSV loading, missing-file error handling, drawdown and consistency calculations, and report formatting.
- **`trades.csv`**, **`clean_eval_trades.json`**, and **`drawdown_stress_trades.csv`**: Sample trade datasets across `NQ`, `ES`, and `CL` covering normal compliance, missing optional risk values, daily loss limit breaches, trailing drawdown pullbacks, and single-day profit concentration.
- **`requirements.txt`**: Lists `pip`-installable third-party dependencies required by the project (empty because the program relies on Python's standard library).
- **`README.md`**: Documents the project's purpose, file structure, CLI usage, design choices, and demo video link.

