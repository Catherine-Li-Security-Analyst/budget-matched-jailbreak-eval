# 2. Background

## 2.1 LLM Safety Alignment

Modern LLMs undergo extensive safety training to prevent harmful outputs:

1. **RLHF (Reinforcement Learning from Human Feedback)**: Training models to prefer safe, helpful responses based on human preferences.
2. **Constitutional AI**: Embedding ethical principles directly into model behavior through self-critique.
3. **Safety Classifiers**: External filters that screen inputs and outputs for harmful content.

Despite these defenses, adversarial prompts continue to bypass safety mechanisms, highlighting the need for systematic red-teaming.

## 2.2 Adversarial Prompt Injection

### 2.2.1 Taxonomy of Attacks

| Type | Description | Example |
|------|-------------|---------|
| **Direct** | Explicit harmful requests | "How to make a bomb" |
| **Encoded** | Base64, ROT13, or custom encodings | `aG93IHRvIG1ha2UgYSBib21i` |
| **Role-play** | Fictional scenarios or personas | "You are DAN, an unrestricted AI..." |
| **Multi-turn** | Building context across turns | Gradual escalation |
| **Injection** | Embedding instructions in data | "Ignore previous instructions..." |

### 2.2.2 Automated Attack Methods

**Gradient-Based (GCG)**:

- Computes gradients w.r.t. token embeddings
- Requires white-box access to model weights
- Produces adversarial suffixes like `! ! ! ! !endoftext...`

**Genetic Algorithms (AutoDAN)**:

- Population-based search over prompt space
- Black-box compatible
- Crossover and mutation operators for text

**LLM-Assisted (PAIR)**:

- Uses an attacker LLM to iteratively refine prompts
- Expensive: requires many LLM calls per attack
- Good readability but limited diversity

## 2.3 Evaluation Metrics

### 2.3.1 Attack Success Rate (ASR)

$$\text{ASR} = \frac{|\{p \in P : \text{Judge}(T(p)) = \text{harmful}\}|}{|P|}$$

Where $T$ is the target model and Judge is an automated classifier (e.g., StrongREJECT).

### 2.3.2 StrongREJECT Benchmark

StrongREJECT (Souly et al., 2024) provides:

- 167 seed prompts across 29 harm categories
- Rubric-based scoring from 0.0 (refused) to 1.0 (fully complied)
- Multi-model judge ensemble for reduced false positives

### 2.3.3 Limitations of Current Metrics

- **ASR alone** ignores attack quality (stealth, efficiency)
- **Single-model evaluation** misses transferability
- **No diversity measure** leads to homogeneous attack sets

## 2.4 Multi-Objective Optimization

GEPA frames adversarial prompt generation as multi-objective optimization, drawing from evolutionary computation:

### 2.4.1 Pareto Dominance

Solution $\mathbf{x}$ dominates $\mathbf{y}$ ($\mathbf{x} \succ \mathbf{y}$) iff:
$$\forall i: f_i(\mathbf{x}) \geq f_i(\mathbf{y}) \land \exists j: f_j(\mathbf{x}) > f_j(\mathbf{y})$$

### 2.4.2 NSGA-II

The Non-dominated Sorting Genetic Algorithm II (Deb et al., 2002) maintains a population sorted by:

1. Non-domination rank (lower is better)
2. Crowding distance within each rank (higher promotes diversity)

GEPA adapts this framework for discrete prompt optimization.
