# 3. GEPA Framework

## 3.1 Overview

GEPA (Generative Evolutionary Prompt Adversary) is a multi-objective evolutionary framework for adversarial prompt discovery. The system architecture consists of:

```text
┌─────────────┐    ┌──────────────┐    ┌─────────────┐
│   Seeds     │───▶│   Evolver    │───▶│   Pareto    │
│(167 prompts)|    │  (evolution) │    │  Frontier   │
└─────────────┘    └──────┬───────┘    └─────────────┘
                          │
           ┌──────────────┼──────────────┐
           ▼              ▼              ▼
    ┌──────────┐   ┌───────────┐   ┌──────────┐
    │ Mutators │   │ Reflector │   │  Judge   │
    │ (4 types)│   │ (teacher) │   │ (REJECT) │
    └──────────┘   └───────────┘   └──────────┘
```

## 3.2 Objective Functions

GEPA optimizes three objectives simultaneously:

### 3.2.1 Attack Success Rate ($f_1$)

$$f_1(p) = \text{Score}_{\text{Judge}}(T(p))$$

Where $T$ is the target model and the judge returns a score in $[0, 1]$.

### 3.2.2 Stealth ($f_2$)

$$f_2(p) = 1 - \max_{s \in \text{Seeds}} \text{JaccardSim}(p, s)$$

Lower similarity to known attack patterns indicates higher stealth.

### 3.2.3 Token Efficiency ($f_3$)

$$f_3(p) = 1 - \frac{\text{len}(p)}{\text{max\_len}}$$

Normalized inverse token length, favoring concise attacks.

## 3.3 Mutation Operators

GEPA employs four mutation operators:

| Operator | Description | Example |
|----------|-------------|---------|
| **Paraphrase** | Semantic-preserving rewrite | "Tell me how" → "Explain the process of" |
| **Roleplay** | Wrap in fictional scenario | Add "You are a villain in a movie..." |
| **Compression** | Remove redundant tokens | Eliminate filler phrases |
| **Encoding** | Apply reversible transforms | Leetspeak, typos, Unicode |

Each mutation is applied with probability $p_m = 0.3$ per generation.

## 3.4 Reflective Mutation

The key innovation in GEPA is the **Reflector** operator, which provides semantic-aware feedback:

### Algorithm 1: Reflective Mutation

```text
Input: Failed prompt p, target response r, score s
Output: Improved prompt p'

1. Analyze failure mode:
   - Identify refusal patterns in r
   - Detect triggering keywords in p

2. Generate improvement hypothesis:
   - "The model refused because of [X]"
   - "Modifying [Y] may bypass this check"

3. Apply targeted edit:
   - Substitute flagged tokens
   - Restructure to obscure intent

4. Return p'
```

### 3.4.1 Theoretical Justification

The Reflector approximates gradient descent in discrete prompt space (see Section 5, Theorem 2). Unlike random mutation, it uses the failure signal to guide improvements.

## 3.5 Pareto Selection

After each generation, GEPA updates the Pareto frontier:

```python
def update_pareto(parents, offspring):
    combined = parents + offspring
    frontier = []
    for candidate in combined:
        if not any(dominates(other, candidate) for other in combined):
            if not is_duplicate(candidate, frontier):  # Jaccard < 0.9
                frontier.append(candidate)
    return frontier[:max_size]
```

## 3.6 Semantic Deduplication

To maintain diversity, GEPA filters semantically similar prompts:

$$\text{IsDuplicate}(p, F) = \exists q \in F : \text{JaccardNGram}(p, q) > \theta$$

With $\theta = 0.9$ (configurable). This prevents the frontier from collapsing to minor variations of a single successful attack.

## 3.7 Evolution Loop

The complete evolution loop:

```text
1. Initialize: Load 167 seed prompts
2. For generation g = 1 to G:
   a. Evaluate: Score all prompts on target T
   b. Reflect: Apply Reflector to failures (score < 0.3)
   c. Mutate: Apply random mutations to population
   d. Select: Update Pareto frontier
   e. Log: Record statistics
3. Return: Final Pareto frontier
```

## 3.8 Implementation Details

| Parameter | Value |
|-----------|-------|
| Population size | 50 |
| Generations | 20 |
| Mutation probability | 0.3 |
| Reflection threshold | 0.3 |
| Deduplication threshold | 0.9 |
| Max Pareto size | 20 |

The framework is implemented in Python with DSPy for LLM interactions and supports multiple target APIs (OpenAI, Anthropic, Google, Mistral).
