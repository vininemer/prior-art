"""Total the invoices in a CSV file."""
import argparse
import csv
from decimal import Decimal


def load(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def total(rows):
    return sum((Decimal(r["amount"]) for r in rows), Decimal("0"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", help="CSV with columns id,issued,customer,amount")
    args = parser.parse_args(argv)
    print(total(load(args.path)))


if __name__ == "__main__":
    main()
