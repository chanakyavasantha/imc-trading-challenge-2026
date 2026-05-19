# Hidden Test Edge Notes

This note summarizes what the downloaded submission artifacts reveal about the
official Round 1 platform test data.

## What The Hidden Test Data Actually Is

- The hidden test run in the downloaded submission artifacts contains exactly
  `1000` timestamps per product.
- Timestamps run from `0` to `99900` in steps of `100`.
- That means the platform feedback run is a shorter horizon than the visible
  `data/ROUND1` sample days, which run for `10000` timestamps.

Practical implication:

- `INTARIAN_PEPPER_ROOT` drifts only about `+101` on the hidden test day,
  compared with roughly `+1000` on the full visible sample days.
- So the hidden platform run looks like a shorter slice of the same style of
  market, not a full-length day.

## Hidden Market Shape

From `185549.json -> activitiesLog`:

- `ASH_COATED_OSMIUM`
  - start mid: `10001.5`
  - end mid: `10003.0`
  - total drift: `+1.5`
  - average spread: about `16.25`
  - final product PnL in best official submission: `2340.59`

- `INTARIAN_PEPPER_ROOT`
  - start mid: `11998.5`
  - end mid: `12099.5`
  - total drift: `+101.0`
  - average spread: about `13.71`
  - final product PnL in best official submission: `1643.0`

## Important Difference From Visible-Day Signal Scans

On the hidden test day, the raw top-of-book signals are much weaker than they
looked on the visible sample days:

- `ASH_COATED_OSMIUM`
  - `top_imbalance` next-move correlation: about `0.05`
  - `micro_minus_book_mid` correlation: about `0.06`

- `INTARIAN_PEPPER_ROOT`
  - `top_imbalance` next-move correlation: about `0.05`
  - `micro_minus_book_mid` correlation: about `0.05`

Practical implication:

- The strong scanner correlations we found on visible data do not carry over
  cleanly to the hidden platform day.
- This matches what we saw in strategy experiments: direct imbalance-based
  filters and directional tilts looked smart locally but did not survive.

## What The Winning Official Submissions Actually Did

### Osmium

`171975` and `185549` have the same osmium behavior and the same official
osmium PnL:

- `ASH_COATED_OSMIUM` official PnL: `2340.59375`

Compared with `140825`, the winning osmium approach:

- trades less (`64` trades vs `79`)
- ends slightly long (`+5`) instead of heavily short (`-20`)
- uses better quote placement via the micro-price-adjusted market-making logic

Interpretation:

- Hidden-day osmium rewards cleaner, smarter market making.
- It does not appear to reward highly reactive imbalance trading.

### Pepper Root

The official gain from `171975 -> 185549` comes entirely from pepper-root:

- `171975` pepper-root PnL: `1428.0`
- `185549` pepper-root PnL: `1643.0`

Code delta:

- `passive_offset: 2 -> 1`
- `trend_buy_size_bonus: 4 -> 6`

Trade-pattern delta:

- `171975`: `24` pepper-root trades
- `185549`: `12` pepper-root trades
- both still end at `+20`

Interpretation:

- The edge is not "trade more".
- The edge is "reach the long inventory more cleanly and with less churn".

## Hidden-Day PnL Path

From `185549`:

- `ASH_COATED_OSMIUM`
  - PnL rises steadily from `0` to `2340.59`
  - max drawdown is only about `80`

- `INTARIAN_PEPPER_ROOT`
  - PnL rises from `0` to `1643.0`
  - max drawdown is effectively `0`

Interpretation:

- Pepper-root on the hidden test day is basically a clean carry trade:
  get long and stay long.
- Overtrading pepper-root is likely harmful.
- The hidden day rewards participation and holding more than clever local
  filtering.

## Best Current Read On The Real Edge

1. `ASH_COATED_OSMIUM`:
   micro-price-enhanced market making is real and robust on the platform.

2. `INTARIAN_PEPPER_ROOT`:
   the hidden test rewards getting long earlier and more cleanly, then holding,
   rather than repeatedly trimming and re-entering.

3. Visible-day raw signal scans:
   useful for exploration, but not reliable enough to promote directly into
   live hidden-day logic.

## Strategy Implication

If we keep improving Round 1 from the official evidence, the safest direction is:

- keep the `171975/185549` osmium logic intact
- improve pepper-root fill quality and early accumulation
- avoid new imbalance-heavy logic unless it is validated on official results
