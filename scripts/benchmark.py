import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.attacks.benchmarks import benchmark

if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
