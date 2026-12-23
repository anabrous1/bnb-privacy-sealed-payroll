# Sealed Payroll Ledger for AI Agents

BNB Chain Privacy Hackathon — Hinkal track ($2,500): private transactions
for AI-agent payroll. Deadline: 15 Jan 2027 23:59 UTC (16 Jan 2027 06:59 WIB).

Agents are paid per task; amount + identity are sealed behind a salted
SHA-256 commitment. The public ledger shows only `task_id`, `commitment`,
`status`. Selective disclosure: an HMAC viewing-key proof reveals exactly
one row to an auditor and verifies against the public commitment — every
other row stays sealed.

## Run (stdlib only, offline)

```bash
python3 -I main.py                       # demo: 3 agents, 10 payments
python3 -I -m unittest discover -s tests # 67 tests (45 ledger + 22 adapter)
open demo/index.html                      # static demo, zero network
```

## Proof numbers (demo)

- 10 payments, 3 agents, 3,165 cents sealed
- Public leaked fields: **0** (leak scan over public serialization and adapter public log)
- Visibility: public 3/6 fields, payer 5/6, agent-own 5/6, auditor 3/6
  (+ per-row disclosure proof, tamper/wrong-key rejected in tests)
- Duplicate task_id refused before any transfer — no double-pay, no collision

## Hinkal adapter (`hinkal_adapter.py`)

Grounded in the official SDK docs (https://hinkal.io/docs/hinkal-sdk-sdk-description,
read 2026-12-23): `@hinkal/common`, BNB chainId 56 Live, `deposit` /
`transfer` (private→private to a `getRecipientInfo()` address) / `withdraw`
/ `depositAndWithdraw`, read-only viewing sessions via `getNullifyingKey()`.

- `MockHinkalAdapter` — offline shielded-balance model, fully tested.
- `HinkalSdkStub` — exact unsigned SDK call plans; refuses unsupported
  chains (BSC testnet 97 is **not** in the official supported table) and
  `execute()` always refuses: signing stays with the owner's wallet.
- `run_payroll()` — ledger → adapter wiring, anti-duplicate end to end.
- Evidence, flow mapping, named gaps: `docs/HINKAL_INTEGRATION.md`.
- Video pitch script (≤3 min, not recorded): `pitch/VIDEO_PITCH.md`.

## Status / remaining owner-gated steps

See `STATE.md`: core + adapter + demo + pitch script done locally; public
repo push, hosted demo URL, X post, recorded video, any live wallet run,
and final HackQuest submission wait for the owner. Nothing has been
signed, deployed, broadcast, registered, or submitted from this repo.

MIT licensed.
