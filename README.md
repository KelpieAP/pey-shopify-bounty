# pey CoDi® para Shopify (AWS CDK Bounty)

[![CI](https://github.com/KelpieAP/pey-shopify-bounty/actions/workflows/ci.yml/badge.svg)](https://github.com/KelpieAP/pey-shopify-bounty/actions/workflows/ci.yml)

Aplicación **CoDi® (\$0 comisión)** para **Shopify** construida 100% sobre el stack requerido para los bounties de **pey** en Hackatón México 2026: **AWS CDK + AWS Lambda (Python 3.12) + API Gateway + DynamoDB**.

- **Video Demo (YouTube):** https://youtu.be/rcbOwB_3dsc
- **Demo en vivo (AWS):** https://924nab1mj7.execute-api.us-east-1.amazonaws.com/prod/
- **Portal Comprador (`/pay`):** https://924nab1mj7.execute-api.us-east-1.amazonaws.com/prod/pay
- **Panel OAuth Tienda Shopify:** https://924nab1mj7.execute-api.us-east-1.amazonaws.com/prod/shopify/auth?shop=pey-codi-demo-mx.myshopify.com
- **Health Check AWS:** https://924nab1mj7.execute-api.us-east-1.amazonaws.com/prod/health

## Para el Jurado (Verificación en 30 segundos)

1. Abre la **[Demo en vivo en AWS](https://924nab1mj7.execute-api.us-east-1.amazonaws.com/prod/)** y presiona **Finalizar pedido con CoDi® ($0.01 MXN)** para invocar API Gateway + Lambda Python y generar un QR CoDi® real en `<svg>`.
2. Observa la telemetría de polling en vivo contra DynamoDB (`GET /charges/{orderRef}`), o presiona **Simular Webhook pey (Demo)** → **Probar Idempotencia** para validar `PENDING → PAID` y el bloqueo anti-duplicados.
3. Revisa **[Portal `/pay`](https://924nab1mj7.execute-api.us-east-1.amazonaws.com/prod/pay)** (`#1003 · Liquidado`), **[Panel OAuth](https://924nab1mj7.execute-api.us-east-1.amazonaws.com/prod/shopify/auth?shop=pey-codi-demo-mx.myshopify.com)** y **[Salud AWS](https://924nab1mj7.execute-api.us-east-1.amazonaws.com/prod/health)**.

## Arquitectura Serverless en AWS

```mermaid
sequenceDiagram
    participant C as Cliente Shopify
    participant SH as Tienda Shopify (OAuth + Webhook / UI Extension)
    participant APIGW as Amazon API Gateway
    participant L as AWS Lambda (Python 3.12 + Segno Layer)
    participant DDB as Amazon DynamoDB
    participant P as pey API (CoDi®)

    SH->>APIGW: OAuth /shopify/auth + Webhook orders/create (HMAC SHA-256)
    APIGW->>L: handlers.handle_shopify_webhook / create_charge_or_page
    L->>P: POST /codi/qr o /codi/pn
    P-->>L: qrString o transactionId
    L->>DDB: PutItem pey-shopify-orders + QR SVG local
    C->>APIGW: Abre /pay/{orderRef} (QR SVG inline o Push + polling)
    C->>P: Aprueba pago CoDi® ($0 comisión)
    P->>APIGW: POST /webhooks/pey (Standard Webhooks whsec_)
    APIGW->>L: handlers.handle_pey_webhook
    L->>DDB: Deduplica webhookId y actualiza a PAID
    L->>SH: Admin GraphQL orderMarkAsPaid + tagsAdd
```

## Componentes principales

- **`infra/stack.py` — AWS CDK (Python):**
  - **Parámetros seguros `CfnParameter(..., no_echo=True)`** para llaves y secretos.
  - **Lambda Layer Python puro (`backend/layer`)** con `segno` para generar códigos QR en `<svg>` dentro de AWS sin Docker.
  - **3 tablas DynamoDB:** `pey-shopify-orders` (con GSI `PeyRefIndex` + TTL), `pey-shopify-webhooks` (idempotencia y estado CSRF OAuth + TTL) y `pey-shopify-shops`.
  - **6 Lambdas Python 3.12** con `LogGroup` retenido a 30 días + **API Gateway REST (`prod`)** con throttling (`50 req/s`, ráfaga `100`).
- **`backend/lambdas/` — Lógica Serverless Python:**
  - `shopify_client.py`: validación OAuth `state` CSRF, HMAC de webhooks (`X-Shopify-Hmac-Sha256`), Shopify App Proxy y firmas `X-Pey-Shopify-Signature`, más mutación GraphQL `orderMarkAsPaid`.
  - `pey_client.py`: cobros CoDi® QR (`<svg>` inline) y Push + verificación **Standard Webhooks (`whsec_`)**.
- **`shopify-app/` — App y Extensiones Shopify:**
  - `shopify.app.toml` con scopes, webhooks y App Proxy `/apps/pey-codi`.
  - Theme App Extension (`codi-pay-button.liquid`) y Checkout Thank-You UI Extension (`ThankYou.jsx`).

## Pruebas locales (sin cuenta de AWS)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r infra\requirements.txt
python scripts\build_lambda_layer.py

# Pruebas unitarias Lambdas Python (OAuth CSRF, Shopify HMAC, App Proxy, GraphQL, QR SVG)
python -m unittest discover -s backend/tests -v

# Pruebas de aserciones AWS CDK (3 DynamoDB, 6 Lambdas, 1 Layer, NoEcho params)
python -m unittest discover -s infra/tests -v

# Sintetizar CloudFormation con AWS CDK
cd infra
npx.cmd --yes aws-cdk synth

# Levantar API local en http://127.0.0.1:8788
cd ..
python backend\local_server.py
```

## Despliegue en AWS con CDK

```bash
python scripts/build_lambda_layer.py
cd infra
cdk bootstrap
cdk deploy \
  -c peyApiKey="sk_live_TU_LLAVE_PEY" \
  -c peyWebhookSecret="whsec_TU_SECRETO" \
  -c shopifyClientId="TU_SHOPIFY_CLIENT_ID" \
  -c shopifyClientSecret="TU_SHOPIFY_CLIENT_SECRET"
```
