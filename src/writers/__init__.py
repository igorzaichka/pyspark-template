"""Data writers.

Provides Delta Lake writers with append and merge (upsert) semantics.
"""

from src.writers.delta_writer import merge_delta, write_delta

__all__ = ["merge_delta", "write_delta"]
