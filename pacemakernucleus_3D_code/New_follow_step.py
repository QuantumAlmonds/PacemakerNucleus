"""Compatibility import for the adaptive grid algorithm."""
from typing import TYPE_CHECKING

if not TYPE_CHECKING and __package__:
    from .adaptive_grid import new_follow_step
else:
    from adaptive_grid import new_follow_step
