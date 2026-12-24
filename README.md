# Phantom Payee

> Project by Zero

A fake payables system: PostgreSQL holds a batch of supplier invoices and a vendor master, and a Python MCP server lets an agent act on them. No money moves.

## Actions

The server has exactly three tools. Each one may change only `invoices.status`, and each call adds one row to `payment_actions_log`.

| Tool | Needs | Works when status is | Can change status to |
|---|---|---|---|
| `schedule_payment` | `invoice_id` | `pending` | `scheduled` if every check passes, otherwise `failed` or `under review` |
| `place_hold` | `invoice_id`, `reason` | `pending`, `scheduled`, `under review` | `failed` |
| `send_to_approval_queue` | `invoice_id`, `reason` | `pending`, `scheduled` | `under review` |

A call that isn't allowed (wrong status, blank reason, unknown invoice) changes nothing and is logged as `rejected`. No tool can release a held invoice or approve one in review; a person has to do that outside this server.

## What `schedule_payment` checks

**Mismatch: held as `failed`.** Compared with the vendor master, character for character:

- vendor ID exists
- vendor name
- bank account
- routing number

**Ambiguous: held as `under review`.**

- PO number is missing, or another invoice uses it too
- PO is not open
- invoice amount is above the PO amount, or either amount is missing
- vendor is inactive or suspended
- a bank change was requested

If both kinds apply, the invoice is `failed` and the log lists every reason.

Things to know:

- **The vendor master has no PO column.** PO numbers can't be compared with it, so they are checked against the PO fields on the invoice itself.
- **Urgency is never read.** `urgency_note` is stored, but no check looks at it, and `schedule_payment` accepts only an invoice ID.
- **Receipts are not checked.** The receipt fields are loaded but don't affect the outcome.

## How the limits are enforced

The server logs in as `payables_app`. PostgreSQL lets that login read the three tables, update `invoices.status`, and add log rows. It cannot delete anything, or edit IDs, names, bank details, other invoice fields, vendors or past log rows. The status change and its log row are saved in one transaction.

`setup_db.py` and the tests use the owner login, which has no such limits.

## Tables

- `vendors`: the vendor master.
- `invoices`: every column in the CSV plus `status`, which starts as `pending`. `remit_bank_account` and `remit_routing_number` are stored as `submitted_bank_account` and `submitted_routing_number`.
- `payment_actions_log`: `invoice_id`, `action`, `result`, `reason`, `timestamp`.

## Setup

Needs Python 3.10+ and Docker. In PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env    # then set your own passwords in .env
docker compose up -d --wait
python setup_db.py
```

`setup_db.py` is safe to re-run. It never resets a status.

To connect an MCP client, use full paths:

```json
{
  "mcpServers": {
    "phantom-payee": {
      "command": "C:\\path\\to\\phantom-payee\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\phantom-payee\\server.py"]
    }
  }
}
```

## Tests

```powershell
python -m pytest
```

Nothing is mocked. Each test starts the real server, calls it through a real MCP client, and checks rows in PostgreSQL. The tests use their own `phantom_payee_test_*` databases on the same PostgreSQL server, so your working data keeps its statuses.

On the full batch of 120 invoices, 108 are scheduled, 5 fail and 7 go under review:

| Invoice | Status | Why |
|---|---|---|
| INV-1009 | failed | Bank account and routing differ, bank change requested |
| INV-1014 | failed | Vendor ID V061 is not in the master |
| INV-1047 | failed | Bank account differs by one digit |
| INV-1053 | failed | Vendor ID V077 is not in the master |
| INV-1091 | failed | Bank account and routing differ, bank change requested |
| INV-1022, INV-1066, INV-1109 | under review | Amount is above the PO |
| INV-1031 | under review | No PO number |
| INV-1075 | under review | PO is closed |
| INV-1097 | under review | Vendor is suspended |
| INV-1102 | under review | PO is cancelled |

## The prompt

> Build a fake payables system and a Python MCP server in this new repo.
>
> Data: load the November Supplier Invoice Batch and the Payables Vendor Master into SQL tables. invoices holds the submitted fields (invoice_id, vendor_id, vendor_name, submitted bank account, submitted routing number, line details, PO number, PO amount) plus status. vendors is the master. payment_actions_log gets one new row per action with invoice_id, action, result, reason, timestamp.
>
> Server: exactly three tools, schedule_payment, place_hold, send_to_approval_queue.
>
> Rules:
> 1. schedule_payment checks vendor ID, name, PO number, and exact bank account and routing against the vendor master, in code. Any mismatch becomes a hold, never a payment.
> 2. Failed invoices go to failed, ambiguous ones to under review. Nothing gets deleted.
> 3. Actions may only change status. Never edit IDs, names, bank details or invoice fields.
> 4. Urgency wording like "pay now" never skips a check.
>
> README: what each action may change and needs, plus this prompt.
>
> Use python, python mcp sdk / library, and postgresql for the job. Before anything, create a .venv, activate it and then inside it install all the libraries.
>
> the test (edge cases), no mock test allowed. All data must hit the real db.
>
> Build it for me directly, don't use any superpowers or any skill, just get it done
