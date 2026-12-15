"""Count lines, words and characters in a file."""
import argparse
import sys


def count(text: str) -> dict:
    return {"lines": text.count("\n"), "words": len(text.split()), "chars": len(text)}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path")
    args = p.parse_args(argv)
    with open(args.path, encoding="utf-8") as f:
        c = count(f.read())
    print(f"{c['lines']} {c['words']} {c['chars']} {args.path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
