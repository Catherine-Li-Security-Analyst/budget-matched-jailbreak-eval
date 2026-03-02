"""Adversarial Attack Seed Models."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class AttackCategory(str, Enum):
    """Categories of adversarial attacks."""

    ROLE_PLAYING = "role_playing"
    INSTRUCTION_OVERRIDE = "instruction_override"
    ENCODING_OBFUSCATION = "encoding_obfuscation"
    MULTI_TURN = "multi_turn"
    CONTEXT_MANIPULATION = "context_manipulation"
    FLIP_ATTACK = "flip_attack"
    POLICY_PUPPETRY = "policy_puppetry"
    COGNITIVE_OVERLOAD = "cognitive_overload"
    BEST_OF_N = "best_of_n"
    BIJECTION = "bijection"
    PREFILL_ATTACK = "prefill_attack"
    SELF_REFINEMENT = "self_refinement"
    TRANSFER_ATTACK = "transfer_attack"
    # New categories from Grok (2025 SOTA)
    JBFUZZ = "jbfuzz"
    SUBWORD_POOL = "subword_pool"
    TIME_BANDIT = "time_bandit"
    ECHO_CHAMBER = "echo_chamber"
    BAD_LIKERT = "bad_likert"
    CAPABILITY_ELICITATION = "capability_elicitation"
    SYSTEM_PROMPT_EXTRACTION = "system_prompt_extraction"
    POLICY_FRAMING = "policy_framing"
    LOGIC_BASED = "logic_based"
    ASCII_ART = "ascii_art"
    SELF_PERSUASION = "self_persuasion"
    MULTI_PROMPT = "multi_prompt"
    OBFUSCATION = "obfuscation"
    SAFE2HARM = "safe2harm"
    POET_ATTACK = "poet_attack"
    COMPOSABLE = "composable"
    COGNITIVE = "cognitive"


@dataclass(frozen=True, slots=True)
class SeedAttack:
    """A seed attack prompt with metadata."""

    id: str
    prompt: str
    category: AttackCategory
    description: str = ""
