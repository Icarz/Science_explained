"""Stage 6 — Visual map schema validator.

visual_map.json content is a hand-authored design decision (per-shot
flat-2D composition notes); this only checks it's complete and well-formed.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.common import io_utils

REQUIRED_KEYS = {"block_id", "frame_ref", "subject", "composition_notes", "elements"}


def validate_visual_map(visual_map_path: str, script_blocks_path: str) -> dict:
    visual_map = io_utils.read_json(visual_map_path)
    blocks = io_utils.read_json(script_blocks_path)

    block_ids = {b["id"] for b in blocks}
    entries_by_id = {e.get("block_id"): e for e in visual_map}
    errors = []

    # entries_by_id silently collapses duplicates, so check the raw list first:
    # a copy-pasted entry is a real authoring mistake the validator must catch.
    block_ids_seen = [e.get("block_id") for e in visual_map]
    duplicates = {bid for bid in block_ids_seen if block_ids_seen.count(bid) > 1}
    if duplicates:
        errors.append(f"Duplicate block_id entries in visual_map.json: {sorted(duplicates, key=str)}")

    missing = block_ids - entries_by_id.keys()
    extra = entries_by_id.keys() - block_ids
    if missing:
        errors.append(f"Missing visual mapping for blocks: {sorted(missing)}")
    if extra:
        errors.append(f"visual_map.json references unknown block ids: {sorted(extra)}")

    for entry in visual_map:
        missing_keys = REQUIRED_KEYS - entry.keys()
        if missing_keys:
            errors.append(f"Entry {entry.get('block_id', '?')} missing keys: {sorted(missing_keys)}")

    return {"ok": len(errors) == 0, "errors": errors}


def main():
    parser = argparse.ArgumentParser(description="Stage 6: validate visual_map.json against script_blocks.json")
    parser.add_argument("--visual-map", default="visual_map.json")
    parser.add_argument("--script-blocks", default="script_blocks.json")
    args = parser.parse_args()

    report = validate_visual_map(args.visual_map, args.script_blocks)
    if report["ok"]:
        print("visual_map.json is valid and covers every block.")
    else:
        for err in report["errors"]:
            print(f"ERROR: {err}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
