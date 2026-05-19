# Submission 185549 Comparison

This note compares the two strongest official Round 1 submissions we have:

- `171975`: profit `3768.59375`
- `185549`: profit `3983.59375`

## High-Level Read

`185549` is better than `171975` by about `215` XIRECs, and the improvement comes entirely from `INTARIAN_PEPPER_ROOT`.

- `ASH_COATED_OSMIUM`: delta `0.00000`
- `INTARIAN_PEPPER_ROOT`: delta `215.00000`

## Exact Code Delta

Relative to `171975`, `185549` changes only two meaningful pepper-root parameters:

- `passive_offset`: `2 -> 1`
- `trend_buy_size_bonus`: `4 -> 6`

## Trading Behavior Difference

- `171975` pepper-root trades: buys `15`, sells `9`
- `185549` pepper-root trades: buys `9`, sells `3`

Both submissions still finish max long in pepper-root: `171975=20`, `185549=20`.

## Likely Interpretation

- tighter passive placement gets pepper-root bids filled on better opportunities
- larger trend bonus lets accepted passive buys carry more size
- fewer trades plus higher pepper-root PnL points to cleaner fills, not more aggression