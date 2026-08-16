"""Stage 8 — Rights/Compliance Gate.

Not a technical check -- a recorded human decision. rights_gate.json
is read by scripts/checkRightsGate.js, which npm's "prerender" hook
runs automatically before `npm run render`.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.common import io_utils
from datetime import datetime, timezone


def read_gate(path: str = "rights_gate.json") -> dict:
    if not os.path.exists(path):
        return {"cleared": False, "note": None, "timestamp": None}
    return io_utils.read_json(path)


def clear_gate(note: str, path: str = "rights_gate.json") -> dict:
    if not note or not note.strip():
        raise ValueError("A note explaining the rights decision is required to clear the gate.")

    data = {
        "cleared": True,
        "note": note,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    io_utils.write_json(path, data)
    return data


def main():
    parser = argparse.ArgumentParser(description="Stage 8: rights/compliance gate")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--status", action="store_true", help="Print current gate state")
    group.add_argument("--clear", metavar="NOTE", help="Clear the gate with a note explaining the decision")
    parser.add_argument("--path", default="rights_gate.json")
    args = parser.parse_args()

    if args.status:
        gate = read_gate(args.path)
        print(gate)
    else:
        result = clear_gate(args.clear, args.path)
        print(f"Rights gate cleared at {result['timestamp']}.")
        print(f"Note: {result['note']}")


if __name__ == "__main__":
    main()
