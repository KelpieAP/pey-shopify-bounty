import base64
import hashlib
import hmac
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable, Dict, List, Optional

SHOPIFY_DOMAIN_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9\-]*\.myshopify\.com$")


def is_valid_shop_domain(shop: str) -> bool:
    return bool(shop and SHOPIFY_DOMAIN_RE.match(shop.strip().lower()))


def verify_shopify_query_hmac(query_params: Dict[str, Any], client_secret: str) -> bool:
    if not client_secret or not query_params:
        return False
    provided = str(query_params.get("hmac", "")).strip()
    if not provided:
        return False

    pairs = []
    for k in sorted(query_params.keys()):
        if k in ("hmac", "signature"):
            continue
        pairs.append(f"{k}={query_params[k]}")
    message = "&".join(pairs)
    expected = hmac.new(
        client_secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, provided)


def verify_shopify_app_proxy_signature(query_params: Dict[str, Any], client_secret: str) -> bool:
    """
    Verifica firmas de Shopify App Proxy (`/apps/pey-codi/...`):
    parámetros ordenados alfabéticamente sin `signature` concatenados sin separador.
    """
    if not client_secret or not query_params:
        return False
    provided = str(query_params.get("signature", "")).strip()
    if not provided:
        return False

    parts = []
    for k in sorted(query_params.keys()):
        if k == "signature":
            continue
        parts.append(f"{k}={query_params[k]}")
    message = "".join(parts)
    expected = hmac.new(
        client_secret.encode("utf-8"), message.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(expected, provided)


def sign_shopify_charge_payload(raw_body: str, timestamp: str, client_secret: str) -> str:
    signed_content = f"{timestamp}.{raw_body}".encode("utf-8")
    return hmac.new(client_secret.encode("utf-8"), signed_content, hashlib.sha256).hexdigest()


def verify_shopify_charge_signature(
    raw_body: str,
    headers: Dict[str, Any],
    client_secret: str,
    tolerance_seconds: int = 300,
    now_ts: Optional[int] = None,
) -> bool:
    if not client_secret:
        return True
    norm = {str(k).lower(): str(v) for k, v in (headers or {}).items() if v is not None}
    got_sig = norm.get("x-pey-shopify-signature", "").strip()
    got_ts = norm.get("x-pey-shopify-timestamp", "").strip()
    if not got_sig or not got_ts:
        return False
    try:
        ts_int = int(got_ts)
    except ValueError:
        return False
    current = int(now_ts if now_ts is not None else time.time())
    if abs(current - ts_int) > tolerance_seconds:
        return False
    expected = sign_shopify_charge_payload(raw_body, got_ts, client_secret)
    return hmac.compare_digest(expected, got_sig)


def verify_shopify_webhook_hmac(raw_body: str, headers: Dict[str, Any], client_secret: str) -> bool:
    if not client_secret:
        return False
    norm = {str(k).lower(): str(v) for k, v in (headers or {}).items() if v is not None}
    provided = norm.get("x-shopify-hmac-sha256", "").strip()
    if not provided:
        return False

    digest = hmac.new(
        client_secret.encode("utf-8"), raw_body.encode("utf-8"), hashlib.sha256
    ).digest()
    expected_b64 = base64.b64encode(digest).decode("ascii")
    return hmac.compare_digest(expected_b64, provided)


def exchange_oauth_code(
    shop_domain: str,
    code: str,
    client_id: str,
    client_secret: str,
    requester: Optional[Callable[[urllib.request.Request], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    url = f"https://{shop_domain}/admin/oauth/access_token"
    payload = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "authorization_code",
            "code": code,
            "expiring": "1",
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "User-Agent": "pey-codi-shopify/1.1",
        },
    )
    if requester is not None:
        return requester(req)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def refresh_offline_token(
    shop_domain: str,
    refresh_token: str,
    client_id: str,
    client_secret: str,
    requester: Optional[Callable[[urllib.request.Request], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Rota un offline access token expirado de Shopify (`grant_type=refresh_token`).
    """
    url = f"https://{shop_domain}/admin/oauth/access_token"
    payload = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "User-Agent": "pey-codi-shopify/1.1",
        },
    )
    if requester is not None:
        return requester(req)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def register_orders_create_webhook(
    shop_domain: str,
    access_token: str,
    callback_url: str,
    graphql_sender: Optional[Callable[[urllib.request.Request], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Registra automáticamente el webhook `orders/create` en Shopify vía Admin GraphQL
    para que cada pedido nuevo genere su cobro CoDi® en DynamoDB al instante.
    """
    if not shop_domain or not access_token or not callback_url:
        return {"skipped": True}

    url = f"https://{shop_domain}/admin/api/2026-10/graphql.json"
    mutation = """
    mutation PeyRegisterOrdersWebhook($topic: WebhookSubscriptionTopic!, $sub: WebhookSubscriptionInput!) {
      webhookSubscriptionCreate(topic: $topic, webhookSubscription: $sub) {
        webhookSubscription { id topic }
        userErrors { field message }
      }
    }
    """
    variables = {
        "topic": "ORDERS_CREATE",
        "sub": {"uri": callback_url, "format": "JSON"},
    }
    body = json.dumps({"query": mutation, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Shopify-Access-Token": access_token,
            "User-Agent": "pey-codi-shopify/1.1",
        },
    )
    if graphql_sender is not None:
        return graphql_sender(req)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def mark_order_as_paid(
    shop_domain: str,
    access_token: str,
    order_gid: str,
    pey_ref: str,
    graphql_sender: Optional[Callable[[urllib.request.Request], Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Marca la orden como pagada en Shopify usando Admin GraphQL API (2025-01)
    y agrega la etiqueta `codi-pey`.
    """
    if not shop_domain or not access_token or not order_gid:
        return {"skipped": True}

    url = f"https://{shop_domain}/admin/api/2026-10/graphql.json"
    mutation = """
    mutation PeyMarkPaid($input: OrderMarkAsPaidInput!, $id: ID!, $tags: [String!]!) {
      orderMarkAsPaid(input: $input) {
        order { id displayFinancialStatus }
        userErrors { field message }
      }
      tagsAdd(id: $id, tags: $tags) {
        node { id }
        userErrors { field message }
      }
    }
    """
    variables = {
        "input": {"id": order_gid},
        "id": order_gid,
        "tags": ["codi-pey", f"pey-ref:{pey_ref}"] if pey_ref else ["codi-pey"],
    }
    body = json.dumps({"query": mutation, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Shopify-Access-Token": access_token,
            "User-Agent": "pey-codi-shopify/1.1",
        },
    )
    if graphql_sender is not None:
        return graphql_sender(req)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_shopify_order(
    shop_domain: str,
    access_token: str,
    order_id: str,
    graphql_sender: Optional[Callable[[urllib.request.Request], Dict[str, Any]]] = None,
) -> Optional[Dict[str, Any]]:
    """
    Consulta una orden existente en Shopify vía Admin GraphQL (2025-01)
    para generar su cobro CoDi® bajo demanda desde `/pay/sh_{orderId}`.
    """
    if not shop_domain or not access_token or not order_id:
        return None

    url = f"https://{shop_domain}/admin/api/2026-10/graphql.json"
    query = """
    query PeyGetOrder($id: ID!) {
      order(id: $id) {
        id
        name
        displayFinancialStatus
        totalPriceSet {
          shopMoney {
            amount
            currencyCode
          }
        }
      }
    }
    """
    order_gid = f"gid://shopify/Order/{order_id}"
    body = json.dumps({"query": query, "variables": {"id": order_gid}}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Shopify-Access-Token": access_token,
            "User-Agent": "pey-codi-shopify/1.1",
        },
    )
    try:
        data = (
            graphql_sender(req)
            if graphql_sender is not None
            else json.loads(urllib.request.urlopen(req, timeout=10).read().decode("utf-8"))
        )
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", "ignore")[:300]
        raise RuntimeError(f"Shopify HTTP {exc.code}: {err_body}") from exc
    order = (data.get("data") or {}).get("order")
    if not order:
        if data.get("errors"):
            raise RuntimeError(f"Shopify GraphQL error: {data.get('errors')}")
        return None
    money = ((order.get("totalPriceSet") or {}).get("shopMoney") or {})
    return {
        "id": str(order.get("id") or order_gid),
        "name": str(order.get("name") or f"#{order_id}"),
        "status": str(order.get("displayFinancialStatus") or "PENDING").upper(),
        "amount": float(money.get("amount") or 0),
    }


def list_shopify_orders(
    shop_domain: str,
    access_token: str,
    limit: int = 10,
    graphql_sender: Optional[Callable[[urllib.request.Request], Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    if not shop_domain or not access_token:
        return []
    url = f"https://{shop_domain}/admin/api/2026-10/graphql.json"
    query = """
    query PeyListOrders($first: Int!) {
      orders(first: $first, sortKey: CREATED_AT, reverse: true) {
        nodes {
          id
          name
          displayFinancialStatus
          totalPriceSet {
            shopMoney {
              amount
              currencyCode
            }
          }
        }
      }
    }
    """
    body = json.dumps({"query": query, "variables": {"first": limit}}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Shopify-Access-Token": access_token,
            "User-Agent": "pey-codi-shopify/1.1",
        },
    )
    data = (
        graphql_sender(req)
        if graphql_sender is not None
        else json.loads(urllib.request.urlopen(req, timeout=10).read().decode("utf-8"))
    )
    nodes = (((data.get("data") or {}).get("orders") or {}).get("nodes") or [])
    out: List[Dict[str, Any]] = []
    for n in nodes:
        gid = str(n.get("id") or "")
        numeric_id = gid.rsplit("/", 1)[-1]
        money = ((n.get("totalPriceSet") or {}).get("shopMoney") or {})
        out.append(
            {
                "orderId": numeric_id,
                "gid": gid,
                "name": str(n.get("name") or f"#{numeric_id}"),
                "status": str(n.get("displayFinancialStatus") or "PENDING").upper(),
                "amount": float(money.get("amount") or 0),
                "currency": str(money.get("currencyCode") or "MXN"),
            }
        )
    return out


def find_shopify_order_by_name(
    shop_domain: str,
    access_token: str,
    order_name: str,
    graphql_sender: Optional[Callable[[urllib.request.Request], Dict[str, Any]]] = None,
) -> Optional[Dict[str, Any]]:
    raw = (order_name or "").strip()
    if not shop_domain or not access_token or not raw:
        return None
    if re.fullmatch(r"\d{8,}", raw):
        found = fetch_shopify_order(shop_domain, access_token, raw, graphql_sender=graphql_sender)
        if found:
            return {"orderId": raw, "name": found["name"], "status": found["status"], "amount": found["amount"]}
    norm = raw if raw.startswith("#") else f"#{raw}"
    url = f"https://{shop_domain}/admin/api/2026-10/graphql.json"
    query = """
    query PeyFindOrder($q: String!) {
      orders(first: 1, query: $q) {
        nodes {
          id
          name
          displayFinancialStatus
          totalPriceSet {
            shopMoney {
              amount
              currencyCode
            }
          }
        }
      }
    }
    """
    body = json.dumps({"query": query, "variables": {"q": f"name:{norm}"}}).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Shopify-Access-Token": access_token,
            "User-Agent": "pey-codi-shopify/1.1",
        },
    )
    data = (
        graphql_sender(req)
        if graphql_sender is not None
        else json.loads(urllib.request.urlopen(req, timeout=10).read().decode("utf-8"))
    )
    nodes = (((data.get("data") or {}).get("orders") or {}).get("nodes") or [])
    if not nodes:
        return None
    n = nodes[0]
    gid = str(n.get("id") or "")
    numeric_id = gid.rsplit("/", 1)[-1]
    money = ((n.get("totalPriceSet") or {}).get("shopMoney") or {})
    return {
        "orderId": numeric_id,
        "gid": gid,
        "name": str(n.get("name") or norm),
        "status": str(n.get("displayFinancialStatus") or "PENDING").upper(),
        "amount": float(money.get("amount") or 0),
    }
