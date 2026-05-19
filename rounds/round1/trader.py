import collections

import jsonpickle

from datamodel import TradingState
from rounds.round1.strategies import PRODUCT_STRATEGIES, compute_mid_price


class Trader:
    def bid(self):
        return 15

    def run(self, state: TradingState):
        if state.traderData:
            try:
                stored_data = jsonpickle.decode(state.traderData)
            except Exception:
                stored_data = {
                    "prices": collections.defaultdict(list),
                    "timestamps": collections.defaultdict(list),
                }
        else:
            stored_data = {
                "prices": collections.defaultdict(list),
                "timestamps": collections.defaultdict(list),
            }

        result = {}
        conversions = 0

        for product in state.order_depths:
            order_depth = state.order_depths[product]
            orders = []

            mid_price = compute_mid_price(order_depth)
            if mid_price is not None:
                stored_data["prices"][product].append(mid_price)
                stored_data["timestamps"][product].append(state.timestamp)
                if len(stored_data["prices"][product]) > 200:
                    stored_data["prices"][product].pop(0)
                    stored_data["timestamps"][product].pop(0)

            strategy = PRODUCT_STRATEGIES.get(product)
            if strategy is not None:
                if product == "INTARIAN_PEPPER_ROOT":
                    orders = strategy(
                        state,
                        product,
                        order_depth,
                        stored_data["prices"][product],
                        stored_data["timestamps"][product],
                    )
                else:
                    orders = strategy(state, product, order_depth)

            result[product] = orders

        return result, conversions, jsonpickle.encode(stored_data)
