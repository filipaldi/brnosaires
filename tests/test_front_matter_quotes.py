"""The CMS quotes a front-matter value that holds ": ". Pelican keeps the quotes."""
import unittest

from tests import plugin_path  # noqa: F401

from pelican.contents import Article
from pelican.settings import DEFAULT_CONFIG

import front_matter_quotes


def _article(**metadata):
    metadata.setdefault("title", "T")
    settings = dict(DEFAULT_CONFIG)
    return Article("body", metadata=metadata, settings=settings, source_path="x.md")


def _read(**metadata):
    article = _article(**metadata)
    front_matter_quotes._strip(article)
    return article


class Stripping(unittest.TestCase):
    def test_single_quoted_title_reaches_the_template_without_quotes(self):
        article = _read(title="'Brunch milonga: Tango, světlo'")
        self.assertEqual(article.title, "Brunch milonga: Tango, světlo")
        self.assertEqual(article.metadata["title"], "Brunch milonga: Tango, světlo")

    def test_double_quoted_description_reaches_the_template_without_quotes(self):
        article = _read(description='"La Cumparsita: poslední skladba"')
        self.assertEqual(article.description, "La Cumparsita: poslední skladba")

    def test_a_value_without_quotes_stays_unchanged(self):
        article = _read(title="Milonga na Náplavce")
        self.assertEqual(article.title, "Milonga na Náplavce")

    def test_quotes_inside_a_value_stay(self):
        article = _read(title="Hraje 'Cumparsita' dnes")
        self.assertEqual(article.title, "Hraje 'Cumparsita' dnes")

    def test_only_one_matching_pair_goes_away(self):
        article = _read(title="''X: Y''")
        self.assertEqual(article.title, "'X: Y'")

    def test_mismatched_ends_stay(self):
        article = _read(title="'X: Y\"")
        self.assertEqual(article.title, "'X: Y\"")

    def test_a_lone_quote_character_stays(self):
        article = _read(title="'")
        self.assertEqual(article.title, "'")


if __name__ == "__main__":
    unittest.main()
