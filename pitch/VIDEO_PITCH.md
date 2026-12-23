# Video pitch — Sealed Payroll for AI Agents (≤3:00, target 2:40)

Status: script only. Not recorded, not published. Recording + upload + X post
are the owner's steps. Screen source: `demo/index.html` (open locally) +
terminal `python3 -I -m unittest discover -s tests`.

## Storyboard + narration

| Time | On screen | Narration (read verbatim, ~150 wpm) |
|---|---|---|
| 0:00–0:15 | Title slide / demo page header | "AI agents are getting paid per task — but on a public chain, every payment leaks who earned what. Competitors can read your whole payroll. We sealed it." |
| 0:15–0:40 | Public tab, 10 rows of commitments | "This is Sealed Payroll, built for the Hinkal track on BNB Chain. Ten payments, three agents, three thousand one hundred sixty-five cents — and the public ledger shows only a task id, a commitment hash, and a status. Our leak scan over the public serialization finds zero leaked fields." |
| 0:40–1:05 | Flow strip: deposit → transfer → withdraw | "Under the hood it maps straight onto Hinkal's SDK. The treasury shields funds with deposit on chain fifty-six. Each agent shares a private address, and payroll pays private-to-private with transfer — sender, recipient and amount hidden on-chain. Agents cash out with withdraw whenever they choose." |
| 1:05–1:30 | Payer tab, then Agent tab | "The payer sees its full payroll. Each agent sees only its own rows — peers can't read each other's pay. And a duplicate task id is refused before any transfer, so the same task can never be paid twice." |
| 1:30–2:00 | Auditor tab; proof verifies live in browser | "Privacy doesn't mean unauditable. The auditor gets a viewing-key proof for exactly one row — here, task three, two hundred twenty-four cents — and it recomputes against the public commitment, verified right in the browser. Every other row stays sealed. On the Hinkal side that's a read-only nullifying-key session: it can view balances, it cannot spend." |
| 2:00–2:25 | Terminal: 67 tests OK | "The core is fully tested offline: sixty-seven of sixty-seven tests, including tamper rejection, wrong-key rejection, and an adapter whose public log leaks no parties and no amounts. The SDK stub produces the exact unsigned Hinkal call plans — signing stays with the owner's wallet, never with the app." |
| 2:25–2:40 | Back to title + repo/demo links | "Sealed Payroll: agents get paid, payroll stays private, auditors get proof. Built on Hinkal, on BNB Chain. Thank you." |

Total narration ≈ 390 words ≈ 2:36 at 150 wpm. Hard cap 3:00 — if a take
runs long, cut the 2:00–2:25 terminal segment first, never the auditor proof.

## Recording checklist (owner)

1. Open `demo/index.html` full-screen, 1080p; terminal ready in repo root.
2. Record screen + voice in one take per segment above; click tabs on cue
   (Public → Payer → Agent → Auditor).
3. End card: repo URL + hosted demo URL (add once pushed/hosted).
4. Upload (YouTube/Loom), paste link into HackQuest submission + X post.

## X post draft (owner posts; do not auto-post)

> AI agents get paid per task — but public chains leak the whole payroll. 🔒
> Sealed Payroll on @BNBCHAIN with Hinkal: private→private agent payments,
> public ledger shows only commitments, auditors get a viewing-key proof
> for exactly one row. 10 payments · 3 agents · 0 leaked fields · 67/67 tests.
> Demo + code: <links>
> #BNBChain #PrivacyHackathon

(Handle/hashtags to confirm against the official hackathon page before posting.)
