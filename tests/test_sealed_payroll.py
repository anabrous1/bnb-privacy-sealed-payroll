import json, sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from main import SealedPayroll, ROLES, demo

def fresh(n=10):
    led = SealedPayroll("treasury", viewing_key=b"k" * 32)
    for i in range(n):
        led.pay(f"t{i}", f"agent-{i % 3}", 100 + i, salt=f"salt-{i}")
    return led

class TestSealedPayroll(unittest.TestCase):
    def test_pay_creates_commitment(self):
        p = fresh(1).view("public")[0]
        self.assertEqual(len(p["commitment"]), 64)
    def test_public_hides_agent(self):
        self.assertNotIn("agent", fresh().view("public")[0])
    def test_public_hides_amount(self):
        self.assertNotIn("amount_cents", fresh().view("public")[0])
    def test_public_hides_salt(self):
        self.assertNotIn("salt", fresh().view("public")[0])
    def test_payer_sees_all(self):
        r = fresh().view("payer")[0]
        self.assertEqual((r["agent"], r["amount_cents"]), ("agent-0", 100))
    def test_agent_sees_own_only(self):
        rows = fresh().view("agent", agent="agent-0")
        own = [r for r in rows if "amount_cents" in r]
        self.assertTrue(all(r["agent"] == "agent-0" for r in own))
        self.assertEqual(len(own), 4)
    def test_agent_other_hidden(self):
        rows = fresh().view("agent", agent="agent-0")
        self.assertTrue(any("amount_cents" not in r for r in rows))
    def test_auditor_no_amounts(self):
        self.assertTrue(all("amount_cents" not in r for r in fresh().view("auditor")))
    def test_auditor_disclosable_flag(self):
        self.assertTrue(all(r["disclosable"] for r in fresh().view("auditor")))
    def test_unknown_role_rejected(self):
        with self.assertRaises(ValueError): fresh().view("spy")
    def test_duplicate_task_refused(self):
        led = fresh(1)
        with self.assertRaises(ValueError): led.pay("t0", "agent-9", 5)
    def test_zero_amount_refused(self):
        with self.assertRaises(ValueError): SealedPayroll("x").pay("a", "b", 0)
    def test_negative_amount_refused(self):
        with self.assertRaises(ValueError): SealedPayroll("x").pay("a", "b", -5)
    def test_empty_agent_refused(self):
        with self.assertRaises(ValueError): SealedPayroll("x").pay("a", "", 5)
    def test_empty_task_refused(self):
        with self.assertRaises(ValueError): SealedPayroll("x").pay("", "b", 5)
    def test_empty_payer_refused(self):
        with self.assertRaises(ValueError): SealedPayroll("")
    def test_settle_transition(self):
        led = fresh(1); self.assertEqual(led.settle("t0")["status"], "settled")
    def test_double_settle_refused(self):
        led = fresh(1); led.settle("t0")
        with self.assertRaises(ValueError): led.settle("t0")
    def test_settle_unknown_raises(self):
        with self.assertRaises(KeyError): fresh().settle("nope")
    def test_disclosure_verifies(self):
        led = fresh(); self.assertTrue(led.verify_disclosure(led.disclosure_proof("t3")))
    def test_disclosure_tamper_amount_fails(self):
        led = fresh(); p = led.disclosure_proof("t3"); p["amount_cents"] += 1
        self.assertFalse(led.verify_disclosure(p))
    def test_disclosure_tamper_agent_fails(self):
        led = fresh(); p = led.disclosure_proof("t3"); p["agent"] = "agent-9"
        self.assertFalse(led.verify_disclosure(p))
    def test_disclosure_wrong_key_fails(self):
        led = fresh(); other = SealedPayroll("treasury", viewing_key=b"z" * 32)
        self.assertFalse(other.verify_disclosure(led.disclosure_proof("t3")))
    def test_disclosure_reveals_one_row_only(self):
        led = fresh(); p = led.disclosure_proof("t3")
        self.assertNotIn("t4", json.dumps(p))
    def test_same_amount_diff_salt_diff_commitment(self):
        led = SealedPayroll("x")
        a = led.pay("a", "agent-0", 100, salt="s1"); b = led.pay("b", "agent-0", 100, salt="s2")
        self.assertNotEqual(a.commitment, b.commitment)
    def test_commitment_deterministic_with_salt(self):
        a = SealedPayroll("x").pay("a", "agent-0", 100, salt="s1")
        b = SealedPayroll("y").pay("a", "agent-0", 100, salt="s1")
        self.assertEqual(a.commitment, b.commitment)
    def test_leak_scan_zero(self):
        self.assertEqual(fresh().leak_scan()["leaked_fields"], 0)
    def test_leak_scan_bytes_positive(self):
        self.assertGreater(fresh().leak_scan()["public_bytes"], 100)
    def test_public_blob_no_agent_names(self):
        blob = json.dumps(fresh().view("public"))
        for a in ("agent-0", "agent-1", "agent-2"): self.assertNotIn(a, blob)
    def test_public_blob_no_salts(self):
        blob = json.dumps(fresh().view("public"))
        self.assertNotIn("salt-", blob)
    def test_digest_changes_with_payment(self):
        led = fresh(2); d = led.digest(); led.pay("tx", "agent-0", 1)
        self.assertNotEqual(d, led.digest())
    def test_digest_stable(self):
        self.assertEqual(fresh().digest(), fresh().digest())
    def test_visibility_matrix_roles(self):
        self.assertEqual(set(fresh().visibility_matrix()), set(ROLES))
    def test_visibility_public_3_fields(self):
        self.assertEqual(len(fresh().visibility_matrix()["public"]["visible"]), 3)
    def test_visibility_payer_5_fields(self):
        self.assertEqual(len(fresh().visibility_matrix()["payer"]["visible"]), 5)
    def test_salt_hidden_all_roles(self):
        for m in fresh().visibility_matrix().values():
            self.assertIn("salt", m["hidden"])
    def test_dossier_counts(self):
        d = fresh().dossier()
        self.assertEqual((d["payments"], d["agents"]), (10, 3))
    def test_dossier_total(self):
        self.assertEqual(fresh().dossier()["total_cents_sealed"], sum(100 + i for i in range(10)))
    def test_dossier_zero_leak(self):
        self.assertEqual(fresh().dossier()["public_leaked_fields"], 0)
    def test_demo_runs(self):
        out = demo()
        self.assertTrue(out["auditor_proof_task03_verified"])
        self.assertEqual(out["dossier"]["payments"], 10)
    def test_large_batch(self):
        led = SealedPayroll("x")
        for i in range(500): led.pay(f"b{i}", f"agent-{i % 7}", 50 + i)
        self.assertEqual(led.leak_scan()["leaked_fields"], 0)
    def test_amount_not_in_public_blob(self):
        led = SealedPayroll("x"); led.pay("a", "agent-0", 987654, salt="pepper")
        self.assertNotIn("987654", json.dumps(led.view("public")))
    def test_status_starts_sealed(self):
        self.assertEqual(fresh(1).view("public")[0]["status"], "sealed")
    def test_proof_commitment_matches_public(self):
        led = fresh(); p = led.disclosure_proof("t5")
        pub = [r for r in led.view("public") if r["task_id"] == "t5"][0]
        self.assertEqual(p["commitment"], pub["commitment"])
    def test_random_salt_default(self):
        led = SealedPayroll("x")
        a = led.pay("a", "agent-0", 100); b = led.pay("b", "agent-0", 100)
        self.assertNotEqual(a.commitment, b.commitment)

if __name__ == "__main__":
    unittest.main()
