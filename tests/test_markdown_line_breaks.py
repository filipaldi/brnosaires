"""A single newline in a Markdown paragraph is a line break."""
import os
import unittest

from tests import REPO_ROOT

import markdown
from pelican.settings import read_settings


def _render(text):
    settings = read_settings(os.path.join(REPO_ROOT, "pelicanconf.py"))
    config = settings["MARKDOWN"]
    return markdown.Markdown(
        extensions=list(config["extension_configs"]), **config
    ).convert(text)


class LineBreaks(unittest.TestCase):
    def test_a_single_newline_becomes_a_br_inside_one_paragraph(self):
        html = _render("Prvni veta.\nDruha veta.")
        self.assertRegex(html, r"^<p>Prvni veta\.<br ?/?>\nDruha veta\.</p>$")

    def test_the_default_extensions_still_apply(self):
        html = _render("**tucne**\n\n| a |\n|---|\n| b |")
        self.assertIn("<strong>tucne</strong>", html)
        self.assertIn("<table>", html)


if __name__ == "__main__":
    unittest.main()
