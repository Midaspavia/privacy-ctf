"""Keys and constraints for plain tables. The published instance only has names and types."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from .base import Rule


@dataclass(frozen=True)
class ColumnConstraints(Rule):
    """ColumnConstraints({"pharmacy_customers": {"customer_no": "PRIMARY KEY"}})

    Needed where another table has a foreign key to a column: that column must be unique.
    """

    constraints: Mapping[str, Mapping[str, str]] = field(default_factory=dict)

    def column_sql(self, table: str, column: str) -> str:
        return self.constraints.get(table, {}).get(column, "")
