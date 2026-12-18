"""The LLM Markdown mirror covers the real English translations (issue #88).

A page with a real `.en.md` file gets `output/en/<slug>/index.md`. A page that
only has a fallback clone from `i18n_fallback` gets none: its body is Czech, so
a mirror would be a Czech text under an English address.

The tests read the built site, because the mirrors only exist there. The
expected count comes from the content folder, so it follows the content.
"""
import glob
import os
import re
import unittest

from tests import REPO_ROOT, build_site

OPT_OUT = re.compile(r"^llm_mirror:\s*(false|no|0)\s*$", re.I | re.M)


def mirrored_translations():
    """Real `.en.md` pages and articles that do not opt out of the mirror.

    The homepage (`index.en.md`) is written as `en/index.md`, one level up,
    so it is not part of the `en/*/index.md` count. `content/navigation` is
    not rendered as pages.
    """
    found = []
    pattern = os.path.join(REPO_ROOT, "content", "**", "*.en.md")
    for path in glob.glob(pattern, recursive=True):
        if os.sep + "navigation" + os.sep in path:
            continue
        if os.path.basename(path) == "index.en.md":
            continue
        with open(path, encoding="utf-8") as fh:
            if OPT_OUT.search(fh.read()):
                continue
        found.append(path)
    return found


class EnglishMirrorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = build_site()

    def test_every_real_translation_has_an_english_mirror(self):
        found = glob.glob(os.path.join(self.out, "en", "*", "index.md"))
        self.assertEqual(len(found), len(mirrored_translations()))

    def test_a_fallback_clone_has_no_mirror(self):
        page = os.path.join(self.out, "en", "8-let-v-adrinele")
        self.assertTrue(os.path.exists(os.path.join(page, "index.html")))
        self.assertFalse(os.path.exists(os.path.join(page, "index.md")))

    def test_english_mirror_carries_the_english_body(self):
        path = os.path.join(self.out, "en", "o-nas", "index.md")
        self.assertTrue(os.path.exists(path))
        with open(path, encoding="utf-8") as fh:
            mirror = fh.read()
        source = os.path.join(REPO_ROOT, "content", "pages", "o-nas.en.md")
        with open(source, encoding="utf-8") as fh:
            raw = fh.read()
        body = raw.split("\n---\n", 1)[-1]
        first_heading = next(line for line in body.splitlines()
                             if line.startswith("# "))
        self.assertIn(first_heading, mirror)
        self.assertRegex(mirror, r'url: "[^"]*/en/o-nas/"')

    def test_czech_mirror_is_unchanged(self):
        path = os.path.join(self.out, "o-nas", "index.md")
        self.assertTrue(os.path.exists(path))


if __name__ == "__main__":
    unittest.main()
