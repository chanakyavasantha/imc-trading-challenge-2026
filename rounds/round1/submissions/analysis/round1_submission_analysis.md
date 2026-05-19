# Round 1 Submission Analysis

Generated from the stored submission payloads under `rounds/round1/submissions/`.

## Outputs

- `plots/total_pnl_curves.svg`: total PnL curve comparison
- `plots/profit_and_drawdown.svg`: final profit and max drawdown bars
- `plots/product_pnl.svg`: final PnL split by product
- `plots/trade_counts.svg`: own trade counts by product and side
- `submission_metrics.csv`: machine-readable summary table

## Ranking

1. `185549`: profit `3983.5938`, max drawdown `27.5938`
2. `171975`: profit `3768.5938`, max drawdown `45.2812`
3. `140825`: profit `2124.6250`, max drawdown `31.8750`
4. `140403`: profit `2061.9375`, max drawdown `31.8750`
5. `132679`: profit `1325.1250`, max drawdown `105.4258`
6. `140325`: profit `1257.6250`, max drawdown `211.7266`

## Cross-Submission Read

- `INTARIAN_PEPPER_ROOT` improves materially from `628.5` to `1643.0` once we stop casually opening shorts and then tighten passive long participation.
- `ASH_COATED_OSMIUM` stays flat at about `696.625` until submission `171975`, where the micro-price market-making upgrade lifts it to `2340.59375`.
- Submission `185549` improves further without changing osmium at all, so the latest official edge comes from pepper-root execution quality.

## Submission `185549`

**Variant**: Pepper-root quote tightening

ASH_COATED_OSMIUM remains unchanged from the osmium micro-price winner. INTARIAN_PEPPER_ROOT tightens passive quote placement and increases trend buy participation, improving official fills without adding more churn.

**Performance**

- Final profit: `3983.5938`
- Final graph PnL: `3981.9258`
- Max drawdown: `27.5938`
- Final product PnL: `{'ASH_COATED_OSMIUM': 2340.59375, 'INTARIAN_PEPPER_ROOT': 1643.0}`
- Final positions: `{'ASH_COATED_OSMIUM': 5, 'INTARIAN_PEPPER_ROOT': 20}`
- Trade count: `103`
- Pepper-root net signed quantity: `20`

**Interpretation**

- This is the current strongest official submission, and the gain over 171975 comes entirely from pepper-root.
- The code change is tiny: passive_offset tightens from 2 to 1 and trend_buy_size_bonus rises from 4 to 6.
- The trade history shows fewer pepper-root trades but the same final max-long exposure, which suggests better fill quality rather than more activity.

## Submission `171975`

**Variant**: Osmium micro-price upgrade

ASH_COATED_OSMIUM blends the fixed 10,000 anchor with top-of-book micro-price to place smarter market-making quotes. INTARIAN_PEPPER_ROOT is effectively unchanged from the prior long-biased variant.

**Performance**

- Final profit: `3768.5938`
- Final graph PnL: `3766.9258`
- Max drawdown: `45.2812`
- Final product PnL: `{'ASH_COATED_OSMIUM': 2340.59375, 'INTARIAN_PEPPER_ROOT': 1428.0}`
- Final positions: `{'ASH_COATED_OSMIUM': 5, 'INTARIAN_PEPPER_ROOT': 20}`
- Trade count: `106`
- Pepper-root net signed quantity: `20`

**Interpretation**

- This is the current strongest official submission, and the big gain comes from osmium rather than pepper-root.
- ASH_COATED_OSMIUM jumps from about 697 to 2341 PnL, while INTARIAN_PEPPER_ROOT stays flat versus the prior submission.
- The next frontier is pepper-root redesign, because osmium is no longer the main bottleneck.

## Submission `140825`

**Variant**: Pepper-root sizing refinement

ASH_COATED_OSMIUM remains unchanged. INTARIAN_PEPPER_ROOT keeps the long-biased rolling fair value approach, but increases passive long participation and reduces unnecessary sell-side churn.

**Performance**

- Final profit: `2124.6250`
- Final graph PnL: `2121.2969`
- Max drawdown: `31.8750`
- Final product PnL: `{'ASH_COATED_OSMIUM': 696.625, 'INTARIAN_PEPPER_ROOT': 1428.0}`
- Final positions: `{'INTARIAN_PEPPER_ROOT': 20, 'ASH_COATED_OSMIUM': -20}`
- Trade count: `124`
- Pepper-root net signed quantity: `20`

**Interpretation**

- Pepper-root improves again while osmium remains flat, which confirms that long-bias and passive accumulation help officially.
- The final position stays max long, so the strategy is still better at entering trend than monetizing it efficiently.
- Next candidates: improve pepper-root exits, not just its buy participation.

## Submission `140403`

**Variant**: Long-biased pepper-root variant

ASH_COATED_OSMIUM remains unchanged. INTARIAN_PEPPER_ROOT keeps the rolling fair value model but stops aggressively opening shorts; sells are mainly used to unwind existing longs, and passive sell size is cut.

**Performance**

- Final profit: `2061.9375`
- Final graph PnL: `2058.8906`
- Max drawdown: `31.8750`
- Final product PnL: `{'ASH_COATED_OSMIUM': 696.625, 'INTARIAN_PEPPER_ROOT': 1365.3125}`
- Final positions: `{'ASH_COATED_OSMIUM': -20, 'INTARIAN_PEPPER_ROOT': 17}`
- Trade count: `124`
- Pepper-root net signed quantity: `17`

**Interpretation**

- This is the first clearly improved pepper-root submission; most of the gain comes from avoiding casual pepper-root shorts.
- ASH_COATED_OSMIUM is unchanged here, so the next upside from this branch comes from pepper-root entry and unwind timing.
- Next candidates: scale passive buy size with trend strength, and tighten pepper-root sell logic to avoid premature long unwinds.

## Submission `132679`

**Variant**: Baseline symmetric strategy

ASH_COATED_OSMIUM uses fixed fair-value market making around 10,000. INTARIAN_PEPPER_ROOT uses a rolling linear fair value and symmetric mean-reversion style entries/exits on both the long and short side.

**Performance**

- Final profit: `1325.1250`
- Final graph PnL: `1325.2969`
- Max drawdown: `105.4258`
- Final product PnL: `{'ASH_COATED_OSMIUM': 696.625, 'INTARIAN_PEPPER_ROOT': 628.5}`
- Final positions: `{'ASH_COATED_OSMIUM': -20, 'INTARIAN_PEPPER_ROOT': -15}`
- Trade count: `132`
- Pepper-root net signed quantity: `-15`

**Interpretation**

- Keep the ASH_COATED_OSMIUM leg; it is stable and already contributes about 697 PnL.
- INTARIAN_PEPPER_ROOT is too willing to short despite the strong upward drift in the sample day.
- Reduce or eliminate new short entries in pepper root and use sells mainly to unwind longs.

## Submission `140325`

**Variant**: Trend-plus-imbalance rewrite

ASH_COATED_OSMIUM remains unchanged. INTARIAN_PEPPER_ROOT was replaced with a deterministic trend anchor, top-of-book imbalance adjustment, and more aggressive passive sizing on both sides.

**Performance**

- Final profit: `1257.6250`
- Final graph PnL: `1256.2969`
- Max drawdown: `211.7266`
- Final product PnL: `{'ASH_COATED_OSMIUM': 696.625, 'INTARIAN_PEPPER_ROOT': 561.0}`
- Final positions: `{'ASH_COATED_OSMIUM': -20, 'INTARIAN_PEPPER_ROOT': 0}`
- Trade count: `142`
- Pepper-root net signed quantity: `0`

**Interpretation**

- The deterministic trend-plus-imbalance rewrite hurt pepper-root PnL versus the baseline.
- The model appears too reactive to top-of-book noise and likely over-trades both sides.
- If revisiting this approach, keep the trend anchor but remove symmetric aggressive selling.
