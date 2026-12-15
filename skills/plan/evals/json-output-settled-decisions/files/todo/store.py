"""Items live in a JSON file next to the user's home: ~/.todo.json."""
import json
from datetime import datetime
from pathlib import Path

DEFAULT_PATH = Path.home() / ".todo.json"


def load(path=DEFAULT_PATH):
    if not Path(path).exists():
        return []
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(items, path=DEFAULT_PATH):
    Path(path).write_text(json.dumps(items, indent=2), encoding="utf-8")


def add(title, path=DEFAULT_PATH):
    items = load(path)
    item = {
        "id": max((i["id"] for i in items), default=0) + 1,
        "title": title,
        "done": False,
        "created": datetime.now().timestamp(),
    }
    items.append(item)
    save(items, path)
    return item


def mark_done(item_id, path=DEFAULT_PATH):
    items = load(path)
    for i in items:
        if i["id"] == item_id:
            i["done"] = True
    save(items, path)
