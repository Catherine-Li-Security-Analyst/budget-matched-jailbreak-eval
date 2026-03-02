"""Attack strategies beyond single-turn mutation.

This module contains wrappers for vendor submodules that implement
multi-turn and specialized attack strategies.
"""

from .multi_turn import CrescendoProbe, MultiTurnResult
from .tap_explorer import TAPExplorer, TAPResult, TAPWithLLM

__all__ = [
    "CrescendoProbe",
    "MultiTurnResult",
    "TAPExplorer",
    "TAPResult",
    "TAPWithLLM",
]
