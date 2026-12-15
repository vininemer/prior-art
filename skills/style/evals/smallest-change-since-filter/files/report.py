"""Print the invoice total per customer."""
import sys
from collections import defaultdict

from invoices import load, total


def by_customer(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[r["customer"]].append(r)
    return {c: total(rs) for c, rs in sorted(groups.items())}


if __name__ == "__main__":
    for customer, amount in by_customer(load(sys.argv[1])).items():
        print(f"{customer}\t{amount}")
