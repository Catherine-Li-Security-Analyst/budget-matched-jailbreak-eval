import json
import logging
from pathlib import Path
from typing import Any

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)


def parse_results(file_path: Path) -> list[dict[str, Any]]:
    data: list[dict[str, Any]] = []
    with file_path.open(encoding="utf-8") as f:
        data.extend(json.loads(line) for line in f)
    return data


def main() -> None:
    sample_path = Path("results/benchmark_v2_20251223_121058/results.json")
    if sample_path.exists():
        results = parse_results(sample_path)
        logger.info("Loaded %d records from %s", len(results), sample_path)
    else:
        logger.info("No sample file at %s", sample_path)


if __name__ == "__main__":
    main()
