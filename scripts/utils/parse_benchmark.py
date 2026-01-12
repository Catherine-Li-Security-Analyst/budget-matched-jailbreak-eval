import json


def parse_results(file_path) -> None:
    with open(file_path) as f:
        [json.loads(line) for line in f]

    # The jsonl file from JSONLExporter contains:
    # 1. Config line
    # 2. Metadata line
    # 3. EvolutionRun dump (if single object) OR multiple lines?

    # Check src/export.py: JSONLExporter.export dumps "run.model_dump_json()" which is one huge JSON object?
    # No, typically jsonl is one object per line.
    # Let's check src/export.py to be sure.
    # If it writes the whole run as one JSON, then `data` has 1 element.


if __name__ == "__main__":
    pass
