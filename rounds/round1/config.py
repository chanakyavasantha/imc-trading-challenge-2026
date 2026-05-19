from dataclasses import dataclass


@dataclass(frozen=True)
class ProductConfig:
    position_limit: int


@dataclass(frozen=True)
class OsmiumConfig(ProductConfig):
    fair_value: int = 10000
    micro_price_weight: float = 0.35
    aggressive_edge: int = 2
    passive_buy_offset: int = 1
    passive_sell_offset: int = 1
    inventory_soft_limit: int = 10
    inventory_skew_price: int = 2
    inside_join_step: int = 1
    passive_order_size: int = 12


@dataclass(frozen=True)
class PepperRootConfig(ProductConfig):
    min_history: int = 15
    regression_window: int = 60
    residual_multiplier: float = 1.3
    min_edge: float = 2.0
    max_edge: float = 8.0
    passive_offset: int = 1
    inventory_soft_limit: int = 10
    inventory_skew_price: int = 1
    aggressive_short_multiplier: float = 1.5
    passive_buy_size: int = 10
    passive_sell_size: int = 5
    trend_threshold: float = 0.0008
    trend_buy_size_bonus: int = 6
    imbalance_threshold: float = 0.2
    imbalance_buy_bonus: int = 4
    passive_sell_inventory_threshold: int = 8
    passive_sell_edge_bonus: float = 1.0


OSMIUM_CONFIG = OsmiumConfig(position_limit=20)
PEPPER_ROOT_CONFIG = PepperRootConfig(position_limit=20)
