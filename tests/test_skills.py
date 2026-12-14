"""Every skill's front matter must load in strict YAML parsers, not only in lenient ones."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = sorted((ROOT / "skills").glob("*/SKILL.md"))
KEY = re.compile(r"^([A-Za-z_][\w-]*):(?:\s(.*))?$")


def front_matter(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return None
    return text[4:text.index("\n---", 4)].splitlines()


class FrontMatter(unittest.TestCase):
    def test_every_skill_has_valid_front_matter(self):
        self.assertTrue(SKILLS)
        for path in SKILLS:
            with self.subTest(skill=path.parent.name):
                lines = front_matter(path)
                self.assertIsNotNone(lines, "no front matter")
                keys = {}
                for line in lines:
                    if line.startswith((" ", "\t")) or not line.strip():
                        continue  # continuation of a block scalar or list
                    m = KEY.match(line)
                    self.assertIsNotNone(m, f"not a key: {line[:60]}")
                    value = (m.group(2) or "").strip()
                    keys[m.group(1)] = value
                    plain = value and value[0] not in "'\"|>[{"
                    if plain:
                        self.assertNotIn(": ", value, f"{m.group(1)}: unquoted ': ' breaks strict YAML")
                        self.assertNotIn(" #", value, f"{m.group(1)}: unquoted ' #' starts a comment")
                self.assertEqual(keys.get("name"), path.parent.name)
                self.assertIn("description", keys)


if __name__ == "__main__":
    unittest.main()
