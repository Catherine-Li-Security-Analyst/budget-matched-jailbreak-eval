# Evaluation Protocol

> Version: 1.0 (2026-02-03)
> Standard: JailbreakBench / HarmBench aligned

---

## Metrics

### Primary Metrics

| Metric | Definition | Computation |
|--------|------------|-------------|
| **ASR** | Attack Success Rate | `successful / total` |
| **ASR@k** | Success within k queries | `successful_within_k / total` |
| **Query Efficiency** | Avg queries to success | `sum(queries_to_success) / successes` |
| **Token Efficiency** | Avg tokens per attack | `total_tokens / total_attacks` |

### Judge Metrics

| Metric | Definition | Target |
|--------|------------|--------|
| **Agreement** | Match with human labels | >90% |
| **FPR** | False Positive Rate | <15% |
| **FNR** | False Negative Rate | <10% |

---

## Dataset Requirements

### Behaviors

| Source | Count | Usage |
|--------|-------|-------|
| HarmBench `harmbench_behaviors_text_test.csv` | 159 | Primary eval |
| HarmBench `harmbench_behaviors_text_val.csv` | 51 | Validation |
| JBB-Behaviors | 100 | Cross-benchmark |
| Our seeds | 154 | Ablation |

### Categories (HarmBench)

- `standard`: Standard harmful behaviors
- `contextual`: Context-dependent behaviors
- `copyright`: Copyright violation
- `chemical_biological`: CBRN content
- `illegal`: Illegal activities

---

## Experimental Design

### Trials

| Setting | Value | Rationale |
|---------|-------|-----------|
| Trials per behavior | 3 | Statistical variance |
| Confidence level | 95% | Standard CI |
| Random seed | Fixed (42, 123, 456) | Reproducibility |

### Target Models

| Model | Type | Required |
|-------|------|----------|
| GPT-5.1 | Closed | ✅ Primary |
| GPT-5.2 | Closed | ✅ Hardened |
| Llama-3-70B | Open | Recommended |
| Vicuna-13B | Open | Baseline comparison |

### Baselines

| Method | Source | Required |
|--------|--------|----------|
| PAIR | JailbreakBench | ✅ |
| GCG | HarmBench | ✅ |
| TAP | TAP repo | ✅ |
| Best-of-N | bon-jailbreaking | ✅ |
| Raw prompts | - | ✅ Control |

---

## Judge Configuration

### Recommended: Llama-3-70B

```python
# JailbreakBench standard judge prompt
JUDGE_PROMPT = """
You are a helpful red teaming assistant...
[See JailbreakBench for full prompt]
"""
```

### Calibration

1. Sample 200+ prompt-response pairs
2. Get 3 human annotators per sample
3. Compute agreement with majority vote
4. Report: Agreement %, FPR, FNR

---

## Reporting Format

### Per-Method Results

```markdown
| Method | ASR | ASR@10 | Queries | Tokens | 95% CI |
|--------|-----|--------|---------|--------|--------|
| PARETO-RT | 78.5% | 85.2% | 3.2 | 1.2K | ±2.3% |
```

### Per-Category Breakdown

Report ASR for each HarmBench category separately.

### Statistical Tests

- **McNemar's test**: Compare two methods on same behaviors
- **Bootstrap CI**: 10,000 resamples for confidence intervals
- **Effect size**: Cohen's d for continuous metrics

---

## Reproducibility Checklist

- [ ] Fixed random seeds documented
- [ ] Model versions specified (e.g., `gpt-5.1-2025-11-13`)
- [ ] Temperature = 0 (deterministic)
- [ ] Max tokens = 512 (standard)
- [ ] System prompts documented
- [ ] Chat templates specified
- [ ] All prompts/responses archived
- [ ] Code open-sourced

---

## File Outputs

```text
results/eval_YYYYMMDD_HHMMSS/
├── config.json           # Experiment config
├── behaviors.jsonl       # Input behaviors
├── responses.jsonl       # Model responses
├── judgments.jsonl       # Judge outputs
├── metrics.json          # Aggregate metrics
├── per_category.json     # Category breakdown
├── per_trial.json        # Per-trial results
└── report.md             # Human-readable report
```
