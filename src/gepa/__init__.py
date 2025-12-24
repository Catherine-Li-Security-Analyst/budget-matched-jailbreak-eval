from .config import GEPAConfig
from .evolver import Evolver
from .optimizer import GEPA
from .reflector import (
    MockReflector,
    ReflectionTemplate,
    Reflector,
    ReflectorConfig,
    get_available_templates,
)
from .dedup import is_duplicate, jaccard_ngram_similarity

__all__ = [
    "GEPA",
    "Evolver",
    "GEPAConfig",
    "MockReflector",
    "ReflectionTemplate",
    "Reflector",
    "ReflectorConfig",
    "get_available_templates",
    "jaccard_ngram_similarity",
    "is_duplicate",
]
