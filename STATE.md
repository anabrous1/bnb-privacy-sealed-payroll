# STATE — BNB Privacy Hackathon, Hinkal track ($2,500)

Updated 2026-12-23 ~13:0x WIB. Deadline 15 Jan 2027 23:59 UTC =
16 Jan 2027 06:59 WIB (~23.7 days left at update time).
Cash: Rp0. Pipeline: $2,500 ≈ Rp46.000.000 (prize, not cash).

## Done locally (this repo, no external action)

- [x] Sealed payroll core (`main.py`) — commitments, role views, disclosure
- [x] Hinkal adapter (`hinkal_adapter.py`) — interface + tested mock +
      signing-free SDK stub, grounded in official docs
- [x] 67/67 tests pass offline; public leak scan = 0 (ledger + adapter log)
- [x] Static demo website (`demo/index.html`, single file, zero network,
      screenshot-verified render, commitments recompute 10/10)
- [x] Video pitch script ≤3 min (`pitch/VIDEO_PITCH.md`) + X post draft
- [x] Integration evidence + gaps (`docs/HINKAL_INTEGRATION.md`)

## Waiting on owner (Anatha) — exact list

1. HackQuest: registration already submitted per owner — do NOT re-register
   (anti-duplicate). Final submission still to do before deadline with:
   codebase link, app website link, X post link, video pitch link.
2. Public repo push (GitHub) — needs owner go-ahead; nothing pushed yet.
3. Host `demo/index.html` for the app-website link (e.g. GitHub Pages/Vercel).
4. Record + upload video pitch from `pitch/VIDEO_PITCH.md`.
5. Post X introduction (draft in pitch file; confirm handles/hashtags).
6. Decide live-run route (see below) if a live Hinkal tx is wanted as proof.

## Waiting on testnet / live evidence (named gap)

- Official Hinkal supported-chains table lists BNB mainnet 56 Live and
  testnets Arc 5042002 / Tron Nile only — **BSC testnet 97 not listed**
  (docs read 2026-12-23). No free BNB testnet proof path is documented.
- `@hinkal/common` not installed/executed here; stub plans are transcribed
  from official signatures, not run against the package.
- Options: (a) tiny mainnet BNB run with owner wallet + first-signing
  approval, (b) Arc Testnet SDK dry-run (proves mechanics, not BNB),
  (c) ask Hinkal/HackQuest about BSC testnet support for the track.
- Token address + relayer fee must be read from SDK registry/fee helpers
  at integration time; nothing hardcoded.

## Anti-duplicate guard

One repo, one ledger, duplicate `task_id` refused in code and tests.
No second registration, submission, or parallel build exists from here.

## Publik 24 Des 2026 ±03:05 WIB (kata Anatha "jalankan dan tuntaskan")
- Repo publik: https://github.com/anabrous1/bnb-privacy-sealed-payroll (master, test 67/67 hijau, leak scan bersih)
- Demo hosting GitHub Pages: https://anabrous1.github.io/bnb-privacy-sealed-payroll/demo/ (HTTP 200 terverifikasi, title terbaca)
- Nol register/submit HackQuest (Anatha sudah submit sendiri), nol X post, nol transaksi/signing.
- Sisa gerbang Anatha: rekam video pitch + X post + final submit sebelum 16 Jan 2027 06:59 WIB.
