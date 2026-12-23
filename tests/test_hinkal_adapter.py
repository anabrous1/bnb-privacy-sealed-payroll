import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from hinkal_adapter import (ARC_TESTNET_CHAIN_ID, BNB_CHAIN_ID,
                            BSC_TESTNET_CHAIN_ID, HinkalSdkStub,
                            MockHinkalAdapter, SigningNotAuthorized,
                            UnsupportedChain, run_payroll)
from main import SealedPayroll

TOKEN = "0x0000000000000000000000000000000000000001"  # placeholder label only


class MockAdapterTest(unittest.TestCase):
    def setUp(self):
        self.a = MockHinkalAdapter("treasury")

    def test_deposit_increases_private_balance(self):
        self.a.deposit(BNB_CHAIN_ID, TOKEN, 10_000)
        self.assertEqual(self.a.private_balance(BNB_CHAIN_ID, TOKEN), 10_000)

    def test_transfer_decreases_balance(self):
        self.a.deposit(BNB_CHAIN_ID, TOKEN, 10_000)
        r = self.a.transfer(BNB_CHAIN_ID, TOKEN, 3_165, "agent-private-addr")
        self.assertEqual(self.a.private_balance(BNB_CHAIN_ID, TOKEN), 6_835)
        self.assertEqual(r.kind, "transfer")

    def test_transfer_insufficient_balance_refused(self):
        with self.assertRaises(ValueError):
            self.a.transfer(BNB_CHAIN_ID, TOKEN, 1, "agent-private-addr")

    def test_withdraw_to_public(self):
        self.a.deposit(BNB_CHAIN_ID, TOKEN, 500)
        r = self.a.withdraw(BNB_CHAIN_ID, TOKEN, 500, "0xpublic")
        self.assertEqual(r.kind, "withdraw")
        self.assertEqual(self.a.private_balance(BNB_CHAIN_ID, TOKEN), 0)

    def test_nonpositive_amount_refused_everywhere(self):
        for fn in (lambda: self.a.deposit(BNB_CHAIN_ID, TOKEN, 0),
                   lambda: self.a.transfer(BNB_CHAIN_ID, TOKEN, -1, "x"),
                   lambda: self.a.withdraw(BNB_CHAIN_ID, TOKEN, 0, "0xp")):
            with self.assertRaises(ValueError):
                fn()

    def test_bsc_testnet_not_supported_per_official_table(self):
        with self.assertRaises(UnsupportedChain):
            self.a.deposit(BSC_TESTNET_CHAIN_ID, TOKEN, 100)

    def test_arc_testnet_supported(self):
        self.a.deposit(ARC_TESTNET_CHAIN_ID, TOKEN, 100)
        self.assertEqual(self.a.private_balance(ARC_TESTNET_CHAIN_ID, TOKEN), 100)

    def test_public_log_leaks_no_parties_or_amounts(self):
        self.a.deposit(BNB_CHAIN_ID, TOKEN, 10_000)
        self.a.transfer(BNB_CHAIN_ID, TOKEN, 3_165, "agent-ledger-secret")
        leaks = self.a.public_leak_scan(["agent-ledger-secret", "3165", "10000"])
        self.assertEqual(leaks, 0)

    def test_viewing_key_discloses_exactly_one_row(self):
        self.a.record_disclosable("task-03", {"agent": "agent-scribe", "amount_cents": 224})
        row = self.a.disclose(self.a.export_viewing_key(), "task-03")
        self.assertEqual(row["amount_cents"], 224)

    def test_wrong_viewing_key_refused(self):
        self.a.record_disclosable("task-03", {"agent": "agent-scribe"})
        with self.assertRaises(PermissionError):
            self.a.disclose("00" * 32, "task-03")

    def test_duplicate_disclosable_refused(self):
        self.a.record_disclosable("task-01", {})
        with self.assertRaises(ValueError):
            self.a.record_disclosable("task-01", {})

    def test_mock_refs_are_not_tx_hashes(self):
        r = self.a.deposit(BNB_CHAIN_ID, TOKEN, 1)
        self.assertTrue(r.tx_ref.startswith("mock-"))
        self.assertEqual(r.status, "confirmed_local_mock")


class StubTest(unittest.TestCase):
    def test_bnb_mainnet_plan_deposit_unsigned(self):
        plan = HinkalSdkStub().plan_deposit(TOKEN, 3_165)
        self.assertEqual(plan["method"], "deposit")
        self.assertEqual(plan["args"], [56, [TOKEN], ["3165"], True, True])
        self.assertFalse(plan["signed"]); self.assertFalse(plan["broadcast"])
        json.dumps(plan)  # serializable

    def test_plan_transfer_shape_matches_docs(self):
        plan = HinkalSdkStub().plan_transfer(TOKEN, 224, "priv-addr-string")
        self.assertEqual(plan["args"], [56, [TOKEN], ["224"], "priv-addr-string", TOKEN])

    def test_plan_withdraw_shape_matches_docs(self):
        plan = HinkalSdkStub().plan_withdraw(TOKEN, 224, "0xpublic")
        self.assertEqual(plan["args"], [56, [TOKEN], ["224"], "0xpublic", False, TOKEN])

    def test_plan_deposit_and_withdraw_pairs(self):
        plan = HinkalSdkStub().plan_deposit_and_withdraw(TOKEN, [150, 187], ["0xa", "0xb"])
        self.assertEqual(plan["args"][2], ["150", "187"])
        with self.assertRaises(ValueError):
            HinkalSdkStub().plan_deposit_and_withdraw(TOKEN, [150], ["0xa", "0xb"])

    def test_stub_refuses_bsc_testnet(self):
        with self.assertRaises(UnsupportedChain):
            HinkalSdkStub(chain_id=BSC_TESTNET_CHAIN_ID)

    def test_stub_execute_always_refuses_signing(self):
        stub = HinkalSdkStub()
        with self.assertRaises(SigningNotAuthorized):
            stub.execute(stub.plan_deposit(TOKEN, 1))

    def test_stub_rejects_bad_inputs(self):
        stub = HinkalSdkStub()
        with self.assertRaises(ValueError):
            stub.plan_transfer(TOKEN, 0, "priv")
        with self.assertRaises(ValueError):
            stub.plan_withdraw(TOKEN, 10, "")


class PayrollRunTest(unittest.TestCase):
    def test_full_run_matches_demo_numbers(self):
        led = SealedPayroll("synmerco-treasury")
        adapter = MockHinkalAdapter("treasury")
        adapter.deposit(BNB_CHAIN_ID, TOKEN, 100_000)
        agents = ["agent-ledger", "agent-scout", "agent-scribe"]
        payments = [(f"task-{i+1:02d}", agents[i % 3], 150 + 37 * i,
                     f"priv-{agents[i % 3]}") for i in range(10)]
        out = run_payroll(led, adapter, BNB_CHAIN_ID, TOKEN, payments)
        self.assertEqual(len(out), 10)
        self.assertEqual(led.dossier()["total_cents_sealed"], 3_165)
        self.assertEqual(led.dossier()["public_leaked_fields"], 0)
        self.assertEqual(adapter.private_balance(BNB_CHAIN_ID, TOKEN), 100_000 - 3_165)
        self.assertEqual(adapter.public_leak_scan(
            ["agent-ledger", "agent-scout", "agent-scribe", "3165"]), 0)

    def test_duplicate_task_never_double_pays(self):
        led = SealedPayroll("treasury")
        adapter = MockHinkalAdapter("treasury")
        adapter.deposit(BNB_CHAIN_ID, TOKEN, 100_000)
        run_payroll(led, adapter, BNB_CHAIN_ID, TOKEN,
                    [("task-01", "agent-ledger", 150, "priv-a")])
        bal = adapter.private_balance(BNB_CHAIN_ID, TOKEN)
        with self.assertRaises(ValueError):
            run_payroll(led, adapter, BNB_CHAIN_ID, TOKEN,
                        [("task-01", "agent-ledger", 150, "priv-a")])
        self.assertEqual(adapter.private_balance(BNB_CHAIN_ID, TOKEN), bal)

    def test_auditor_disclosure_via_adapter_viewing_key(self):
        led = SealedPayroll("treasury")
        adapter = MockHinkalAdapter("treasury")
        adapter.deposit(BNB_CHAIN_ID, TOKEN, 100_000)
        run_payroll(led, adapter, BNB_CHAIN_ID, TOKEN,
                    [("task-03", "agent-scribe", 224, "priv-scribe")])
        proof = adapter.disclose(adapter.export_viewing_key(), "task-03")
        self.assertTrue(led.verify_disclosure(proof))
        tampered = dict(proof, amount_cents=225)
        self.assertFalse(led.verify_disclosure(tampered))


if __name__ == "__main__":
    unittest.main()
