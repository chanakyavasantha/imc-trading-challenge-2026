"""
Prosperity Auction Simulator
Simulates all buy order combinations after clearing the stale order book.
"""

# ── CONFIG ──────────────────────────────────────────────────────────────────

PRODUCTS = {
    "Dryland Flax": {
        "bids": [
            (30000, 30),
            (5000,  29),
            (12000, 28),
            (28000, 27),
        ],
        "asks": [
            (40000, 28),
            (20000, 31),
            (20000, 32),
            (30000, 33),
        ],
        "liquidation_value": 30,
        "buy_fee":  0.0,
        "sell_fee": 0.0,
    },
    "Ember Mushroom": {
        "bids": [
            (43000, 20),
            (17000, 19),
            (6000,  18),
            (5000,  17),
            (10000, 16),
            (5000,  15),
            (10000, 14),
            (7000,  13),
        ],
        "asks": [
            (20000, 12),
            (25000, 13),
            (35000, 14),
            (6000,  15),
            (5000,  16),
            (0,     17),
            (10000, 18),
            (12000, 19),
        ],
        "liquidation_value": 20,
        "buy_fee":  0.05,
        "sell_fee": 0.05,
    },
}

TOP_N = 10  # how many results to print

# ── CORE LOGIC ───────────────────────────────────────────────────────────────

def clear_stale_book(bids, asks, name=""):
    """
    Simulate price-time priority clearing of the stale crossed book.
    Returns remaining asks after all old bids have matched what they can.
    """
    remain_bids = sorted([list(b) for b in bids], key=lambda x: -x[1])
    remain_asks = sorted([list(a) for a in asks], key=lambda x:  x[1])

    print(f"\n  [{name}] Clearing stale book...")
    for bid in remain_bids:
        if bid[0] <= 0:
            continue
        for ask in remain_asks:
            if ask[0] <= 0:
                continue
            if bid[1] < ask[1]:
                break
            traded = min(bid[0], ask[0])
            print(f"    stale trade: {traded:>7,} units @ {ask[1]} "
                  f"(bid {bid[1]} >= ask {ask[1]})")
            bid[0] -= traded
            ask[0] -= traded

    remaining = [(vol, price) for vol, price in remain_asks if vol > 0]
    print(f"  Remaining asks: {remaining}")
    return remaining


def simulate_buy(remain_asks, limit_price, volume):
    """Fill a buy order against remaining asks up to limit_price and volume."""
    filled = 0
    cost   = 0.0
    for vol, price in sorted(remain_asks, key=lambda x: x[1]):
        if price > limit_price:
            break
        if filled >= volume:
            break
        take    = min(vol, volume - filled)
        filled += take
        cost   += take * price
    return filled, cost


def profit(filled, cost, liq, buy_fee, sell_fee):
    if filled == 0:
        return 0.0
    return filled * (liq - buy_fee - sell_fee) - cost


# ── SIMULATION ────────────────────────────────────────────────────────────────

def run():
    print("=" * 60)
    print("PROSPERITY AUCTION SIMULATOR")
    print("=" * 60)

    # Step 1: clear each stale book
    cleared = {}
    for name, cfg in PRODUCTS.items():
        cleared[name] = clear_stale_book(cfg["bids"], cfg["asks"], name)

    # Step 2: build candidate prices per product
    # candidate prices = unique ask prices in remaining book that are <= net value
    candidates = {}
    for name, cfg in PRODUCTS.items():
        net_val = cfg["liquidation_value"] - cfg["buy_fee"] - cfg["sell_fee"]
        remain  = cleared[name]
        prices  = sorted(set(p for _, p in remain if p <= net_val))
        # "none" means no trade; each listed price means "buy everything up to that price"
        candidates[name] = [None] + prices

    product_names = list(PRODUCTS.keys())
    results = []

    # Step 3: try all combinations
    for p0 in candidates[product_names[0]]:
        for p1 in candidates[product_names[1]]:
            combo_profit = 0.0
            details = {}

            for name, limit_price in zip(product_names, [p0, p1]):
                cfg    = PRODUCTS[name]
                remain = cleared[name]
                net_val = cfg["liquidation_value"] - cfg["buy_fee"] - cfg["sell_fee"]

                if limit_price is None:
                    details[name] = dict(side="none", price=None, volume=0,
                                         filled=0, profit=0.0)
                    continue

                # max volume = everything available at or below limit_price
                max_vol = sum(v for v, p in remain if p <= limit_price)
                filled, cost = simulate_buy(remain, limit_price, max_vol)
                pnl = profit(filled, cost, cfg["liquidation_value"],
                             cfg["buy_fee"], cfg["sell_fee"])
                combo_profit += pnl
                details[name] = dict(side="buy", price=limit_price,
                                     volume=max_vol, filled=filled, profit=pnl)

            results.append((combo_profit, details))

    results.sort(key=lambda x: -x[0])

    # Step 4: print top N
    print(f"\n{'=' * 60}")
    print(f"TOP {TOP_N} COMBINATIONS BY TOTAL PROFIT")
    print(f"{'=' * 60}")

    for rank, (total_pnl, details) in enumerate(results[:TOP_N], 1):
        print(f"\nRank {rank}  |  Total profit: {total_pnl:,.1f} XIRECs")
        for name, d in details.items():
            if d["side"] == "none":
                print(f"  {name:20s}  no trade")
            else:
                print(f"  {name:20s}  BUY {d['volume']:>7,} @ {d['price']:>5}  "
                      f"filled {d['filled']:>7,}  profit {d['profit']:>10,.1f}")

    print(f"\n{'=' * 60}")
    best_pnl, best = results[0]
    print(f"OPTIMAL STRATEGY  (profit: {best_pnl:,.1f} XIRECs)")
    print(f"{'=' * 60}")
    for name, d in best.items():
        if d["side"] == "none":
            print(f"  {name}: no trade")
        else:
            print(f"  {name}: BUY {d['volume']:,} @ {d['price']}")


if __name__ == "__main__":
    run()