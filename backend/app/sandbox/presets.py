"""Which challenge has which special rules. The one place to touch for a new challenge.

A challenge without an entry is the plain case: the player may SELECT from its tables.

To give a challenge special rules, add an entry to CHALLENGE_RULES with the id of the challenge:

    CHALLENGE_RULES = {
        "injury-4": PHARMACY_RULES,
        "my-challenge": (SuppressedTable(view="visits", mask_column="diagnosis", insert_limit=0),),
    }

A kind of rule that does not exist yet is a subclass of Rule (see rules/base.py), no change in core.py.
"""

from __future__ import annotations

from typing import Mapping, Sequence

from .core import Sandbox
from .limits import Limits
from .models import Tables
from .rules import ColumnConstraints, Rule, SuppressedTable

def pharmacy_rules(insert_limit: int) -> tuple[Rule, ...]:
    """pharmacy_sales is a view on a hidden table that shows rare products as '*'. Customers and
    products need keys, because the hidden table refers to them.

    insert_limit: how many rows the player may INSERT per run. 0 = the view is read-only.
    """
    return (
        ColumnConstraints(
            {
                "pharmacy_customers": {"customer_no": "PRIMARY KEY"},
                "pharmacy_products": {"product_id": "PRIMARY KEY", "product": "UNIQUE"},
            }
        ),
        SuppressedTable(
            view="pharmacy_sales",
            mask_column="product",
            raw_column_sql={
                "sale_id": "PRIMARY KEY",
                "customer_no": "NOT NULL REFERENCES pharmacy_customers(customer_no)",
                "week": "NOT NULL CHECK (week GLOB '[0-9][0-9][0-9][0-9]-W[0-9][0-9]')",
                "product": "NOT NULL REFERENCES pharmacy_products(product)",
            },
            min_count=3,
            insert_limit=insert_limit,
        ),
    )


# The pharmacy challenge (injury-4): read-only. New sales come only from the webshop, which adds
# the player's purchases to the published tables before the sandbox is built (app/shop/rows.py,
# docs/shop-entscheide.md section 6). With INSERT the budget of the shop could be bypassed.
PHARMACY_RULES: Sequence[Rule] = pharmacy_rules(insert_limit=0)

# The same view with INSERT, as injury-4 was before the webshop. Kept for other challenges and
# for the tests of SuppressedTable.
PHARMACY_RULES_WITH_INSERT: Sequence[Rule] = pharmacy_rules(insert_limit=4)

CHALLENGE_RULES: Mapping[str, Sequence[Rule]] = {
    # the loyalty card uses the pharmacy tables: rare products must be hidden there too
    "injury-loyalty": PHARMACY_RULES,
    "injury-4": PHARMACY_RULES,
}


def sandbox_for(challenge_id: str, tables: Tables, *, limits: Limits = Limits()) -> Sandbox:
    """The sandbox of a challenge. `tables` are the published tables of this challenge."""
    return Sandbox(tables, CHALLENGE_RULES.get(challenge_id, ()), limits=limits)
