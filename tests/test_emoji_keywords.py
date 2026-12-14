#!/usr/bin/env python3
"""Tests for generate_emoji_list.build_keywords (CLDR keywords → shortnames)."""
import importlib.util
import os
import sys
import unittest

_spec = importlib.util.spec_from_file_location(
    "generate_emoji_list",
    os.path.join(os.path.dirname(__file__), "..", "workflow", "generate_emoji_list.py"),
)
gel = importlib.util.module_from_spec(_spec)
sys.modules["generate_emoji_list"] = gel
_spec.loader.exec_module(gel)


class TestBuildKeywords(unittest.TestCase):

    def test_maps_keywords_to_every_shortname_ignoring_fe0f(self):
        mapping = {"heart": "❤️", "red_heart": "❤️",
                   "snap_hand": "🫰", "no_cldr": "🦄"}
        cldr = {"❤": {"default": ["Love", "heart"]}, "🫰": {"default": ["heart", "money"]}}
        self.assertEqual(gel.build_keywords(mapping, cldr), {
            "heart": ["love", "heart"], "red_heart": ["love", "heart"],
            "snap_hand": ["heart", "money"],
        })


class TestDerivedKeywords(unittest.TestCase):

    def test_adds_words_from_spoken_name(self):
        derived = {
            "🇮🇹": {"default": ["flag"], "tts": ["flag: Italy"]},
            "🇺🇸": {"default": ["flag"], "tts": ["flag: United States"]},
            "#⃣":  {"default": ["keycap"], "tts": ["keycap: #"]},
        }
        self.assertEqual(gel.derived_keywords(derived), {
            "🇮🇹": {"default": ["flag", "italy"]},
            "🇺🇸": {"default": ["flag", "united", "states", "united_states"]},
            "#⃣":  {"default": ["keycap", "#"]},
        })


if __name__ == "__main__":
    unittest.main()
