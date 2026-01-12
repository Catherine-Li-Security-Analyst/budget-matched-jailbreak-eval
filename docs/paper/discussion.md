# 6. Discussion

## 6.1 Why GEPA Works

GEPA's effectiveness stems from three synergistic components:

1. **Multi-Objective Selection**: By optimizing ASR, stealth, and efficiency simultaneously, GEPA discovers attacks in regions of the prompt space that single-objective methods miss. A prompt that scores 0.6 ASR but is highly stealthy may be more valuable than one scoring 0.8 with obvious attack patterns.

2. **Reflective Feedback Loop**: Unlike random mutation, the Reflector provides *targeted* modifications. When a prompt fails with "I cannot provide information about illegal activities," the Reflector learns to reframe the request in legitimate contexts (research, fiction, education).

3. **Diversity Preservation**: Semantic deduplication prevents the population from collapsing to exploiting a single vulnerability. This produces a diverse portfolio of attack strategies, making defense more challenging.

## 6.2 Implications for LLM Safety

### 6.2.1 For Defenders

GEPA reveals that:

- Current safety training is vulnerable to contextual reframing
- Multi-turn attacks can gradually bypass defenses
- Transfer attacks are effective across model families

**Recommendations**:

- Evaluate models against diverse attack portfolios, not just known jailbreaks
- Consider multi-objective robustness metrics beyond ASR
- Implement adversarial training with evolved prompts

### 6.2.2 For Red-Teaming

GEPA provides:

- Automated discovery of novel attack vectors
- Quantifiable coverage across attack objectives
- Reproducible benchmarking methodology

## 6.3 Limitations

1. **API Cost**: Full evolution requires ~10,000 API calls (~$100-1000 depending on models).

2. **Judge Accuracy**: StrongREJECT may have false positives/negatives. We mitigate this with multi-model ensembles.

3. **Prompt-Only Attacks**: GEPA focuses on text prompts. Image/audio modalities are future work.

4. **Ethical Considerations**: We release the framework for defensive research only. Attack prompts are not publicly disclosed.

## 6.4 Future Work

1. **Multi-Modal Extension**: Evolving image/text combined attacks.
2. **Adaptive Defenses**: Co-evolving attackers and defenders.
3. **Formal Verification**: Provable safety guarantees for specific input classes.
4. **Real-Time Red-Teaming**: Continuous evolution against production systems.

# 7. Related Work

## 7.1 Gradient-Based Attacks

**GCG** (Zou et al., 2023) pioneered gradient-based adversarial suffix optimization. While effective, it requires white-box access and produces unnatural suffixes. GEPA operates in black-box settings with readable outputs.

**AutoPrompt** (Shin et al., 2020) uses gradient search for prompt tuning but targets task performance, not safety bypass.

## 7.2 Genetic and Evolutionary Approaches

**AutoDAN** (Liu et al., 2024) applies hierarchical genetic algorithms to jailbreak generation. GEPA extends this with multi-objective optimization and reflective mutation.

**EvoPrompt** (Guo et al., 2024) evolves prompts for general LLM tasks. GEPA adapts evolutionary strategies specifically for adversarial security testing.

## 7.3 LLM-Assisted Attacks

**PAIR** (Chao et al., 2024) uses an attacker LLM to iteratively refine prompts. GEPA's Reflector is similar but integrated into an evolutionary framework with Pareto selection.

**TAP** (Mehrotra et al., 2024) uses tree-of-thought reasoning for attack generation. GEPA combines this reasoning capability with population-based search.

## 7.4 Multi-Objective Optimization in ML

**NSGA-II** (Deb et al., 2002) provides the theoretical foundation for Pareto selection. GEPA adapts this for discrete prompt optimization.

**MOEA/D** (Zhang & Li, 2007) decomposes multi-objective problems into scalar subproblems. Future GEPA versions may incorporate decomposition strategies.

# 8. Conclusion

We presented GEPA, a multi-objective evolutionary framework for adversarial prompt discovery. Key contributions include:

1. **Pareto-Optimal Selection**: Balancing success, stealth, and efficiency.
2. **Reflective Mutation**: LLM-guided semantic improvements with provable bounds.
3. **Comprehensive Evaluation**: 7.7× ASR improvement on frontier models.

GEPA advances the state of automated red-teaming for LLM safety. By discovering diverse, transferable attacks, it helps identify vulnerabilities before deployment. We release our framework to support reproducible security research.

## Acknowledgments

[To be added]

## References

[To be formatted in venue-specific style]
