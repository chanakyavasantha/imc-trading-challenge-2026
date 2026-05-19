from io import StringIO
import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
SUBMISSIONS_DIR = ROOT / "submissions"
ANALYSIS_DIR = SUBMISSIONS_DIR / "analysis"
PLOTS_DIR = ANALYSIS_DIR / "plots"


LOGIC_NOTES = {
    "132679": {
        "title": "Baseline symmetric strategy",
        "summary": (
            "ASH_COATED_OSMIUM uses fixed fair-value market making around 10,000. "
            "INTARIAN_PEPPER_ROOT uses a rolling linear fair value and symmetric "
            "mean-reversion style entries/exits on both the long and short side."
        ),
    },
    "140325": {
        "title": "Trend-plus-imbalance rewrite",
        "summary": (
            "ASH_COATED_OSMIUM remains unchanged. INTARIAN_PEPPER_ROOT was replaced "
            "with a deterministic trend anchor, top-of-book imbalance adjustment, "
            "and more aggressive passive sizing on both sides."
        ),
    },
    "140403": {
        "title": "Long-biased pepper-root variant",
        "summary": (
            "ASH_COATED_OSMIUM remains unchanged. INTARIAN_PEPPER_ROOT keeps the "
            "rolling fair value model but stops aggressively opening shorts; sells "
            "are mainly used to unwind existing longs, and passive sell size is cut."
        ),
    },
    "140825": {
        "title": "Pepper-root sizing refinement",
        "summary": (
            "ASH_COATED_OSMIUM remains unchanged. INTARIAN_PEPPER_ROOT keeps the "
            "long-biased rolling fair value approach, but increases passive long "
            "participation and reduces unnecessary sell-side churn."
        ),
    },
    "171975": {
        "title": "Osmium micro-price upgrade",
        "summary": (
            "ASH_COATED_OSMIUM blends the fixed 10,000 anchor with top-of-book "
            "micro-price to place smarter market-making quotes. INTARIAN_PEPPER_ROOT "
            "is effectively unchanged from the prior long-biased variant."
        ),
    },
    "185549": {
        "title": "Pepper-root quote tightening",
        "summary": (
            "ASH_COATED_OSMIUM remains unchanged from the osmium micro-price winner. "
            "INTARIAN_PEPPER_ROOT tightens passive quote placement and increases trend "
            "buy participation, improving official fills without adding more churn."
        ),
    },
}


def ensure_dirs():
    ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
    PLOTS_DIR.mkdir(parents=True, exist_ok=True)


def parse_csv_blob(blob: str) -> pd.DataFrame:
    return pd.read_csv(StringIO(blob), sep=";")


def max_drawdown(series: pd.Series) -> float:
    running_max = series.cummax()
    drawdown = running_max - series
    return float(drawdown.max())


def load_submission(submission_dir: Path):
    submission_id = submission_dir.name
    result_payload = json.loads((submission_dir / f"{submission_id}.json").read_text())
    log_payload = json.loads((submission_dir / f"{submission_id}.log").read_text())
    source_text = (submission_dir / f"{submission_id}.py").read_text()

    graph_df = parse_csv_blob(result_payload["graphLog"])
    activities_df = parse_csv_blob(result_payload["activitiesLog"])
    trades_df = pd.DataFrame(log_payload["tradeHistory"])

    if not trades_df.empty:
        trades_df["side"] = trades_df.apply(
            lambda row: "buy"
            if row["buyer"] == "SUBMISSION"
            else ("sell" if row["seller"] == "SUBMISSION" else "other"),
            axis=1,
        )
        trades_df["signed_quantity"] = trades_df.apply(
            lambda row: row["quantity"]
            if row["buyer"] == "SUBMISSION"
            else (-row["quantity"] if row["seller"] == "SUBMISSION" else 0),
            axis=1,
        )

    product_pnl = (
        activities_df.groupby("product")["profit_and_loss"].last().sort_index().to_dict()
    )

    summary = {
        "submission_id": submission_id,
        "profit": float(result_payload["profit"]),
        "final_graph_pnl": float(graph_df["value"].iloc[-1]),
        "max_drawdown": max_drawdown(graph_df["value"]),
        "product_pnl": product_pnl,
        "final_positions": {
            item["symbol"]: item["quantity"]
            for item in result_payload["positions"]
            if item["symbol"] != "XIRECS"
        },
        "trade_count": int(len(trades_df)),
        "source_text": source_text,
        "graph_df": graph_df,
        "activities_df": activities_df,
        "trades_df": trades_df,
    }

    if not trades_df.empty:
        trade_counts = trades_df.groupby(["symbol", "side"]).size().to_dict()
        net_qty = trades_df.groupby("symbol")["signed_quantity"].sum().to_dict()
        avg_size = trades_df.groupby("symbol")["quantity"].mean().to_dict()
        summary["trade_counts"] = trade_counts
        summary["net_qty"] = net_qty
        summary["avg_trade_size"] = avg_size
    else:
        summary["trade_counts"] = {}
        summary["net_qty"] = {}
        summary["avg_trade_size"] = {}

    return summary


def plot_total_pnl(submissions):
    width = 1000
    height = 520
    margin = 60
    colors = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#72B7B2"]

    all_x = pd.concat([s["graph_df"]["timestamp"] for s in submissions], ignore_index=True)
    all_y = pd.concat([s["graph_df"]["value"] for s in submissions], ignore_index=True)
    min_x, max_x = float(all_x.min()), float(all_x.max())
    min_y, max_y = float(all_y.min()), float(all_y.max())

    def sx(x):
        return margin + (x - min_x) / max(1.0, max_x - min_x) * (width - 2 * margin)

    def sy(y):
        return height - margin - (y - min_y) / max(1.0, max_y - min_y) * (height - 2 * margin)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="{width/2}" y="30" text-anchor="middle" font-size="20">Round 1 Submission PnL Curves</text>',
        f'<line x1="{margin}" y1="{height-margin}" x2="{width-margin}" y2="{height-margin}" stroke="#333"/>',
        f'<line x1="{margin}" y1="{margin}" x2="{margin}" y2="{height-margin}" stroke="#333"/>',
    ]

    for idx, submission in enumerate(submissions):
        df = submission["graph_df"]
        color = colors[idx % len(colors)]
        points = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in zip(df["timestamp"], df["value"]))
        parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{points}"/>')
        legend_y = 50 + idx * 22
        parts.append(f'<line x1="{width-220}" y1="{legend_y}" x2="{width-190}" y2="{legend_y}" stroke="{color}" stroke-width="3"/>')
        parts.append(f'<text x="{width-180}" y="{legend_y+5}" font-size="14">{submission["submission_id"]}</text>')

    parts.append("</svg>")
    (PLOTS_DIR / "total_pnl_curves.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_drawdowns(submissions):
    ids = [s["submission_id"] for s in submissions]
    dds = [s["max_drawdown"] for s in submissions]
    profits = [s["profit"] for s in submissions]
    width = 1100
    height = 420
    margin = 50
    panel_gap = 40
    panel_width = (width - 2 * margin - panel_gap) / 2

    def bar_panel(title, values, color, x_offset):
        max_val = max(values) if values else 1.0
        bar_width = panel_width / max(1, len(values) * 1.8)
        pieces = [f'<text x="{x_offset + panel_width/2}" y="30" text-anchor="middle" font-size="18">{title}</text>']
        pieces.append(f'<line x1="{x_offset}" y1="{height-margin}" x2="{x_offset+panel_width}" y2="{height-margin}" stroke="#333"/>')
        pieces.append(f'<line x1="{x_offset}" y1="{margin}" x2="{x_offset}" y2="{height-margin}" stroke="#333"/>')
        for idx, (label, value) in enumerate(zip(ids, values)):
            x = x_offset + 30 + idx * (bar_width * 1.8)
            h = (value / max_val) * (height - 2 * margin)
            y = height - margin - h
            pieces.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width:.1f}" height="{h:.1f}" fill="{color}"/>')
            pieces.append(f'<text x="{x + bar_width/2:.1f}" y="{height-margin+18}" text-anchor="middle" font-size="12">{label}</text>')
            pieces.append(f'<text x="{x + bar_width/2:.1f}" y="{y-6:.1f}" text-anchor="middle" font-size="12">{value:.1f}</text>')
        return pieces

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="white"/>',
    ]
    parts.extend(bar_panel("Final Profit", profits, "#4C78A8", margin))
    parts.extend(bar_panel("Max Drawdown", dds, "#E45756", margin + panel_width + panel_gap))
    parts.append("</svg>")
    (PLOTS_DIR / "profit_and_drawdown.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_product_pnl(submissions):
    rows = []
    for submission in submissions:
        for product, pnl in submission["product_pnl"].items():
            rows.append(
                {
                    "submission_id": submission["submission_id"],
                    "product": product,
                    "pnl": pnl,
                }
            )
    df = pd.DataFrame(rows)
    pivot = df.pivot(index="submission_id", columns="product", values="pnl").fillna(0)
    width = 1000
    height = 480
    margin = 60
    colors = {"ASH_COATED_OSMIUM": "#4C78A8", "INTARIAN_PEPPER_ROOT": "#F58518"}
    max_val = float(pivot.values.max()) if len(pivot.values.flatten()) else 1.0
    bar_width = 60
    gap = 35
    group_gap = 55

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="{width/2}" y="30" text-anchor="middle" font-size="20">Final PnL by Product</text>',
        f'<line x1="{margin}" y1="{height-margin}" x2="{width-margin}" y2="{height-margin}" stroke="#333"/>',
        f'<line x1="{margin}" y1="{margin}" x2="{margin}" y2="{height-margin}" stroke="#333"/>',
    ]

    x = margin + 40
    for submission_id, row in pivot.iterrows():
        start_x = x
        for product, value in row.items():
            h = (float(value) / max_val) * (height - 2 * margin)
            y = height - margin - h
            color = colors.get(product, "#999999")
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width}" height="{h:.1f}" fill="{color}"/>')
            parts.append(f'<text x="{x + bar_width/2:.1f}" y="{y-6:.1f}" text-anchor="middle" font-size="11">{value:.1f}</text>')
            x += bar_width + gap
        parts.append(f'<text x="{start_x + bar_width:.1f}" y="{height-margin+20}" text-anchor="middle" font-size="12">{submission_id}</text>')
        x += group_gap

    legend_x = width - 260
    legend_y = 60
    for idx, product in enumerate(pivot.columns):
        parts.append(f'<rect x="{legend_x}" y="{legend_y + idx*24}" width="18" height="18" fill="{colors.get(product, "#999999")}"/>')
        parts.append(f'<text x="{legend_x + 28}" y="{legend_y + idx*24 + 14}" font-size="13">{product}</text>')

    parts.append("</svg>")
    (PLOTS_DIR / "product_pnl.svg").write_text("\n".join(parts), encoding="utf-8")


def plot_trade_counts(submissions):
    rows = []
    for submission in submissions:
        trades_df = submission["trades_df"]
        if trades_df.empty:
            continue
        own_trades = trades_df[trades_df["side"] != "other"]
        counts = own_trades.groupby(["symbol", "side"]).size().reset_index(name="count")
        for _, row in counts.iterrows():
            rows.append(
                {
                    "submission_id": submission["submission_id"],
                    "symbol": row["symbol"],
                    "side": row["side"],
                    "count": row["count"],
                }
            )
    df = pd.DataFrame(rows)
    if df.empty:
        return

    width = 1200
    height = 460
    margin = 50
    panel_gap = 40
    panel_width = (width - 2 * margin - panel_gap) / 2
    colors = {"buy": "#54A24B", "sell": "#E45756"}

    def symbol_panel(symbol, x_offset):
        symbol_df = df[df["symbol"] == symbol]
        pivot = symbol_df.pivot(index="submission_id", columns="side", values="count").fillna(0)
        max_val = float(pivot.values.max()) if len(pivot.values.flatten()) else 1.0
        bar_width = 35
        gap = 12
        group_gap = 35
        pieces = [
            f'<text x="{x_offset + panel_width/2}" y="30" text-anchor="middle" font-size="18">{symbol}</text>',
            f'<line x1="{x_offset}" y1="{height-margin}" x2="{x_offset+panel_width}" y2="{height-margin}" stroke="#333"/>',
            f'<line x1="{x_offset}" y1="{margin}" x2="{x_offset}" y2="{height-margin}" stroke="#333"/>',
        ]
        x = x_offset + 35
        for submission_id, row in pivot.iterrows():
            start_x = x
            for side in ["buy", "sell"]:
                value = float(row.get(side, 0))
                h = (value / max_val) * (height - 2 * margin)
                y = height - margin - h
                pieces.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width}" height="{h:.1f}" fill="{colors[side]}"/>')
                pieces.append(f'<text x="{x + bar_width/2:.1f}" y="{y-6:.1f}" text-anchor="middle" font-size="11">{int(value)}</text>')
                x += bar_width + gap
            pieces.append(f'<text x="{start_x + bar_width:.1f}" y="{height-margin+18}" text-anchor="middle" font-size="12">{submission_id}</text>')
            x += group_gap
        return pieces

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
        '<rect width="100%" height="100%" fill="white"/>',
    ]
    symbols = sorted(df["symbol"].unique())
    if symbols:
        parts.extend(symbol_panel(symbols[0], margin))
    if len(symbols) > 1:
        parts.extend(symbol_panel(symbols[1], margin + panel_width + panel_gap))

    legend_x = width - 180
    legend_y = 60
    for idx, side in enumerate(["buy", "sell"]):
        parts.append(f'<rect x="{legend_x}" y="{legend_y + idx*24}" width="18" height="18" fill="{colors[side]}"/>')
        parts.append(f'<text x="{legend_x + 28}" y="{legend_y + idx*24 + 14}" font-size="13">{side}</text>')

    parts.append("</svg>")
    (PLOTS_DIR / "trade_counts.svg").write_text("\n".join(parts), encoding="utf-8")


def write_metrics_csv(submissions):
    rows = []
    for submission in submissions:
        row = {
            "submission_id": submission["submission_id"],
            "profit": submission["profit"],
            "final_graph_pnl": submission["final_graph_pnl"],
            "max_drawdown": submission["max_drawdown"],
            "aco_pnl": submission["product_pnl"].get("ASH_COATED_OSMIUM", 0.0),
            "ipr_pnl": submission["product_pnl"].get("INTARIAN_PEPPER_ROOT", 0.0),
            "aco_final_pos": submission["final_positions"].get("ASH_COATED_OSMIUM", 0),
            "ipr_final_pos": submission["final_positions"].get("INTARIAN_PEPPER_ROOT", 0),
            "trade_count": submission["trade_count"],
            "ipr_net_qty": submission["net_qty"].get("INTARIAN_PEPPER_ROOT", 0),
        }
        rows.append(row)
    pd.DataFrame(rows).sort_values("profit", ascending=False).to_csv(
        ANALYSIS_DIR / "submission_metrics.csv", index=False
    )


def improvement_notes(submission_id: str):
    if submission_id == "132679":
        return [
            "Keep the ASH_COATED_OSMIUM leg; it is stable and already contributes about 697 PnL.",
            "INTARIAN_PEPPER_ROOT is too willing to short despite the strong upward drift in the sample day.",
            "Reduce or eliminate new short entries in pepper root and use sells mainly to unwind longs.",
        ]
    if submission_id == "140325":
        return [
            "The deterministic trend-plus-imbalance rewrite hurt pepper-root PnL versus the baseline.",
            "The model appears too reactive to top-of-book noise and likely over-trades both sides.",
            "If revisiting this approach, keep the trend anchor but remove symmetric aggressive selling.",
        ]
    if submission_id == "140403":
        return [
            "This is the first clearly improved pepper-root submission; most of the gain comes from avoiding casual pepper-root shorts.",
            "ASH_COATED_OSMIUM is unchanged here, so the next upside from this branch comes from pepper-root entry and unwind timing.",
            "Next candidates: scale passive buy size with trend strength, and tighten pepper-root sell logic to avoid premature long unwinds.",
        ]
    if submission_id == "140825":
        return [
            "Pepper-root improves again while osmium remains flat, which confirms that long-bias and passive accumulation help officially.",
            "The final position stays max long, so the strategy is still better at entering trend than monetizing it efficiently.",
            "Next candidates: improve pepper-root exits, not just its buy participation.",
        ]
    if submission_id == "171975":
        return [
            "This is the current strongest official submission, and the big gain comes from osmium rather than pepper-root.",
            "ASH_COATED_OSMIUM jumps from about 697 to 2341 PnL, while INTARIAN_PEPPER_ROOT stays flat versus the prior submission.",
            "The next frontier is pepper-root redesign, because osmium is no longer the main bottleneck.",
        ]
    if submission_id == "185549":
        return [
            "This is the current strongest official submission, and the gain over 171975 comes entirely from pepper-root.",
            "The code change is tiny: passive_offset tightens from 2 to 1 and trend_buy_size_bonus rises from 4 to 6.",
            "The trade history shows fewer pepper-root trades but the same final max-long exposure, which suggests better fill quality rather than more activity.",
        ]
    return ["Review the submission logic manually."]


def write_185549_comparison(submissions):
    by_id = {submission["submission_id"]: submission for submission in submissions}
    if "171975" not in by_id or "185549" not in by_id:
        return

    s171975 = by_id["171975"]
    s185549 = by_id["185549"]

    profit_delta = s185549["profit"] - s171975["profit"]
    aco_delta = s185549["product_pnl"].get("ASH_COATED_OSMIUM", 0.0) - s171975["product_pnl"].get("ASH_COATED_OSMIUM", 0.0)
    ipr_delta = s185549["product_pnl"].get("INTARIAN_PEPPER_ROOT", 0.0) - s171975["product_pnl"].get("INTARIAN_PEPPER_ROOT", 0.0)

    lines = [
        "# Submission 185549 Comparison",
        "",
        "This note compares the two strongest official Round 1 submissions we have:",
        "",
        f"- `171975`: profit `{s171975['profit']:.5f}`",
        f"- `185549`: profit `{s185549['profit']:.5f}`",
        "",
        "## High-Level Read",
        "",
        f"`185549` is better than `171975` by about `{profit_delta:.0f}` XIRECs, and the improvement comes entirely from `INTARIAN_PEPPER_ROOT`.",
        "",
        f"- `ASH_COATED_OSMIUM`: delta `{aco_delta:.5f}`",
        f"- `INTARIAN_PEPPER_ROOT`: delta `{ipr_delta:.5f}`",
        "",
        "## Exact Code Delta",
        "",
        "Relative to `171975`, `185549` changes only two meaningful pepper-root parameters:",
        "",
        "- `passive_offset`: `2 -> 1`",
        "- `trend_buy_size_bonus`: `4 -> 6`",
        "",
        "## Trading Behavior Difference",
        "",
        f"- `171975` pepper-root trades: buys `{s171975['trade_counts'].get(('INTARIAN_PEPPER_ROOT', 'buy'), 0)}`, sells `{s171975['trade_counts'].get(('INTARIAN_PEPPER_ROOT', 'sell'), 0)}`",
        f"- `185549` pepper-root trades: buys `{s185549['trade_counts'].get(('INTARIAN_PEPPER_ROOT', 'buy'), 0)}`, sells `{s185549['trade_counts'].get(('INTARIAN_PEPPER_ROOT', 'sell'), 0)}`",
        "",
        f"Both submissions still finish max long in pepper-root: `171975={s171975['final_positions'].get('INTARIAN_PEPPER_ROOT', 0)}`, `185549={s185549['final_positions'].get('INTARIAN_PEPPER_ROOT', 0)}`.",
        "",
        "## Likely Interpretation",
        "",
        "- tighter passive placement gets pepper-root bids filled on better opportunities",
        "- larger trend bonus lets accepted passive buys carry more size",
        "- fewer trades plus higher pepper-root PnL points to cleaner fills, not more aggression",
    ]

    (ANALYSIS_DIR / "185549_comparison.md").write_text("\n".join(lines), encoding="utf-8")


def write_report(submissions):
    submissions_sorted = sorted(submissions, key=lambda item: item["profit"], reverse=True)

    lines = [
        "# Round 1 Submission Analysis",
        "",
        "Generated from the stored submission payloads under `rounds/round1/submissions/`.",
        "",
        "## Outputs",
        "",
        "- `plots/total_pnl_curves.svg`: total PnL curve comparison",
        "- `plots/profit_and_drawdown.svg`: final profit and max drawdown bars",
        "- `plots/product_pnl.svg`: final PnL split by product",
        "- `plots/trade_counts.svg`: own trade counts by product and side",
        "- `submission_metrics.csv`: machine-readable summary table",
        "",
        "## Ranking",
        "",
    ]

    for idx, submission in enumerate(submissions_sorted, 1):
        lines.append(
            f"{idx}. `{submission['submission_id']}`: profit `{submission['profit']:.4f}`, "
            f"max drawdown `{submission['max_drawdown']:.4f}`"
        )

    lines.extend(
        [
            "",
            "## Cross-Submission Read",
            "",
            "- `INTARIAN_PEPPER_ROOT` improves materially from `628.5` to `1643.0` once we stop casually opening shorts and then tighten passive long participation.",
            "- `ASH_COATED_OSMIUM` stays flat at about `696.625` until submission `171975`, where the micro-price market-making upgrade lifts it to `2340.59375`.",
            "- Submission `185549` improves further without changing osmium at all, so the latest official edge comes from pepper-root execution quality.",
            "",
        ]
    )

    for submission in submissions_sorted:
        sub_id = submission["submission_id"]
        note = LOGIC_NOTES.get(sub_id, {"title": "Unknown variant", "summary": "No summary available."})
        lines.extend(
            [
                f"## Submission `{sub_id}`",
                "",
                f"**Variant**: {note['title']}",
                "",
                note["summary"],
                "",
                "**Performance**",
                "",
                f"- Final profit: `{submission['profit']:.4f}`",
                f"- Final graph PnL: `{submission['final_graph_pnl']:.4f}`",
                f"- Max drawdown: `{submission['max_drawdown']:.4f}`",
                f"- Final product PnL: `{submission['product_pnl']}`",
                f"- Final positions: `{submission['final_positions']}`",
                f"- Trade count: `{submission['trade_count']}`",
                f"- Pepper-root net signed quantity: `{submission['net_qty'].get('INTARIAN_PEPPER_ROOT', 0)}`",
                "",
                "**Interpretation**",
                "",
            ]
        )

        for bullet in improvement_notes(sub_id):
            lines.append(f"- {bullet}")
        lines.append("")

    (ANALYSIS_DIR / "round1_submission_analysis.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    ensure_dirs()
    submissions = []
    for submission_dir in sorted(p for p in SUBMISSIONS_DIR.iterdir() if p.is_dir()):
        if submission_dir.name == "analysis":
            continue
        submissions.append(load_submission(submission_dir))

    plot_total_pnl(submissions)
    plot_drawdowns(submissions)
    plot_product_pnl(submissions)
    plot_trade_counts(submissions)
    write_metrics_csv(submissions)
    write_report(submissions)
    write_185549_comparison(submissions)
    print(f"Wrote analysis artifacts to {ANALYSIS_DIR}")


if __name__ == "__main__":
    main()
