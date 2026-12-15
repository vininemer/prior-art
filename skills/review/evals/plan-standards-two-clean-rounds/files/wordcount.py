import sys


def count(text):
    return {"lines": len(text.splitlines()), "words": len(text.split()), "chars": len(text)}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    with open(argv[0], encoding="utf-8") as f:
        result = count(f.read())
    print(f"{result['lines']} {result['words']} {result['chars']}")


if __name__ == "__main__":
    main()
