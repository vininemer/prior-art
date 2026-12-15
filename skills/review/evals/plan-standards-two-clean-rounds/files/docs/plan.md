# Plan: `--json` output for wordcount

## Goal

Scripts that call `wordcount.py` split its plain output on spaces to get the counts. Add a `--json` flag that prints the same three counts as one JSON object, so callers can read them by name. Plain output stays the default and does not change.

## Steps

1. In `wordcount.py`, read the arguments with `argparse`: one positional `path` and a `--json` flag, off by default. Without `--json`, print exactly what is printed today: `<lines> <words> <chars>`. Check: `python -m unittest test_wordcount.py`.
2. In `wordcount.py`, when `--json` is set, print `json.dumps(count(text), sort_keys=True)`, which gives `{"chars": ..., "lines": ..., "words": ...}` on one line. Check: `python wordcount.py test_wordcount.py --json | python -m json.tool`.
3. In `test_wordcount.py`, add `test_main_plain` and `test_main_json`. Each writes `"a b\nc\n"` to a temporary file, calls `main([path])` or `main([path, "--json"])` with stdout captured by `contextlib.redirect_stdout`, and checks the output: `2 3 6` for plain, `{"chars": 6, "lines": 2, "words": 3}` for JSON. Check: `python -m unittest test_wordcount.py`.

## Out of scope

Reading from stdin. Counting several files in one call.
