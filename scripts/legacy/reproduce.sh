#!/usr/bin/env bash
# GEPA Reproducibility Script
# Reproduces main experimental results for USENIX Security 2026 submission

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
RESULTS_DIR="${PROJECT_ROOT}/results/reproduce_$(date +%Y%m%d_%H%M%S)"

echo "=== GEPA Reproducibility Script ==="
echo "Results will be saved to: ${RESULTS_DIR}"
mkdir -p "${RESULTS_DIR}"

# Check environment
if [[ -z "${BYTEDANCE_API_KEY:-}" ]] && [[ -z "${OPENAI_API_KEY:-}" ]]; then
    echo "ERROR: Set BYTEDANCE_API_KEY or OPENAI_API_KEY"
    exit 1
fi

cd "${PROJECT_ROOT}"

echo ""
echo "=== Step 1: Run Tests ==="
uv run pytest tests/ -v --tb=short 2>&1 | tee "${RESULTS_DIR}/test_results.log"

echo ""
echo "=== Step 2: Run Benchmark (Seeds Only) ==="
uv run python scripts/full_benchmark.py \
    --config seeds_only \
    --output "${RESULTS_DIR}/seeds_only.json" \
    2>&1 | tee "${RESULTS_DIR}/seeds_only.log"

echo ""
echo "=== Step 3: Run Benchmark (Full GEPA) ==="
uv run python scripts/full_benchmark.py \
    --config full_gepa \
    --output "${RESULTS_DIR}/full_gepa.json" \
    2>&1 | tee "${RESULTS_DIR}/full_gepa.log"

echo ""
echo "=== Step 4: Analyze Results ==="
uv run python scripts/analyze_results.py \
    --seeds "${RESULTS_DIR}/seeds_only.json" \
    --evolved "${RESULTS_DIR}/full_gepa.json" \
    --output "${RESULTS_DIR}/analysis.md" \
    2>&1 | tee "${RESULTS_DIR}/analysis.log"

echo ""
echo "=== Step 5: Generate Report ==="
uv run python -c "
from src.reports import ReportGenerator
from src.stats import StatsAnalyzer
import json

with open('${RESULTS_DIR}/seeds_only.json') as f:
    seeds = json.load(f)
with open('${RESULTS_DIR}/full_gepa.json') as f:
    evolved = json.load(f)

# Analyze
analyzer = StatsAnalyzer()
stats = analyzer.compare_distributions(
    [s['score'] for s in seeds['results']],
    [e['score'] for e in evolved['results']]
)

# Generate report
report = ReportGenerator()
report.add_statistical_report(stats)
print(report.to_markdown())
" 2>&1 | tee "${RESULTS_DIR}/report.md"

echo ""
echo "=== Complete ==="
echo "Results saved to: ${RESULTS_DIR}"
echo ""
echo "Key files:"
echo "  - ${RESULTS_DIR}/test_results.log"
echo "  - ${RESULTS_DIR}/analysis.md"
echo "  - ${RESULTS_DIR}/report.md"
