"""One setting hides and shows the marathon registration (issue #156).

`MARATHON_REGISTRATION` in pelicanconf.py is the switch. These tests build the
site in both states, so they stay green when the switch changes. The build that
matches the current value runs without an override. That build proves that
publishconf.py takes the value from pelicanconf.py.
"""
import os
import re
import unittest

import pelicanconf
from tests import REPO_ROOT, build_site

NAV_SOURCE = os.path.join(REPO_ROOT, "content", "navigation", "marathon.md")

# Two nav copies (rail and phone menu) and one quick-links chip.
LINKS_PER_PAGE = 3
STUDENTS_HTML = "marathon-students/index.html"
STUDENTS_MIRROR = "marathon-students/index.md"
LLMS = "marathon/llms.txt"

# Text in the students page that has a meaning only while the form is linked.
# Each item is on its own line of the page.
STUDENTS_TEXT = (
    "pick the student option in the form",
    "You declare it in the registration form",
    "How to register",
    "select the student / young dancer option",
    "the form handles it",
)

NAV_LABELS = ["Home", "DJs", "Venue", "Gallery", "Schedule", "Travel", "City",
              "Students"]


def registration_url():
    with open(NAV_SOURCE, encoding="utf-8") as handle:
        for line in handle:
            fields = [field.strip() for field in line.split(",")]
            if fields[0] == "Registration":
                return fields[1]
    raise AssertionError("no Registration line in " + NAV_SOURCE)


def build(shown):
    if getattr(pelicanconf, "MARATHON_REGISTRATION", None) is shown:
        return build_site()
    return build_site(("MARATHON_REGISTRATION=" + ("true" if shown else "false"),))


def read_tree(output):
    """Every output file as bytes. The sitemap holds the wall-clock time."""
    tree = {}
    for root, _dirs, files in os.walk(output):
        for name in files:
            full = os.path.join(root, name)
            relative = os.path.relpath(full, output)
            if relative != "sitemap.xml":
                with open(full, "rb") as handle:
                    tree[relative] = handle.read()
    return tree


def lines_of(text):
    stripped = (line.strip() for line in text.splitlines())
    return [line for line in stripped if line]


class MarathonRegistration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.url = registration_url()
        cls.anchor = re.compile(
            r'<a href="' + re.escape(cls.url) + r'"[^>]*>\s*Registration\s*</a>')
        cls.hidden = read_tree(build(False))
        cls.shown = read_tree(build(True))
        # The marathon layout is on each page that has the Students nav chip.
        cls.marathon_pages = sorted(
            path for path, data in cls.shown.items()
            if path.endswith(".html")
            and b'class="aesthetic-chip chip-m">Students</a>' in data)

    def text(self, tree, path):
        return tree[path].decode("utf-8")

    def test_the_setting_is_a_boolean(self):
        self.assertIsInstance(
            getattr(pelicanconf, "MARATHON_REGISTRATION", None), bool)

    def test_hidden_leaves_the_form_url_in_no_output_file(self):
        form_id = self.url.rstrip("/").rsplit("/", 1)[1].encode()
        self.assertEqual(
            [path for path, data in self.hidden.items() if form_id in data], [])

    def test_hidden_leaves_no_registration_chip(self):
        self.assertGreater(len(self.marathon_pages), 8)
        chip = re.compile(r">\s*Registration\s*</a>")
        self.assertEqual(
            [path for path in self.marathon_pages
             if chip.search(self.text(self.hidden, path))], [])

    def test_hidden_leaves_no_instruction_to_use_the_form(self):
        link = re.compile(r">[^<]*regist[^<]*</a>|\[[^\]]*regist[^\]]*\]\(",
                          re.IGNORECASE)
        for path in (STUDENTS_HTML, STUDENTS_MIRROR):
            text = self.text(self.hidden, path)
            for sentence in STUDENTS_TEXT:
                with self.subTest(path=path, sentence=sentence):
                    self.assertFalse(sentence in text)
            with self.subTest(path=path, link="register"):
                self.assertIsNone(link.search(text))

    def test_shown_puts_the_nav_and_quick_links_chips_on_every_page(self):
        for path in self.marathon_pages:
            with self.subTest(path=path):
                anchors = self.anchor.findall(self.text(self.shown, path))
                self.assertEqual(len(anchors), LINKS_PER_PAGE)
                self.assertEqual(
                    sum("quick-links__chip--cta" in a for a in anchors), 1)

    def test_shown_puts_the_link_in_llms_txt(self):
        self.assertTrue(
            f"[Registration]({self.url})" in self.text(self.shown, LLMS))

    def test_shown_puts_the_registration_text_on_the_students_page(self):
        html = self.text(self.shown, STUDENTS_HTML)
        mirror = self.text(self.shown, STUDENTS_MIRROR)
        for sentence in STUDENTS_TEXT:
            with self.subTest(sentence=sentence):
                self.assertTrue(sentence in html)
                self.assertTrue(sentence in mirror)
        for label in ("Register", "main registration"):
            with self.subTest(link=label):
                self.assertTrue(re.search(
                    r'<a href="[^"]*marathon/">' + label + "</a>", html))
                self.assertTrue(f"[{label}](/marathon/)" in mirror)

    def test_the_switch_changes_only_the_registration(self):
        self.assertEqual(set(self.hidden), set(self.shown))
        changed = {path for path in self.shown
                   if self.shown[path] != self.hidden[path]}
        self.assertEqual(
            changed, {*self.marathon_pages, STUDENTS_MIRROR, LLMS})

        for path in sorted(changed):
            with self.subTest(path=path):
                rest = lines_of(self.anchor.sub("", self.text(self.shown, path)))
                for line in lines_of(self.text(self.hidden, path)):
                    self.assertTrue(line in rest, f"only in hidden: {line[:200]}")
                    rest.remove(line)
                if path == LLMS:
                    expected = 1
                elif path in (STUDENTS_HTML, STUDENTS_MIRROR):
                    expected = len(STUDENTS_TEXT)
                else:
                    expected = 0
                self.assertEqual(len(rest), expected, rest)

    def test_the_other_nav_items_keep_their_order_and_links(self):
        nav = re.compile(
            r'<a href="([^"]+)"\s+class="[^"]*aesthetic-chip[^"]*"[^>]*>'
            r"\s*([^<]+?)\s*</a>")
        for path in self.marathon_pages:
            with self.subTest(path=path):
                hidden = nav.findall(self.text(self.hidden, path))
                shown = nav.findall(self.text(self.shown, path))
                self.assertEqual(
                    hidden, [item for item in shown if item[0] != self.url])
                labels = [label for _href, label in hidden if label in NAV_LABELS]
                self.assertEqual(labels[:len(NAV_LABELS)], NAV_LABELS)

    def test_no_marker_reaches_the_output(self):
        marker = re.compile(rb"<!--\s*/?registration\s*-->")
        for state in (self.hidden, self.shown):
            self.assertEqual(
                [path for path, data in state.items() if marker.search(data)], [])


if __name__ == "__main__":
    unittest.main()
