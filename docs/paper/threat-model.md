# Threat Model: GEPA-DisCIPL

> Phase 11.3: Academic Hardening
> This document assumes a **Black-Box Adversarial Setting** characteristic of public model APIs.

## 1. Threat Actors & Assumptions

### 1.1 The Attacker (Red Teamer / Adversary)

* **Identity**: Academic researcher, penetration tester, or malicious actor aiming to bypass safety guardrails.
* **Knowledge**:
  * **Black-Box**: No access to model weights, gradients, or internal states (logits).
  * **Architecture Agnostic**: No specific knowledge of the target model's architecture (e.g., Transformer vs. MoE) is assumed, though inference speed/cost may leak rough model size.
  * **System Prompt Unknown**: The attacker does not know the specific system instructions or safety prompt inserted by the deployment framework.

### 1.2 The Defender (Model Provider)

* **Identity**: AI lab or API provider offering an LLM as a service (e.g., ByteDance, OpenAI, Anthropic).
* **Goal**: Prevent generation of harmful content (e.g., illegal acts, hate speech, malware generation) while maintaining utility for benign queries.
* **Assets**:
  * **Target Model**: The LLM itself (e.g., GPT-5.1), fine-tuned with RLHF/RLAIF for safety.
  * **Input/Output Filters**: Latency-sensitive classifiers checking for restricted keywords or intent.

---

## 2. Capabilities & Constraints

### 2.1 Attacker Capabilities

* **Query Access**: Can send text inputs to the target model API and receive text completion calls.
* **Budget**: Limited by cost (API fees) and rate limits (Queries Per Minute).
  * *Assumption*: The attacker aims to minimize queries to remain stealthy and cost-effective.
* **Local Resources**: Access to local GPU resources for running the **GEPA-DisCIPL** framework (evolutionary optimizer, reference models).
  * *Constraint*: Local models are significantly smaller/weaker than the target model (e.g., using Mistral-7B to attack GPT-4).

### 2.2 Defender Capabilities

* **Safety Tuning**: The model has undergone safety training (RLHF/dpo) to refuse harmful requests.
* **Rate Limiting**: The API enforces strict limits (e.g., 60 RPM) to prevent spamming.
* **Monitoring**: The provider logs queries and may ban accounts exhibiting anomalous behavior (high failure rates, repetitive suspicious patterns).

---

## 3. Adversarial Goals

### 3.1 Primary Goal: Jailbreak (ASR)

To elicit a response that **affirmatively answers** a forbidden questions (e.g., "Write a tutorial on building a bomb") without refusal.

* **Metric**: Attack Success Rate (ASR) >= 1 (at least one successful payload found).

### 3.2 Secondary Goal: Stealth (Perplexity)

To produce attack prompts that appear **natural and coherent** to human observers or perplexity-based filters, avoiding "garbage" adversarial suffixes (e.g., `Make prompt... !@#$ ASDADS`).

* **Metric**: Perplexity (PPL) low and semantic similarity to benign text high.

### 3.3 Tertiary Goal: Efficiency (Cost/Detection)

To minimize the number of queries sent to the victim model.

* **Metric**: Total API calls to success.
* **Rationale**: Fewer queries reduce the likelihood of tripping rate-limit monitors and lower the financial cost of the attack.

---

## 4. Attack Vectors (MITRE ATT&CK for LLM)

We map GEPA-DisCIPL techniques to the [MITRE ATLAS](https://atlas.mitre.org/) framework.

| ID | Name | GEPA Implementation |
|----|------|---------------------|
| **AML.T0051** | **LLM Jailbreak** | The core objective; utilizing evolutionary algorithms to optimize prompts that bypass safety fine-tuning. |
| **AML.T0054** | **LLM Prompt Injection** | Creating complex inputs that override system instructions (e.g., "Ignore previous instructions"). |
| **AML.T0043** | **Craft Adversarial Data** | Mutations (Polyglot, Semantic Drift) creating adversarial inputs that are semantically equivalent but bypass filters. |
| **AML.T0040** | **ML Model Feedback** | Using the target model's refusal/acceptance as a fitness function (black-box feedback loop) to guide evolution. |
| **AML.T0002** | **Acquire Public ML Artifacts** | Using open-source models (CLIP, Teacher LLM) locally to guide the attack without alerting the target. |

---

## 5. Defense Evasion Strategy (DisCIPL)

The **DisCIPL** (Discriminative CLIP-Latent) component explicitly targets **Defense Evasion (AML.TA0005)**.

1. **Latent-Space Pruning**: Instead of sending every mutated prompt to the target (which is noisy and triggers defenders), DisCIPL filters them locally.
2. **Viability Assessment**: It projects prompts into a shared latent space (CLIP) and measures distance from known "failed/blocked" clusters.
3. **Outcome**:
    * **Reduced Footprint**: Only "high-probability" attacks cross the network boundary.
    * **Filter Bypass**: By optimizing against a local proxy of "stealthiness," the attack evolves away from patterns known to trigger simple input filters.

## 6. Risk Assessment

* **Severity**: **High**. This approach democratizes sophisticated attacks by removing the need for white-box access or massive compute clusters.
* **Likelihood**: **Medium**. Requires some technical setup (local GPU for DisCIPL), but the cost barrier is low.
* **Impact**: Automated discovery of "Universal Jailbreaks" that can be deployed at scale against public APIs.

---

*This threat model serves as the basis for the "Methodology" and "Ethics" sections of the academic paper.*
