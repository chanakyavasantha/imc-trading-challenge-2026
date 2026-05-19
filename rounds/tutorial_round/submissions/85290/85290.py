from datamodel import OrderDepth, TradingState, Order
from typing import List, Dict, Any
import collections
import jsonpickle
import statistics

class Trader:
    POSITION_LIMIT = 20
    
    def bid(self) -> int:
        return 15

    def run(self, state: TradingState):
        """
        Main loop for the trading algorithm.
        Returns (orders_dict, conversions, traderData).
        """
        # 1. Restore state from traderData
        if state.traderData:
            try:
                stored_data = jsonpickle.decode(state.traderData)
            except Exception:
                # Fallback if decode fails
                stored_data = {"prices": collections.defaultdict(list)}
        else:
            stored_data = {
                "prices": collections.defaultdict(list) 
            }

        result = {}
        conversions = 0

        for product in state.order_depths:
            order_depth = state.order_depths[product]
            orders: List[Order] = []
            
            # Update price history for all products
            if len(order_depth.buy_orders) > 0 and len(order_depth.sell_orders) > 0:
                best_bid = max(order_depth.buy_orders.keys())
                best_ask = min(order_depth.sell_orders.keys())
                mid_price = (best_bid + best_ask) / 2
                stored_data["prices"][product].append(mid_price)
                if len(stored_data["prices"][product]) > 100:
                    stored_data["prices"][product].pop(0)

            # Route to product-specific strategies
            if product == "EMERALDS":
                orders = self.process_emeralds(state, product, order_depth)
            elif product == "TOMATOES":
                orders = self.process_tomatoes(state, product, order_depth, stored_data["prices"][product])
            
            result[product] = orders

        # 2. Serialize state for next iteration
        new_traderData = jsonpickle.encode(stored_data)
        
        return result, conversions, new_traderData

    def process_emeralds(self, state: TradingState, product: str, order_depth: OrderDepth) -> List[Order]:
        """
        EMERALDS: Market Making around constant fair value of 10,000 with Inventory Management.
        """
        orders: List[Order] = []
        fair_value = 10000
        current_pos = state.position.get(product, 0)
        
        # --- Aggressive Taking (Always take profit if offered) ---
        sorted_asks = sorted(order_depth.sell_orders.items())
        for price, qty in sorted_asks:
            if price < fair_value:
                buy_qty = min(abs(qty), self.POSITION_LIMIT - current_pos)
                if buy_qty > 0:
                    orders.append(Order(product, price, buy_qty))
                    current_pos += buy_qty
            
        sorted_bids = sorted(order_depth.buy_orders.items(), reverse=True)
        for price, qty in sorted_bids:
            if price > fair_value:
                sell_qty = min(abs(qty), self.POSITION_LIMIT + current_pos)
                if sell_qty > 0:
                    orders.append(Order(product, price, -sell_qty))
                    current_pos -= sell_qty

        # --- Passive Posting (Market Making with Price Skewing) ---
        # Base Prices
        buy_price = 9999
        sell_price = 10001
        
        # Skew logic: If we are heavily long, we want to sell more aggressively (lower price).
        # If we are heavily short, we want to buy more aggressively (higher price).
        if current_pos > 10:
            sell_price = 10000 # Lower sell price to exit long sooner
        elif current_pos < -10:
            buy_price = 10000 # Higher buy price to cover short sooner

        # Post orders
        if current_pos < self.POSITION_LIMIT:
            orders.append(Order(product, buy_price, self.POSITION_LIMIT - current_pos))
        
        if current_pos > -self.POSITION_LIMIT:
            orders.append(Order(product, sell_price, -(self.POSITION_LIMIT + current_pos)))

        return orders

    def process_tomatoes(self, state: TradingState, product: str, order_depth: OrderDepth, price_history: List[float]) -> List[Order]:
        """
        TOMATOES: Mean Reversion using adaptive SMA thresholds based on inventory.
        """
        orders: List[Order] = []
        if len(price_history) < 20:
            return orders
            
        sma = statistics.mean(price_history[-20:])
        current_pos = state.position.get(product, 0)
        
        # Adaptive Threshold
        # Base threshold is 2.0. If inventory is high, we demand a better price to enter further.
        threshold_buy = 2.0
        threshold_sell = 2.0
        
        if current_pos > 10: 
            threshold_buy = 3.0 # demand deeper discount to buy more
        elif current_pos < -10:
            threshold_sell = 3.0 # demand higher premium to sell more

        # Buy if price is below SMA
        if len(order_depth.sell_orders) > 0:
            best_ask = min(order_depth.sell_orders.keys())
            if best_ask < sma - threshold_buy:
                buy_qty = self.POSITION_LIMIT - current_pos
                if buy_qty > 0:
                    orders.append(Order(product, best_ask, buy_qty))

        # Sell if price is above SMA
        if len(order_depth.buy_orders) > 0:
            best_bid = max(order_depth.buy_orders.keys())
            if best_bid > sma + threshold_sell:
                sell_qty = self.POSITION_LIMIT + current_pos
                if sell_qty > 0:
                    orders.append(Order(product, best_bid, -sell_qty))

        return orders