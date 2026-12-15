import argparse

from todo import store


def format_item(item):
    box = "[x]" if item["done"] else "[ ]"
    return f"{item['id']:>3} {box} {item['title']}"


def main(argv=None, path=store.DEFAULT_PATH):
    parser = argparse.ArgumentParser(prog="todo")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_add = sub.add_parser("add")
    p_add.add_argument("title")
    sub.add_parser("list")
    p_done = sub.add_parser("done")
    p_done.add_argument("id", type=int)
    args = parser.parse_args(argv)

    if args.cmd == "add":
        item = store.add(args.title, path)
        print(f"added {item['id']}")
    elif args.cmd == "list":
        for item in store.load(path):
            print(format_item(item))
    elif args.cmd == "done":
        store.mark_done(args.id, path)
    return 0
