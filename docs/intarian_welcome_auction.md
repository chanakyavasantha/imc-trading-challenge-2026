# Intarian Welcome Auction Notes

## Setup

This is a one-shot auction, not a continuous trading market and not part of the algorithmic `Trader` flow.

We can submit at most one order per product:

- `Dryland Flax`
- `Ember Mushroom`

After the auction clears:

- any `Dryland Flax` we buy is immediately sold for `30 XIRECs` per unit
- any `Ember Mushroom` we buy is immediately sold for `20 XIRECs` per unit

For `Ember Mushroom`, there is a trading fee of:

- `0.05` per unit when buying
- `0.05` per unit when selling

So the effective net liquidation value for `Ember Mushroom` is:

- `20 - 0.05 - 0.05 = 19.9`

## Auction mechanics

The important rule is `price-time priority`:

- better prices execute before worse prices
- if two orders are at the same price, older resting orders execute before our newly submitted order

Because the displayed books are stale, we should first mentally clear the existing crossed orders before deciding what quantity is actually still available for us.

## Dryland Flax

### Stale book

Bids:

- `30k @ 30`
- `5k @ 29`
- `12k @ 28`
- `28k @ 27`

Asks:

- `40k @ 28`
- `20k @ 31`
- `20k @ 32`
- `30k @ 33`

### Why we cannot buy at 28

The ask at `28` looks attractive because the guaranteed resale value is `30`.

But the existing stale book already contains older bids that can trade with that ask:

1. `30k @ 30` executes first against the `40k @ 28` ask
2. `5k @ 29` executes next against the same `28` ask
3. `5k` more from the `12k @ 28` bid consumes the rest

That fully removes the entire `40k @ 28` ask before our new order is considered.

So if we submit `Buy @ 28`, there is no `28` ask left for us to match with.

The next available asks are:

- `20k @ 31`
- `20k @ 32`
- `30k @ 33`

All of these are above the guaranteed liquidation value of `30`, so buying them would lose money.

### Dryland Flax conclusion

Best action:

- do not trade `Dryland Flax`

Equivalent practical submission:

- no order
- or `Buy 0 @ 0` if the UI requires a filled form

## Ember Mushroom

### Stale book

Bids:

- `43k @ 20`
- `17k @ 19`
- `6k @ 18`
- `5k @ 17`
- `10k @ 16`
- `5k @ 15`
- `10k @ 14`
- `7k @ 13`

Asks:

- `20k @ 12`
- `25k @ 13`
- `35k @ 14`
- `6k @ 15`
- `5k @ 16`
- `0 @ 17`
- `10k @ 18`
- `12k @ 19`

### Profit threshold

Net value after fees is `19.9`, so:

- buying at `18` earns `1.9` per unit
- buying at `19` earns `0.9` per unit
- buying at `20` or higher is not attractive

### Clearing the stale book first

We should clear the old resting orders before our own order gets a turn.

Step 1:

- `43k @ 20` bid consumes:
- `20k @ 12`
- `23k` of `25k @ 13`

Remaining after step 1:

- bids left: `17k @ 19`, `6k @ 18`, `5k @ 17`, `10k @ 16`, `5k @ 15`, `10k @ 14`, `7k @ 13`
- asks left: `2k @ 13`, `35k @ 14`, `6k @ 15`, `5k @ 16`, `10k @ 18`, `12k @ 19`

Step 2:

- `17k @ 19` bid consumes:
- `2k @ 13`
- `15k` of `35k @ 14`

Remaining after step 2:

- asks left: `20k @ 14`, `6k @ 15`, `5k @ 16`, `10k @ 18`, `12k @ 19`

Step 3:

- `6k @ 18` bid consumes `6k @ 14`

Remaining asks:

- `14k @ 14`, `6k @ 15`, `5k @ 16`, `10k @ 18`, `12k @ 19`

Step 4:

- `5k @ 17` bid consumes `5k @ 14`

Remaining asks:

- `9k @ 14`, `6k @ 15`, `5k @ 16`, `10k @ 18`, `12k @ 19`

Step 5:

- `10k @ 16` bid consumes:
- `9k @ 14`
- `1k @ 15`

Remaining asks:

- `5k @ 15`, `5k @ 16`, `10k @ 18`, `12k @ 19`

Step 6:

- `5k @ 15` bid consumes `5k @ 15`

Remaining asks:

- `5k @ 16`, `10k @ 18`, `12k @ 19`

Step 7:

- `10k @ 14` and `7k @ 13` cannot consume `16+` asks

So after all stale orders clear, the remaining sell-side book is:

- `5k @ 16`
- `10k @ 18`
- `12k @ 19`

### What our order can take

If we submit `Buy @ 19`, we can match with all asks priced `19` or lower that remain when our order arrives.

That means we can buy:

- `5k @ 16`
- `10k @ 18`
- `12k @ 19`

Total available quantity at profitable prices:

- `5,000 + 10,000 + 12,000 = 27,000`

### Profit from each price level

- `5,000 @ 16` gives `3.9` per unit profit
- `10,000 @ 18` gives `1.9` per unit profit
- `12,000 @ 19` gives `0.9` per unit profit

Total expected profit:

- `5,000 * 3.9 = 19,500`
- `10,000 * 1.9 = 19,000`
- `12,000 * 0.9 = 10,800`

Total:

- `19,500 + 19,000 + 10,800 = 49,300 XIRECs`

## Final recommendation

### Dryland Flax

- no trade

### Ember Mushroom

- `Buy 27,000 @ 19`

## Key intuition

The main mistake to avoid is reading the stale order book as if all visible cheap asks are available to us.

They are not.

We only get what remains after:

1. better-priced old orders execute first
2. same-priced older orders execute before our new order

So the correct workflow is:

1. clear the stale crossed book
2. find the remaining asks
3. compare remaining ask prices to guaranteed liquidation value minus fees
4. buy all still-profitable remaining volume
