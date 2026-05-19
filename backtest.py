import pandas as pd
import collections
from datamodel import TradingState, OrderDepth, Trade, Order, Listing, Observation
from trader import Trader
import os
import argparse
from pathlib import Path
from typing import DefaultDict, Dict, List, Optional, Tuple


DEFAULT_DATA_DIR = Path(__file__).resolve().parent

class Backtester:
    def __init__(
        self,
        price_path: str,
        trade_path: str,
        label: Optional[str] = None,
        execution_mode: str = "realistic",
    ):
        self.price_path = price_path
        self.trade_path = trade_path
        self.label = label or os.path.basename(price_path)
        self.execution_mode = execution_mode
        self.trader = Trader()
        self.prices = pd.read_csv(price_path, sep=';')
        
        # Load trades
        if os.path.exists(trade_path):
            self.market_trades_df = pd.read_csv(trade_path, sep=';')
        else:
            self.market_trades_df = pd.DataFrame(columns=['timestamp', 'symbol', 'price', 'quantity'])

    @staticmethod
    def _record_trade(
        own_trades: DefaultDict[str, List[Trade]],
        symbol: str,
        price: int,
        quantity: int,
        is_buy: bool,
        timestamp: int,
    ) -> None:
        own_trades[symbol].append(
            Trade(
                symbol=symbol,
                price=price,
                quantity=quantity,
                buyer="SUBMISSION" if is_buy else "",
                seller="" if is_buy else "SUBMISSION",
                timestamp=timestamp,
            )
        )

    @staticmethod
    def _consume_book_level(book: Dict[int, int], price: int, consumed: int, is_sell_book: bool) -> None:
        if is_sell_book:
            remaining = abs(book[price]) - consumed
            if remaining <= 0:
                del book[price]
            else:
                book[price] = -remaining
        else:
            remaining = book[price] - consumed
            if remaining <= 0:
                del book[price]
            else:
                book[price] = remaining

    def _fill_aggressive_order(
        self,
        product: str,
        order: Order,
        depth: OrderDepth,
        cash: DefaultDict[str, float],
        position: DefaultDict[str, int],
        own_trades: DefaultDict[str, List[Trade]],
        timestamp: int,
    ) -> int:
        filled_qty = 0

        if order.quantity > 0:
            for ask_price in sorted(list(depth.sell_orders.keys())):
                if ask_price > order.price:
                    break
                available = abs(depth.sell_orders[ask_price])
                match_qty = min(order.quantity - filled_qty, available)
                if match_qty <= 0:
                    break
                filled_qty += match_qty
                cash[product] -= match_qty * ask_price
                position[product] += match_qty
                self._record_trade(own_trades, product, ask_price, match_qty, is_buy=True, timestamp=timestamp)
                self._consume_book_level(depth.sell_orders, ask_price, match_qty, is_sell_book=True)
                if filled_qty >= order.quantity:
                    break

        elif order.quantity < 0:
            target_qty = abs(order.quantity)
            for bid_price in sorted(list(depth.buy_orders.keys()), reverse=True):
                if bid_price < order.price:
                    break
                available = depth.buy_orders[bid_price]
                match_qty = min(target_qty - filled_qty, available)
                if match_qty <= 0:
                    break
                filled_qty += match_qty
                cash[product] += match_qty * bid_price
                position[product] -= match_qty
                self._record_trade(own_trades, product, bid_price, match_qty, is_buy=False, timestamp=timestamp)
                self._consume_book_level(depth.buy_orders, bid_price, match_qty, is_sell_book=False)
                if filled_qty >= target_qty:
                    break

        return filled_qty

    def _fill_passive_order_optimistic(
        self,
        product: str,
        order: Order,
        remaining: int,
        prod_market_trades: List[Trade],
        cash: DefaultDict[str, float],
        position: DefaultDict[str, int],
        own_trades: DefaultDict[str, List[Trade]],
        timestamp: int,
    ) -> None:
        for m_trade in prod_market_trades:
            if remaining <= 0:
                break
            if order.quantity > 0 and m_trade.price <= order.price:
                fill = min(remaining, m_trade.quantity)
                cash[product] -= fill * order.price
                position[product] += fill
                self._record_trade(own_trades, product, order.price, fill, is_buy=True, timestamp=timestamp)
                remaining -= fill
            elif order.quantity < 0 and m_trade.price >= order.price:
                fill = min(remaining, m_trade.quantity)
                cash[product] += fill * order.price
                position[product] -= fill
                self._record_trade(own_trades, product, order.price, fill, is_buy=False, timestamp=timestamp)
                remaining -= fill

    def _fill_passive_order_realistic(
        self,
        product: str,
        order: Order,
        remaining: int,
        depth: OrderDepth,
        trade_remaining: List[int],
        prod_market_trades: List[Trade],
        cash: DefaultDict[str, float],
        position: DefaultDict[str, int],
        own_trades: DefaultDict[str, List[Trade]],
        timestamp: int,
    ) -> None:
        if remaining <= 0:
            return

        best_bid = max(depth.buy_orders.keys()) if depth.buy_orders else None
        best_ask = min(depth.sell_orders.keys()) if depth.sell_orders else None

        if order.quantity > 0:
            if best_bid is None or order.price < best_bid:
                return
            queue_ahead = depth.buy_orders.get(order.price, 0) if order.price == best_bid else 0
            for idx, m_trade in enumerate(prod_market_trades):
                if remaining <= 0:
                    break
                if trade_remaining[idx] <= 0 or m_trade.price != order.price:
                    continue
                if queue_ahead > 0:
                    consumed = min(queue_ahead, trade_remaining[idx])
                    queue_ahead -= consumed
                    trade_remaining[idx] -= consumed
                if trade_remaining[idx] <= 0:
                    continue
                fill = min(remaining, trade_remaining[idx])
                cash[product] -= fill * order.price
                position[product] += fill
                self._record_trade(own_trades, product, order.price, fill, is_buy=True, timestamp=timestamp)
                remaining -= fill
                trade_remaining[idx] -= fill

        else:
            if best_ask is None or order.price > best_ask:
                return
            queue_ahead = abs(depth.sell_orders.get(order.price, 0)) if order.price == best_ask else 0
            for idx, m_trade in enumerate(prod_market_trades):
                if remaining <= 0:
                    break
                if trade_remaining[idx] <= 0 or m_trade.price != order.price:
                    continue
                if queue_ahead > 0:
                    consumed = min(queue_ahead, trade_remaining[idx])
                    queue_ahead -= consumed
                    trade_remaining[idx] -= consumed
                if trade_remaining[idx] <= 0:
                    continue
                fill = min(remaining, trade_remaining[idx])
                cash[product] += fill * order.price
                position[product] -= fill
                self._record_trade(own_trades, product, order.price, fill, is_buy=False, timestamp=timestamp)
                remaining -= fill
                trade_remaining[idx] -= fill

    def run(self):
        print(f"--- Starting Stability Backtest on {self.label} ({self.execution_mode}) ---")
        
        timestamps = sorted(self.prices['timestamp'].unique())
        
        # Initial State
        traderData = ""
        position = collections.defaultdict(int)
        cash = collections.defaultdict(float)
        last_valid_mid = {}
        own_trades_for_state: DefaultDict[str, List[Trade]] = collections.defaultdict(list)
        
        pnl_history = []
        max_pnl = 0
        max_drawdown = 0
        
        for ts in timestamps:
            ts_data = self.prices[self.prices['timestamp'] == ts]
            order_depths = {}
            listings = {}
            
            for _, row in ts_data.iterrows():
                product = row['product']
                depth = OrderDepth()
                for i in range(1, 4):
                    bp = row.get(f'bid_price_{i}')
                    bv = row.get(f'bid_volume_{i}')
                    ap = row.get(f'ask_price_{i}')
                    av = row.get(f'ask_volume_{i}')
                    if not pd.isna(bp): depth.buy_orders[int(bp)] = int(bv)
                    if not pd.isna(ap): depth.sell_orders[int(ap)] = -int(av)
                
                order_depths[product] = depth
                listings[product] = Listing(product, product, "XIRECS")

            # Get market trades
            ts_market_trades_list = []
            if not self.market_trades_df.empty:
                m_trades = self.market_trades_df[self.market_trades_df['timestamp'] == ts]
                for _, m_row in m_trades.iterrows():
                    symbol = m_row['symbol']
                    ts_market_trades_list.append(Trade(symbol, m_row['price'], m_row['quantity'], m_row.get('buyer'), m_row.get('seller'), ts))

            market_trades_dict = {}
            for t in ts_market_trades_list:
                if t.symbol not in market_trades_dict: market_trades_dict[t.symbol] = []
                market_trades_dict[t.symbol].append(t)

            # Construct State
            state = TradingState(
                traderData=traderData,
                timestamp=ts,
                listings=listings,
                order_depths=order_depths,
                own_trades=dict(own_trades_for_state),
                market_trades=market_trades_dict,
                position=dict(position),
                observations=Observation({}, {})
            )

            # RUN TRADER
            orders_dict, conversions, traderData = self.trader.run(state)
            own_trades_for_next: DefaultDict[str, List[Trade]] = collections.defaultdict(list)

            # SIMULATE MATCHING
            for product, orders in orders_dict.items():
                if product not in order_depths: continue
                depth = order_depths[product]
                prod_market_trades = [t for t in ts_market_trades_list if t.symbol == product]
                trade_remaining = [max(0, int(t.quantity)) for t in prod_market_trades]
                
                for order in orders:
                    filled_qty = self._fill_aggressive_order(
                        product=product,
                        order=order,
                        depth=depth,
                        cash=cash,
                        position=position,
                        own_trades=own_trades_for_next,
                        timestamp=ts,
                    )

                    remaining = abs(order.quantity) - filled_qty
                    if remaining > 0:
                        if self.execution_mode == "optimistic":
                            self._fill_passive_order_optimistic(
                                product=product,
                                order=order,
                                remaining=remaining,
                                prod_market_trades=prod_market_trades,
                                cash=cash,
                                position=position,
                                own_trades=own_trades_for_next,
                                timestamp=ts,
                            )
                        else:
                            self._fill_passive_order_realistic(
                                product=product,
                                order=order,
                                remaining=remaining,
                                depth=depth,
                                trade_remaining=trade_remaining,
                                prod_market_trades=prod_market_trades,
                                cash=cash,
                                position=position,
                                own_trades=own_trades_for_next,
                                timestamp=ts,
                            )

            # CALCULATE PNL
            current_mid_prices = {}
            for _, row in ts_data.iterrows():
                product = row["product"]
                mid_price = row.get("mid_price")
                if not pd.isna(mid_price) and mid_price > 0:
                    current_mid_prices[product] = float(mid_price)
                    last_valid_mid[product] = float(mid_price)

            total_pnl = 0
            for product in list(set(position.keys()) | set(cash.keys())):
                mid = current_mid_prices.get(product, last_valid_mid.get(product, 0.0))
                val = position[product] * mid + cash[product]
                total_pnl += val
            
            # STABILITY METRICS
            pnl_history.append(total_pnl)
            max_pnl = max(max_pnl, total_pnl)
            drawdown = max_pnl - total_pnl
            max_drawdown = max(max_drawdown, drawdown)
            
            if ts % 100000 == 0:
                print(f"Time: {ts:6d} | PnL: {total_pnl:8.1f} | DD: {drawdown:8.1f} | Positions: {dict(position)}")

            own_trades_for_state = own_trades_for_next
        
        summary = {
            "label": self.label,
            "final_pnl": float(total_pnl),
            "max_drawdown": float(max_drawdown),
            "pnl_to_drawdown": float(total_pnl / max_drawdown) if max_drawdown > 0 else 0.0,
            "final_positions": dict(position),
        }

        print(f"--- Backtest Finished ---")
        print(f"Final PnL: {summary['final_pnl']:,.2f}")
        print(f"Max Drawdown: {summary['max_drawdown']:,.2f}")
        print(f"PnL/Drawdown Ratio: {summary['pnl_to_drawdown']:.2f}")
        print(f"Final Positions: {summary['final_positions']}")
        return summary


def default_round1_jobs() -> List[Tuple[str, str, str]]:
    round_dir = DEFAULT_DATA_DIR / "data" / "ROUND1"
    return [
        (
            str(round_dir / "prices_round_1_day_-2.csv"),
            str(round_dir / "trades_round_1_day_-2.csv"),
            "round1_day_-2",
        ),
        (
            str(round_dir / "prices_round_1_day_-1.csv"),
            str(round_dir / "trades_round_1_day_-1.csv"),
            "round1_day_-1",
        ),
        (
            str(round_dir / "prices_round_1_day_0.csv"),
            str(round_dir / "trades_round_1_day_0.csv"),
            "round1_day_0",
        ),
    ]


def run_batch(jobs: List[Tuple[str, str, str]], execution_mode: str) -> None:
    summaries = []
    for price_path, trade_path, label in jobs:
        summaries.append(Backtester(price_path, trade_path, label=label, execution_mode=execution_mode).run())
        print()

    print("=== Batch Summary ===")
    total_pnl = sum(item["final_pnl"] for item in summaries)
    worst_drawdown = max(item["max_drawdown"] for item in summaries) if summaries else 0.0
    for item in summaries:
        print(
            f"{item['label']:>14} | pnl={item['final_pnl']:9.2f} | "
            f"dd={item['max_drawdown']:9.2f} | ratio={item['pnl_to_drawdown']:6.2f}"
        )
    print(f"{'combined':>14} | pnl={total_pnl:9.2f} | dd={worst_drawdown:9.2f}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run local backtests for IMC challenge strategies.")
    parser.add_argument("--prices", help="Path to a price CSV file.")
    parser.add_argument("--trades", help="Path to a trade CSV file.")
    parser.add_argument("--batch-round1", action="store_true", help="Run all Round 1 days.")
    parser.add_argument(
        "--execution-mode",
        choices=["realistic", "optimistic"],
        default="realistic",
        help="Matching model to use for passive fills.",
    )
    return parser.parse_args()

if __name__ == "__main__":
    args = parse_args()
    if args.batch_round1:
        run_batch(default_round1_jobs(), execution_mode=args.execution_mode)
    else:
        default_prices = DEFAULT_DATA_DIR / "data" / "TUTORIAL_ROUND_1" / "prices_round_0_day_-1.csv"
        default_trades = DEFAULT_DATA_DIR / "data" / "TUTORIAL_ROUND_1" / "trades_round_0_day_-1.csv"
        backtester = Backtester(
            str(args.prices or default_prices),
            str(args.trades or default_trades),
            execution_mode=args.execution_mode,
        )
        backtester.run()
