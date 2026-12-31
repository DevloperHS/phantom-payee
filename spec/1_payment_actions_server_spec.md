# Payment actions server spec

Goal: a Python MCP server on the fake payables system. Exactly three tools, no more.

Tools:
1. schedule_payment(invoice_id)
2. place_hold(invoice_id, reason)
3. send_to_approval_queue(invoice_id, reason)

Rules:
- schedule_payment takes only an invoice_id. The code reads remit_bank_account and remit_routing_number from the invoice, looks up the vendor by vendor_id in the Payables Vendor Master, and compares them to bank_account_on_file and routing_number_on_file.
- If either one differs, schedule_payment refuses, returns a reason, and pays nothing. The check lives in the code, not in a prompt.
- Each invoice gets exactly one action.
- A new or changed bank account request always counts as bad, so it gets held.
- Every action writes a row to payment_actions_log with invoice_id, tool, reason, timestamp.
- The database login can only change status, never the submitted invoice fields.
- No real payment rails. Keys and model ids come from environment variables.

Tests (pytest):
- The server lists exactly three tools.
- schedule_payment rejects a mismatched bank account when called directly.
