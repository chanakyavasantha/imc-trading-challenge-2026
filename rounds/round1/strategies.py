from typing import List, Optional, Tuple

import numpy as np

from datamodel import Order, OrderDepth, TradingState
from rounds.round1.config import OSMIUM_CONFIG, PEPPER_ROOT_CONFIG


def best_bid(order_depth: OrderDepth) -> Optional[int]:
    return max(order_depth.buy_orders.keys()) if order_depth.buy_orders else None


def best_ask(order_depth: OrderDepth) -> Optional[int]:
    return min(order_depth.sell_orders.keys()) if order_depth.sell_orders else None


def compute_mid_price(order_depth: OrderDepth) -> Optional[float]:
    bid = best_bid(order_depth)
    ask = best_ask(order_depth)
    if bid is None or ask is None:
        return None
    return (bid + ask) / 2


def compute_micro_price(order_depth: OrderDepth) -> Optional[float]:
    bid = best_bid(order_depth)
    ask = best_ask(order_depth)
    if bid is None or ask is None:
        return None

    bid_qty = order_depth.buy_orders.get(bid, 0)
    ask_qty = abs(order_depth.sell_orders.get(ask, 0))
    total_qty = bid_qty + ask_qty
    if total_qty <= 0:
        return None

    return (bid * ask_qty + ask * bid_qty) / total_qty


def compute_top_level_imbalance(order_depth: OrderDepth) -> float:
    bid = best_bid(order_depth)
    ask = best_ask(order_depth)
    if bid is None or ask is None:
        return 0.0

    bid_qty = float(order_depth.buy_orders.get(bid, 0))
    ask_qty = float(abs(order_depth.sell_orders.get(ask, 0)))
    total_qty = bid_qty + ask_qty
    if total_qty <= 0:
        return 0.0

    return (bid_qty - ask_qty) / total_qty


def _take_osmium_edge(
    product: str,
    order_depth: OrderDepth,
    fair_value: int,
    aggressive_edge: int,
    position_limit: int,
    current_pos: int,
) -> Tuple[List[Order], int]:
    orders: List[Order] = []

    for price, qty in sorted(order_depth.sell_orders.items()):
        if price > fair_value - aggressive_edge:
            break
        buy_qty = min(abs(qty), position_limit - current_pos)
        if buy_qty <= 0:
            break
        orders.append(Order(product, price, buy_qty))
        current_pos += buy_qty

    for price, qty in sorted(order_depth.buy_orders.items(), reverse=True):
        if price < fair_value + aggressive_edge:
            break
        sell_qty = min(abs(qty), position_limit + current_pos)
        if sell_qty <= 0:
            break
        orders.append(Order(product, price, -sell_qty))
        current_pos -= sell_qty

    return orders, current_pos


def trade_ash_coated_osmium(state: TradingState, product: str, order_depth: OrderDepth) -> List[Order]:
    current_pos = state.position.get(product, 0)
    cfg = OSMIUM_CONFIG
    bid = best_bid(order_depth)
    ask = best_ask(order_depth)
    micro_price = compute_micro_price(order_depth)
    fair_value = cfg.fair_value
    if micro_price is not None:
        fair_value = int(round((1.0 - cfg.micro_price_weight) * cfg.fair_value + cfg.micro_price_weight * micro_price))

    orders, current_pos = _take_osmium_edge(
        product=product,
        order_depth=order_depth,
        fair_value=fair_value,
        aggressive_edge=cfg.aggressive_edge,
        position_limit=cfg.position_limit,
        current_pos=current_pos,
    )

    buy_price = fair_value - cfg.passive_buy_offset
    sell_price = fair_value + cfg.passive_sell_offset

    if bid is not None:
        buy_price = min(buy_price, bid + cfg.inside_join_step)
    if ask is not None:
        sell_price = max(sell_price, ask - cfg.inside_join_step)

    if current_pos > cfg.inventory_soft_limit:
        sell_price -= cfg.inventory_skew_price
    elif current_pos < -cfg.inventory_soft_limit:
        buy_price += cfg.inventory_skew_price

    if ask is not None:
        buy_price = min(buy_price, ask - 1)
    if bid is not None:
        sell_price = max(sell_price, bid + 1)

    if bid is not None and ask is not None and buy_price >= sell_price:
        buy_price = min(buy_price, sell_price - 1)
        sell_price = max(sell_price, buy_price + 1)

    if current_pos < cfg.position_limit:
        buy_size = min(cfg.passive_order_size, cfg.position_limit - current_pos)
        if buy_size > 0:
            orders.append(Order(product, buy_price, buy_size))
    if current_pos > -cfg.position_limit:
        sell_size = min(cfg.passive_order_size, cfg.position_limit + current_pos)
        if sell_size > 0:
            orders.append(Order(product, sell_price, -sell_size))

    return orders


def _linear_fair_value(price_history: List[float], time_history: List[int]) -> Tuple[float, float, float]:
    cfg = PEPPER_ROOT_CONFIG
    window = min(cfg.regression_window, len(price_history), len(time_history))
    prices = np.array(price_history[-window:], dtype=float)
    times = np.array(time_history[-window:], dtype=float)

    if window < 2:
        fair_value = float(prices[-1])
        return fair_value, 0.0, 0.0

    centered_times = times - times[0]
    slope, intercept = np.polyfit(centered_times, prices, 1)
    fitted = intercept + slope * centered_times
    residual_std = float(np.std(prices - fitted))
    fair_value = float(fitted[-1] + slope * 100.0)
    return fair_value, residual_std, float(slope)


def trade_intarian_pepper_root(
    state: TradingState,
    product: str,
    order_depth: OrderDepth,
    price_history: List[float],
    time_history: List[int],
) -> List[Order]:
    cfg = PEPPER_ROOT_CONFIG
    if len(price_history) < cfg.min_history:
        return []

    fair_value, residual_std, slope = _linear_fair_value(price_history, time_history)
    edge = min(cfg.max_edge, max(cfg.min_edge, residual_std * cfg.residual_multiplier))

    bid = best_bid(order_depth)
    ask = best_ask(order_depth)
    if bid is None or ask is None:
        return []

    current_pos = state.position.get(product, 0)
    orders: List[Order] = []
    imbalance = compute_top_level_imbalance(order_depth)
    trend_is_up = slope > cfg.trend_threshold

    if ask <= fair_value - edge:
        buy_qty = cfg.position_limit - current_pos
        if buy_qty > 0:
            orders.append(Order(product, ask, buy_qty))
            current_pos += buy_qty

    elif bid >= fair_value + edge * cfg.aggressive_short_multiplier:
        sell_qty = current_pos if current_pos > 0 else 0
        if sell_qty > 0:
            orders.append(Order(product, bid, -sell_qty))
            current_pos -= sell_qty

    passive_buy = int(np.floor(fair_value - cfg.passive_offset))
    passive_sell = int(np.ceil(fair_value + cfg.passive_offset))

    if current_pos > cfg.inventory_soft_limit:
        passive_sell -= cfg.inventory_skew_price
    elif current_pos < -cfg.inventory_soft_limit:
        passive_buy += cfg.inventory_skew_price

    if current_pos < cfg.position_limit:
        target_buy_size = cfg.passive_buy_size + (cfg.trend_buy_size_bonus if trend_is_up else 0)
        if imbalance > cfg.imbalance_threshold:
            target_buy_size += cfg.imbalance_buy_bonus
        buy_size = max(0, min(cfg.position_limit - current_pos, target_buy_size))
        if buy_size > 0 and passive_buy < ask:
            orders.append(Order(product, passive_buy, buy_size))

    if current_pos >= cfg.passive_sell_inventory_threshold and passive_sell >= fair_value + cfg.passive_sell_edge_bonus:
        sell_size = max(0, min(current_pos, cfg.passive_sell_size))
        if sell_size > 0 and passive_sell > bid:
            orders.append(Order(product, passive_sell, -sell_size))

    return orders


PRODUCT_STRATEGIES = {
    "ASH_COATED_OSMIUM": trade_ash_coated_osmium,
    "INTARIAN_PEPPER_ROOT": trade_intarian_pepper_root,
    "EMERALDS": trade_ash_coated_osmium,
}
