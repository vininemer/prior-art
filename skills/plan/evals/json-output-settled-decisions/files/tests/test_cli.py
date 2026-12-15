import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from todo import cli, store


class ListCommand(unittest.TestCase):
    def test_text_output(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "todo.json"
            store.add("buy milk", path)
            store.add("call mom", path)
            store.mark_done(2, path)
            out = io.StringIO()
            with redirect_stdout(out):
                cli.main(["list"], path)
            self.assertEqual(out.getvalue(), "  1 [ ] buy milk\n  2 [x] call mom\n")
