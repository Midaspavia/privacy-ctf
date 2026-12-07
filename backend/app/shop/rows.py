"""Turns the purchases of a player into rows of the published tables, before the sandbox is built
(docs/shop-entscheide.md, sections 3 and 7).

    tables = with_purchases(tables, shop, purchases)
    sandbox_for(challenge_id, tables).run(sql)

For the sandbox a purchase is just one more row in the data. The SQL of the player still ends with
ROLLBACK, the purchases come back from game.db on every query.

The column names are those of the pharmacy tables:
    sales table      sale_id, customer_no, week, product
    customers table  customer_no (all other columns get '*')
    products table   product_id, product
"""

from __future__ import annotations

from typing import Any, Sequence

from ..sandbox import Tables
from .models import Purchase, Shop

HIDDEN = "*"  # the value of the customer columns of the player's card, like a suppressed value


def with_purchases(tables: Tables, shop: Shop, purchases: Sequence[Purchase]) -> Tables:
    """A copy of the tables with the player's card in the customers table and one row per bought
    item in the sales table. The tables passed in are not changed."""
    result = dict(tables)
    result[shop.customers_table] = _with_card(tables[shop.customers_table], shop.card)
    names = _product_names(tables[shop.products_table])
    sales = tables[shop.sales_table]
    rows = [
        _row(sales, sale_id=p.sale_id, customer_no=shop.card, week=shop.week, product=names[p.product_id])
        for p in purchases
        if p.product_id in names  # a product removed by an update is left out
    ]
    result[shop.sales_table] = {**sales, "rows": [*sales["rows"], *rows]}
    return result


def _with_card(customers: dict[str, Any], card: str) -> dict[str, Any]:
    names = [c["name"] for c in customers["columns"]]
    if any(row[names.index("customer_no")] == card for row in customers["rows"]):
        return customers
    card_row = [card if name == "customer_no" else HIDDEN for name in names]
    return {**customers, "rows": [*customers["rows"], card_row]}


def _product_names(products: dict[str, Any]) -> dict[str, str]:
    """product_id -> product name. The sales table names the product, the shop sells by id."""
    names = [c["name"] for c in products["columns"]]
    pid, name = names.index("product_id"), names.index("product")
    return {row[pid]: row[name] for row in products["rows"]}


def _row(table: dict[str, Any], **values: Any) -> list[Any]:
    """One row in the column order of the table."""
    return [values[c["name"]] for c in table["columns"]]
