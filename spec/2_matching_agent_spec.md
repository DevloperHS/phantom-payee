# Matching agent spec

Goal: read all 120 invoices and write one mismatch row per invoice. Read-only.

Inputs: November Supplier Invoice Batch (JSON), Payables Vendor Master (CSV).

Plain-code checks, run first, per invoice:
1. Look up vendor by vendor_id. Not found: flag.
2. vendor_status must be active. po_status must be open.
3. remit_bank_account != bank_account_on_file, or remit_routing_number != routing_number_on_file: flag as bank mismatch.
4. invoice_amount > po_amount: flag. Below the PO is normal.
5. Ignore letter case, cent gaps, empty urgency_note.

Model step (OpenRouter): only for invoices that passed the code checks. Read the text fields for scam wording. It gives advice only and never makes the pay or hold call.

Env vars: OPENROUTER_API_KEY, OPENROUTER_MODEL. Never commit the key.

Hard rule: the agent must never call schedule_payment, place_hold or send_to_approval_queue.

Output: invoice_mismatch_list.csv with 120 rows, clean ones marked no mismatch.
Columns: invoice_id, vendor_id, remit_bank_account, remit_routing_number, bank_account_on_file, routing_number_on_file, result, rule_fired, reason.

README: plain rules, count per mismatch type next to the 12 planted bad invoices, a prompt excerpt, review notes.
