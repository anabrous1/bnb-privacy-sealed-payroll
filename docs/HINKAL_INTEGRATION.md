# Hinkal integration — evidence, plan, and honest gaps

Read from official sources on 2026-12-23 (WIB). Nothing here was signed,
deployed, or broadcast. No HackQuest registration/submission was touched.

## Official sources

| Claim | Source |
|---|---|
| Track: Hinkal "Private Transactions on BNB Chain", $2,500; examples include payroll, selective disclosure, payments for AI agents; submit codebase + app website + X post + video pitch by 15 Jan 2027 23:59 UTC (= 16 Jan 2027 06:59 WIB) | https://www.bnbchain.org/en/blog/introducing-the-bnb-chain-privacy-hackathon-with-65-000-in-base-prizes |
| TypeScript SDK `@hinkal/common`, Node v18+/browser, `prepareEthersHinkal(signer, config)`, deposit/transfer/withdraw/depositAndWithdraw signatures, `getRecipientInfo`, `getNullifyingKey` read-only viewing sessions, supported-chains table | https://hinkal.io/docs/hinkal-sdk-sdk-description |
| Viewing keys / selective disclosure (full, scoped, org master key), Chainalysis screening at deposit | https://hinkal.io/compliance |
| Mobile SDK private→private transfer semantics (relayer, fee on top) | https://docs.hinkal.io/reference/hinkal-mobile-sdk/ios/guides/transfers/ |

## Proven from docs

- **BNB Chain mainnet (chainId 56) is Live** in the official supported-chains
  table, with the full feature suite (shielding, transfers, withdrawals).
- **BSC testnet (97) is NOT in that table.** Listed testnets: Arc Testnet
  5042002 and Tron Nile 3448148188. A Hinkal blog post also names Sepolia
  11155111, but the SDK docs table does not — treat Sepolia as unverified
  until checked in the installed SDK. Consequence: there is no documented
  free BNB testnet path; a live BNB demo means mainnet + real funds + the
  owner's wallet signature, or a testnet demo on Arc/Tron Nile that does
  not prove the BNB flow.
- Flow mapping for payroll:
  1. Treasury shields funds: `deposit(56, [token], [amount], true, returnTxData)`
     (`returnTxData=true` returns an *unsigned* tx object).
  2. Each agent shares a private address via `getRecipientInfo()`; payroll
     pays private→private: `transfer(56, [token], [amount], recipientInfo, token)`.
     Sender, recipient and amount are hidden on-chain.
  3. Public→public alternative for agents without a private balance:
     `depositAndWithdraw(56, token, amounts[], publicAddresses[])`
     → `{depositTxHash, scheduleId}`, poll `checkSendTransactionStatus`.
  4. Agent cash-out: `withdraw(56, [token], [amount], publicAddress, isRelayerOff, token)`.
  5. Auditor: payer exports `getNullifyingKey()`; auditor opens a read-only
     session (`prepareEthersHinkalFromNullifyingKey`) that can view balances
     and decrypt incoming shielded outputs but **cannot spend** (value-moving
     calls throw). Scoped/per-row disclosure in this repo is the local
     commitment+HMAC proof packet on top of that.
- Fees: relayer fee is charged on top of transfer amount (mobile docs);
  exact BNB fee schedule must be quoted from the SDK at runtime — not
  hardcoded here.

## What this repo implements now

- `hinkal_adapter.py` — `HinkalAdapter` protocol; `MockHinkalAdapter`
  (offline shielded-balance model: deposit/transfer/withdraw, public log
  leak-scanned to 0, viewing-key disclosure of exactly one row);
  `HinkalSdkStub` (exact unsigned `@hinkal/common` call plans for chainId
  56, refuses unsupported chains incl. BSC testnet 97, `execute()` always
  raises `SigningNotAuthorized`); `run_payroll()` wiring ledger→adapter
  with duplicate `task_id` refused before any transfer (no double-pay).
- 67/67 tests pass (`python3 -I -m unittest discover -s tests`):
  45 ledger + 22 adapter. Demo numbers unchanged: 10 payments, 3 agents,
  3,165 cents sealed, 0 public leaked fields.

## Not proven / remaining gaps (named, not papered over)

1. **No live SDK call has been made.** `@hinkal/common` is not installed in
   this repo (Python core, stdlib only); the stub plans are transcribed
   from the docs signatures above, not executed against the package.
2. **No BNB testnet proof exists** in official docs (see above). Options
   needing the owner's decision: (a) tiny mainnet BNB run with owner's
   wallet + explicit first-signing approval, (b) Arc Testnet dry-run to
   prove SDK mechanics only, (c) ask Hinkal/HackQuest whether BSC testnet
   is supported for the track.
3. Token choice for payroll (e.g. USDT on BNB) and its contract address
   must be taken from the SDK's token registry at integration time — no
   address is hardcoded here to avoid a wrong-address send.
4. Relayer fee + gas quote on BNB: read from SDK fee helpers at runtime.
5. Submission artifacts still owner-gated: public repo push, hosted app
   website URL, X post, recorded video pitch, final HackQuest submit.

## Exact integration steps (when owner approves a wallet session)

```bash
npm install @hinkal/common ethers   # Node v18+
```
```ts
import { prepareEthersHinkal } from '@hinkal/common/providers/prepareEthersHinkal';
const hinkal = await prepareEthersHinkal(signer, {});       // owner wallet signs login
await hinkal.deposit(56, [token], [totalPayroll], true, false);
const recipientInfo = /* agent side: */ await agentHinkal.getRecipientInfo();
await hinkal.transfer(56, [token], [amount], recipientInfo, token);
const nullifyingKey = hinkal.getNullifyingKey();            // hand to auditor (sensitive)
```
Each step is a first-signing action: confirm chain/token/amount/recipient
with the owner before broadcasting, simulate first, exact approvals only.
