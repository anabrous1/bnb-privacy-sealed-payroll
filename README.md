# Sealed Payroll Ledger for AI Agents

BNB Chain Privacy Hackathon — Hinkal track ($2,500): private transactions
for AI-agent payroll.

Agents are paid per task; amount + identity are sealed behind a salted
SHA-256 commitment. The public ledger shows only `task_id`, `commitment`,
`status`. Selective disclosure: an HMAC viewing-key proof reveals exactly
one row to an auditor and verifies against the public commitment — every
other row stays sealed.

## Run (stdlib only, offline)

```bash
python3 -I main.py                       # demo: 3 agents, 10 payments
python3 -I -m unittest discover -s tests # 45 tests
```

## Proof numbers (demo)

- 10 payments, 3 agents, 3,165 cents sealed
- Public leaked fields: **0** (leak scan over public serialization)
- Visibility: public 3/6 fields, payer 5/6, agent-own 5/6, auditor 3/6
  (+ per-row disclosure proof, tamper/wrong-key rejected in tests)
- Duplicate task_id refused — no double-pay, no collision

## Hinkal adapter seam

`SealedPayroll.pay()` produces the commitment that a Hinkal private
transfer carries on BNB Chain; `settle()` flips status on confirmation;
`disclosure_proof()` is the auditor packet. Chain wiring is intentionally
behind this seam — the privacy core above is fully tested offline.

MIT licensed.
