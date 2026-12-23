# Automation Workflow — Daily Refund Sweep

1. Export the refund sheet to CSV each morning.
2. Run: `refund-clock-guard refunds.csv --strict` in CI or a scheduled job; a non-zero exit means money is stuck.
3. Send OVERDUE and DUE_SOON drafts to customers (seller approves before sending).
4. Reconcile DUPLICATE_TRX / MISSING_TRX rows against the wallet statement before marking anything completed.
5. Archive the JSON report weekly to track overdue amount trend.
