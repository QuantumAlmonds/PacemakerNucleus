"""Compatibility import for the adaptive grid algorithm."""
if __package__:
    from .adaptive_grid import initialize_follow
else:
    from adaptive_grid import initialize_follow
