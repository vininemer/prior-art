# Issue 12: Export orders as CSV

Shop owners want to download their orders as a CSV file from the admin page.

## Acceptance criteria

1. The admin orders page has an "Export CSV" button, visible only to users with the `owner` role.
2. The file has one row per order with: order id, date (ISO 8601, shop time zone), customer email, total in cents.
3. Exports of up to 10,000 rows download right away.
4. Exports over 10,000 rows run in the background and the owner gets an email with a download link that expires after 24 hours.
5. Every export is written to the audit log with the user id and row count.
