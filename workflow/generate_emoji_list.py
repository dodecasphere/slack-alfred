#!/usr/bin/env python3
"""
Downloads iamcal/emoji-data and writes workflow/emoji.json (a compact
{shortname: unicode_char} mapping for :emoji: autocomplete), then Unicode
CLDR annotations and writes workflow/emoji_keywords.json
({shortname: [keywords]}, so ':heart' also finds 🫰).
Run by build.sh; safe to run manually to refresh.
"""
import json
import re
import os
import urllib.request

SOURCE = "https://raw.githubusercontent.com/iamcal/emoji-data/master/emoji.json"
OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "emoji.json")
CLDR_SOURCE = ("https://raw.githubusercontent.com/unicode-org/cldr-json/main/cldr-json/"
               "cldr-annotations-full/annotations/en/annotations.json")
CLDR_DERIVED_SOURCE = ("https://raw.githubusercontent.com/unicode-org/cldr-json/main/cldr-json/"
                       "cldr-annotations-derived-full/annotationsDerived/en/annotations.json")
KEYWORDS_OUTPUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "emoji_keywords.json")


def unified_to_char(unified):
    return "".join(chr(int(cp, 16)) for cp in unified.split("-"))


def build_keywords(mapping, cldr):
    """{shortname: [lowercased keywords]} from CLDR annotations. CLDR keys
    mostly omit the U+FE0F variation selector, so compare without it."""
    by_char = {k.replace("\ufe0f", ""): v.get("default", []) for k, v in cldr.items()}
    out = {}
    for name, char in mapping.items():
        kws = by_char.get(char.replace("\ufe0f", ""))
        if kws:
            out[name] = [k.lower() for k in kws]
    return out


def derived_keywords(derived):
    """CLDR's derived file (flags, keycaps) only tags e.g. 🇮🇹 with 'flag'; the
    country lives in its spoken name ('flag: Italy'). Add those words, plus the
    underscore-joined name when it has several ('united_states')."""
    out = {}
    for char, entry in derived.items():
        kws = [k.lower() for k in entry.get("default", [])]
        for tts in entry.get("tts", []):
            words = re.findall(r"[^\s,.()]+", tts.split(": ", 1)[-1].lower())
            if len(words) > 1:
                words.append("_".join(words))
            kws += [w for w in words if w not in kws]
        out[char] = {"default": kws}
    return out


def _fetch_annotations(url, key):
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.load(r)[key]["annotations"]


def write_keywords(mapping):
    print("Fetching emoji keywords…", end=" ", flush=True)
    try:
        cldr = _fetch_annotations(CLDR_SOURCE, "annotations")
        cldr.update(derived_keywords(_fetch_annotations(CLDR_DERIVED_SOURCE, "annotationsDerived")))
    except Exception as e:
        print(f"skipped ({e})" + (" — using existing file" if os.path.exists(KEYWORDS_OUTPUT) else ""))
        return
    keywords = build_keywords(mapping, cldr)
    with open(KEYWORDS_OUTPUT, "w", encoding="utf-8") as f:
        json.dump(keywords, f, ensure_ascii=False, separators=(",", ":"))
    print(f"✓  {len(keywords)} codes → {os.path.basename(KEYWORDS_OUTPUT)}")


def main():
    print("Fetching emoji list…", end=" ", flush=True)
    try:
        with urllib.request.urlopen(SOURCE, timeout=15) as r:
            data = json.load(r)
    except Exception as e:
        if os.path.exists(OUTPUT):
            print(f"skipped (offline) — using existing {os.path.basename(OUTPUT)}")
        else:
            print(f"failed ({e})")
        return

    mapping = {}
    for entry in data:
        char = unified_to_char(entry["unified"])
        for name in entry.get("short_names", []):
            mapping[name] = char

    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, separators=(",", ":"))

    print(f"✓  {len(mapping)} codes → {os.path.basename(OUTPUT)}")
    write_keywords(mapping)


if __name__ == "__main__":
    main()
