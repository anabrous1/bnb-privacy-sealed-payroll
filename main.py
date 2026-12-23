#!/usr/bin/env python3
"""Sealed Payroll Ledger for AI Agents — BNB Privacy Hackathon, Hinkal track.

Private agent payroll: amount + agent identity are sealed behind a salted
SHA-256 commitment. The public ledger row carries only the commitment hash,
task id and status. Selective disclosure: a viewing key (HMAC) lets an
auditor verify a disclosed (agent, amount, salt) tuple against the public
commitment without exposing any other row.

Stdlib only. No network, no chain calls: this is the local proof core that a
Hinkal private-transaction adapter plugs into (see README adapter seam).
"""
import hashlib, hmac, json, secrets, time
from dataclasses import dataclass, field, asdict

ROLES = ("public", "payer", "agent", "auditor")

def _sha(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()

@dataclass
class SealedPayment:
    task_id: str
    commitment: str          # public: sha256(agent|amount|salt)
    status: str = "sealed"   # sealed -> settled -> disclosed
    created_at: float = field(default_factory=time.time)
    # private fields never leave the payer vault / public view
    _agent: str = ""
    _amount: int = 0         # minor units (cents)
    _salt: str = ""

    def public_row(self) -> dict:
        return {"task_id": self.task_id, "commitment": self.commitment,
                "status": self.status, "created_at": round(self.created_at, 3)}

class SealedPayroll:
    def __init__(self, payer: str, viewing_key: bytes | None = None):
        if not payer: raise ValueError("payer required")
        self.payer = payer
        self._viewing_key = viewing_key or secrets.token_bytes(32)
        self._payments: list[SealedPayment] = []
        self._seen_tasks: set[str] = set()

    # --- core flow -------------------------------------------------------
    def pay(self, task_id: str, agent: str, amount_cents: int,
            salt: str | None = None) -> SealedPayment:
        if not task_id or not agent: raise ValueError("task_id and agent required")
        if amount_cents <= 0: raise ValueError("amount must be positive")
        if task_id in self._seen_tasks:
            raise ValueError(f"duplicate task_id refused: {task_id}")
        salt = salt or secrets.token_hex(16)
        commitment = _sha(f"{agent}|{amount_cents}|{salt}")
        p = SealedPayment(task_id, commitment, _agent=agent,
                          _amount=amount_cents, _salt=salt)
        self._payments.append(p); self._seen_tasks.add(task_id)
        return p

    def settle(self, task_id: str) -> dict:
        p = self._find(task_id)
        if p.status != "sealed": raise ValueError(f"cannot settle from {p.status}")
        p.status = "settled"
        return p.public_row()

    def _find(self, task_id: str) -> SealedPayment:
        for p in self._payments:
            if p.task_id == task_id: return p
        raise KeyError(task_id)

    # --- selective disclosure -------------------------------------------
    def disclosure_proof(self, task_id: str) -> dict:
        """Auditor packet: reveals ONE row, HMAC-bound to the viewing key."""
        p = self._find(task_id)
        body = f"{p.task_id}|{p._agent}|{p._amount}|{p._salt}|{p.commitment}"
        tag = hmac.new(self._viewing_key, body.encode(), hashlib.sha256).hexdigest()
        return {"task_id": p.task_id, "agent": p._agent, "amount_cents": p._amount,
                "salt": p._salt, "commitment": p.commitment, "tag": tag}

    def verify_disclosure(self, proof: dict) -> bool:
        body = (f"{proof['task_id']}|{proof['agent']}|{proof['amount_cents']}|"
                f"{proof['salt']}|{proof['commitment']}")
        tag = hmac.new(self._viewing_key, body.encode(), hashlib.sha256).hexdigest()
        recomputed = _sha(f"{proof['agent']}|{proof['amount_cents']}|{proof['salt']}")
        return hmac.compare_digest(tag, proof["tag"]) and \
               hmac.compare_digest(recomputed, proof["commitment"])

    # --- role views: who can see what ------------------------------------
    def view(self, role: str, agent: str | None = None) -> list[dict]:
        if role not in ROLES: raise ValueError(f"unknown role {role}")
        rows = []
        for p in self._payments:
            row = p.public_row()
            if role == "payer":
                row.update(agent=p._agent, amount_cents=p._amount)
            elif role == "agent" and agent == p._agent:
                row.update(agent=p._agent, amount_cents=p._amount)
            elif role == "auditor":
                row.update(disclosable=True)  # amounts only via proof packet
            rows.append(row)
        return rows

    def visibility_matrix(self) -> dict:
        """Counterfactual replay: field visibility per role, counted."""
        fields = ["task_id", "commitment", "status", "agent", "amount_cents", "salt"]
        matrix = {}
        for role in ROLES:
            sample = self.view(role, agent=self._payments[0]._agent if self._payments else None)
            visible = [f for f in fields if sample and f in sample[0]]
            matrix[role] = {"visible": visible, "hidden": [f for f in fields if f not in visible]}
        return matrix

    def leak_scan(self) -> dict:
        """Prove zero private fields in the public serialization."""
        rows = [p.public_row() for p in self._payments]
        blob = json.dumps(rows)
        public_values = {str(v) for r in rows for v in r.values()}
        leaks = []
        for p in self._payments:
            for secret in (p._agent, str(p._amount), p._salt):
                if secret and secret in public_values:
                    leaks.append((p.task_id, secret[:4] + "…"))
        return {"public_bytes": len(blob), "leaked_fields": len(leaks), "leaks": leaks}

    def digest(self) -> str:
        return _sha(json.dumps([p.public_row() for p in self._payments], sort_keys=True))

    def dossier(self) -> dict:
        t0 = time.perf_counter()
        scan = self.leak_scan(); matrix = self.visibility_matrix()
        return {"payments": len(self._payments),
                "agents": len({p._agent for p in self._payments}),
                "total_cents_sealed": sum(p._amount for p in self._payments),
                "public_leaked_fields": scan["leaked_fields"],
                "public_bytes": scan["public_bytes"],
                "ledger_digest": self.digest(),
                "visibility": {r: len(m["visible"]) for r, m in matrix.items()},
                "scan_ms": round((time.perf_counter() - t0) * 1000, 3)}

def demo() -> dict:
    led = SealedPayroll("synmerco-treasury")
    agents = ["agent-ledger", "agent-scout", "agent-scribe"]
    for i in range(10):
        led.pay(f"task-{i+1:02d}", agents[i % 3], 150 + 37 * i)
        led.settle(f"task-{i+1:02d}")
    proof = led.disclosure_proof("task-03")
    out = {"dossier": led.dossier(),
           "public_view": led.view("public")[:3],
           "auditor_proof_task03_verified": led.verify_disclosure(proof),
           "visibility_matrix": led.visibility_matrix()}
    print(json.dumps(out, indent=2))
    return out

if __name__ == "__main__":
    demo()
