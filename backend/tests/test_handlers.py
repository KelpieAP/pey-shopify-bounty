import base64
import hashlib
import hmac
import json
import sys
import time
import urllib.parse
import unittest
from pathlib import Path

LAMBDAS_DIR = str(Path(__file__).resolve().parent.parent / "lambdas")
LAYER_DIR = str(Path(__file__).resolve().parent.parent / "layer" / "python")
for p in (LAMBDAS_DIR, LAYER_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from handlers import (  # noqa: E402
    create_charge_or_page,
    get_charge_status,
    handle_pey_webhook,
    handle_shopify_webhook,
    health_check,
    shopify_auth,
)
from pey_client import PeyClient  # noqa: E402
from shopify_client import sign_shopify_charge_payload, verify_shopify_query_hmac  # noqa: E402


class InMemoryTable:
    def __init__(self, key_name: str):
        self.key_name = key_name
        self.rows = {}

    def put_item(self, Item):
        self.rows[Item[self.key_name]] = dict(Item)

    def get_item(self, Key):
        k = Key[self.key_name]
        item = self.rows.get(k)
        return {"Item": dict(item)} if item is not None else {}

    def find_by_pey_ref(self, pey_ref: str):
        for item in self.rows.values():
            if item.get("peyRef") == pey_ref:
                return dict(item)
        return None


def sign_shopify_webhook(raw_body: str, secret: str) -> str:
    return base64.b64encode(
        hmac.new(secret.encode("utf-8"), raw_body.encode("utf-8"), hashlib.sha256).digest()
    ).decode("ascii")


def sign_pey_webhook(wh_id: str, ts: int, body: str, raw_key: bytes) -> str:
    signed = f"{wh_id}.{ts}.{body}".encode("utf-8")
    sig = base64.b64encode(hmac.new(raw_key, signed, hashlib.sha256).digest()).decode("ascii")
    return f"v1,{sig}"


def signed_charge_event(payload: dict, secret: str) -> dict:
    raw = json.dumps(payload)
    ts = str(int(time.time()))
    sig = sign_shopify_charge_payload(raw, ts, secret)
    return {
        "httpMethod": "POST",
        "body": raw,
        "headers": {
            "X-Pey-Shopify-Timestamp": ts,
            "X-Pey-Shopify-Signature": sig,
        },
    }


class TestShopifyBountyHandlers(unittest.TestCase):
    def setUp(self):
        self.orders = InMemoryTable("orderRef")
        self.webhooks = InMemoryTable("webhookId")
        self.shops = InMemoryTable("shopDomain")
        self.client = PeyClient(api_key="", webhook_secret="")
        self.shopify_secret = "shopify-test-secret"

    def test_health_check(self):
        res = health_check({}, pey_client=self.client)
        self.assertEqual(res["statusCode"], 200)
        data = json.loads(res["body"])
        self.assertTrue(data["ok"])
        self.assertEqual(data["service"], "pey-shopify-bounty")

    def test_shopify_oauth_state_csrf_and_hmac(self):
        # 1. Start OAuth -> saves oauth_state:{nonce} in webhooks_table
        auth_res = shopify_auth(
            {"path": "/shopify/auth", "queryStringParameters": {"shop": "tienda-demo.myshopify.com"}},
            shops_table=self.shops,
            webhooks_table=self.webhooks,
            client_secret=self.shopify_secret,
        )
        self.assertEqual(auth_res["statusCode"], 302)
        loc = auth_res["headers"]["Location"]
        state = urllib.parse.parse_qs(urllib.parse.urlparse(loc).query)["state"][0]

        # 2. Invalid state rejected even with valid HMAC
        bad_params = {
            "code": "abc123",
            "shop": "tienda-demo.myshopify.com",
            "state": "forged-state",
            "timestamp": "1733555555",
        }
        msg = "&".join(f"{k}={bad_params[k]}" for k in sorted(bad_params.keys()))
        bad_params["hmac"] = hmac.new(
            self.shopify_secret.encode("utf-8"), msg.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        self.assertTrue(verify_shopify_query_hmac(bad_params, self.shopify_secret))
        cb_bad = shopify_auth(
            {"path": "/shopify/callback", "queryStringParameters": bad_params},
            shops_table=self.shops,
            webhooks_table=self.webhooks,
            client_secret=self.shopify_secret,
        )
        self.assertEqual(cb_bad["statusCode"], 401)

        # 3. Valid state + HMAC installs shop token
        good_params = {
            "code": "abc123",
            "shop": "tienda-demo.myshopify.com",
            "state": state,
            "timestamp": "1733555555",
        }
        good_msg = "&".join(f"{k}={good_params[k]}" for k in sorted(good_params.keys()))
        good_params["hmac"] = hmac.new(
            self.shopify_secret.encode("utf-8"), good_msg.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        cb_ok = shopify_auth(
            {"path": "/shopify/callback", "queryStringParameters": good_params},
            shops_table=self.shops,
            webhooks_table=self.webhooks,
            client_secret=self.shopify_secret,
            oauth_requester=lambda _req: {"access_token": "shpat_live_tok", "scope": "read_orders"},
        )
        self.assertEqual(cb_ok["statusCode"], 200)
        self.assertEqual(self.shops.rows["tienda-demo.myshopify.com"]["accessToken"], "shpat_live_tok")

    def test_post_charges_requires_signature_or_app_proxy(self):
        # Unsigned rejected when secret is configured
        unsigned = create_charge_or_page(
            {"httpMethod": "POST", "body": json.dumps({"orderId": "1", "amount": 50})},
            orders_table=self.orders,
            pey_client=self.client,
            client_secret=self.shopify_secret,
        )
        self.assertEqual(unsigned["statusCode"], 401)

        # App Proxy query signature accepted
        proxy_q = {"shop": "cafe-mx.myshopify.com", "timestamp": "1733555555"}
        proxy_msg = "".join(f"{k}={proxy_q[k]}" for k in sorted(proxy_q.keys()))
        proxy_q["signature"] = hmac.new(
            self.shopify_secret.encode("utf-8"), proxy_msg.encode("utf-8"), hashlib.sha256
        ).hexdigest()
        proxy_ok = create_charge_or_page(
            {
                "httpMethod": "POST",
                "queryStringParameters": proxy_q,
                "body": json.dumps({"orderId": "2", "amount": 90.0}),
            },
            orders_table=self.orders,
            pey_client=self.client,
            client_secret=self.shopify_secret,
        )
        self.assertEqual(proxy_ok["statusCode"], 200)

    def test_shopify_webhook_orders_create_and_html_pay_page(self):
        order_payload = json.dumps(
            {
                "id": 987654,
                "name": "#1008",
                "admin_graphql_api_id": "gid://shopify/Order/987654",
                "total_price": "249.50",
            }
        )
        bad = handle_shopify_webhook(
            {"body": order_payload, "headers": {"X-Shopify-Hmac-Sha256": "invalid"}},
            orders_table=self.orders,
            shops_table=self.shops,
            pey_client=self.client,
            client_secret=self.shopify_secret,
        )
        self.assertEqual(bad["statusCode"], 401)

        sig = sign_shopify_webhook(order_payload, self.shopify_secret)
        ok = handle_shopify_webhook(
            {
                "body": order_payload,
                "headers": {
                    "X-Shopify-Hmac-Sha256": sig,
                    "X-Shopify-Topic": "orders/create",
                    "X-Shopify-Shop-Domain": "cafe-mx.myshopify.com",
                },
            },
            orders_table=self.orders,
            shops_table=self.shops,
            pey_client=self.client,
            client_secret=self.shopify_secret,
        )
        self.assertEqual(ok["statusCode"], 200)
        created = json.loads(ok["body"])
        order_ref = created["orderRef"]

        page_res = create_charge_or_page(
            {"httpMethod": "GET", "pathParameters": {"orderRef": order_ref}},
            orders_table=self.orders,
            pey_client=self.client,
        )
        self.assertEqual(page_res["statusCode"], 200)
        self.assertIn("<svg", page_res["body"])
        self.assertIn("Hackatón México 2026", page_res["body"])
        self.assertIn("Aviso de Privacidad", page_res["body"])

    def test_charge_demo_mode_polling_and_pey_webhook_marks_shopify_paid(self):
        self.shops.put_item({"shopDomain": "tienda-mx.myshopify.com", "accessToken": "shpat_test_123"})

        res = create_charge_or_page(
            signed_charge_event(
                {
                    "orderId": "5001",
                    "orderRef": "sh_5001_fixed",
                    "orderName": "#5001",
                    "shopDomain": "tienda-mx.myshopify.com",
                    "amount": 320.0,
                    "demoMode": True,
                    "paymentMethod": "qr",
                },
                self.shopify_secret,
            ),
            orders_table=self.orders,
            pey_client=self.client,
            client_secret=self.shopify_secret,
        )
        self.assertEqual(res["statusCode"], 200)
        data = json.loads(res["body"])
        self.assertEqual(data["chargedAmountMxn"], 0.01)
        self.assertIn("<svg", data["qrSvg"])

        raw_key = b"shopify-bounty-webhook-secret-key"
        whsec = "whsec_" + base64.b64encode(raw_key).decode("ascii")
        wh_id = "msg_sh_001"
        ts = int(time.time())
        wh_body = json.dumps(
            {
                "type": "codi.qr.payment_received",
                "codiQrId": data["peyRef"],
                "metadata": {"orderRef": "sh_5001_fixed"},
            }
        )
        headers = {
            "webhook-id": wh_id,
            "webhook-timestamp": str(ts),
            "webhook-signature": sign_pey_webhook(wh_id, ts, wh_body, raw_key),
        }

        graphql_calls = []

        def fake_graphql(req):
            graphql_calls.append(
                {
                    "url": req.full_url,
                    "token": req.get_header("X-shopify-access-token"),
                    "body": json.loads(req.data.decode("utf-8")),
                }
            )
            return {"data": {"orderMarkAsPaid": {"order": {"displayFinancialStatus": "PAID"}, "userErrors": []}}}

        wh_res = handle_pey_webhook(
            {"body": wh_body, "headers": headers},
            orders_table=self.orders,
            webhooks_table=self.webhooks,
            shops_table=self.shops,
            webhook_secret=whsec,
            graphql_sender=fake_graphql,
        )
        self.assertEqual(wh_res["statusCode"], 200)
        wh_json = json.loads(wh_res["body"])
        self.assertTrue(wh_json["matched"])
        self.assertTrue(wh_json["shopifySynced"])
        self.assertEqual(len(graphql_calls), 1)
        self.assertEqual(self.orders.rows["sh_5001_fixed"]["status"], "PAID")

        # Duplicate webhook -> idempotent, zero extra GraphQL calls
        dup_res = handle_pey_webhook(
            {"body": wh_body, "headers": headers},
            orders_table=self.orders,
            webhooks_table=self.webhooks,
            shops_table=self.shops,
            webhook_secret=whsec,
            graphql_sender=fake_graphql,
        )
        self.assertTrue(json.loads(dup_res["body"])["duplicate"])
        self.assertEqual(len(graphql_calls), 1)

        st_res = get_charge_status(
            {"pathParameters": {"orderRef": "sh_5001_fixed"}},
            orders_table=self.orders,
            shops_table=self.shops,
            pey_client=self.client,
        )
        self.assertEqual(json.loads(st_res["body"])["status"], "PAID")

        # Paid /pay/{orderRef} page should say "Compartir comprobante" + Volver a la Demo AWS
        paid_page = create_charge_or_page(
            {"httpMethod": "GET", "pathParameters": {"orderRef": "sh_5001_fixed"}},
            orders_table=self.orders,
            shops_table=self.shops,
        )
        self.assertEqual(paid_page["statusCode"], 200)
        self.assertIn("Compartir comprobante por WhatsApp", paid_page["body"])
        self.assertIn("Volver a la Demo AWS", paid_page["body"])

        # /health HTML view + /demo/charge simulate_webhook idempotency
        h_html = health_check(
            {"path": "/health", "headers": {"Accept": "text/html"}},
            pey_client=self.client,
        )
        self.assertEqual(h_html["statusCode"], 200)
        self.assertIn("Salud AWS", h_html["body"])

        demo_res = create_charge_or_page(
            {
                "httpMethod": "POST",
                "path": "/demo/charge",
                "body": json.dumps({"orderId": "2041", "amount": 1290, "paymentMethod": "qr", "demoMode": True}),
                "headers": {},
            },
            orders_table=self.orders,
            shops_table=self.shops,
            pey_client=self.client,
        )
        self.assertEqual(demo_res["statusCode"], 200)
        d_ref = json.loads(demo_res["body"])["orderRef"]

        s1 = create_charge_or_page(
            {"httpMethod": "POST", "path": "/demo/charge", "body": json.dumps({"action": "simulate_webhook", "orderRef": d_ref}), "headers": {}},
            orders_table=self.orders,
            shops_table=self.shops,
            pey_client=self.client,
        )
        self.assertEqual(s1["statusCode"], 200)
        self.assertFalse(json.loads(s1["body"])["idempotent"])

        s2 = create_charge_or_page(
            {"httpMethod": "POST", "path": "/demo/charge", "body": json.dumps({"action": "simulate_webhook", "orderRef": d_ref}), "headers": {}},
            orders_table=self.orders,
            shops_table=self.shops,
            pey_client=self.client,
        )
        self.assertEqual(s2["statusCode"], 200)
        self.assertTrue(json.loads(s2["body"])["idempotent"])


if __name__ == "__main__":
    unittest.main()
