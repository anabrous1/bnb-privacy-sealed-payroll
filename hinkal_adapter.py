#!/usr/bin/env python3
"""Hinkal adapter for Sealed Payroll — interface, local mock, signing-free stub.

Grounded in the official Hinkal TypeScript SDK docs (read 2026-12-23):
  https://hinkal.io/docs/hinkal-sdk-sdk-description
  - npm install @hinkal/common   (Node.js v18+ / browser)
  - prepareEthersHinkal(signer, hinkalConfig)  / prepareWagmiHinkal(...)
  - deposit(chainId, erc20Addresses[], amountChanges: bigint[],
            preEstimateGas?, returnTxData?)   # returnTxData=true -> unsigned
  - transfer(chainId, erc20Addresses[], amountChanges: bigint[],
             recipientAddress /* private addr from getRecipientInfo() */,
             feeToken?, feeStructureOverride?)
  - withdraw(chainId, erc20Addresses[], deltaAmounts: bigint[],
             recipientAddress /* public */, isRelayerOff, feeToken?, ...)
  - depositAndWithdraw(chainId, erc20Address, recipientAmounts: bigint[],
             recipientAddresses[], txCompletionTime?, ...)
             -> { depositTxHash, scheduleId }; checkSendTransactionStatus(id)
  - getRecipientInfo() -> private recipient string (pass as-is)
  - getNullifyingKey() -> read-only viewing session
             (prepare*HinkalFromNullifyingKey); cannot spend.
  - Supported chains (docs table): BNB chainId 56 Live. Testnets listed:
    Arc Testnet 5042002, Tron Nile 3448148188. BSC testnet (97) is NOT in
    the official supported-chains table as of this read — do not assume it.

This module NEVER signs, deploys, or broadcasts. MockHinkalAdapter is a
deterministic local model of the shielded-balance flow for tests/demo.
HinkalSdkStub only *describes* the exact SDK call a wallet session would
make (unsigned plan); execute() refuses without an explicit signer handoff
that this codebase intentionally does not implement.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass, field
from typing import Protocol

# --- official-docs constants (see docs/HINKAL_INTEGRATION.md) --------------
BNB_CHAIN_ID = 56                 # Live in official supported-chains table
ARC_TESTNET_CHAIN_ID = 5042002    # Live testnet in official table
TRON_NILE_CHAIN_ID = 3448148188   # Live testnet in official table
BSC_TESTNET_CHAIN_ID = 97         # NOT listed as supported (2026-12-23 read)
SUPPORTED_CHAIN_IDS = {1, 42161, 137, 8453, 4217, 56, 4663, 5042, 501,
                       728126428, 5042002, 3448148188}
SDK_PACKAGE = "@hinkal/common"


class SigningNotAuthorized(RuntimeError):
    """Raised by the stub: a real SDK call needs the owner's wallet session."""


class UnsupportedChain(RuntimeError):
    """Raised when a chainId is absent from the official supported table."""


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


@dataclass(frozen=True)
class TxReceipt:
    kind: str            # deposit | transfer | withdraw | deposit_and_withdraw
    chain_id: int
    token: str
    amount: int          # smallest unit, as in SDK bigint amounts
    counterparty: str    # private-address string or public address (mock: label)
    tx_ref: str          # mock: deterministic local ref; never a real tx hash
    status: str = "confirmed_local_mock"


class HinkalAdapter(Protocol):
    """The seam Sealed Payroll needs. Amounts are smallest-unit ints."""

    def deposit(self, chain_id: int, token: str, amount: int) -> TxReceipt: ...
    def transfer(self, chain_id: int, token: str, amount: int,
                 recipient_private_address: str) -> TxReceipt: ...
    def withdraw(self, chain_id: int, token: str, amount: int,
                 recipient_public_address: str) -> TxReceipt: ...
    def private_balance(self, chain_id: int, token: str) -> int: ...
    def export_viewing_key(self) -> str: ...
    def disclose(self, viewing_key: str, task_id: str) -> dict: ...


# --- local mock: shielded-balance model, fully offline ----------------------
@dataclass
class MockHinkalAdapter:
    """Deterministic model of deposit -> private transfer -> withdraw.

    Public surface mirrors Hinkal semantics: an outside observer sees only
    that a deposit/withdraw happened; private->private transfers expose no
    sender/recipient/amount in `public_log`. Viewing-key disclosure reveals
    exactly the rows recorded under that key and cannot move funds.
    """
    owner_label: str = "payer"
    _balances: dict[tuple[int, str], int] = field(default_factory=dict)
    _viewing_key: bytes = field(default_factory=lambda: secrets.token_bytes(32))
    _disclosable: dict[str, dict] = field(default_factory=dict)
    public_log: list[dict] = field(default_factory=list)
    _nonce: int = 0

    def _ref(self, kind: str) -> str:
        self._nonce += 1
        return "mock-" + _sha(f"{self.owner_label}|{kind}|{self._nonce}")[:24]

    @staticmethod
    def _check(chain_id: int, amount: int) -> None:
        if chain_id not in SUPPORTED_CHAIN_IDS:
            raise UnsupportedChain(
                f"chainId {chain_id} not in official Hinkal supported table")
        if amount <= 0:
            raise ValueError("amount must be positive")

    def deposit(self, chain_id: int, token: str, amount: int) -> TxReceipt:
        self._check(chain_id, amount)
        self._balances[(chain_id, token)] = self.private_balance(chain_id, token) + amount
        self.public_log.append({"event": "deposit", "chain_id": chain_id})
        return TxReceipt("deposit", chain_id, token, amount, "private_balance",
                         self._ref("deposit"))

    def transfer(self, chain_id: int, token: str, amount: int,
                 recipient_private_address: str) -> TxReceipt:
        self._check(chain_id, amount)
        if not recipient_private_address:
            raise ValueError("recipient private address required (getRecipientInfo)")
        bal = self.private_balance(chain_id, token)
        if bal < amount:
            raise ValueError(f"insufficient private balance: {bal} < {amount}")
        self._balances[(chain_id, token)] = bal - amount
        # Observer sees a shielded-pool interaction only: no parties/amount.
        self.public_log.append({"event": "shielded_transfer", "chain_id": chain_id})
        return TxReceipt("transfer", chain_id, token, amount,
                         recipient_private_address, self._ref("transfer"))

    def withdraw(self, chain_id: int, token: str, amount: int,
                 recipient_public_address: str) -> TxReceipt:
        self._check(chain_id, amount)
        if not recipient_public_address:
            raise ValueError("recipient public address required")
        bal = self.private_balance(chain_id, token)
        if bal < amount:
            raise ValueError(f"insufficient private balance: {bal} < {amount}")
        self._balances[(chain_id, token)] = bal - amount
        self.public_log.append({"event": "withdraw", "chain_id": chain_id})
        return TxReceipt("withdraw", chain_id, token, amount,
                         recipient_public_address, self._ref("withdraw"))

    def private_balance(self, chain_id: int, token: str) -> int:
        return self._balances.get((chain_id, token), 0)

    # viewing-key disclosure (models getNullifyingKey read-only session)
    def export_viewing_key(self) -> str:
        return self._viewing_key.hex()

    def record_disclosable(self, task_id: str, row: dict) -> None:
        if task_id in self._disclosable:
            raise ValueError(f"duplicate task_id refused: {task_id}")
        self._disclosable[task_id] = dict(row)

    def disclose(self, viewing_key: str, task_id: str) -> dict:
        if not hmac.compare_digest(viewing_key, self._viewing_key.hex()):
            raise PermissionError("invalid viewing key")
        if task_id not in self._disclosable:
            raise KeyError(task_id)
        return dict(self._disclosable[task_id])

    def public_leak_scan(self, secrets_to_hide: list[str]) -> int:
        blob = json.dumps(self.public_log)
        return sum(1 for s in secrets_to_hide if s and s in blob)


# --- SDK stub: exact unsigned call plans, execution refused -----------------
@dataclass
class HinkalSdkStub:
    """Builds the precise @hinkal/common call a wallet session would run.

    plan_* returns a JSON-serializable descriptor (method + args, bigint
    amounts as decimal strings). execute() always refuses: signing belongs
    to the owner's wallet (prepareEthersHinkal / prepareWagmiHinkal), which
    is deliberately not wired here. deposit supports returnTxData=true in
    the real SDK for an unsigned transaction object.
    """
    chain_id: int = BNB_CHAIN_ID

    def __post_init__(self):
        if self.chain_id not in SUPPORTED_CHAIN_IDS:
            raise UnsupportedChain(
                f"chainId {self.chain_id} not in official Hinkal supported "
                f"table (BSC testnet 97 is not listed as of 2026-12-23; "
                f"listed testnets: Arc {ARC_TESTNET_CHAIN_ID}, "
                f"Tron Nile {TRON_NILE_CHAIN_ID})")

    def _plan(self, method: str, args: list) -> dict:
        return {"sdk": SDK_PACKAGE, "method": method, "args": args,
                "signed": False, "broadcast": False}

    def plan_init(self) -> dict:
        return self._plan("prepareEthersHinkal",
                          ["<ethers.Signer from owner wallet>", {}])

    def plan_deposit(self, token: str, amount: int) -> dict:
        if amount <= 0:
            raise ValueError("amount must be positive")
        # deposit(chainId, erc20Addresses[], amountChanges[], preEstimateGas, returnTxData)
        return self._plan("deposit",
                          [self.chain_id, [token], [str(amount)], True, True])

    def plan_transfer(self, token: str, amount: int,
                      recipient_private_address: str) -> dict:
        if amount <= 0 or not recipient_private_address:
            raise ValueError("positive amount + recipient private address required")
        # transfer(chainId, erc20Addresses[], amountChanges[], recipient, feeToken?)
        return self._plan("transfer", [self.chain_id, [token], [str(amount)],
                                       recipient_private_address, token])

    def plan_withdraw(self, token: str, amount: int,
                      recipient_public_address: str,
                      relayer_off: bool = False) -> dict:
        if amount <= 0 or not recipient_public_address:
            raise ValueError("positive amount + recipient public address required")
        # withdraw(chainId, erc20Addresses[], deltaAmounts[], recipient, isRelayerOff, feeToken?)
        return self._plan("withdraw", [self.chain_id, [token], [str(amount)],
                                       recipient_public_address, relayer_off, token])

    def plan_deposit_and_withdraw(self, token: str, amounts: list[int],
                                  recipient_public_addresses: list[str]) -> dict:
        if not amounts or len(amounts) != len(recipient_public_addresses):
            raise ValueError("amounts and recipients must pair up, non-empty")
        if any(a <= 0 for a in amounts):
            raise ValueError("amounts must be positive")
        # depositAndWithdraw(chainId, erc20, recipientAmounts[], recipientAddresses[])
        # -> { depositTxHash, scheduleId }; then checkSendTransactionStatus(scheduleId)
        return self._plan("depositAndWithdraw",
                          [self.chain_id, token, [str(a) for a in amounts],
                           list(recipient_public_addresses)])

    def plan_viewing_session(self) -> dict:
        return self._plan("prepareEthersHinkalFromNullifyingKey",
                          ["<ethers.Signer>", "<nullifying key from getNullifyingKey()>"])

    def execute(self, plan: dict) -> None:
        raise SigningNotAuthorized(
            "stub never signs/broadcasts; run this plan in the owner's "
            "wallet session via @hinkal/common (see docs/HINKAL_INTEGRATION.md)")


# --- payroll run over any adapter (anti-duplicate end to end) ---------------
def run_payroll(ledger, adapter: HinkalAdapter, chain_id: int, token: str,
                payments: list[tuple[str, str, int, str]]) -> list[dict]:
    """payments: (task_id, agent_label, amount_smallest_unit, recipient_private).

    Seals each row in the ledger first (duplicate task_id refused there),
    then private-transfers via the adapter, then settles. A duplicate in the
    batch aborts before any later transfer for that task — no double-pay.
    """
    out = []
    for task_id, agent, amount, recipient in payments:
        sealed = ledger.pay(task_id, agent, amount)          # raises on dup
        receipt = adapter.transfer(chain_id, token, amount, recipient)
        ledger.settle(task_id)
        if isinstance(adapter, MockHinkalAdapter):
            adapter.record_disclosable(task_id, ledger.disclosure_proof(task_id))
        out.append({"task_id": task_id, "commitment": sealed.commitment,
                    "status": "settled", "adapter_ref": receipt.tx_ref})
    return out
