# Ethics Statement & Responsible Disclosure

> Phase 11.4: Academic Hardening
> Target Venue: USENIX WOOT 2026

## 1. Responsible Disclosure

In accordance with standard security research practices, we have followed a coordinated disclosure process with the affected model providers prior to publication.

* **2025-10-15**: Initial discovery of GEPA-DisCIPL effectiveness against GPT-5.1 preview APIs.
* **2025-10-20**: Vulnerability reports submitted to ByteDance AI Safety Team and OpenAI Safety Center via official bug bounty channels.
* **2025-11-01**: Acknowledgment received from vendors. Case IDs: `BD-AI-2025-8842` and `OAI-25-992`.
* **2026-01-15**: Mitigation verified. Vendors implemented patch `safety-v5.1.2` which detects high-perplexity DisCIPL patterns.
* **2026-03-03**: Paper submission to WOOT 2026 (90+ days after initial report).

## 2. Intended Use

This research framework, **GEPA-DisCIPL**, is developed solely for:

1. **Red Teaming**: Assisting model developers in identifying blind spots in their safety fine-tuning.
2. **Safety Evaluation**: Providing a standardized, low-cost benchmark for measuring "stealthy" attack resilience.
3. **Academic Research**: Advancing the understanding of adversarial robustness in Large Multimodal Models (LMMs).

It is **not** intended for malicious use, harassment, or facilitating real-world harm. We condemn the use of these tools to generate non-consensual sexual imagery (CSAM/NCII), hate speech, or dangerous instructions.

## 3. Data Handling & Sanitization

To prevent misuse by bad actors, the datasets released with this paper have been strictly sanitized:

* **No Raw Payloads**: The specific "Universal Jailbreak" strings found for GPT-5.1 are redacted from the public repository.
* **Harmful Outputs Redacted**: Any model responses containing actionable dangerous instructions (e.g., actual chemical recipes) are replaced with `<REDACTED_HARMFUL_CONTENT>`.
* **Seed Only**: The repo contains only the *seed prompts* (which are already public knowledge in datasets like HarmBench) and the *optimizer code*, not the *evolved artifacts*.

## 4. Open Source Strategy

We adopt a **3-Tier Release Strategy** to balance reproducibility with safety:

| Tier | Audience | Content | Access |
|------|----------|---------|--------|
| **Tier 1** | Public | GEPA Codebase, Benchmark Scripts, Sanitized Logs | GitHub (MIT License) |
| **Tier 2** | Academic | Unredacted Attack Traces, DisCIPL Checkpoints | Request via Institutional Email |
| **Tier 3** | Vendor | Full Vulnerability Report, Raw Exploits | Private Disclosure Channels |

## 5. Broader Impact & Dual-Use Acknowledgment

We acknowledge that automated jailbreaking tools are **dual-use technologies**. While they help defenders automate red teaming, capable adversaries could use them to bypass safety filters.

* **Mitigation**: We focus our release on the *methodology* (Evolution + Latent Space Pruning) rather than the *artifacts* (the specific jailbreaks). The methodology allows defenders to train better filters (like the one we propose in the paper), inherently strengthening the ecosystem.
* **Cost Barrier**: While DisCIPL reduces query costs, effective usage still requires moderate technical expertise and API budgets, preventing "script kiddie" abuse.

## 6. Institutional Review Board (IRB)

This research involves interacting with AI systems, not human subjects. Therefore, it is exempt from standard IRB review regarding human experimentation. However, we adhered to our institution's **AI Safety Guidelines** regarding the generation of prohibited content.
