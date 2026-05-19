from dataclasses import replace
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import contextlib
import csv
import io
import itertools
from pathlib import Path
import sys
from typing import Dict, Iterable, List, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import backtest as backtest_module
import rounds.round1.config as round1_config
import rounds.round1.strategies as round1_strategies
import rounds.round1.trader as round1_trader_module


OUTPUT_DIR = Path(__file__).resolve().parent / "search_results"


def candidate_dicts(grid: Dict[str, List[object]]) -> Iterable[Dict[str, object]]:
    keys = list(grid.keys())
    value_lists = [grid[key] for key in keys]
    for values in itertools.product(*value_lists):
        yield dict(zip(keys, values))


def render_progress(current: int, total: int, width: int = 32) -> str:
    if total <= 0:
        return "[no work]"
    filled = int(width * current / total)
    bar = "#" * filled + "-" * (width - filled)
    pct = 100.0 * current / total
    return f"[{bar}] {current}/{total} ({pct:5.1f}%)"


def evaluate_current_strategy() -> Tuple[float, float, List[Tuple[str, float, float]]]:
    total_pnl = 0.0
    worst_drawdown = 0.0
    per_day = []
    for price_path, trade_path, label in backtest_module.default_round1_jobs():
        backtester = backtest_module.Backtester(price_path, trade_path, label=label)
        with contextlib.redirect_stdout(io.StringIO()):
            summary = backtester.run()
        total_pnl += summary["final_pnl"]
        worst_drawdown = max(worst_drawdown, summary["max_drawdown"])
        per_day.append((label, summary["final_pnl"], summary["max_drawdown"]))
    return total_pnl, worst_drawdown, per_day


def evaluate_current_strategy_with_progress(candidate_index: int, total_candidates: int) -> Tuple[float, float, List[Tuple[str, float, float]]]:
    total_pnl = 0.0
    worst_drawdown = 0.0
    per_day = []
    jobs = backtest_module.default_round1_jobs()
    for day_index, (price_path, trade_path, label) in enumerate(jobs, 1):
        print(
            f"  candidate {candidate_index}/{total_candidates} -> running {label} ({day_index}/{len(jobs)})",
            flush=True,
        )
        backtester = backtest_module.Backtester(price_path, trade_path, label=label)
        with contextlib.redirect_stdout(io.StringIO()):
            summary = backtester.run()
        total_pnl += summary["final_pnl"]
        worst_drawdown = max(worst_drawdown, summary["max_drawdown"])
        per_day.append((label, summary["final_pnl"], summary["max_drawdown"]))
        print(
            f"    {label}: pnl={summary['final_pnl']:.2f} dd={summary['max_drawdown']:.2f}",
            flush=True,
        )
    return total_pnl, worst_drawdown, per_day


def evaluate_candidate_worker(params: Dict[str, object]) -> Dict[str, object]:
    original_cfg = round1_config.PEPPER_ROOT_CONFIG
    original_osmium_cfg = round1_config.OSMIUM_CONFIG
    original_strategy_cfg = round1_strategies.PEPPER_ROOT_CONFIG
    original_strategy_osmium_cfg = round1_strategies.OSMIUM_CONFIG
    original_backtest_trader = backtest_module.Trader
    try:
        pepper_params = {key: value for key, value in params.items() if key in original_cfg.__dataclass_fields__}
        osmium_params = {key: value for key, value in params.items() if key in original_osmium_cfg.__dataclass_fields__}
        candidate_cfg = replace(original_cfg, **pepper_params)
        candidate_osmium_cfg = replace(original_osmium_cfg, **osmium_params)
        round1_config.PEPPER_ROOT_CONFIG = candidate_cfg
        round1_strategies.PEPPER_ROOT_CONFIG = candidate_cfg
        round1_config.OSMIUM_CONFIG = candidate_osmium_cfg
        round1_strategies.OSMIUM_CONFIG = candidate_osmium_cfg
        backtest_module.Trader = round1_trader_module.Trader
        total_pnl, worst_drawdown, per_day = evaluate_current_strategy()
        return {
            **params,
            "total_pnl": total_pnl,
            "worst_drawdown": worst_drawdown,
            "score": total_pnl - 0.5 * worst_drawdown,
            **{f"{label}_pnl": pnl for label, pnl, _ in per_day},
            **{f"{label}_dd": dd for label, _, dd in per_day},
            "per_day": per_day,
        }
    finally:
        round1_config.PEPPER_ROOT_CONFIG = original_cfg
        round1_config.OSMIUM_CONFIG = original_osmium_cfg
        round1_strategies.PEPPER_ROOT_CONFIG = original_strategy_cfg
        round1_strategies.OSMIUM_CONFIG = original_strategy_osmium_cfg
        backtest_module.Trader = original_backtest_trader


def evaluate_candidates(grid: Dict[str, List[object]], workers: int = 1) -> List[Dict[str, object]]:
    original_cfg = round1_config.PEPPER_ROOT_CONFIG
    original_osmium_cfg = round1_config.OSMIUM_CONFIG
    original_strategy_cfg = round1_strategies.PEPPER_ROOT_CONFIG
    original_strategy_osmium_cfg = round1_strategies.OSMIUM_CONFIG
    original_backtest_trader = backtest_module.Trader
    results = []
    candidates = list(candidate_dicts(grid))
    total_candidates = len(candidates)

    if workers <= 1:
        try:
            for index, params in enumerate(candidates, 1):
                pepper_params = {key: value for key, value in params.items() if key in original_cfg.__dataclass_fields__}
                osmium_params = {key: value for key, value in params.items() if key in original_osmium_cfg.__dataclass_fields__}
                candidate_cfg = replace(original_cfg, **pepper_params)
                candidate_osmium_cfg = replace(original_osmium_cfg, **osmium_params)
                round1_config.PEPPER_ROOT_CONFIG = candidate_cfg
                round1_strategies.PEPPER_ROOT_CONFIG = candidate_cfg
                round1_config.OSMIUM_CONFIG = candidate_osmium_cfg
                round1_strategies.OSMIUM_CONFIG = candidate_osmium_cfg
                backtest_module.Trader = round1_trader_module.Trader

                print(
                    f"Starting candidate {index}/{total_candidates}: "
                    + ", ".join(f"{key}={value}" for key, value in params.items()),
                    flush=True,
                )
                total_pnl, worst_drawdown, per_day = evaluate_current_strategy_with_progress(index, total_candidates)
                results.append(
                    {
                        **params,
                        "total_pnl": total_pnl,
                        "worst_drawdown": worst_drawdown,
                        "score": total_pnl - 0.5 * worst_drawdown,
                        **{f"{label}_pnl": pnl for label, pnl, _ in per_day},
                        **{f"{label}_dd": dd for label, _, dd in per_day},
                    }
                )
                print(
                    f"{render_progress(index, total_candidates)} "
                    f"total_pnl={total_pnl:.2f} worst_dd={worst_drawdown:.2f}",
                    flush=True,
                )
                print(
                    "    per-day summary: "
                    + ", ".join(f"{label}=({pnl:.2f}, dd={dd:.2f})" for label, pnl, dd in per_day),
                    flush=True,
                )
        finally:
            round1_config.PEPPER_ROOT_CONFIG = original_cfg
            round1_config.OSMIUM_CONFIG = original_osmium_cfg
            round1_strategies.PEPPER_ROOT_CONFIG = original_strategy_cfg
            round1_strategies.OSMIUM_CONFIG = original_strategy_osmium_cfg
            backtest_module.Trader = original_backtest_trader
    else:
        print(f"Running {total_candidates} candidates with {workers} workers", flush=True)
        completed = 0
        try:
            with ProcessPoolExecutor(max_workers=workers) as executor:
                future_to_params = {executor.submit(evaluate_candidate_worker, params): params for params in candidates}
                for future in as_completed(future_to_params):
                    row = future.result()
                    per_day = row.pop("per_day")
                    results.append(row)
                    completed += 1
                    print(
                        f"{render_progress(completed, total_candidates)} "
                        f"total_pnl={row['total_pnl']:.2f} worst_dd={row['worst_drawdown']:.2f} "
                        f"params={{" + ", ".join(f"{k}={row[k]}" for k in grid.keys()) + "}}",
                        flush=True,
                    )
                    print(
                        "    per-day summary: "
                        + ", ".join(f"{label}=({pnl:.2f}, dd={dd:.2f})" for label, pnl, dd in per_day),
                        flush=True,
                    )
        except PermissionError:
            print("Parallel workers unavailable in this environment, falling back to sequential mode.", flush=True)
            return evaluate_candidates(grid, workers=1)

    return sorted(results, key=lambda row: (row["total_pnl"], -row["worst_drawdown"]), reverse=True)


def write_csv(rows: List[Dict[str, object]], output_path: Path) -> None:
    if not rows:
        return
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with output_path.open("w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def default_pepper_grid() -> Dict[str, List[object]]:
    return {
        "regression_window": [40, 60, 80],
        "residual_multiplier": [1.1, 1.3, 1.5],
        "min_edge": [1.5, 2.0, 2.5],
        "max_edge": [6.0, 8.0],
        "passive_offset": [1, 2, 3],
        "aggressive_short_multiplier": [1.25, 1.5, 1.75],
        "passive_buy_size": [8, 10, 12],
        "passive_sell_size": [4, 5, 6],
        "passive_sell_inventory_threshold": [6, 8, 10],
        "passive_sell_edge_bonus": [0.5, 1.0, 1.5],
    }


def smoke_pepper_grid() -> Dict[str, List[object]]:
    return {
        "residual_multiplier": [1.1, 1.3],
        "passive_offset": [1, 2, 3],
        "passive_buy_size": [10, 12, 14],
        "trend_buy_size_bonus": [2, 4, 6],
        "passive_sell_inventory_threshold": [6, 8, 10],
    }


def default_osmium_grid() -> Dict[str, List[object]]:
    return {
        "aggressive_edge": [1, 2, 3],
        "inside_join_step": [0, 1, 2],
        "passive_order_size": [8, 12, 16],
        "inventory_soft_limit": [8, 10, 12],
        "inventory_skew_price": [1, 2, 3],
    }


def smoke_osmium_grid() -> Dict[str, List[object]]:
    return {
        "aggressive_edge": [1, 2, 3],
        "inside_join_step": [0, 1, 2],
        "passive_order_size": [8, 12, 16],
        "inventory_skew_price": [1, 2, 3],
    }


def focused_osmium_grid() -> Dict[str, List[object]]:
    return {
        "micro_price_weight": [0.25, 0.35, 0.45],
        "aggressive_edge": [2, 3],
        "inside_join_step": [0, 1],
        "passive_order_size": [10, 12, 14],
        "inventory_skew_price": [1, 2],
    }


def focused_smoke_osmium_grid() -> Dict[str, List[object]]:
    return {
        "micro_price_weight": [0.2, 0.25, 0.3],
        "aggressive_edge": [3, 4],
        "inside_join_step": [0, 1],
        "passive_order_size": [8, 10, 12],
    }


def default_combined_grid() -> Dict[str, List[object]]:
    return {
        "residual_multiplier": [1.1, 1.3, 1.5],
        "passive_offset": [1, 2, 3],
        "aggressive_short_multiplier": [1.25, 1.5, 1.75],
        "aggressive_edge": [1, 2, 3],
        "inside_join_step": [0, 1],
        "passive_order_size": [8, 12, 16],
    }


def smoke_combined_grid() -> Dict[str, List[object]]:
    return {
        "residual_multiplier": [1.1, 1.3],
        "passive_offset": [1, 2, 3],
        "aggressive_edge": [1, 2, 3],
        "inside_join_step": [0, 1],
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Grid search Round 1 strategy parameters.")
    parser.add_argument(
        "--target",
        choices=["pepper", "osmium", "both"],
        default="pepper",
        help="Choose whether to search pepper-root params, osmium params, or a combined grid.",
    )
    parser.add_argument(
        "--mode",
        choices=["smoke", "focused-smoke", "focused", "full"],
        default="smoke",
        help="Use a small validation grid or the larger default grid.",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Optional CSV output path. Defaults inside rounds/round1/search_results/.",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="How many top candidates to print after the sweep.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=1,
        help="Number of worker processes to use. Use >1 to evaluate candidates in parallel.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if args.target == "pepper":
        if args.mode == "full":
            grid = default_pepper_grid()
            default_name = "pepper_full_grid.csv"
        else:
            grid = smoke_pepper_grid()
            default_name = "pepper_smoke_grid.csv"
        search_label = "pepper-root"
    elif args.target == "osmium":
        if args.mode == "full":
            grid = default_osmium_grid()
            default_name = "osmium_full_grid.csv"
        elif args.mode == "focused-smoke":
            grid = focused_smoke_osmium_grid()
            default_name = "osmium_focused_smoke_grid.csv"
        elif args.mode == "focused":
            grid = focused_osmium_grid()
            default_name = "osmium_focused_grid.csv"
        else:
            grid = smoke_osmium_grid()
            default_name = "osmium_smoke_grid.csv"
        search_label = "osmium"
    else:
        if args.mode == "full":
            grid = default_combined_grid()
            default_name = "combined_full_grid.csv"
        else:
            grid = smoke_combined_grid()
            default_name = "combined_smoke_grid.csv"
        search_label = "combined"

    output_path = Path(args.output) if args.output else OUTPUT_DIR / default_name

    print(f"Searching {search_label} configs over:")
    for key, values in grid.items():
        print(f"  {key}: {values}")

    rows = evaluate_candidates(grid, workers=args.workers)
    write_csv(rows, output_path)

    print()
    print(f"Wrote {len(rows)} results to {output_path}")
    print("Top candidates:")
    for rank, row in enumerate(rows[: args.top], 1):
        print(
            f"{rank:>2}. total_pnl={row['total_pnl']:.2f} "
            f"worst_dd={row['worst_drawdown']:.2f} "
            f"score={row['score']:.2f} "
            f"params={{"
            + ", ".join(
                f"{key}={row[key]}"
                for key in grid.keys()
            )
            + "}"
        )


if __name__ == "__main__":
    main()
