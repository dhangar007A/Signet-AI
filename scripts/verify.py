"""Offline verifier. Pin the issuer from a trusted registry, not from the file."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.core.proof import inspect_proof


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("--issuer", required=True, help="Trusted coordinator DID")
    args = parser.parse_args()
    try:
        data = json.loads(args.file.read_text(encoding="utf-8"))
    except (ValueError, OSError) as error:
        parser.error(str(error))
    result = inspect_proof(data, args.issuer)
    print(json.dumps(result, indent=2))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
