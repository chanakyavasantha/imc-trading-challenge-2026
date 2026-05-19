# IMC Trading Challenge Workspace

Local research sandbox for developing and backtesting product-specific trading strategies across multiple Prosperity rounds.

## Layout

- `backtest.py`: local backtest runner for single-day and batch evaluations
- `trader.py`: thin submission-friendly adapter that exposes the active `Trader` class
- `rounds/round1/trader.py`: Round 1 `Trader` implementation
- `rounds/round1/strategies.py`: Round 1 product-specific trading logic
- `rounds/round1/config.py`: Round 1 strategy parameters and limits
- `datamodel.py`: local exchange object model used by the backtester and trader
- `data/ROUND1/`: Round 1 market data
- `data/TUTORIAL_ROUND_1/`: tutorial market data

## Multi-round workflow

Keep the top-level `trader.py` tiny. Each round gets its own folder under `rounds/` with its own `trader.py`, configs, and helpers. When a new round starts:

1. Create `rounds/roundN/`
2. Implement that round's logic in `rounds/roundN/trader.py`
3. Regenerate the standalone upload file with `python3 scripts/build_submission.py roundN`

This keeps the source maintainable while still giving you a single self-contained `trader.py` to upload.

## Usage

Run the default tutorial backtest:

```bash
python3 backtest.py
```

Run all Round 1 days:

```bash
python3 backtest.py --batch-round1
```

Run a specific dataset:

```bash
python3 backtest.py --prices data/ROUND1/prices_round_1_day_-1.csv --trades data/ROUND1/trades_round_1_day_-1.csv
```

Build the uploadable single-file submission:

```bash
python3 scripts/build_submission.py round1
```

Run a small Round 1 parameter search:

```bash
python3 rounds/round1/search_params.py --target pepper --mode smoke --workers 4
```

Search osmium-only parameters:

```bash
python3 rounds/round1/search_params.py --target osmium --mode smoke --workers 4
```

Search a small combined grid across both products:

```bash
python3 rounds/round1/search_params.py --target both --mode smoke --workers 4
```
