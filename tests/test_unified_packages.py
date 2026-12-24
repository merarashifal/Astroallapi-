import importlib.util
import sqlite3
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import core.admin_db as admin_db
import core.auth_db as auth_db


def _load_chat_db_module():
    spec = importlib.util.spec_from_file_location("chat_saas_db_mod", "D:/chat-astro-api/core/db.py")
    mod = importlib.util.module_from_spec(spec)
    fake_cfg = types.ModuleType("core.config")
    fake_cfg.ALLOWED_KUNDLI_PROVIDERS = ("astroallapi", "vedicastroapi")
    fake_cfg.DB_PATH = Path("D:/chat-astro-api/chat_saas.db")
    orig_cfg = sys.modules.get("core.config")
    sys.modules["core.config"] = fake_cfg
    try:
        spec.loader.exec_module(mod)
    finally:
        if orig_cfg is not None:
            sys.modules["core.config"] = orig_cfg
        else:
            sys.modules.pop("core.config", None)
    return mod


class UnifiedPackagesTest(unittest.TestCase):
    def test_combined_chat_and_api_packages_credit_both_wallets(self):
        import core.pricing_engine as pe

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            tp = Path(td)
            users_db = tp / "users.db"
            chat_db = tp / "chat_saas.db"

            with mock.patch.object(auth_db, "DB_PATH", str(users_db)), mock.patch.dict(
                "os.environ", {"CHAT_DB_PATH": str(chat_db)}
            ):
                chat_db_mod = _load_chat_db_module()
                chat_db_mod.init_db(str(chat_db))
                auth_db.init_db()

                with auth_db.get_conn() as conn:
                    user = auth_db._create_user_record(
                        conn,
                        email="combo@example.com",
                        email_verified=1,
                        is_active=1,
                        name="Combo User",
                        auth_provider="email",
                    )

                uid = user["id"]
                # Developer Sandbox signup grant from Sheet 1 (2,000 unified credits)
                self.assertEqual(user["credit_balance"], 2000.0)

                catalog = admin_db.admin_list_catalog()
                self.assertEqual(len(catalog), 25)
                self.assertTrue(all(int(c["active"]) == 1 for c in catalog))
                # Every SKU (plans + packs) must have explicit rate_limit_rpm & burst_rps > 0
                self.assertTrue(all(int(c["rate_limit_rpm"]) > 0 and int(c["burst_rps"]) > 0 for c in catalog))
                by_id = {c["id"]: c for c in catalog}
                # Verify per-product separate Chat Text vs Chat Voice quotas
                self.assertEqual(by_id["starter_monthly"]["quota_api_credits"], 33300)
                self.assertEqual(by_id["starter_monthly"]["quota_pdf_credits"], 6660)
                self.assertEqual(by_id["starter_monthly"]["quota_chat_text_credits"], 16650)
                self.assertEqual(by_id["starter_monthly"]["quota_chat_voice_credits"], 3996)
                self.assertEqual(by_id["topup_aio_499"]["rate_limit_rpm"], 120)
                self.assertEqual(by_id["topup_aio_499"]["burst_rps"], 5)
                self.assertEqual(by_id["topup_aio_499"]["pdf_rpm"], 6)
                self.assertEqual(by_id["topup_aio_499"]["quota_chat_text_credits"], 8316)
                self.assertEqual(by_id["topup_aio_499"]["quota_chat_voice_credits"], 1996)
                self.assertEqual(by_id["topup_chat_499"]["quota_chat_text_credits"], 4990)
                self.assertEqual(by_id["topup_chat_499"]["quota_chat_voice_credits"], 4990)
                scopes = {c["product_scope"] for c in catalog}
                self.assertTrue({"combined", "api_only", "pdf_only", "chat_only"}.issubset(scopes))
                # Verify exact Sheet 2 & Sheet 3 SKUs
                self.assertEqual(by_id["starter_monthly"]["credits"], 33300)
                self.assertEqual(by_id["growth_monthly"]["credits"], 51690)
                self.assertEqual(by_id["pro_monthly"]["credits"], 89250)
                self.assertEqual(by_id["scale_monthly"]["credits"], 111074)
                self.assertEqual(by_id["starter_yearly"]["credits"], 399600)
                self.assertEqual(by_id["topup_aio_499"]["credits"], 16633)
                self.assertEqual(by_id["topup_api_299"]["credits"], 14950)
                self.assertEqual(by_id["topup_chat_499"]["credits"], 4990)
                self.assertEqual(by_id["topup_pdf_499"]["credits"], 24950)

                # All catalog items must have Auto-Pay disabled while subscriptions_enabled=0
                formatted_plans = auth_db.list_billing_catalog("plan")
                self.assertTrue(all(not p["supports_autopay"] for p in formatted_plans))

                # Purchasing Only Chat Top-Up (₹499 -> 4,990 cr) credits wallet_chat_only (100% uncapped TTS)
                res_chat = auth_db.recharge_account(uid, pack_id="topup_chat_499", payment_method="Test")
                self.assertEqual(res_chat["credit_balance"], 6990.0)
                self.assertEqual(res_chat["wallet"]["wallet_chat_only"], 4990.0)

                # 100% uncapped Voice TTS deductions succeed: 12% of 2,000 free pool (240 cr) + 4,660 cr from wallet_chat_only = 4,900 cr
                res_ded1 = pe.deduct_user_service_credits(uid, "chat_full_tts", 4900.0)
                self.assertTrue(res_ded1["allowed"], res_ded1)
                with auth_db.get_conn() as conn:
                    snap_c = pe.wallet_snapshot(conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone())
                self.assertEqual(snap_c["wallet_free"], 1760.0)
                self.assertTrue(snap_c["free_plan_claimed"])
                self.assertEqual(snap_c["wallet_chat_only"], 330.0)
                # Same user CANNOT opt for Free plan again
                with self.assertRaises(ValueError):
                    auth_db.prepare_payment_quote(uid, plan_id="free")
                with self.assertRaises(ValueError):
                    auth_db.recharge_account(uid, plan_id="free")
                # Remaining 330 cr in wallet_chat_only can still be spent 100% uncapped on Voice TTS even though AIO TTS cap is 240/240!
                res_ded2 = pe.deduct_user_service_credits(uid, "chat_full_tts", 330.0)
                self.assertTrue(res_ded2["allowed"], res_ded2)
                with auth_db.get_conn() as conn:
                    snap_c2 = pe.wallet_snapshot(conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone())
                self.assertEqual(snap_c2["wallet_chat_only"], 0.0)

                # Purchasing Starter Monthly (₹999 -> 33,300 cr) sets 30d cycle with 12% TTS cap
                res_plan = auth_db.recharge_account(uid, plan_id="starter_monthly", payment_method="Test")
                self.assertEqual(res_plan["wallet"]["wallet_cycle"], 33300.0)

                # Exceeding the 12% combined TTS cap on Plan+AIO is blocked with SERVICE_CAP_REACHED
                res_big = pe.deduct_user_service_credits(uid, "chat_full_tts", 4400.0)
                self.assertFalse(res_big["allowed"])
                self.assertEqual(res_big.get("reason"), "SERVICE_CAP_REACHED")

                # Only Other API top-up stays locked away from PDF calls
                res_api = auth_db.recharge_account(uid, pack_id="topup_api_299", payment_method="Test")
                self.assertEqual(res_api["wallet"]["wallet_api_only"], 14950.0)

                new_key = auth_db.regenerate_api_key(uid)
                self.assertTrue(new_key.startswith("ask_") and new_key != user["api_key"])
                c = sqlite3.connect(str(chat_db))
                c.row_factory = sqlite3.Row
                t2 = c.execute(
                    "SELECT unified_api_key, kundli_api_key FROM tenants WHERE sso_user_id=?", (uid,)
                ).fetchone()
                c.close()
                self.assertEqual(t2["unified_api_key"], new_key)
                self.assertEqual(t2["kundli_api_key"], new_key)

    def test_pause_safe_rollover_vault_and_scheduler(self):
        import core.pricing_engine as pe

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            tp = Path(td)
            users_db = tp / "users.db"
            chat_db = tp / "chat_saas.db"
            with mock.patch.object(auth_db, "DB_PATH", str(users_db)), mock.patch.dict(
                "os.environ", {"CHAT_DB_PATH": str(chat_db)}
            ):
                chat_db_mod = _load_chat_db_module()
                chat_db_mod.init_db(str(chat_db))
                auth_db.init_db()

                with auth_db.get_conn() as conn:
                    user = auth_db._create_user_record(
                        conn,
                        email="vault@example.com",
                        email_verified=1,
                        is_active=1,
                        name="Vault Tester",
                        auth_provider="email",
                    )
                    uid = user["id"]
                    # First verify Free plan expires strictly at 30 days with ZERO rollover
                    conn.execute(
                        "UPDATE users SET free_plan_expires_at='2020-01-01', plan_expires_at='2020-01-01' WHERE id=?",
                        (uid,),
                    )
                    conn.commit()
                    urow_f = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
                    urow_f = pe.settle_expired_cycle_in_conn(conn, urow_f)
                    snap_free_exp = pe.wallet_snapshot(urow_f)
                    self.assertEqual(snap_free_exp["wallet_free"], 0.0)
                    self.assertEqual(snap_free_exp["rollover_vault"], 0.0)

                    # Now simulate expired PAID 30-day cycle ending with 200 unused wallet_cycle credits
                    conn.execute(
                        """
                        UPDATE users
                        SET plan_id='starter_monthly', wallet_cycle = 200, wallet_aio = 0, wallet_free = 0,
                            wallet_rollover = 0, rollover_vault = 0, cap_budget_base = 200,
                            plan_expires_at = '2020-02-01', cycle_settled_exp = '', credit_balance = 200
                        WHERE id = ?
                        """,
                        (uid,),
                    )
                    conn.commit()
                    # Settle expired cycle -> 50% (100) enters Pause-Safe Vault; settle again (pause) -> still 100!
                    urow = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
                    urow = pe.settle_expired_cycle_in_conn(conn, urow)
                    urow = pe.settle_expired_cycle_in_conn(conn, urow)
                    snap = pe.wallet_snapshot(urow)
                    self.assertEqual(snap["wallet_cycle"], 0.0)
                    self.assertEqual(snap["rollover_vault"], 100.0)

                    # Recharge 100 new credits -> unlocks MIN(100, 25% of 100) = 25 credits into wallet_rollover!
                    pe.grant_purchase_to_wallet_in_conn(
                        conn,
                        urow,
                        product_scope="combined",
                        credits_to_add=100.0,
                        new_plan_id="test_100",
                        new_plan_expires_at="2099-01-01",
                        new_monthly_quota=100,
                        validity_days=30,
                        is_plan=True,
                        item_title="Test 100cr Pack",
                        ref_id="ORD-VAULT-1",
                    )
                    conn.commit()
                    urow2 = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
                    snap2 = pe.wallet_snapshot(urow2)
                    self.assertEqual(snap2["wallet_rollover"], 25.0)
                    self.assertEqual(snap2["rollover_vault"], 0.0)
                    self.assertEqual(snap2["wallet_cycle"], 100.0)

                # Rollover credits MUST be consumed first before wallet_cycle
                res_roll = pe.deduct_user_service_credits(uid, "other_api", 10.0)
                self.assertTrue(res_roll["allowed"], res_roll)
                with auth_db.get_conn() as conn:
                    snap_r = pe.wallet_snapshot(conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone())
                self.assertEqual(snap_r["wallet_rollover"], 15.0)
                self.assertEqual(snap_r["wallet_cycle"], 100.0)

                # Future Scheduler: schedule credit_cost_other_api = 4 for future, confirm live stays 2, then make due
                sched = pe.schedule_pricing_change(
                    title="Future API Rate Test",
                    target_type="variables",
                    payload={"credit_cost_other_api": 4},
                    effective_at="2099-01-01T00:00:00+05:30",
                )
                self.assertEqual(pe.get_pricing_variables()["credit_cost_other_api"], 2.0)

                with auth_db.get_conn() as conn:
                    conn.execute(
                        "UPDATE scheduled_pricing_changes SET effective_at = '2020-01-01T00:00:00+05:30' WHERE id = ?",
                        (sched["id"],),
                    )
                    conn.commit()

                pe.invalidate_pricing_cache()
                self.assertEqual(pe.get_pricing_variables()["credit_cost_other_api"], 4.0)

    def test_yearly_plan_monthly_tranche_release_and_rollover(self):
        import core.pricing_engine as pe

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            tp = Path(td)
            users_db = tp / "users.db"
            chat_db = tp / "chat_saas.db"
            with mock.patch.object(auth_db, "DB_PATH", str(users_db)), mock.patch.dict(
                "os.environ", {"CHAT_DB_PATH": str(chat_db)}
            ):
                chat_db_mod = _load_chat_db_module()
                chat_db_mod.init_db(str(chat_db))
                auth_db.init_db()
                with auth_db.get_conn() as conn:
                    user = auth_db._create_user_record(
                        conn,
                        email="yearly@example.com",
                        email_verified=1,
                        is_active=1,
                        name="Yearly Tester",
                        auth_provider="email",
                    )
                    uid = user["id"]
                    urow = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
                    # Grant starter_yearly: 399,600/yr must NOT be granted in one go -> Month 1 = 33,300 only
                    gres = pe.grant_purchase_to_wallet_in_conn(
                        conn,
                        urow,
                        product_scope="combined",
                        credits_to_add=399600.0,
                        new_plan_id="starter_yearly",
                        new_plan_expires_at="2099-01-01",
                        new_monthly_quota=33300,
                        validity_days=365,
                        is_plan=True,
                        item_title="Starter Yearly (11+1)",
                        ref_id="ORD-YEARLY-1",
                    )
                    conn.commit()
                    self.assertTrue(gres["is_yearly"])
                    self.assertEqual(gres["credited_now"], 33300.0)

                    urow1 = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
                    snap1 = pe.wallet_snapshot(urow1)
                    self.assertEqual(snap1["wallet_cycle"], 33300.0)
                    tranche1 = pe.get_active_yearly_tranche(conn, uid)
                    self.assertIsNotNone(tranche1)
                    self.assertEqual(tranche1["months_granted"], 1)
                    self.assertEqual(tranche1["months_total"], 12)
                    self.assertEqual(tranche1["monthly_credits"], 33300.0)

                # Spend 13,300 credits in Month 1 -> leaves 20,000 unused in wallet_cycle
                ded = pe.deduct_user_service_credits(uid, "other_api", 13300.0)
                self.assertTrue(ded["allowed"], ded)

                # Expire Month 1 cycle yesterday and make Month 2 tranche due today (so only Month 2 drips)
                from datetime import datetime, timedelta
                yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
                with auth_db.get_conn() as conn:
                    conn.execute(
                        "UPDATE users SET plan_expires_at=?, cycle_settled_exp='' WHERE id=?",
                        (yesterday, uid),
                    )
                    conn.execute(
                        "UPDATE yearly_tranches SET next_release_at=? WHERE user_id=? AND status='ACTIVE'",
                        (yesterday, uid),
                    )
                    conn.commit()
                    urow_due = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
                    urow2 = pe.settle_expired_cycle_in_conn(conn, urow_due)
                    conn.commit()
                    snap2 = pe.wallet_snapshot(urow2)
                    tranche2 = pe.get_active_yearly_tranche(conn, uid)

                # Month 2 (33,300) released + 50% of 20,000 (=10,000) capped at 25% of 33,300 (=8,325) in wallet_rollover
                self.assertEqual(snap2["wallet_cycle"], 33300.0)
                self.assertEqual(snap2["wallet_rollover"], 8325.0)
                self.assertIsNotNone(tranche2)
                self.assertEqual(tranche2["months_granted"], 2)

    def test_optimum_catalog_limits_and_global_capacity_guards(self):
        import core.pricing_engine as pe
        import core.rate_limiter as rl

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            tp = Path(td)
            users_db = tp / "users.db"
            rl_db = tp / "rate_limit_state.sqlite"
            chat_db = tp / "chat_saas.db"
            with mock.patch.object(auth_db, "DB_PATH", str(users_db)), \
                 mock.patch.object(rl, "RL_DB_PATH", str(rl_db)), \
                 mock.patch.object(rl, "_SCHEMA_READY", False), \
                 mock.patch.dict("os.environ", {"CHAT_DB_PATH": str(chat_db)}):
                chat_db_mod = _load_chat_db_module()
                chat_db_mod.init_db(str(chat_db))
                auth_db.init_db()
                rl.invalidate_rate_limit_cache()

                with auth_db.get_conn() as conn:
                    rows = {
                        r["id"]: dict(r)
                        for r in conn.execute("SELECT id, rate_limit_rpm, pdf_rpm FROM billing_catalog").fetchall()
                    }
                self.assertEqual(rows["free"]["rate_limit_rpm"], 20)
                self.assertEqual(rows["free"]["pdf_rpm"], 2)
                self.assertEqual(rows["starter_monthly"]["pdf_rpm"], 6)
                self.assertEqual(rows["growth_monthly"]["pdf_rpm"], 10)
                self.assertEqual(rows["pro_monthly"]["pdf_rpm"], 15)
                self.assertEqual(rows["scale_monthly"]["pdf_rpm"], 22)
                self.assertEqual(rows["topup_pdf_1999"]["pdf_rpm"], 22)

                # Configure tight global server guards across 2 separate Scale users:
                # global_max_api_rpm=3, global_max_burst_rps=10, global_max_pdf_rpm=1
                pe.save_pricing_variables(
                    {
                        "global_max_api_rpm": 3,
                        "global_max_burst_rps": 10,
                        "global_max_pdf_rpm": 1,
                        "global_max_pdf_inflight": 2,
                    }
                )
                u1 = {"id": "u1", "plan_id": "scale_monthly", "plan_expires_at": "2099-01-01"}
                u2 = {"id": "u2", "plan_id": "scale_monthly", "plan_expires_at": "2099-01-01"}

                # 1st PDF (key 1) allowed -> consumes global PDF slot 1/1 & global API 1/3
                r1 = rl.check_and_consume_rate_limit("ask_k1", u1, "/v3-json/pdf/basic-horoscope")
                self.assertTrue(r1["allowed"], r1)
                # 2nd PDF (different key 2!) blocked by server-wide global_pdf_rpm=1 even though key 2's plan allows 22 PDF/min
                r2 = rl.check_and_consume_rate_limit("ask_k2", u2, "/v3-json/pdf/basic-horoscope")
                self.assertFalse(r2["allowed"])
                self.assertTrue(r2.get("global_stop"))
                self.assertEqual(r2["limit_type"], "global_pdf_rpm")

                # JSON calls across both keys fill remaining global_max_api_rpm (slots 2 & 3 -> slot 4 blocks!)
                j2 = rl.check_and_consume_rate_limit("ask_k1", u1, "/v3-json/panchang/panchang")
                j3 = rl.check_and_consume_rate_limit("ask_k2", u2, "/v3-json/panchang/panchang")
                j4 = rl.check_and_consume_rate_limit("ask_k2", u2, "/v3-json/panchang/panchang")
                self.assertTrue(j2["allowed"])
                self.assertTrue(j3["allowed"])
                self.assertFalse(j4["allowed"])
                self.assertTrue(j4.get("global_stop"))
                self.assertEqual(j4["limit_type"], "global_api_rpm")

                # Verify FastAPI exception handler turns PDFCapacityBusyError into HTTP 429 & deducts 0 credits
                from fastapi.testclient import TestClient
                import main
                from core.mr_pdf_renderer import PDFCapacityBusyError

                pe.save_pricing_variables({"global_max_api_rpm": 1500, "global_max_burst_rps": 50, "global_max_pdf_rpm": 24})
                with auth_db.get_conn() as conn:
                    u_pdf = auth_db._create_user_record(
                        conn, email="pdfbusy@example.com", email_verified=1, is_active=1,
                        name="PDF Busy Tester", auth_provider="email",
                    )
                    conn.execute("UPDATE users SET plan_id='starter_monthly', plan_expires_at='2099-01-01', wallet_aio=500, credit_balance=500 WHERE id=?", (u_pdf["id"],))
                    conn.commit()
                    bal_before = float(conn.execute("SELECT credit_balance FROM users WHERE id=?", (u_pdf["id"],)).fetchone()[0])

                tc = TestClient(main.app, raise_server_exceptions=False)
                with mock.patch("api.v1.router.generate_basic_horoscope_pdf", side_effect=PDFCapacityBusyError("PDF queue full")):
                    resp = tc.get(f"/v3-json/pdf/basic-horoscope?api_key={u_pdf['api_key']}")
                self.assertEqual(resp.status_code, 429)
                self.assertEqual(resp.json().get("error"), "server_capacity_guard")
                with auth_db.get_conn() as conn:
                    bal_after = float(conn.execute("SELECT credit_balance FROM users WHERE id=?", (u_pdf["id"],)).fetchone()[0])
                self.assertEqual(bal_before, bal_after)

    def test_legacy_unique_mobile_migration_and_shared_billing_phone(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            users_db = Path(td) / "legacy_users.db"
            # Simulate legacy SQLite schema with UNIQUE NOT NULL on users.mobile
            c = sqlite3.connect(str(users_db))
            c.execute(
                """
                CREATE TABLE users (
                    id TEXT PRIMARY KEY,
                    mobile TEXT UNIQUE NOT NULL,
                    name TEXT DEFAULT '',
                    email TEXT DEFAULT '',
                    api_key TEXT UNIQUE NOT NULL,
                    created_at TEXT NOT NULL,
                    is_active INTEGER DEFAULT 1,
                    request_count INTEGER DEFAULT 0,
                    last_seen TEXT
                )
                """
            )
            c.execute(
                "INSERT INTO users (id, mobile, name, email, api_key, created_at) VALUES ('u1', '+919354406907', 'Owner', 'owner@example.com', 'ask_test1', '2026-01-01')"
            )
            c.execute(
                "INSERT INTO users (id, mobile, name, email, api_key, created_at) VALUES ('u2', '', 'Second', 'second@example.com', 'ask_test2', '2026-01-02')"
            )
            c.commit()
            c.close()

            chat_db = Path(td) / "chat_saas.db"
            with mock.patch.object(auth_db, "DB_PATH", str(users_db)), mock.patch.dict(
                "os.environ", {"CHAT_DB_PATH": str(chat_db)}
            ):
                chat_db_mod = _load_chat_db_module()
                chat_db_mod.init_db(str(chat_db))
                auth_db.init_db()

                # Second user updates billing profile with the EXACT same phone number -> must succeed!
                updated = auth_db.update_user_profile(
                    "u2",
                    name="Second Billing",
                    email="second@example.com",
                    company_name="",
                    gstin="",
                    mobile="9354406907",
                    country_iso="IN",
                    billing_country="IN",
                    billing_state="Uttar Pradesh",
                    billing_postal_code="201214",
                    billing_city="Ghaziabad",
                    billing_address="Indirapuram",
                    update_login_email=False,
                )
                self.assertEqual(updated["mobile"], "+919354406907")
                self.assertEqual(updated["billing_postal_code"], "201214")

    def test_universe_local_chatbot_routes_and_templates(self):
        from fastapi.testclient import TestClient
        import core.universe_kb as ukb
        import main as app_main

        # 1. Inspect entire KB tree strictly for compliance & sanitization rules
        ctx = ukb._live_ctx()
        nodes = ukb._build_nodes(ctx)
        self.assertGreaterEqual(len(nodes), 55)
        for nid, node in nodes.items():
            blob = f"{node['title']} {node['answer']}"
            self.assertNotIn("TEST", blob, f"Forbidden coupon code leaked in node {nid}")
            low = blob.lower()
            for forbidden in ("swiss ephemeris", "gemini", "chirp3", "indirapuram", "ghaziabad", "ashinsa", "ahinsa", "tushar"):
                self.assertNotIn(forbidden, low, f"Forbidden/unsanitized string '{forbidden}' in node {nid}")

        client = TestClient(app_main.app)

        # 2. Bootstrap /api/universe/tree
        r_tree = client.get("/api/universe/tree")
        self.assertEqual(r_tree.status_code, 200)
        tree = r_tree.json()
        self.assertEqual(tree["bot_name"], "Universe")
        self.assertEqual(tree["button_label"], "Ask The Universe")
        self.assertEqual(len(tree["categories"]), 10)
        self.assertGreaterEqual(len(tree["welcome"]["links"]), 2)
        self.assertTrue(any(l["url"] == "/docs" for l in tree["welcome"]["links"]))

        # 3. Nested node drill-down: root -> cat_credits -> q_rollover_vault
        r_cat = client.post("/api/universe/ask", json={"node_id": "cat_credits"})
        self.assertEqual(r_cat.status_code, 200)
        d_cat = r_cat.json()
        self.assertEqual(d_cat["node_id"], "cat_credits")
        self.assertEqual(d_cat["parent"]["id"], "root")
        child_ids = {s["id"] for s in d_cat["suggestions"]}
        self.assertIn("q_rollover_vault", child_ids)
        self.assertIn("q_wallet_order", child_ids)

        r_leaf = client.post("/api/universe/ask", json={"node_id": "q_rollover_vault"})
        self.assertEqual(r_leaf.status_code, 200)
        d_leaf = r_leaf.json()
        self.assertEqual(d_leaf["parent"]["id"], "cat_credits")
        self.assertTrue(any(l["url"].startswith("/pricing") or l["url"].startswith("/accounts") for l in d_leaf["links"]))

        # 4. Free-text queries (product + unconventional/company queries)
        cases = [
            ("rollover", ("/pricing", "/accounts", "/docs")),
            ("rollover vault", ("/pricing", "/accounts")),
            ("yearly", ("/pricing",)),
            ("coupon", ("/checkout",)),
            ("pdf branding", ("/docs", "/api-explorer")),
            ("voice avatar", ("/chat", "/pricing")),
            ("429", ("/docs", "/accounts")),
            ("who are you", ("/about", "/contact")),
            ("where is your office", ("/contact",)),
            ("who owns astroallapi", ("/contact", "/team")),
            ("is astroallapi legitimate", ("/terms", "/privacy")),
            ("how to contact support", ("/contact",)),
            ("payment deducted", ("/accounts", "/contact")),
            ("hi", ("/pricing", "/docs", "/accounts")),
        ]
        for q, expected_prefixes in cases:
            resp = client.post("/api/universe/ask", json={"query": q})
            self.assertEqual(resp.status_code, 200)
            body = resp.json()
            self.assertTrue(body["matched"], f"Query '{q}' did not match locally")
            urls = [l["url"] for l in body.get("links", [])]
            self.assertTrue(
                any(any(u.startswith(p) for p in expected_prefixes) for u in urls) or "href='" in body["answer_html"],
                f"Expected hyperlinked navigation for '{q}', got {urls}",
            )

        # Verify exact sanitized answers requested by user
        off = client.post("/api/universe/ask", json={"query": "where is your office"}).json()
        self.assertEqual(off["node_id"], "q_office_location")
        self.assertIn("New Delhi", off["answer_html"])
        self.assertIn("support@astroallapi.com", off["answer_html"])

        own = client.post("/api/universe/ask", json={"query": "who owns or founded AstroAllAPI?"}).json()
        self.assertEqual(own["node_id"], "q_who_owns")
        self.assertIn("Contact Us", own["answer_html"])
        self.assertIn("support@astroallapi.com", own["answer_html"])

        leg = client.post("/api/universe/ask", json={"query": "is astroallapi legitimate and registered in india"}).json()
        self.assertEqual(leg["node_id"], "q_legitimate_trust")
        self.assertIn("<strong>MeraRashifal Technologies</strong> (New Delhi, India)", leg["answer_html"])
        self.assertIn("Razorpay", leg["answer_html"])
        self.assertIn("DPDP Act 2023", leg["answer_html"])

        # 5. Fallback response on unknown query
        r_fb = client.post("/api/universe/ask", json={"query": "zzzznonexistentxyz"})
        self.assertEqual(r_fb.status_code, 200)
        d_fb = r_fb.json()
        self.assertFalse(d_fb["matched"])
        self.assertEqual(d_fb["node_id"], "fallback")
        self.assertIn("/docs", d_fb["answer_html"])

        # 6. Widget renders across public + authenticated pages with sessionStorage persistence
        for pub_path in ("/", "/pricing", "/docs", "/login", "/reset-password"):
            html = client.get(pub_path).text
            self.assertIn("Ask The Universe", html, f"Missing launcher on {pub_path}")
            self.assertIn('id="universe-panel"', html, f"Missing drawer on {pub_path}")
            self.assertIn("astro_universe_session_v1", html, f"Missing sessionStorage persistence on {pub_path}")

        with mock.patch.object(app_main, "_current_session_user", return_value={"id": "u_test", "email": "t@example.com"}):
            for auth_path in ("/checkout", "/accounts"):
                html = client.get(auth_path).text
                self.assertIn("Ask The Universe", html, f"Missing launcher on {auth_path}")
                self.assertIn('id="universe-panel"', html, f"Missing drawer on {auth_path}")
                self.assertIn("astro_universe_session_v1", html, f"Missing sessionStorage persistence on {auth_path}")


if __name__ == "__main__":
    unittest.main()
