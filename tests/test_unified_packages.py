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
                self.assertEqual(user["credit_balance"], 100.0)

                catalog = admin_db.admin_list_catalog()
                scopes = {c["product_scope"] for c in catalog}
                self.assertTrue({"api", "chat", "combined"}.issubset(scopes))

                custom = admin_db.admin_upsert_catalog_item(
                    item_id="bundle_pro_test",
                    kind="pack",
                    product_scope="combined",
                    name="Pro API + Chat Bundle",
                    price_inr=2999.0,
                    credits=40000,
                    chat_credits=1200,
                    validity_days=180,
                    badge="API + Chat",
                )
                self.assertEqual(custom["product_scope"], "combined")
                self.assertEqual(custom["chat_credits"], 1200)

                res = auth_db.recharge_account(uid, pack_id="bundle_pro_test", payment_method="Test")
                self.assertEqual(res["credit_balance"], 40100.0)
                self.assertEqual(res["chat_credits_added"], 1200)
                self.assertEqual(res["chat_credit_balance"], 1200)
                self.assertEqual(res["invoice"]["chat_credits_added"], 1200)

                c = sqlite3.connect(str(chat_db))
                c.row_factory = sqlite3.Row
                t = c.execute("SELECT * FROM tenants WHERE sso_user_id=?", (uid,)).fetchone()
                c.close()
                self.assertIsNotNone(t)
                self.assertEqual(t["unified_api_key"], user["api_key"])
                self.assertEqual(t["cumulative_credits"], 1200)

                res_chat = auth_db.recharge_account(uid, pack_id="chat_starter", payment_method="Test")
                self.assertEqual(res_chat["credit_balance"], 40100.0)
                self.assertEqual(res_chat["chat_credits_added"], 500)
                self.assertEqual(res_chat["chat_credit_balance"], 1700)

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


if __name__ == "__main__":
    unittest.main()
