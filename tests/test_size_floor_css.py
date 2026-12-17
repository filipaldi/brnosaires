import re
import unittest
from pathlib import Path

VARIABLES = Path(__file__).resolve().parent.parent / "theme/static/css/variables.css"


def root_size_value():
    css = re.sub(r"/\*.*?\*/", "", VARIABLES.read_text(encoding="utf-8"), flags=re.S)
    root = re.search(r":root\s*\{(.*?)\n\}", css, flags=re.S).group(1)
    declaration = re.search(r"(?:^|;|\s)--size\s*:\s*([^;]+);", root)
    return re.sub(r"\s+", " ", declaration.group(1)).strip()


class SizeFloorTest(unittest.TestCase):
    def test_size_has_a_rem_floor(self):
        self.assertEqual(
            root_size_value(),
            "max(0.051rem, clamp(0.058vw, 0.072rem, 0.18vw))",
        )


if __name__ == "__main__":
    unittest.main()
