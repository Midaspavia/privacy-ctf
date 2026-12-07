"""The settings of a webshop. Only data, no logic (docs/shop-entscheide.md, sections 4 to 7).

They are written next to their challenge in source/storylines/ and go into content.db with the
rest of the challenge content, sealed like it (docs/backend-entscheide.md, section 21).

Money is counted in Rappen (1 CHF = 100 Rappen) as whole numbers, so 0.1 + 0.2 never gives
0.30000000000000004.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class Shop:
    name: str  # shown as the title of the shop
    # where a purchase ends up: one row per item in sales_table, the card in customers_table
    sales_table: str
    customers_table: str
    products_table: str  # the catalogue: what can be bought (column product_id)
    card: str  # the loyalty card number of the player, shown in the shop
    week: str  # the week written into every purchase, a fixed week of the game
    first_sale_id: int  # sale_id of the first purchase, then counting up (not used in the data)
    start_balance: int  # Rappen
    topup: int  # Rappen added for one solved captcha
    prices: dict[str, int] = field(default_factory=dict)  # product_id -> Rappen


@dataclass(frozen=True)
class Purchase:
    """One bought item, as game.db keeps it (table shop_purchases)."""

    sale_id: int
    product_id: str
    price: int  # Rappen, the price at the time of the purchase
    bought_at: datetime  # UTC


class NotEnoughBalance(Exception):
    """A purchase costs more than the balance. Nothing was bought."""

    def __init__(self, balance: int, cost: int):
        super().__init__(f"balance {balance} Rappen, cost {cost} Rappen")
        self.balance = balance
        self.cost = cost
