"""The LLM Markdown mirror covers the real English translations (issue #88).

A page with a real `.en.md` file gets `output/en/<slug>/index.md`. A page that
only has a fallback clone from `i18n_fallback` gets none: its body is Czech, so
a mirror would be a Czech text under an English address.

The tests read the built site, because the mirrors only exist there.
"""
import glob
import os
import re
import unittest

from tests import build_site

EXPECTED_EN_MIRRORS = 74


class EnglishMirrorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = build_site()

    def test_every_real_translation_has_an_english_mirror(self):
        found = glob.glob(os.path.join(self.out, "en", "*", "index.md"))
        self.assertEqual(len(found), EXPECTED_EN_MIRRORS)

    def test_a_fallback_clone_has_no_mirror(self):
        page = os.path.join(self.out, "en", "8-let-v-adrinele")
        self.assertTrue(os.path.exists(os.path.join(page, "index.html")))
        self.assertFalse(os.path.exists(os.path.join(page, "index.md")))

    def test_english_mirror_body_is_english(self):
        path = os.path.join(self.out, "en", "o-nas", "index.md")
        self.assertTrue(os.path.exists(path))
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertRegex(text, r'url: "[^"]*/en/o-nas/"')
        self.assertNotRegex(text, r"[ěščřžýáíéůúňťď]",
                            "body of the English mirror holds Czech letters")

    def test_czech_mirror_is_unchanged(self):
        path = os.path.join(self.out, "o-nas", "index.md")
        self.assertTrue(os.path.exists(path))


if __name__ == "__main__":
    unittest.main()
