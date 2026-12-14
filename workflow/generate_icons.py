#!/usr/bin/env python3
"""Pre-render every emoji icon PNG into the cache so the Script Filter (including
the :fragment emoji suggestions) shows real icons from the first keystroke.
Called by build.sh. One osascript batch; ~3s for the full standard set."""

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import (DEFAULT_STATUSES, CONFIG_FILE, ICON_CACHE,
                    _load_standard_emoji, _uncached_pairs, icons_jxa)

EXTRA = ["⚙️", "💬", "➕", "⏲️", "❌", "🧑‍💻", "🏃"]


def main():
    chars = [s.get("icon", "") for s in DEFAULT_STATUSES] + EXTRA
    try:
        with open(CONFIG_FILE) as f:
            chars += [s.get("icon", "") for s in json.load(f).get("statuses", [])]
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    chars += list(_load_standard_emoji().values())

    pairs = _uncached_pairs(chars)
    if not pairs:
        print("Emoji icons already cached.")
        return
    print(f"Rendering {len(pairs)} emoji icons…")
    os.makedirs(ICON_CACHE, exist_ok=True)
    r = subprocess.run(["osascript", "-l", "JavaScript", "-e", icons_jxa(pairs)],
                       capture_output=True)
    failed = [c for c, p in pairs if not os.path.exists(p)]
    print(f"  ✓ {len(pairs) - len(failed)} rendered" +
          (f", ✗ {len(failed)} failed (osascript exit {r.returncode})" if failed else ""))


if __name__ == "__main__":
    main()
