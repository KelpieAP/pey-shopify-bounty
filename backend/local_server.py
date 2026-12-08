#!/usr/bin/env python3
"""
Servidor local de desarrollo para probar la app Shopify + CoDi® sin AWS.
Envuelve exactamente las funciones Lambda en backend/lambdas/handlers.py.
"""

import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

LAMBDAS_DIR = str(Path(__file__).resolve().parent / "lambdas")
if LAMBDAS_DIR not in sys.path:
    sys.path.insert(0, LAMBDAS_DIR)

from handlers import (  # noqa: E402
    create_charge_or_page,
    get_charge_status,
    handle_pey_webhook,
    handle_shopify_webhook,
    health_check,
    shopify_auth,
)
from pey_client import PeyClient  # noqa: E402


class LocalMemoryTable:
    def __init__(self, key_name: str):
        self.key_name = key_name
        self.rows = {}

    def put_item(self, Item):
        self.rows[Item[self.key_name]] = dict(Item)

    def get_item(self, Key):
        item = self.rows.get(Key[self.key_name])
        return {"Item": dict(item)} if item is not None else {}

    def find_by_pey_ref(self, pey_ref: str):
        for item in self.rows.values():
            if item.get("peyRef") == pey_ref:
                return dict(item)
        return None


ORDERS_TABLE = LocalMemoryTable("orderRef")
WEBHOOKS_TABLE = LocalMemoryTable("webhookId")
SHOPS_TABLE = LocalMemoryTable("shopDomain")
PEY_CLIENT = PeyClient()


class ShopifyLocalHandler(BaseHTTPRequestHandler):
    def _send_lambda_response(self, res: dict):
        status = int(res.get("statusCode", 200))
        headers = res.get("headers") or {}
        body = (res.get("body") or "").encode("utf-8")
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type,X-Shopify-Hmac-Sha256,X-Pey-Shopify-Signature,X-Pey-Shopify-Timestamp,Authorization",
        )
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        headers = dict(self.headers.items())

        if path == "/health":
            self._send_lambda_response(health_check({"headers": headers}, pey_client=PEY_CLIENT))
            return

        if path in ("/shopify/auth", "/shopify/callback"):
            self._send_lambda_response(
                shopify_auth(
                    {"path": path, "queryStringParameters": query, "headers": headers},
                    shops_table=SHOPS_TABLE,
                    webhooks_table=WEBHOOKS_TABLE,
                )
            )
            return

        if path.startswith("/charges/"):
            ref = path[len("/charges/") :]
            self._send_lambda_response(
                get_charge_status(
                    {"pathParameters": {"orderRef": ref}},
                    orders_table=ORDERS_TABLE,
                    shops_table=SHOPS_TABLE,
                    pey_client=PEY_CLIENT,
                )
            )
            return

        if path.startswith("/pay/"):
            ref = path[len("/pay/") :]
            self._send_lambda_response(
                create_charge_or_page(
                    {"httpMethod": "GET", "pathParameters": {"orderRef": ref}},
                    orders_table=ORDERS_TABLE,
                    pey_client=PEY_CLIENT,
                )
            )
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/")
        query = {k: v[0] for k, v in parse_qs(parsed.query).items()}
        length = int(self.headers.get("Content-Length", "0") or "0")
        raw_body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
        headers = dict(self.headers.items())

        if path == "/charges":
            self._send_lambda_response(
                create_charge_or_page(
                    {
                        "httpMethod": "POST",
                        "body": raw_body,
                        "headers": headers,
                        "queryStringParameters": query,
                    },
                    orders_table=ORDERS_TABLE,
                    pey_client=PEY_CLIENT,
                )
            )
            return

        if path.startswith("/webhooks/shopify/"):
            self._send_lambda_response(
                handle_shopify_webhook(
                    {"body": raw_body, "headers": headers},
                    orders_table=ORDERS_TABLE,
                    shops_table=SHOPS_TABLE,
                    pey_client=PEY_CLIENT,
                )
            )
            return

        if path == "/webhooks/pey":
            self._send_lambda_response(
                handle_pey_webhook(
                    {"body": raw_body, "headers": headers},
                    orders_table=ORDERS_TABLE,
                    webhooks_table=WEBHOOKS_TABLE,
                    shops_table=SHOPS_TABLE,
                )
            )
            return

        if path.startswith("/dev/simulate-pay/"):
            ref = path[len("/dev/simulate-pay/") :]
            item = ORDERS_TABLE.get_item({"orderRef": ref}).get("Item")
            if not item:
                self._send_lambda_response(
                    {"statusCode": 404, "headers": {"Content-Type": "application/json"}, "body": '{"error":"Not found"}'}
                )
                return
            item["status"] = "PAID"
            item["paidVia"] = "simulation"
            item["paidAt"] = int(time.time())
            ORDERS_TABLE.put_item(item)
            self._send_lambda_response(
                {
                    "statusCode": 200,
                    "headers": {"Content-Type": "application/json"},
                    "body": json.dumps({"ok": True, "orderRef": ref, "status": "PAID"}),
                }
            )
            return

        self.send_response(404)
        self.end_headers()


def main():
    port = int(os.getenv("LOCAL_API_PORT", "8788"))
    server = ThreadingHTTPServer(("127.0.0.1", port), ShopifyLocalHandler)
    print(f"pey Shopify Bounty local API running on http://127.0.0.1:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
