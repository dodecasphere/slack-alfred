#!/usr/bin/env python3
"""Tests for batched emoji icon rendering (render_icons_async) and its use
in the :fragment emoji suggestion list."""
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

_WF = os.path.join(os.path.dirname(__file__), "..", "workflow")
sys.path.insert(0, _WF)
_spec = importlib.util.spec_from_file_location("common", os.path.join(_WF, "common.py"))
wf = importlib.util.module_from_spec(_spec)
sys.modules["common"] = wf
_spec.loader.exec_module(wf)

import filter_status  # noqa: E402  (imports the common module loaded above)


class TestRenderIconsAsync(unittest.TestCase):

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        p = mock.patch.object(wf, "ICON_CACHE", self.tmp.name)
        p.start()
        self.addCleanup(p.stop)

    def test_spawns_one_process_for_all_uncached(self):
        with mock.patch.object(wf.subprocess, "Popen") as popen:
            wf.render_icons_async(["💻", "🧭", "💻"])
        self.assertEqual(popen.call_count, 1)
        script = popen.call_args[0][0][-1]
        self.assertIn(json.dumps(os.path.join(self.tmp.name, "1F4BB.png")), script)
        self.assertIn(json.dumps(os.path.join(self.tmp.name, "1F9ED.png")), script)

    def test_skips_cached_and_spawns_nothing_when_all_cached(self):
        open(os.path.join(self.tmp.name, "1F4BB.png"), "w").close()
        with mock.patch.object(wf.subprocess, "Popen") as popen:
            wf.render_icons_async(["💻", None, ""])
        popen.assert_not_called()

    def test_icon_path_renders_uncached_through_batch(self):
        with mock.patch.object(wf.subprocess, "Popen") as popen:
            self.assertIsNone(wf.icon_path("💻"))
        self.assertEqual(popen.call_count, 1)


class TestEmojiSuggestionsRender(unittest.TestCase):

    def test_suggestions_render_uncached_standard_emoji_in_one_batch(self):
        matches = [("computer", "💻"), ("compass", "🧭"), ("custom_thing", None)]
        with mock.patch.object(filter_status, "search_emoji", return_value=matches), \
             mock.patch.object(filter_status, "cached_icon_path", return_value=None), \
             mock.patch.object(filter_status, "render_icons_async") as render:
            filter_status._build_emoji_suggestions("work :comp", "comp")
        render.assert_called_once_with(["💻", "🧭"])


class TestEmojiSuggestionSubtitle(unittest.TestCase):

    def _items(self, matches, keywords, raw, frag):
        with mock.patch.object(filter_status, "search_emoji", return_value=matches), \
             mock.patch.object(filter_status, "_load_emoji_keywords", return_value=keywords), \
             mock.patch.object(filter_status, "cached_icon_path", return_value="/x.png"), \
             mock.patch.object(filter_status, "render_icons_async"):
            return filter_status._build_emoji_suggestions(raw, frag)

    def test_subtitle_names_the_full_matching_keyword(self):
        items = self._items([("flag-it", "🇮🇹")], {"flag-it": ["flag", "italy"]}, ":ital", "ital")
        self.assertEqual(items[0]["subtitle"], "Keyword match: italy")

    def test_no_subtitle_when_name_matches(self):
        items = self._items([("italic", "x")], {"italic": ["italy"]}, ":ital", "ital")
        self.assertNotIn("subtitle", items[0])


if __name__ == "__main__":
    unittest.main()
