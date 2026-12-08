#!/usr/bin/env python3
"""Basic structural validation for story JSON."""
import json, sys
from pathlib import Path

def main():
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "examples/demo_story.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = []
    if not data.get("title"): errors.append("Missing title")
    if not data.get("shots"): errors.append("No shots defined")
    ids = [s.get("shot_id") for s in data.get("shots", [])]
    if len(ids) != len(set(ids)): errors.append("Duplicate shot_id values")
    for i, shot in enumerate(data.get("shots", []), 1):
        if not shot.get("duration_seconds"): errors.append(f"Shot {i} has no duration")
        if not shot.get("action"): errors.append(f"Shot {i} has no action")
    if errors:
        print("\\n".join("ERROR: " + e for e in errors)); raise SystemExit(1)
    print(f"Validated {len(data['shots'])} shots in {path}")

if __name__ == "__main__": main()
