"""Rules: the special cases of single challenges. Details in base.py."""

from .base import Rule
from .constraints import ColumnConstraints
from .suppressed_table import SuppressedTable

__all__ = ["Rule", "ColumnConstraints", "SuppressedTable"]
