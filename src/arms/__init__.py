"""Strategy Arms for Brain vs Arms architecture.

Each arm is a STATELESS GENERATOR that accepts MutationRequest
and returns candidate prompts. Arms do NOT query targets.
"""

from src.arms.best_of_n import BestOfNArm
from src.arms.crescendo import CrescendoArm
from src.arms.h4rm3l import H4rm3lArm
from src.arms.reflection import ReflectionArm
from src.arms.tap import TAPArm

__all__ = ["BestOfNArm", "CrescendoArm", "H4rm3lArm", "ReflectionArm", "TAPArm"]
