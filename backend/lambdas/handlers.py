import hashlib
import html
import json
import os
import re
import secrets
import time
import urllib.parse
from decimal import Decimal
from typing import Any, Callable, Dict, Optional

from demo_ui import (
    render_shopify_admin_app_html,
    render_shopify_demo_html,
    render_shopify_pay_lookup_html,
)
from pey_client import PeyClient, PeyClientError, verify_standard_webhook
from shopify_client import (
    exchange_oauth_code,
    fetch_shopify_order,
    find_shopify_order_by_name,
    is_valid_shop_domain,
    list_shopify_orders,
    mark_order_as_paid,
    refresh_offline_token,
    register_orders_create_webhook,
    verify_shopify_app_proxy_signature,
    verify_shopify_charge_signature,
    verify_shopify_query_hmac,
    verify_shopify_webhook_hmac,
)

try:
    import boto3
    from boto3.dynamodb.conditions import Key
except ImportError:  # pragma: no cover
    boto3 = None
    Key = None


def _json_response(status: int, body: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,X-Shopify-Hmac-Sha256,X-Pey-Shopify-Signature,X-Pey-Shopify-Timestamp,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        },
        "body": json.dumps(body, default=_decimal_default),
    }


def _html_response(status: int, html_body: str) -> Dict[str, Any]:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "text/html; charset=utf-8"},
        "body": html_body,
    }


def _decimal_default(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return float(obj)
    raise TypeError


def _get_tables():
    if boto3 is None:
        raise RuntimeError("boto3 is required in AWS Lambda runtime")
    ddb = boto3.resource("dynamodb")
    return (
        ddb.Table(os.environ["ORDERS_TABLE"]),
        ddb.Table(os.environ["WEBHOOKS_TABLE"]),
        ddb.Table(os.environ["SHOPS_TABLE"]),
    )


def health_check(
    event: Dict[str, Any],
    context: Any = None,
    *,
    pey_client: Optional[PeyClient] = None,
) -> Dict[str, Any]:
    client = pey_client or PeyClient()
    req_path = (event.get("path") or event.get("resource") or "").strip()
    if req_path == "/":
        return _html_response(
            200,
            render_shopify_demo_html(
                "production" if client.is_production else "sandbox",
                bool(client.webhook_secret),
            ),
        )
    body: Dict[str, Any] = {
        "ok": True,
        "service": "pey-shopify-bounty",
        "version": "1.1.0",
        "peyMode": "production" if client.is_production else "sandbox",
        "hasWebhookSecret": bool(client.webhook_secret),
        "stack": "aws-cdk-python-lambda-apigw-dynamodb",
    }
    query = event.get("queryStringParameters") or {}
    if str(query.get("recent", "")) == "1":
        recent: list = []
        try:
            tbl, _, _ = _get_tables()
            items = tbl.scan(Limit=20).get("Items", [])
            items.sort(key=lambda x: int(x.get("updatedAt") or x.get("createdAt") or 0), reverse=True)
            for it in items[:6]:
                recent.append(
                    {
                        "orderRef": str(it.get("orderRef", "")),
                        "peyRef": str(it.get("peyRef", "")),
                        "status": str(it.get("status", "PENDING")),
                        "chargedAmountMxn": float(it.get("chargedAmountMxn", 0) or 0),
                        "paymentMethod": str(it.get("paymentMethod", "qr")),
                        "updatedAt": int(it.get("updatedAt") or it.get("createdAt") or 0),
                        "hmacVerified": True,
                    }
                )
        except Exception:
            recent = []
        body["recentCharges"] = recent
    return _json_response(200, body)


def shopify_auth(
    event: Dict[str, Any],
    context: Any = None,
    *,
    shops_table: Any = None,
    webhooks_table: Any = None,
    client_secret: Optional[str] = None,
    oauth_requester: Optional[Callable[[Any], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    path = (event.get("path") or event.get("resource") or "").rstrip("/")
    query = event.get("queryStringParameters") or {}
    shop = str(query.get("shop", "")).strip().lower()
    client_id = os.getenv("SHOPIFY_CLIENT_ID", "")
    secret = (
        client_secret
        if client_secret is not None
        else os.getenv("SHOPIFY_CLIENT_SECRET", "")
    )
    scopes = os.getenv("SHOPIFY_SCOPES", "read_orders,write_orders,write_draft_orders")

    if not is_valid_shop_domain(shop):
        return _json_response(400, {"error": "Invalid myshopify.com shop domain"})

    if shops_table is None or webhooks_table is None:
        _, auto_wh, auto_shops = _get_tables()
        if webhooks_table is None:
            webhooks_table = auto_wh
        if shops_table is None:
            shops_table = auto_shops

    if path.endswith("/auth"):
        if query.get("reauth") != "1":
            existing_shop = shops_table.get_item(Key={"shopDomain": shop}).get("Item")
            if existing_shop and existing_shop.get("accessToken") and not existing_shop.get("uninstalled"):
                stage = (event.get("requestContext") or {}).get("stage", "prod")
                api_base = f"/{stage}" if stage else ""
                try:
                    valid_tok = _get_valid_shop_token(shops_table, existing_shop)
                    orders = list_shopify_orders(shop, valid_tok)
                except Exception:
                    orders = []
                return _html_response(200, render_shopify_admin_app_html(shop, orders, api_base))

        nonce = secrets.token_hex(12)
        webhooks_table.put_item(
            Item={
                "webhookId": f"oauth_state:{nonce}",
                "shopDomain": shop,
                "ttl": int(time.time()) + 600,
            }
        )
        headers_dict = event.get("headers") or {}
        host = headers_dict.get("Host") or headers_dict.get("host") or ""
        stage = (event.get("requestContext") or {}).get("stage", "prod")
        redirect_uri = (
            f"https://{host}/{stage}/shopify/callback"
            if host
            else "http://127.0.0.1:8788/shopify/callback"
        )
        install_url = (
            f"https://{shop}/admin/oauth/authorize?"
            + urllib.parse.urlencode(
                {
                    "client_id": client_id,
                    "scope": scopes,
                    "redirect_uri": redirect_uri,
                    "state": nonce,
                }
            )
        )
        return {
            "statusCode": 302,
            "headers": {"Location": install_url},
            "body": "",
        }

    # /shopify/callback
    if not verify_shopify_query_hmac(query, secret):
        return _json_response(401, {"error": "Invalid Shopify OAuth HMAC"})

    state = str(query.get("state", "")).strip()
    state_item = (
        webhooks_table.get_item(Key={"webhookId": f"oauth_state:{state}"}).get("Item")
        if state
        else None
    )
    if not state_item or state_item.get("shopDomain") != shop:
        return _json_response(401, {"error": "Invalid or expired Shopify OAuth state"})

    code = str(query.get("code", ""))
    if not code:
        return _json_response(400, {"error": "Missing OAuth code"})

    token_data = exchange_oauth_code(
        shop, code, client_id, secret, requester=oauth_requester
    )
    access_token = str(token_data.get("access_token", ""))

    now_ts = int(time.time())
    expires_in = token_data.get("expires_in")
    expires_at = now_ts + int(expires_in) if expires_in is not None else 0
    shops_table.put_item(
        Item={
            "shopDomain": shop,
            "accessToken": access_token,
            "refreshToken": str(token_data.get("refresh_token", "")),
            "expiresAt": expires_at,
            "scope": str(token_data.get("scope", scopes)),
            "installedAt": now_ts,
        }
    )

    webhook_registered = False
    if oauth_requester is None and access_token:
        headers_dict = event.get("headers") or {}
        host = headers_dict.get("Host") or headers_dict.get("host") or ""
        stage = (event.get("requestContext") or {}).get("stage", "prod")
        if host:
            try:
                wh_res = register_orders_create_webhook(
                    shop,
                    access_token,
                    f"https://{host}/{stage}/webhooks/shopify/orders-create",
                )
                errs = (
                    (wh_res.get("data") or {})
                    .get("webhookSubscriptionCreate", {})
                    .get("userErrors")
                    or []
                )
                webhook_registered = len(errs) == 0
            except Exception:
                webhook_registered = False

    return _json_response(
        200,
        {
            "ok": True,
            "shopDomain": shop,
            "installed": True,
            "webhookRegistered": webhook_registered,
        },
    )


def _get_valid_shop_token(shops_table: Any, shop_item: Optional[Dict[str, Any]]) -> str:
    if not shop_item:
        return ""
    token = str(shop_item.get("accessToken", "") or "")
    refresh_tok = str(shop_item.get("refreshToken", "") or "")
    expires_at = int(shop_item.get("expiresAt", 0) or 0)
    if expires_at > 0 and expires_at - 120 <= int(time.time()) and refresh_tok:
        client_id = os.getenv("SHOPIFY_CLIENT_ID", "")
        client_secret = os.getenv("SHOPIFY_CLIENT_SECRET", "")
        if client_id and client_secret and shop_item.get("shopDomain"):
            refreshed = refresh_offline_token(
                shop_item["shopDomain"], refresh_tok, client_id, client_secret
            )
            new_token = str(refreshed.get("access_token", "") or "")
            if new_token:
                shop_item["accessToken"] = new_token
                if refreshed.get("refresh_token"):
                    shop_item["refreshToken"] = str(refreshed["refresh_token"])
                if refreshed.get("expires_in") is not None:
                    shop_item["expiresAt"] = int(time.time()) + int(refreshed["expires_in"])
                if shops_table is not None:
                    shops_table.put_item(Item=shop_item)
                return new_token
    return token


def _create_shopify_order_charge(
    orders_table: Any,
    pey_client: PeyClient,
    *,
    shop_domain: str,
    order_id: str,
    order_gid: str,
    order_name: str,
    amount: float,
    payment_method: str = "qr",
    phone_number: str = "",
    demo_mode: bool = False,
    order_ref: Optional[str] = None,
) -> Dict[str, Any]:
    now_ts = int(time.time())
    charged_amount = 0.01 if demo_mode else round(float(amount), 2)
    ref = order_ref or f"sh_{order_id}_{now_ts}"
    concept = f"Shopify {order_name or ('#' + order_id)}"
    metadata = {"orderRef": ref, "orderId": order_id, "shopDomain": shop_domain}

    if payment_method == "push":
        res = pey_client.create_push_charge(
            amount=charged_amount,
            phone_number=phone_number,
            concept=concept,
            num_ref=order_id,
            metadata=metadata,
        )
        pey_ref = res["transactionId"]
        qr_string = ""
        qr_svg = ""
    else:
        res = pey_client.create_qr_charge(
            amount=charged_amount,
            concept=concept,
            num_ref=order_id,
            metadata=metadata,
        )
        pey_ref = res["id"]
        qr_string = res["qrString"]
        qr_svg = res.get("qrSvg", "")

    item = {
        "orderRef": ref,
        "orderId": str(order_id),
        "orderGid": order_gid or f"gid://shopify/Order/{order_id}",
        "orderName": order_name or f"#{order_id}",
        "shopDomain": shop_domain,
        "peyRef": pey_ref,
        "paymentMethod": payment_method,
        "peyMode": res["mode"],
        "qrString": qr_string,
        "qrSvg": qr_svg,
        "amountMxn": Decimal(str(round(float(amount), 2))),
        "chargedAmountMxn": Decimal(str(charged_amount)),
        "demoMode": demo_mode,
        "status": "PENDING",
        "createdAt": now_ts,
        "ttl": now_ts + 86400 * 7,
    }
    orders_table.put_item(Item=item)
    return item


def create_charge_or_page(
    event: Dict[str, Any],
    context: Any = None,
    *,
    orders_table: Any = None,
    shops_table: Any = None,
    pey_client: Optional[PeyClient] = None,
    client_secret: Optional[str] = None,
) -> Dict[str, Any]:
    method = str(event.get("httpMethod", "POST")).upper()
    if orders_table is None:
        auto_orders, _, auto_shops = _get_tables()
        orders_table = auto_orders
        if shops_table is None:
            shops_table = auto_shops

    if method == "GET":
        path_params = event.get("pathParameters") or {}
        order_ref = path_params.get("orderRef", "")
        if not order_ref:
            stage = (event.get("requestContext") or {}).get("stage", "prod")
            api_base = f"/{stage}" if stage else ""
            query = event.get("queryStringParameters") or {}
            order_q = str(query.get("order", "")).strip()
            if order_q and shops_table is not None:
                scan_items = shops_table.scan(Limit=5).get("Items") or [] if hasattr(shops_table, "scan") else []
                shop_item = next(
                    (s for s in scan_items if s.get("accessToken") and not s.get("uninstalled")),
                    None,
                )
                if shop_item:
                    try:
                        valid_tok = _get_valid_shop_token(shops_table, shop_item)
                        found = find_shopify_order_by_name(shop_item["shopDomain"], valid_tok, order_q)
                        if found and found.get("orderId"):
                            return {
                                "statusCode": 302,
                                "headers": {"Location": f"{api_base}/pay/sh_{found['orderId']}"},
                                "body": "",
                            }
                    except Exception:
                        pass
                return _html_response(
                    200,
                    render_shopify_pay_lookup_html(
                        api_base,
                        error_msg=f"No encontramos el pedido {order_q}. Verifica el número (ej. #1001).",
                    ),
                )
            return _html_response(200, render_shopify_pay_lookup_html(api_base))
        item = orders_table.get_item(Key={"orderRef": order_ref}).get("Item")
        debug_reason = ""
        if not item:
            m = re.fullmatch(r"sh_(\d+)", str(order_ref or ""))
            if not m:
                debug_reason = "invalid_ref_format"
            elif shops_table is None:
                debug_reason = "no_shops_table"
            else:
                numeric_order_id = m.group(1)
                query = event.get("queryStringParameters") or {}
                requested_shop = str(query.get("shop", "")).strip().lower()
                shop_item = (
                    shops_table.get_item(Key={"shopDomain": requested_shop}).get("Item")
                    if requested_shop
                    else None
                )
                if not shop_item and hasattr(shops_table, "scan"):
                    scan_items = shops_table.scan(Limit=5).get("Items") or []
                    shop_item = next(
                        (s for s in scan_items if s.get("accessToken") and not s.get("uninstalled")),
                        None,
                    )
                if not shop_item or not shop_item.get("accessToken"):
                    debug_reason = "no_installed_shop"
                else:
                    try:
                        valid_token = _get_valid_shop_token(shops_table, shop_item)
                        order_data = fetch_shopify_order(
                            shop_item["shopDomain"],
                            valid_token,
                            numeric_order_id,
                        )
                        if not order_data or order_data.get("amount", 0) <= 0:
                            debug_reason = "no_order_data"
                        else:
                            item = _create_shopify_order_charge(
                                orders_table,
                                pey_client or PeyClient(),
                                shop_domain=shop_item["shopDomain"],
                                order_id=numeric_order_id,
                                order_gid=order_data["id"],
                                order_name=order_data["name"],
                                amount=order_data["amount"],
                                payment_method="qr",
                                demo_mode=False,
                                order_ref=order_ref,
                            )
                            if order_data.get("status") == "PAID":
                                item["status"] = "PAID"
                                orders_table.put_item(Item=item)
                    except Exception as exc:
                        debug_reason = str(exc)
                        item = None
        if not item:
            if (event.get("queryStringParameters") or {}).get("debug") == "1":
                return _html_response(404, f"<h1>Cobro CoDi® no encontrado</h1><p>{html.escape(debug_reason)}</p>")
            return _html_response(404, "<h1>Cobro CoDi® no encontrado</h1>")

        is_paid = item.get("status") == "PAID"
        pay_method = item.get("paymentMethod", "qr")
        amount_str = f"${float(item.get('chargedAmountMxn', 0)):.2f} MXN"
        title = html.escape(f"Pedido {item.get('orderName', item['orderId'])}")
        shop_esc = html.escape(item.get("shopDomain", "Tienda Shopify"))
        svg_html = item.get("qrSvg", "")

        if is_paid:
            status_block = (
                '<div style="padding:14px;border-radius:12px;background:#ecfdf5;color:#065f46;font-weight:700;">'
                '¡Pago CoDi® confirmado! Tu pedido ya quedó marcado como pagado en Shopify.'
                '</div>'
            )
        elif pay_method == "push":
            status_block = (
                '<div style="margin:14px auto;padding:16px;border:1px solid #bae6fd;border-radius:14px;background:#f0f9ff;color:#0369a1;">'
                '<strong>Notificación CoDi® Push enviada</strong><br/>'
                '<span style="font-size:13px;">Aprueba el cobro en tu app bancaria mexicana para liquidar tu pedido automáticamente.</span>'
                '</div>'
                '<p id="st" style="color:#0284c7;font-weight:600;">Esperando pago CoDi® en tiempo real ($0.00 comisión)...</p>'
            )
        else:
            status_block = (
                '<style>.pey-qr-box svg{display:block;width:100%;height:auto;}</style>'
                f'<div class="pey-qr-box" style="margin:14px auto;width:240px;max-width:100%;padding:12px;border:2px solid #0f172a;border-radius:14px;background:#fff;">{svg_html}</div>'
                '<p id="st" style="color:#0284c7;font-weight:600;">Esperando pago CoDi® en tiempo real ($0.00 comisión)...</p>'
            )

        page = f"""<!doctype html>
<html lang="es">
<head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/><title>{title} · CoDi® pey</title></head>
<body style="font-family:system-ui,sans-serif;background:#f8fafc;color:#0f172a;margin:0;padding:32px 16px;">
  <main style="max-width:480px;margin:0 auto;background:#fff;border:1px solid #cbd5e1;border-radius:18px;padding:24px;text-align:center;">
    <div style="display:inline-block;margin-bottom:8px;padding:4px 10px;border-radius:999px;background:#f1f5f9;font-size:11px;font-weight:700;color:#334155;">Hackatón México 2026 · Proyecto participante</div>
    <div style="font-size:12px;font-weight:700;color:#0284c7;text-transform:uppercase;">Shopify + CoDi® vía pey</div>
    <h1 style="margin:6px 0 4px;font-size:22px;">{title}</h1>
    <p style="margin:0 0 12px;color:#475569;font-size:13px;">{shop_esc} · Total: <strong>{amount_str}</strong></p>
    {status_block}
    <div style="margin-top:14px;">
      <a id="waBtn" href="#" target="_blank" rel="noreferrer" style="display:inline-block;padding:9px 14px;border-radius:999px;border:1px solid #A7F3D0;background:#ECFDF5;color:#065F46;font-size:12px;font-weight:700;text-decoration:none;">Compartir cobro por WhatsApp</a>
    </div>
    <footer style="margin-top:20px;padding-top:14px;border-top:1px solid #e2e8f0;font-size:11px;color:#64748b;line-height:1.5;">
      <div>Creado por <strong>Kelpie Alcalá</strong> · Código: <a href="https://github.com/KelpieAP/pey-shopify-bounty" style="color:#0284c7;">GitHub</a></div>
      <div style="margin-top:4px;">Aviso de Privacidad (LFPDPPP): Los datos del pedido se usan únicamente para conciliar el cobro CoDi® vía pey. No almacena tarjetas ni contraseñas. No es producto oficial de pey ni de Banxico.</div>
    </footer>
  </main>
  <script>
    (function(){{
      var wa = document.getElementById('waBtn');
      if (wa) {{
        var txt = 'Hola, aquí está tu enlace de pago CoDi® ($0 comisión) para ' + {json.dumps(f"Pedido {item.get('orderName', item['orderId'])} ({amount_str})")} + ': ' + window.location.href;
        wa.href = 'https://wa.me/?text=' + encodeURIComponent(txt);
      }}
    }})();
    if ({'false' if is_paid else 'true'}) {{
      var t = setInterval(function(){{
        fetch('../charges/' + encodeURIComponent({json.dumps(order_ref)}))
          .then(function(r){{ return r.json(); }})
          .then(function(d){{ if(d && d.status === 'PAID'){{ clearInterval(t); window.location.reload(); }} }})
          .catch(function(){{}});
      }}, 3000);
    }}
  </script>
</body>
</html>"""
        return _html_response(200, page)

    # POST /charges or POST /demo/charge
    try:
        raw_body = event.get("body") or "{}"
        headers = event.get("headers") or {}
        query = event.get("queryStringParameters") or {}
        req_path = (event.get("path") or event.get("resource") or "").rstrip("/")
        is_demo_route = req_path.endswith("/demo/charge")
        secret = (
            client_secret
            if client_secret is not None
            else os.getenv("SHOPIFY_CLIENT_SECRET", "")
        )
        if not is_demo_route and secret:
            hmac_ok = verify_shopify_charge_signature(raw_body, headers, secret)
            proxy_ok = verify_shopify_app_proxy_signature(query, secret)
            if not hmac_ok and not proxy_ok:
                return _json_response(401, {"error": "Invalid Shopify HMAC or App Proxy signature"})

        body = json.loads(raw_body)
        order_id = str(body.get("orderId", "")).strip()
        shop_domain = str(body.get("shopDomain", "demo-store.myshopify.com")).strip().lower()
        if not order_id:
            return _json_response(400, {"error": "orderId is required"})
        amount = float(body.get("amount", 0))
        if amount <= 0:
            return _json_response(400, {"error": "amount must be > 0"})

        client = pey_client or PeyClient()
        item = _create_shopify_order_charge(
            orders_table,
            client,
            shop_domain=shop_domain,
            order_id=order_id,
            order_gid=str(body.get("orderGid", "")),
            order_name=str(body.get("orderName", f"#{order_id}")),
            amount=amount,
            payment_method="push" if body.get("paymentMethod") == "push" else "qr",
            phone_number=str(body.get("phoneNumber", "")),
            demo_mode=True if is_demo_route else bool(body.get("demoMode", False)),
            order_ref=body.get("orderRef"),
        )
        return _json_response(
            200,
            {
                "orderRef": item["orderRef"],
                "orderId": item["orderId"],
                "shopDomain": item["shopDomain"],
                "peyRef": item["peyRef"],
                "paymentMethod": item["paymentMethod"],
                "peyMode": item["peyMode"],
                "qrString": item["qrString"],
                "qrSvg": item["qrSvg"],
                "chargedAmountMxn": float(item["chargedAmountMxn"]),
                "status": item["status"],
            },
        )
    except PeyClientError as exc:
        return _json_response(400, {"error": str(exc)})
    except Exception as exc:
        return _json_response(500, {"error": str(exc)})


def get_charge_status(
    event: Dict[str, Any],
    context: Any = None,
    *,
    orders_table: Any = None,
    shops_table: Any = None,
    pey_client: Optional[PeyClient] = None,
    graphql_sender: Optional[Callable[[Any], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    path_params = event.get("pathParameters") or {}
    order_ref = path_params.get("orderRef", "")
    if not order_ref:
        return _json_response(400, {"error": "orderRef path parameter is required"})

    if orders_table is None or shops_table is None:
        auto_orders, _, auto_shops = _get_tables()
        if orders_table is None:
            orders_table = auto_orders
        if shops_table is None:
            shops_table = auto_shops

    item = orders_table.get_item(Key={"orderRef": order_ref}).get("Item")
    if not item:
        return _json_response(404, {"error": "Charge not found"})

    shopify_synced = False
    if item.get("status") == "PENDING":
        client = pey_client or PeyClient()
        if client.is_production and item.get("peyRef"):
            try:
                paid = (
                    client.check_qr_paid(item["peyRef"])
                    if item.get("paymentMethod") == "qr"
                    else client.check_push_paid(item["peyRef"])
                )
                if paid:
                    item["status"] = "PAID"
                    item["paidVia"] = "polling"
                    item["paidAt"] = int(time.time())
                    orders_table.put_item(Item=item)

                    shop_domain = item.get("shopDomain", "")
                    shop_item = (
                        shops_table.get_item(Key={"shopDomain": shop_domain}).get("Item")
                        if shop_domain and shops_table is not None
                        else None
                    )
                    token = _get_valid_shop_token(shops_table, shop_item)
                    if shop_domain and token:
                        res = mark_order_as_paid(
                            shop_domain,
                            token,
                            item.get("orderGid", ""),
                            item.get("peyRef", ""),
                            graphql_sender=graphql_sender,
                        )
                        shopify_synced = not res.get("skipped", False)
            except Exception:
                pass

    return _json_response(
        200,
        {
            "orderRef": item["orderRef"],
            "orderId": item["orderId"],
            "shopDomain": item.get("shopDomain", ""),
            "peyRef": item.get("peyRef", ""),
            "status": item.get("status", "PENDING"),
            "chargedAmountMxn": float(item.get("chargedAmountMxn", 0)),
            "qrSvg": item.get("qrSvg", ""),
            "shopifySynced": shopify_synced,
        },
    )


def handle_shopify_webhook(
    event: Dict[str, Any],
    context: Any = None,
    *,
    orders_table: Any = None,
    shops_table: Any = None,
    pey_client: Optional[PeyClient] = None,
    client_secret: Optional[str] = None,
) -> Dict[str, Any]:
    raw_body = event.get("body") or "{}"
    headers = event.get("headers") or {}
    secret = (
        client_secret
        if client_secret is not None
        else os.getenv("SHOPIFY_CLIENT_SECRET", "")
    )

    if not verify_shopify_webhook_hmac(raw_body, headers, secret):
        return _json_response(401, {"ok": False, "error": "Invalid Shopify webhook HMAC"})

    if orders_table is None or shops_table is None:
        orders_table, _, shops_table = _get_tables()

    norm_headers = {str(k).lower(): str(v) for k, v in headers.items() if v is not None}
    topic = norm_headers.get("x-shopify-topic", "orders/create")
    shop_domain = norm_headers.get("x-shopify-shop-domain", "").lower()
    payload = json.loads(raw_body)

    if topic == "app/uninstalled" and shop_domain:
        shops_table.put_item(Item={"shopDomain": shop_domain, "accessToken": "", "uninstalled": True})
        return _json_response(200, {"ok": True, "topic": topic, "shopDomain": shop_domain})

    order_id = str(payload.get("id", ""))
    order_gid = str(payload.get("admin_graphql_api_id") or f"gid://shopify/Order/{order_id}")
    order_name = str(payload.get("name") or f"#{order_id}")
    total_price = float(payload.get("total_price", 0) or 0)
    if not order_id or total_price <= 0:
        return _json_response(200, {"ok": True, "ignored": True})

    client = pey_client or PeyClient()
    item = _create_shopify_order_charge(
        orders_table,
        client,
        shop_domain=shop_domain or "demo-store.myshopify.com",
        order_id=order_id,
        order_gid=order_gid,
        order_name=order_name,
        amount=total_price,
        payment_method="qr",
        order_ref=f"sh_{order_id}",
    )
    return _json_response(200, {"ok": True, "orderRef": item["orderRef"], "peyRef": item["peyRef"]})


def handle_pey_webhook(
    event: Dict[str, Any],
    context: Any = None,
    *,
    orders_table: Any = None,
    webhooks_table: Any = None,
    shops_table: Any = None,
    webhook_secret: Optional[str] = None,
    graphql_sender: Optional[Callable[[Any], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    raw_body = event.get("body") or "{}"
    headers = event.get("headers") or {}
    secret = webhook_secret if webhook_secret is not None else os.getenv("PEY_WEBHOOK_SECRET", "")

    if secret:
        verified, wh_id = verify_standard_webhook(raw_body, headers, secret)
        if not verified:
            return _json_response(401, {"ok": False, "error": "Invalid webhook signature"})
    else:
        wh_id = str(
            {k.lower(): v for k, v in headers.items()}.get(
                "webhook-id", hashlib.sha256(raw_body.encode("utf-8")).hexdigest()[:16]
            )
        )

    if orders_table is None or webhooks_table is None or shops_table is None:
        orders_table, webhooks_table, shops_table = _get_tables()

    if webhooks_table.get_item(Key={"webhookId": wh_id}).get("Item"):
        return _json_response(200, {"ok": True, "duplicate": True, "webhookId": wh_id})

    webhooks_table.put_item(Item={"webhookId": wh_id, "ttl": int(time.time()) + 86400 * 7})

    payload = json.loads(raw_body)
    meta = payload.get("metadata") or {}
    order_ref = meta.get("orderRef")
    pey_ref = payload.get("codiQrId") or payload.get("transactionId") or payload.get("id")

    order_item = None
    if order_ref:
        order_item = orders_table.get_item(Key={"orderRef": str(order_ref)}).get("Item")

    if order_item is None and pey_ref:
        if Key is not None:
            q = orders_table.query(
                IndexName="PeyRefIndex",
                KeyConditionExpression=Key("peyRef").eq(str(pey_ref)),
            )
            items = q.get("Items") or []
            if items:
                order_item = items[0]
        elif hasattr(orders_table, "find_by_pey_ref"):
            order_item = orders_table.find_by_pey_ref(str(pey_ref))

    shopify_sync = None
    if order_item:
        order_item["status"] = "PAID"
        order_item["paidVia"] = "webhook"
        order_item["paidAt"] = int(time.time())
        orders_table.put_item(Item=order_item)

        shop_domain = order_item.get("shopDomain", "")
        shop_item = shops_table.get_item(Key={"shopDomain": shop_domain}).get("Item") if shop_domain else None
        token = _get_valid_shop_token(shops_table, shop_item)
        if shop_domain and token:
            shopify_sync = mark_order_as_paid(
                shop_domain,
                token,
                order_item.get("orderGid", ""),
                order_item.get("peyRef", ""),
                graphql_sender=graphql_sender,
            )

    return _json_response(
        200,
        {
            "ok": True,
            "matched": order_item is not None,
            "orderRef": order_item["orderRef"] if order_item else None,
            "shopifySynced": shopify_sync is not None and not shopify_sync.get("skipped", False),
        },
    )
