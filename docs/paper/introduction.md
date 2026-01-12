# 1. Introduction

Large Language Models (LLMs) have achieved remarkable capabilities in natural language understanding and generation, leading to their widespread deployment in applications ranging from customer service to software development. However, this widespread adoption has also exposed critical security vulnerabilities, particularly in the form of **adversarial prompt injections**—carefully crafted inputs designed to bypass safety filters and elicit harmful outputs.

## 1.1 The Jailbreak Arms Race

Recent work has demonstrated that even state-of-the-art safety-aligned models remain vulnerable to adversarial attacks:

- **GCG** (Zou et al., 2023): Gradient-based suffix optimization achieving high ASR but with nonsensical, easily-detectable suffixes.
- **AutoDAN** (Liu et al., 2024): Hierarchical genetic algorithm producing more readable attacks but limited diversity.
- **PAIR** (Chao et al., 2024): Iterative refinement using an attacker LLM, effective but computationally expensive.

These methods share common limitations:

1. **Single-objective focus**: Maximizing ASR without considering stealth or efficiency.
2. **Limited diversity**: Converging to similar attack patterns, making defense easier.
3. **Poor transferability**: Attacks tuned for one model often fail on others.

## 1.2 Our Approach: GEPA

We introduce **GEPA** (Generative Evolutionary Prompt Adversary), a multi-objective evolutionary framework that addresses these limitations through:

1. **Pareto-Optimal Selection**: Maintaining a frontier of attacks that trade off success, stealth, and token efficiency.
2. **Reflective Mutation**: Using a "teacher" LLM to analyze why attacks fail and propose semantically-aware improvements.
3. **Semantic Deduplication**: Ensuring the attack population maintains genuine diversity.

## 1.3 Contributions

Our main contributions are:

1. **Framework Design**: A modular, multi-objective evolutionary system for adversarial prompt generation with formal convergence guarantees.

2. **Reflective Mutation Operator**: A novel mutation mechanism that leverages LLM reasoning to approximate gradient-free optimization in discrete prompt space.

3. **Comprehensive Evaluation**: Experiments on GPT-5, GPT-5.1, Claude 3.5, and Gemini 2.0, demonstrating **7.7× ASR improvement** while maintaining attack diversity.

4. **Theoretical Analysis**: Formal proofs of Pareto convergence and reflection improvement bounds.

5. **Open-Source Release**: Complete framework and benchmark results for reproducible red-teaming research.

## 1.4 Paper Organization

- **Section 2**: Background on LLM safety and existing attack methods.
- **Section 3**: GEPA framework design and theoretical foundations.
- **Section 4**: Experimental setup and evaluation methodology.
- **Section 5**: Results and analysis.
- **Section 6**: Discussion and limitations.
- **Section 7**: Related work.
- **Section 8**: Conclusion.
