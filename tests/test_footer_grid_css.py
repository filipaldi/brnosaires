import os
import re
import unittest

from tests import REPO_ROOT

COMPONENTS_CSS = os.path.join(REPO_ROOT, "theme", "static", "css", "components.css")

COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
RULE = re.compile(r"([^{}]+)\{([^{}]*)\}")
GRID_COLUMNS = re.compile(
    r"grid-template-columns\s*:\s*repeat\(\s*auto-fit\s*,\s*minmax\(\s*([^,]+?)\s*,")


def rule_body(css, selector):
    for selectors, body in RULE.findall(COMMENT.sub("", css)):
        if selector in [part.strip() for part in selectors.split(",")]:
            return body
    return None


class FooterGridColumnMinimumTest(unittest.TestCase):
    def test_footer_groups_column_minimum_is_size_3xl(self):
        with open(COMPONENTS_CSS, encoding="utf-8") as handle:
            body = rule_body(handle.read(), ".site-footer__groups")
        self.assertIsNotNone(body, ".site-footer__groups rule not found")
        match = GRID_COLUMNS.search(body)
        self.assertIsNotNone(match, "auto-fit minmax grid-template-columns not found")
        self.assertEqual(match.group(1), "var(--size-3xl)")


if __name__ == "__main__":
    unittest.main()
