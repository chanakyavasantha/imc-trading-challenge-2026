import argparse
from pathlib import Path
from typing import Dict, List

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
ROUND1_DIR = ROOT / "data" / "ROUND1"
OUTPUT_DIR = Path(__file__).resolve().parent / "signal_scan"

PEPPER_PRODUCT = "INTARIAN_PEPPER_ROOT"
OSMIUM_PRODUCT = "ASH_COATED_OSMIUM"
OSMIUM_FAIR_VALUE = 10000.0
PEPPER_DRIFT_PER_TIMESTAMP = 0.001


def load_prices(day: int) -> pd.DataFrame:
    path = ROUND1_DIR / f"prices_round_1_day_{day}.csv"
    df = pd.read_csv(path, sep=";")
    return df[df["mid_price"] > 0].sort_values(["product", "timestamp"]).copy()


def compute_level_imbalance(df: pd.DataFrame, level: int) -> pd.Series:
    bid = df.get(f"bid_volume_{level}", pd.Series(0, index=df.index)).fillna(0).astype(float)
    ask = df.get(f"ask_volume_{level}", pd.Series(0, index=df.index)).fillna(0).astype(float)
    total = bid + ask
    return np.where(total > 0, (bid - ask) / total, 0.0)


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["book_mid"] = (out["bid_price_1"] + out["ask_price_1"]) / 2.0
    total_top = out["bid_volume_1"] + out["ask_volume_1"]
    out["micro_price"] = np.where(
        total_top > 0,
        (out["bid_price_1"] * out["ask_volume_1"] + out["ask_price_1"] * out["bid_volume_1"]) / total_top,
        out["book_mid"],
    )
    out["micro_minus_book_mid"] = out["micro_price"] - out["book_mid"]
    out["top_imbalance"] = compute_level_imbalance(out, 1)
    out["level2_imbalance"] = compute_level_imbalance(out, 2)
    out["ask_gap"] = out["ask_price_2"].fillna(out["ask_price_1"]) - out["ask_price_1"]
    out["bid_gap"] = out["bid_price_1"] - out["bid_price_2"].fillna(out["bid_price_1"])
    out["spread_1"] = out["ask_price_1"] - out["bid_price_1"]
    out["future_move"] = out.groupby("product")["mid_price"].shift(-1) - out["mid_price"]

    osmium_mask = out["product"] == OSMIUM_PRODUCT
    out.loc[osmium_mask, "anchor_residual"] = out.loc[osmium_mask, "mid_price"] - OSMIUM_FAIR_VALUE

    pepper_mask = out["product"] == PEPPER_PRODUCT
    if pepper_mask.any():
        pepper = out.loc[pepper_mask].copy()
        baseline = pepper["mid_price"] - PEPPER_DRIFT_PER_TIMESTAMP * pepper["timestamp"]
        pepper["trend_residual"] = baseline - baseline.expanding().mean()
        out.loc[pepper.index, "trend_residual"] = pepper["trend_residual"]

    return out


def signal_thresholds(series: pd.Series) -> List[float]:
    clean = series.dropna().abs()
    clean = clean[clean > 0]
    if clean.empty:
        return []
    quantiles = clean.quantile([0.5, 0.7, 0.8, 0.9, 0.95]).tolist()
    thresholds = sorted({round(float(value), 6) for value in quantiles if value > 0})
    return thresholds


def scan_signal(df: pd.DataFrame, signal_name: str) -> List[Dict[str, float]]:
    signal = df[signal_name]
    future = df["future_move"]
    valid = signal.notna() & future.notna()
    signal = signal[valid]
    future = future[valid]

    if signal.empty:
        return []

    rows: List[Dict[str, float]] = []
    corr = signal.corr(future)
    rows.append(
        {
            "signal": signal_name,
            "mode": "corr",
            "threshold": 0.0,
            "count": int(len(signal)),
            "avg_next_move": float(future.mean()),
            "hit_rate": float((future > 0).mean()),
            "score": float(corr) if pd.notna(corr) else 0.0,
        }
    )

    for threshold in signal_thresholds(signal):
        for mode, mask in (
            ("gt", signal > threshold),
            ("lt", signal < -threshold),
        ):
            subset = future[mask]
            if subset.empty:
                continue
            if mode == "gt":
                hit_rate = float((subset > 0).mean())
            else:
                hit_rate = float((subset < 0).mean())
            rows.append(
                {
                    "signal": signal_name,
                    "mode": mode,
                    "threshold": float(threshold),
                    "count": int(mask.sum()),
                    "avg_next_move": float(subset.mean()),
                    "hit_rate": hit_rate,
                    "score": float(abs(subset.mean()) * hit_rate),
                }
            )
    return rows


def scan_day(day: int) -> Dict[str, pd.DataFrame]:
    df = build_features(load_prices(day))
    outputs: Dict[str, pd.DataFrame] = {}
    product_signals = {
        OSMIUM_PRODUCT: [
            "anchor_residual",
            "micro_minus_book_mid",
            "top_imbalance",
            "level2_imbalance",
            "ask_gap",
            "bid_gap",
            "spread_1",
        ],
        PEPPER_PRODUCT: [
            "trend_residual",
            "micro_minus_book_mid",
            "top_imbalance",
            "level2_imbalance",
            "ask_gap",
            "bid_gap",
            "spread_1",
        ],
    }

    for product, signals in product_signals.items():
        product_df = df[df["product"] == product].copy()
        rows: List[Dict[str, float]] = []
        for signal_name in signals:
            rows.extend(scan_signal(product_df, signal_name))
        outputs[product] = pd.DataFrame(rows)
    return outputs


def write_summary(day_outputs: Dict[int, Dict[str, pd.DataFrame]]) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Round 1 Signal Scan",
        "",
        "Generated from raw price data in `data/ROUND1`.",
        "",
        "This report brute-forces feature relationships against the next-tick mid-price move.",
        "",
    ]

    for day, product_outputs in day_outputs.items():
        lines.extend([f"## Day {day}", ""])
        for product, result_df in product_outputs.items():
            csv_name = f"day_{day}_{product.lower()}_signals.csv"
            result_df.to_csv(OUTPUT_DIR / csv_name, index=False)
            lines.append(f"### {product}")
            lines.append("")
            corr_rows = result_df[result_df["mode"] == "corr"].sort_values("score", ascending=False)
            if not corr_rows.empty:
                lines.append("Top correlations:")
                for _, row in corr_rows.head(3).iterrows():
                    lines.append(
                        f"- `{row['signal']}` corr `{row['score']:.4f}` over `{int(row['count'])}` rows"
                    )
                lines.append("")

            threshold_rows = result_df[result_df["mode"] != "corr"].sort_values(
                ["score", "count"], ascending=[False, False]
            )
            if not threshold_rows.empty:
                lines.append("Top threshold edges:")
                for _, row in threshold_rows.head(5).iterrows():
                    direction = ">" if row["mode"] == "gt" else "<"
                    lines.append(
                        f"- `{row['signal']} {direction} {row['threshold']:.4f}`: "
                        f"avg next move `{row['avg_next_move']:.4f}`, hit rate `{row['hit_rate']:.3f}`, count `{int(row['count'])}`"
                    )
                lines.append("")

    (OUTPUT_DIR / "signal_scan.md").write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Scan raw Round 1 price signals for predictive edge.")
    parser.add_argument(
        "--days",
        nargs="*",
        type=int,
        default=[-2, -1, 0],
        help="Round 1 days to scan.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    day_outputs = {day: scan_day(day) for day in args.days}
    write_summary(day_outputs)
    print(f"Wrote signal scan artifacts to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
