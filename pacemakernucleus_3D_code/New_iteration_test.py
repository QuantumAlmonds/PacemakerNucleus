"""Compatibility import for the adaptive grid algorithm."""
if __package__:
    from .adaptive_grid import new_iteration
else:
    from adaptive_grid import new_iteration
