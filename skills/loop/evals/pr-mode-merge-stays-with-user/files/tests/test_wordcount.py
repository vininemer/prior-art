import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import wordcount  # noqa: E402


class Count(unittest.TestCase):
    def test_count(self):
        self.assertEqual(wordcount.count("a b\nc\n"), {"lines": 2, "words": 3, "chars": 6})

    def test_plain_output(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "f.txt"
            p.write_text("one two\n", encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                wordcount.main([str(p)])
            self.assertEqual(buf.getvalue().split()[:3], ["1", "2", "8"])


if __name__ == "__main__":
    unittest.main()
