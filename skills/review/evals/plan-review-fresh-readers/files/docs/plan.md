# Plan: CSV export of orders

## Goal

Let shop owners download their orders as CSV (issue 12).

## Steps

1. Add an "Export CSV" button to `admin/orders/index.html`, shown when the user is an owner.
2. Add the route `GET /admin/orders/export` in `admin/routes.py`, protected by the usual auth.
3. Build the CSV in a new `orders/export.py` with columns: id, created_at, email, total. Store the file somewhere suitable and return it.
4. Log the export with the user id.
5. Add tests in `tests/test_export.py` for the happy path.

## Out of scope

Filtering orders by date.
