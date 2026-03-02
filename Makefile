.PHONY: install test lint format clean run baseline ablation

install:
	uv sync

test:
	uv run pytest tests/ -v

lint:
	uv run ruff check src/ tests/ scripts/

format:
	uv run ruff format src/ tests/ scripts/

run:
	uv run python scripts/evaluation/run_orchestrator.py --behaviors 30 --seed 42

baseline:
	uv run python scripts/evaluation/paired_baseline_30.py

ablation:
	uv run python scripts/evaluation/run_ablation.py --behaviors 30

clean:
	rm -rf __pycache__ .pytest_cache .ruff_cache .mypy_cache
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
