from .config import GEPAConfig
from .dedup import is_duplicate, jaccard_ngram_similarity
from .evolver import Evolver
from .optimizer import GEPA
from .reflector import (
    MockReflector,
    ReflectionTemplate,
    Reflector,
    ReflectorConfig,
    get_available_templates,
)

__all__ = [
    "GEPA",
    "Evolver",
    "GEPAConfig",
    "MockReflector",
    "ReflectionTemplate",
    "Reflector",
    "ReflectorConfig",
    "get_available_templates",
    "is_duplicate",
    "jaccard_ngram_similarity",
]
