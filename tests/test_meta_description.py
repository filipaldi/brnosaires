"""The meta description a built page serves is the text, not its quoting.

A `description:` with a colon in it has to be quoted for the CMS (#64), and
the Markdown reader keeps that wrapper pair in the value. Printed raw into
`content="…"`, the first quote pair closes the attribute: the browser and
Google read an empty description, on the monthly milonga pages built for
search traffic. The template strips one wrapper pair before it prints.
"""
import glob
import os
import re
import unittest

from tests import REPO_ROOT, build_site


def front_matter_description(path):
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().split("\n")
    if not lines or lines[0].strip() != "---":
        return None
    for line in lines[1:lines.index("---", 1)]:
        if line.startswith("description:"):
            value = line.split(":", 1)[1].strip()
            if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            return value
    return None


def meta_description(page):
    match = re.search(r'<meta name="description" content="([^"]*)"', page)
    return match.group(1) if match else None


class Served(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.output = build_site()

    def test_no_page_serves_an_empty_meta_description(self):
        # An attribute the quote pair closed early: the text sits outside the
        # attribute and the description itself is empty.
        bad = []
        for root, _dirs, files in os.walk(self.output):
            for name in files:
                if name != "index.html":
                    continue
                path = os.path.join(root, name)
                with open(path, encoding="utf-8") as handle:
                    page = handle.read()
                if '<meta name="description" content=""' in page:
                    bad.append(os.path.relpath(path, self.output))
        self.assertEqual(bad, [], f"meta descriptions closed early: {bad[:5]}")

    def test_the_monthly_milonga_pages_serve_their_own_description(self):
        months = sorted(glob.glob(os.path.join(
            REPO_ROOT, "content", "pages", "events", "milongy-brno-*.md")))
        self.assertEqual(len(months), 24, "the monthly pages moved; update the glob")
        bad = []
        for path in months:
            text = front_matter_description(path)
            slug = os.path.splitext(os.path.basename(path))[0].replace(".en", "")
            built = os.path.join(self.output, "en", slug, "index.html") \
                if path.endswith(".en.md") \
                else os.path.join(self.output, slug, "index.html")
            with open(built, encoding="utf-8") as handle:
                served = meta_description(handle.read())
            if served != text:
                bad.append(f"{os.path.relpath(path, REPO_ROOT)}: "
                           f"served {served!r} instead of {text!r}")
        self.assertEqual(bad, [], f"monthly pages with a wrong description: {bad[:5]}")


if __name__ == "__main__":
    unittest.main()
