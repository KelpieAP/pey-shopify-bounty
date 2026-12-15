import html


def render_shopify_demo_html(pey_mode: str, has_webhook_secret: bool) -> str:
    mode_label = "En vivo · AWS Lambda Python 3.12 · DynamoDB" if pey_mode == "production" else "Sandbox · AWS Lambda Python 3.12"
    wh_badge = "Webhook firmado activo" if has_webhook_secret else "Polling activo"
    mode_esc = html.escape(mode_label)
    wh_esc = html.escape(wh_badge)

    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>pey CoDi® · App Shopify (Demo AWS)</title>
  <style>
    :root {{
      --bg: #FAF9F6;
      --card: #FFFFFF;
      --ink: #111827;
      --muted: #57534E;
      --border: #E7E5E0;
      --shop: #008060;
      --shop-soft: #ECFDF5;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.5;
    }}
    .wrap {{ max-width: 1140px; margin: 0 auto; padding: 0 18px 48px; }}
    header {{
      position: sticky; top: 0; z-index: 20;
      background: rgba(250,249,246,0.92); backdrop-filter: blur(8px);
      border-bottom: 1px solid var(--border);
    }}
    @media (max-width: 768px) {{
      header {{ position: static; }}
      .hero {{ padding: 12px 0 10px !important; }}
      .steps-3 {{ grid-template-columns: 1fr !important; }}
    }}
    .steps-3 {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; font-size: 12px; color: var(--muted); }}
    .nav {{
      max-width: 1140px; margin: 0 auto; padding: 10px 18px;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
    }}
    @media (min-width: 900px) {{
      .nav {{ flex-wrap: nowrap; }}
      .actions {{ flex-wrap: nowrap; }}
    }}
    .brand {{ display: flex; align-items: center; gap: 10px; }}
    .logo {{
      width: 38px; height: 38px; border-radius: 11px;
      background: var(--shop); color: #fff;
      display: grid; place-items: center; font-weight: 800; font-size: 16px;
    }}
    .title {{ font-weight: 800; font-size: 15px; letter-spacing: -0.01em; }}
    .sub {{ font-size: 11px; color: var(--muted); }}
    .actions {{ display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }}
    .pill {{
      display: inline-flex; align-items: center; gap: 6px; white-space: nowrap;
      padding: 5px 11px; border-radius: 999px; font-size: 11px; font-weight: 700;
      background: var(--shop-soft); color: #065F46; border: 1px solid #A7F3D0;
    }}
    .dot {{ width: 7px; height: 7px; border-radius: 50%; background: var(--shop); }}
    .btn-ghost {{
      border: 1px solid var(--border); background: #fff; color: var(--ink);
      padding: 7px 12px; border-radius: 999px; font-size: 12px; font-weight: 600;
      cursor: pointer; text-decoration: none; white-space: nowrap;
    }}
    .btn-dark {{
      background: #111827; color: #6EE7B7; border: none;
      padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: 600;
      text-decoration: none; white-space: nowrap;
    }}
    .hero {{ padding: 16px 0 12px; }}
    .hero h1 {{ margin: 0 0 6px; font-size: 28px; letter-spacing: -0.02em; }}
    .hero p {{ margin: 0; color: var(--muted); font-size: 14px; max-width: 720px; }}
    .judge-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 12px; }}
    @media (max-width: 820px) {{ .judge-grid {{ grid-template-columns: 1fr; }} }}
    .judge-card {{
      display: block; text-decoration: none; color: inherit;
      background: #fff; border: 1px solid var(--border); border-radius: 16px;
      padding: 14px 16px; transition: border-color .15s ease, transform .15s ease;
    }}
    .judge-card:hover {{ border-color: var(--shop); transform: translateY(-1px); }}
    .judge-tag {{ font-size: 11px; font-weight: 800; color: var(--shop); text-transform: uppercase; letter-spacing: .04em; margin-bottom: 4px; }}
    .judge-title {{ font-size: 14px; font-weight: 800; color: var(--ink); margin-bottom: 3px; }}
    .judge-desc {{ font-size: 12px; color: var(--muted); }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; align-items: start; }}
    @media (max-width: 820px) {{ .grid {{ grid-template-columns: 1fr; }} }}
    .card {{
      background: var(--card); border: 1px solid var(--border);
      border-radius: 18px; padding: 20px; box-shadow: 0 1px 3px rgba(0,0,0,0.03);
    }}
    .card h2 {{ margin: 0 0 14px; font-size: 16px; }}
    .prod-list {{ display: grid; gap: 9px; margin-bottom: 16px; }}
    .prod {{
      display: flex; justify-content: space-between; align-items: center; gap: 10px;
      padding: 11px 13px; border-radius: 12px; border: 1.5px solid var(--border);
      cursor: pointer; background: #fff; text-align: left; width: 100%;
    }}
    .prod.active {{ border-color: var(--shop); background: var(--shop-soft); }}
    .prod-name {{ font-weight: 700; font-size: 13px; color: var(--ink); }}
    .prod-desc {{ font-size: 11px; color: var(--muted); }}
    .prod-price {{ font-weight: 800; font-size: 13px; color: var(--shop); white-space: nowrap; }}
    .demo-bar {{
      display: flex; align-items: center; justify-content: space-between;
      background: var(--shop-soft); border: 1px solid #A7F3D0;
      border-radius: 12px; padding: 10px 13px; margin-bottom: 14px;
      font-size: 12px; color: #065F46; font-weight: 700;
    }}
    .seg {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 14px; }}
    .seg button {{
      padding: 10px; border-radius: 11px; border: 1.5px solid var(--border);
      background: #fff; font-weight: 700; font-size: 13px; cursor: pointer; color: var(--muted);
    }}
    .seg button.active {{ border-color: var(--ink); background: var(--ink); color: #fff; }}
    .field {{ margin-bottom: 14px; }}
    .field label {{ display: block; font-size: 12px; font-weight: 700; margin-bottom: 5px; }}
    .field input {{
      width: 100%; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--border);
      font-size: 14px;
    }}
    .cta {{
      width: 100%; padding: 13px 16px; border: none; border-radius: 12px;
      background: var(--shop); color: #fff; font-weight: 800; font-size: 14px;
      cursor: pointer;
    }}
    .cta:disabled {{ opacity: 0.6; cursor: wait; }}
    .steps {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-bottom: 16px; }}
    .step {{
      padding: 8px 9px; border-radius: 10px; border: 1px solid var(--border);
      font-size: 11px; font-weight: 700; color: var(--muted); background: #FAF9F6;
    }}
    .step.done {{ border-color: #A7F3D0; background: var(--shop-soft); color: #065F46; }}
    .step.active {{ border-color: var(--shop); background: var(--shop-soft); color: var(--shop); }}
    .qr-box {{
      border: 1px dashed var(--border); border-radius: 14px; padding: 18px;
      text-align: center; background: #FAF9F6; min-height: 240px;
      display: flex; flex-direction: column; align-items: center; justify-content: center;
    }}
    .qr-box svg {{ width: 200px; height: 200px; background: #fff; padding: 8px; border-radius: 12px; }}
    .meta {{
      margin-top: 12px; width: 100%; text-align: left; font-size: 12px;
      background: #fff; border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px;
    }}
    .link-btn {{
      display: inline-block; margin-top: 10px; padding: 8px 13px; border-radius: 999px;
      background: #111827; color: #fff; text-decoration: none; font-size: 12px; font-weight: 700;
    }}
    .err {{
      margin-top: 10px; padding: 10px 12px; border-radius: 10px;
      background: #FEF2F2; border: 1px solid #FECACA; color: #991B1B; font-size: 12px;
    }}
    .paid-box {{
      padding: 18px; border-radius: 14px; background: var(--shop-soft);
      border: 1px solid #6EE7B7; color: #065F46; text-align: center;
    }}
  </style>
</head>
<body>
  <header>
    <div class="nav">
      <div class="brand">
        <div class="logo">S</div>
        <div>
          <div class="title">pey CoDi® · App Shopify</div>
          <div class="sub">{mode_esc} · {wh_esc}</div>
        </div>
      </div>
      <div class="actions">
        <span class="pill"><span class="dot"></span>$0.00 comisión bancaria</span>
        <a class="btn-ghost" href="/prod/shopify/auth?shop=pey-codi-demo-mx.myshopify.com" target="_blank" rel="noreferrer">Panel OAuth</a>
        <a class="btn-ghost" href="/prod/pay" target="_blank" rel="noreferrer">Portal /pay</a>
        <a class="btn-ghost" href="/prod/health">Salud AWS</a>
        <a class="btn-ghost" href="https://youtu.be/rcbOwB_3dsc" target="_blank" rel="noreferrer">Video Demo</a>
        <button class="btn-ghost" type="button" onclick="resetDemo()">Reiniciar</button>
        <a class="btn-dark" href="https://github.com/KelpieAP/pey-shopify-bounty" target="_blank" rel="noreferrer">GitHub</a>
      </div>
    </div>
  </header>

  <main class="wrap">
    <section class="hero">
      <h1>Checkout Shopify con CoDi® en vivo</h1>
      <p>
        Demo interactiva desplegada con <strong>AWS CDK + Python 3.12 Lambdas + API Gateway + DynamoDB</strong>.
        Simula un pedido de <code>pey-codi-demo-mx.myshopify.com</code> y págalo con <strong>$0.01 MXN</strong> vía CoDi®.
      </p>
      <div style="margin-top:12px;padding:12px 14px;border-radius:14px;background:#ECFDF5;border:1px solid #A7F3D0;font-size:12px;color:#065F46;">
        <strong>Para el Jurado (&lt; 30 segundos):</strong>
        1) Presiona <strong>Finalizar pedido con CoDi® ($0.01 MXN)</strong> para generar el QR real →
        2) Observa el polling en vivo o presiona <strong>Simular Webhook pey (Demo)</strong> →
        3) Haz clic en <strong>Probar Idempotencia</strong> para verificar bloqueo anti-duplicados y consulta <strong>Salud AWS</strong>.
      </div>
    </section>

    <section class="judge-grid" aria-label="Accesos en vivo para evaluadores">
      <a class="judge-card" href="/prod/shopify/auth?shop=pey-codi-demo-mx.myshopify.com" target="_blank" rel="noreferrer">
        <div class="judge-tag">OAuth 2026 · Tienda Real</div>
        <div class="judge-title">Panel de Pedidos Shopify →</div>
        <div class="judge-desc">Pedidos reales (#1001–#1003) conectados con OAuth, rotación de tokens y webhook ORDERS_CREATE.</div>
      </a>
      <a class="judge-card" href="/prod/pay" target="_blank" rel="noreferrer">
        <div class="judge-tag">Experiencia Comprador</div>
        <div class="judge-title">Portal /prod/pay →</div>
        <div class="judge-desc">Consulta el pedido #1003 y verifica su recibo CoDi® de $0.01 MXN ya liquidado en tiempo real.</div>
      </a>
      <a class="judge-card" href="/prod/health">
        <div class="judge-tag">Salud AWS · API Gateway + 6 Lambdas</div>
        <div class="judge-title">Inspeccionar Salud AWS en vivo →</div>
        <div class="judge-desc">Verifica DynamoDB, Standard Webhooks (whsec_), HMAC-SHA256 y mira el <span style="text-decoration:underline;">Video Demo (1:28)</span> aparte arriba.</div>
      </a>
    </section>

    <div class="grid">
      <section class="card">
        <h2>1. Pedido Shopify</h2>
        <div class="prod-list">
          <button type="button" class="prod active" onclick="pickProduct(0, this)">
            <div>
              <div class="prod-name">Tenis Urbanos Oaxaca</div>
              <div class="prod-desc">Pedido Shopify #2041 · pey-codi-demo-mx.myshopify.com</div>
            </div>
            <div class="prod-price">$1,290.00 MXN</div>
          </button>
          <button type="button" class="prod" onclick="pickProduct(1, this)">
            <div>
              <div class="prod-name">Mochila Minimalista Impermeable</div>
              <div class="prod-desc">Pedido Shopify #2042 · pey-codi-demo-mx.myshopify.com</div>
            </div>
            <div class="prod-price">$890.00 MXN</div>
          </button>
          <button type="button" class="prod" onclick="pickProduct(2, this)">
            <div>
              <div class="prod-name">Gorra Edición México 2026</div>
              <div class="prod-desc">Pedido Shopify #2043 · pey-codi-demo-mx.myshopify.com</div>
            </div>
            <div class="prod-price">$350.00 MXN</div>
          </button>
        </div>

        <div class="demo-bar">
          <span>Modo Demo $0.01 MXN (Activo)</span>
          <span>Cobra $0.01 real</span>
        </div>

        <div id="savingsBox" style="background:#FAF9F6;border:1px solid var(--border);border-radius:12px;padding:10px 13px;margin-bottom:14px;font-size:12px;color:var(--muted);">
          Comisión CoDi®: <strong style="color:#065F46;">$0.00 MXN</strong> vs Tarjeta (~4.06%): <strong style="color:#111827;">$52.37 MXN</strong> ahorrados en este pedido.
        </div>

        <div class="seg">
          <button type="button" id="btnQr" class="active" onclick="setMethod('qr')">CoDi® QR</button>
          <button type="button" id="btnPush" onclick="setMethod('push')">CoDi® Push</button>
        </div>

        <div class="field" id="phoneWrap" style="display:none;">
          <label for="phoneInput">Celular mexicano (10 dígitos para Push CoDi®)</label>
          <input id="phoneInput" type="tel" maxlength="10" placeholder="5512345678" />
        </div>

        <button class="cta" id="payBtn" type="button" onclick="createCharge()">
          Finalizar pedido con CoDi® ($0.01 MXN)
        </button>
        <div id="errBox" class="err" style="display:none;"></div>
      </section>

      <section class="card">
        <h2>2. Página de Cobro CoDi® + Conciliación Shopify</h2>
        <div class="steps">
          <div class="step" id="st1">1. Pedido en DynamoDB</div>
          <div class="step" id="st2">2. Cobro CoDi® pey</div>
          <div class="step" id="st3">3. Shopify PAID</div>
        </div>

        <div id="resultBox" class="qr-box">
          <div style="font-size:13px; color:var(--muted); max-width:300px;">
            Presiona <strong>"Finalizar pedido con CoDi® ($0.01 MXN)"</strong> para generar el QR real y la URL <code>/pay/{{orderRef}}</code> en AWS.
          </div>
        </div>
      </section>
    </div>

    <section class="card" style="margin-top:18px;">
      <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;margin-bottom:10px;">
        <h2 style="margin:0;">Monitor en Vivo de DynamoDB y Webhooks</h2>
        <button class="btn-ghost" type="button" onclick="loadRecent()">Actualizar tabla</button>
      </div>
      <div id="ddbMonitor" style="font-size:12px;color:var(--muted);overflow-x:auto;">Cargando últimos registros desde DynamoDB...</div>
    </section>

    <section class="card" style="margin-top:18px;">
      <h2 style="margin:0 0 10px;">Instalación en Shopify en 60 segundos (OAuth + Webhook)</h2>
      <div class="steps-3">
        <div style="background:#FAF9F6;border:1px solid var(--border);border-radius:12px;padding:10px;"><strong>1. Autoriza OAuth 2.0</strong><br/>Conecta tu tienda Shopify con rotación automática de tokens y estado CSRF en DynamoDB.</div>
        <div style="background:#FAF9F6;border:1px solid var(--border);border-radius:12px;padding:10px;"><strong>2. Webhook ORDERS_CREATE</strong><br/>Cada pedido nuevo genera automáticamente su cobro CoDi® QR/Push firmado con HMAC-SHA256.</div>
        <div style="background:#FAF9F6;border:1px solid var(--border);border-radius:12px;padding:10px;"><strong>3. Conciliación GraphQL</strong><br/>Al recibir el webhook de pey se ejecuta <code>orderMarkAsPaid</code> con $0.00 comisión.</div>
      </div>
    </section>

    <footer style="margin-top:26px;padding-top:16px;border-top:1px solid var(--border);font-size:12px;color:var(--muted);display:flex;flex-wrap:wrap;justify-content:space-between;gap:10px;line-height:1.5;">
      <div>
        Proyecto desarrollado para el <strong>Hackatón México 2026</strong> · Creado por <strong>Kelpie Alcalá</strong> ·
        <a href="https://github.com/KelpieAP/pey-shopify-bounty" target="_blank" rel="noreferrer" style="color:var(--shop);font-weight:700;">GitHub</a>
      </div>
      <div>
        Aviso de Privacidad (LFPDPPP): Sin custodia de fondos; cobros directos cuenta-a-cuenta vía Banxico CoDi® / pey ($0.00 comisión). No es producto oficial de pey ni de Banco de México.
      </div>
    </footer>
  </main>

  <script>
    const API_BASE = window.location.pathname.replace(/\\/+$/, '');
    const PRODUCTS = [
      {{ orderId: '2041', orderName: '#2041', amount: 1290 }},
      {{ orderId: '2042', orderName: '#2042', amount: 890 }},
      {{ orderId: '2043', orderName: '#2043', amount: 350 }},
    ];
    let selectedIdx = 0;
    let method = 'qr';
    let pollTimer = null;

    function pickProduct(idx, el) {{
      selectedIdx = idx;
      document.querySelectorAll('.prod').forEach(b => b.classList.remove('active'));
      el.classList.add('active');
      const amt = PRODUCTS[idx].amount;
      const fee = (amt * 0.0406).toFixed(2);
      document.getElementById('savingsBox').innerHTML =
        `Comisión CoDi®: <strong style="color:#065F46;">$0.00 MXN</strong> vs Tarjeta (~4.06%): <strong style="color:#111827;">$${{fee}} MXN</strong> ahorrados en este pedido.`;
    }}

    async function loadRecent() {{
      const el = document.getElementById('ddbMonitor');
      try {{
        const r = await fetch(API_BASE + '/health?recent=1');
        const d = await r.json();
        const rows = (d && d.recentCharges) || [];
        if (!rows.length) {{
          el.textContent = 'Aún no hay cobros recientes. Genera uno arriba para verlo aparecer en DynamoDB.';
          return;
        }}
        el.innerHTML = '<table style="width:100%;border-collapse:collapse;text-align:left;">' +
          '<thead><tr style="border-bottom:1px solid var(--border);color:#57534E;"><th style="padding:6px;">orderRef</th><th style="padding:6px;">peyRef</th><th style="padding:6px;">Monto</th><th style="padding:6px;">Estado</th><th style="padding:6px;">Seguridad</th></tr></thead><tbody>' +
          rows.map(x => `<tr style="border-bottom:1px solid #F1EFEA;"><td style="padding:6px;font-family:monospace;">${{x.orderRef}}</td><td style="padding:6px;font-family:monospace;">${{x.peyRef || '-'}}</td><td style="padding:6px;">$${{Number(x.chargedAmountMxn || 0).toFixed(2)}}</td><td style="padding:6px;font-weight:700;color:${{x.status === 'PAID' ? '#065F46' : '#92400E'}};">${{x.status}}</td><td style="padding:6px;color:#065F46;">HMAC-SHA256 ✓</td></tr>`).join('') +
          '</tbody></table>';
      }} catch (_) {{
        el.textContent = 'No se pudo consultar DynamoDB en este momento.';
      }}
    }}
    loadRecent();

    let pollTicks = 0;

    async function checkChargeNow(orderRef) {{
      if (!orderRef) return;
      try {{
        const stRes = await fetch(API_BASE + '/charges/' + encodeURIComponent(orderRef));
        const st = await stRes.json();
        pollTicks += 1;
        const tickEl = document.getElementById('pollTelemetry');
        if (tickEl) {{
          tickEl.textContent = `GET /charges/${{orderRef}} → HTTP ${{stRes.status}} (${{st.status || 'PENDING'}}) · Consulta #${{pollTicks}}`;
        }}
        if (st && st.status === 'PAID') {{
          if (pollTimer) clearInterval(pollTimer);
          setSteps('done', 'done', 'done');
          loadRecent();
          renderPaidState(st);
        }}
      }} catch (_) {{}}
    }}

    function renderPaidState(st) {{
      const box = document.getElementById('resultBox');
      box.className = 'paid-box';
      const idempCount = Number(st.idempotencyBlocked || 0);
      box.innerHTML = `
        <div style="font-size:18px; font-weight:800; margin-bottom:6px;">¡Pedido pagado y conciliado en Shopify!</div>
        <div style="font-size:13px; margin-bottom:10px;">Orden guardada en DynamoDB como <strong>PAID</strong> con <strong>$0.00 comisión</strong>.</div>
        <div class="meta" style="color:#111827;">
          <div><strong>orderRef:</strong> ${{st.orderRef}}</div>
          <div><strong>peyRef:</strong> ${{st.peyRef || '-'}}</div>
          <div><strong>shopDomain:</strong> ${{st.shopDomain}} · <strong>Anti-duplicados:</strong> ${{idempCount}}</div>
        </div>
        <div style="margin-top:12px;display:flex;flex-wrap:wrap;justify-content:center;gap:8px;">
          <button type="button" class="btn-ghost" onclick="simulateWebhook('${{st.orderRef}}', this)">Probar Idempotencia (${{idempCount}})</button>
        </div>`;
    }}

    async function simulateWebhook(orderRef, btnEl) {{
      if (btnEl) btnEl.disabled = true;
      try {{
        const res = await fetch(API_BASE + '/demo/charge', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ action: 'simulate_webhook', orderRef }})
        }});
        const d = await res.json();
        if (!res.ok) throw new Error(d.error || 'Error simulando webhook');
        setSteps('done', 'done', 'done');
        loadRecent();
        renderPaidState(d.order);
        const tickEl = document.getElementById('pollTelemetry');
        if (tickEl) tickEl.textContent = d.message || 'Webhook conciliado ✓';
      }} catch (e) {{
        alert(e.message || 'Error');
      }} finally {{
        if (btnEl) btnEl.disabled = false;
      }}
    }}

    function setMethod(m) {{
      method = m;
      document.getElementById('btnQr').classList.toggle('active', m === 'qr');
      document.getElementById('btnPush').classList.toggle('active', m === 'push');
      document.getElementById('phoneWrap').style.display = m === 'push' ? 'block' : 'none';
    }}

    function setSteps(s1, s2, s3) {{
      document.getElementById('st1').className = 'step ' + s1;
      document.getElementById('st2').className = 'step ' + s2;
      document.getElementById('st3').className = 'step ' + s3;
    }}

    function resetDemo() {{
      if (pollTimer) clearInterval(pollTimer);
      pollTimer = null;
      setSteps('', '', '');
      document.getElementById('errBox').style.display = 'none';
      document.getElementById('resultBox').className = 'qr-box';
      document.getElementById('resultBox').innerHTML = '<div style="font-size:13px; color:var(--muted); max-width:300px;">Presiona <strong>"Finalizar pedido con CoDi® ($0.01 MXN)"</strong> para generar el QR real y la URL <code>/pay/{{orderRef}}</code> en AWS.</div>';
    }}

    async function createCharge() {{
      const btn = document.getElementById('payBtn');
      const errBox = document.getElementById('errBox');
      errBox.style.display = 'none';
      if (pollTimer) clearInterval(pollTimer);

      const prod = PRODUCTS[selectedIdx];
      const phone = document.getElementById('phoneInput').value.trim();
      btn.disabled = true;
      btn.textContent = 'Generando cobro en AWS...';
      setSteps('active', '', '');

      try {{
        const res = await fetch(API_BASE + '/demo/charge', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{
            orderId: prod.orderId,
            orderName: prod.orderName,
            shopDomain: 'pey-codi-demo-mx.myshopify.com',
            amount: prod.amount,
            paymentMethod: method,
            phoneNumber: method === 'push' ? phone : '',
            demoMode: true
          }})
        }});
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Error creando cobro');

        setSteps('done', 'active', '');
        loadRecent();

    let pollTicks = 0;

    async function checkChargeNow(orderRef) {{
      if (!orderRef) return;
      try {{
        const stRes = await fetch(API_BASE + '/charges/' + encodeURIComponent(orderRef));
        const st = await stRes.json();
        pollTicks += 1;
        const tickEl = document.getElementById('pollTelemetry');
        if (tickEl) {{
          tickEl.textContent = `GET /charges/${{orderRef}} → HTTP ${{stRes.status}} (${{st.status || 'PENDING'}}) · Consulta #${{pollTicks}}`;
        }}
        if (st && st.status === 'PAID') {{
          if (pollTimer) clearInterval(pollTimer);
          setSteps('done', 'done', 'done');
          loadRecent();
          renderPaidState(st);
        }}
      }} catch (_) {{}}
    }}

    function renderPaidState(st) {{
      const box = document.getElementById('resultBox');
      box.className = 'paid-box';
      const idempCount = Number(st.idempotencyBlocked || 0);
      box.innerHTML = `
        <div style="font-size:18px; font-weight:800; margin-bottom:6px;">¡Pedido pagado y conciliado en Shopify!</div>
        <div style="font-size:13px; margin-bottom:10px;">Orden guardada en DynamoDB como <strong>PAID</strong> con <strong>$0.00 comisión</strong>.</div>
        <div class="meta" style="color:#111827;">
          <div><strong>orderRef:</strong> ${{st.orderRef}}</div>
          <div><strong>peyRef:</strong> ${{st.peyRef || '-'}}</div>
          <div><strong>shopDomain:</strong> ${{st.shopDomain}} · <strong>Anti-duplicados:</strong> ${{idempCount}}</div>
        </div>
        <div style="margin-top:12px;display:flex;flex-wrap:wrap;justify-content:center;gap:8px;">
          <button type="button" class="btn-ghost" onclick="simulateWebhook('${{st.orderRef}}', this)">Probar Idempotencia (${{idempCount}})</button>
        </div>`;
    }}

    async function simulateWebhook(orderRef, btnEl) {{
      if (btnEl) btnEl.disabled = true;
      try {{
        const res = await fetch(API_BASE + '/demo/charge', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{ action: 'simulate_webhook', orderRef }})
        }});
        const d = await res.json();
        if (!res.ok) throw new Error(d.error || 'Error simulando webhook');
        setSteps('done', 'done', 'done');
        loadRecent();
        renderPaidState(d.order);
        const tickEl = document.getElementById('pollTelemetry');
        if (tickEl) tickEl.textContent = d.message || 'Webhook conciliado ✓';
      }} catch (e) {{
        alert(e.message || 'Error');
      }} finally {{
        if (btnEl) btnEl.disabled = false;
      }}
    }}
        const payHref = API_BASE + '/pay/' + encodeURIComponent(data.orderRef);
        const box = document.getElementById('resultBox');
        box.className = 'qr-box';
        if (method === 'push') {{
          box.innerHTML = `
            <div style="font-weight:800; color:var(--shop); margin-bottom:6px;">Notificación CoDi® Push enviada</div>
            <div style="font-size:13px; color:var(--muted);">Autoriza el cobro de <strong>$0.01 MXN</strong> en tu app bancaria.</div>
            <a class="link-btn" href="${{payHref}}" target="_blank" rel="noreferrer">Abrir página /pay/${{data.orderRef}}</a>
            <div class="meta">
              <div><strong>orderRef:</strong> ${{data.orderRef}}</div>
              <div><strong>peyRef:</strong> ${{data.peyRef}}</div>
              <div><strong>Estado:</strong> Esperando confirmación...</div>
            </div>
            <div id="pollTelemetry" style="margin-top:8px;font-family:monospace;font-size:11px;color:#065F46;">Polling activo cada 3s en DynamoDB...</div>
            <div style="margin-top:10px;display:flex;flex-wrap:wrap;justify-content:center;gap:8px;">
              <button type="button" class="btn-ghost" onclick="checkChargeNow('${{data.orderRef}}')">Verificar estado ahora</button>
              <button type="button" class="btn-ghost" onclick="simulateWebhook('${{data.orderRef}}', this)">Simular Webhook pey (Demo)</button>
            </div>`;
        }} else {{
          box.innerHTML = `
            ${{data.qrSvg}}
            <div style="font-size:12px; font-weight:700; margin-top:8px;">Escanea con tu app bancaria ($0.01 MXN)</div>
            <a class="link-btn" href="${{payHref}}" target="_blank" rel="noreferrer">Abrir página de cobro /pay/${{data.orderRef}}</a>
            <div class="meta">
              <div><strong>orderRef:</strong> ${{data.orderRef}}</div>
              <div><strong>peyRef:</strong> ${{data.peyRef}}</div>
              <div><strong>Estado:</strong> Esperando webhook / pago...</div>
            </div>
            <div id="pollTelemetry" style="margin-top:8px;font-family:monospace;font-size:11px;color:#065F46;">Polling activo cada 3s en DynamoDB...</div>
            <div style="margin-top:10px;display:flex;flex-wrap:wrap;justify-content:center;gap:8px;">
              <button type="button" class="btn-ghost" onclick="checkChargeNow('${{data.orderRef}}')">Verificar estado ahora</button>
              <button type="button" class="btn-ghost" onclick="simulateWebhook('${{data.orderRef}}', this)">Simular Webhook pey (Demo)</button>
            </div>`;
        }}
        pollTicks = 0;

        pollTimer = setInterval(() => checkChargeNow(data.orderRef), 3000);
      }} catch (err) {{
        setSteps('', '', '');
        errBox.textContent = err.message || 'Error inesperado';
        errBox.style.display = 'block';
      }} finally {{
        btn.disabled = false;
        btn.textContent = 'Finalizar pedido con CoDi® ($0.01 MXN)';
      }}
    }}
  </script>
</body>
</html>"""


def render_shopify_admin_app_html(shop_domain: str, orders: list, api_base: str) -> str:
    shop_esc = html.escape(shop_domain)
    base_esc = html.escape(api_base)
    rows_html = ""
    for o in orders:
        oid = html.escape(str(o.get("orderId", "")))
        name = html.escape(str(o.get("name", f"#{oid}")))
        amt = float(o.get("amount", 0))
        cur = html.escape(str(o.get("currency", "MXN")))
        st = str(o.get("status", "PENDING")).upper()
        is_paid = st == "PAID"
        badge_bg = "#ECFDF5" if is_paid else "#FFFBEB"
        badge_fg = "#065F46" if is_paid else "#92400E"
        badge_txt = "Pagado" if is_paid else "Pago pendiente"
        pay_url = f"{base_esc}/pay/sh_{oid}?settled=1" if is_paid else f"{base_esc}/pay/sh_{oid}"
        action_label = "Ver Comprobante ✓" if is_paid else "Abrir QR CoDi®"
        rows_html += f"""
        <div class="row">
          <div>
            <div style="font-weight:800;font-size:15px;">Pedido {name} <span class="badge" style="background:{badge_bg};color:{badge_fg};">{badge_txt}</span></div>
            <div style="font-size:12px;color:#57534E;">Total: ${amt:.2f} {cur} · ID: {oid}</div>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">
            <a class="btn-shop" href="{pay_url}" target="_blank" rel="noreferrer">{action_label}</a>
            <button type="button" class="btn-ghost" onclick="copyLink(this, '{pay_url}')">Copiar link</button>
          </div>
        </div>"""

    if not rows_html:
        rows_html = '<div style="padding:20px;text-align:center;color:#57534E;font-size:13px;">Aún no hay pedidos en esta tienda. Crea un pedido en Shopify Admin y recarga esta pantalla.</div>'

    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>pey CoDi® · Panel de Pedidos ({shop_esc})</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: system-ui, -apple-system, sans-serif; background: #FAF9F6; color: #111827; }}
    .wrap {{ max-width: 860px; margin: 28px auto; padding: 0 18px 40px; }}
    .top {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 18px; }}
    .pill {{ display: inline-flex; align-items: center; gap: 6px; padding: 5px 11px; border-radius: 999px; background: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0; font-size: 12px; font-weight: 700; }}
    .card {{ background: #fff; border: 1px solid #E7E5E0; border-radius: 18px; padding: 18px; box-shadow: 0 1px 3px rgba(0,0,0,0.03); }}
    .row {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px; padding: 14px 12px; border-bottom: 1px solid #F1EFEA; }}
    .row:last-child {{ border-bottom: none; }}
    .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; margin-left: 6px; }}
    .btn-shop {{ background: #008060; color: #fff; text-decoration: none; padding: 8px 14px; border-radius: 999px; font-size: 12px; font-weight: 700; }}
    .btn-ghost {{ border: 1px solid #E7E5E0; background: #fff; color: #111827; padding: 7px 12px; border-radius: 999px; font-size: 12px; font-weight: 600; cursor: pointer; text-decoration: none; }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top">
      <div>
        <div class="pill">Conectada por OAuth · Webhook activo · $0.00 comisión</div>
        <h1 style="margin:8px 0 2px;font-size:24px;">pey CoDi® · {shop_esc}</h1>
        <div style="font-size:13px;color:#57534E;">Panel de pedidos reales conectados a AWS Lambda + DynamoDB.</div>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <a class="btn-ghost" href="{base_esc}/">← Volver a la Demo AWS</a>
        <a class="btn-ghost" href="{base_esc}/shopify/auth?shop={shop_esc}">Actualizar</a>
        <a class="btn-ghost" href="{base_esc}/pay" target="_blank" rel="noreferrer">Portal Comprador</a>
      </div>
    </div>
    <div class="card">{rows_html}</div>
    <footer style="margin-top:20px;padding-top:14px;border-top:1px solid #E7E5E0;font-size:11px;color:#57534E;line-height:1.5;">
      Proyecto desarrollado para el <strong>Hackatón México 2026</strong> · Creado por <strong>Kelpie Alcalá</strong> ·
      Aviso de Privacidad (LFPDPPP): Sin custodia de fondos; cobros directos vía Banxico CoDi® / pey ($0.00 comisión). No es producto oficial de pey ni de Banco de México.
    </footer>
  </div>
  <script>
    function copyLink(btn, path) {{
      const full = window.location.origin + path;
      navigator.clipboard.writeText(full).then(() => {{
        const prev = btn.textContent;
        btn.textContent = '¡Copiado!';
        setTimeout(() => btn.textContent = prev, 1500);
      }});
    }}
  </script>
</body>
</html>"""


def render_shopify_pay_lookup_html(api_base: str, error_msg: str = "") -> str:
    base_esc = html.escape(api_base)
    err_html = (
        f'<div style="margin-top:12px;padding:10px 12px;border-radius:10px;background:#FEF2F2;border:1px solid #FECACA;color:#991B1B;font-size:13px;">{html.escape(error_msg)}</div>'
        if error_msg
        else ""
    )
    return f"""<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Pagar pedido Shopify con CoDi® · pey</title>
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; font-family: system-ui, -apple-system, sans-serif; background: #FAF9F6; color: #111827; padding: 24px 16px; }}
    .box {{ max-width: 440px; margin: 40px auto; background: #fff; border: 1px solid #E7E5E0; border-radius: 18px; padding: 26px; text-align: center; box-shadow: 0 2px 6px rgba(0,0,0,0.04); }}
    input {{ width: 100%; padding: 12px 14px; border-radius: 12px; border: 1.5px solid #D6D3CD; font-size: 16px; text-align: center; margin: 14px 0; }}
    button {{ width: 100%; padding: 13px; border: none; border-radius: 12px; background: #008060; color: #fff; font-weight: 800; font-size: 15px; cursor: pointer; }}
  </style>
</head>
<body>
  <div class="box">
    <div style="font-size:11px;font-weight:700;color:#065F46;background:#ECFDF5;display:inline-block;padding:4px 10px;border-radius:999px;">SHOPIFY + CODI® VÍA PEY ($0.00 COMISIÓN)</div>
    <h1 style="margin:12px 0 6px;font-size:22px;">Paga tu pedido con CoDi®</h1>
    <p style="margin:0;color:#57534E;font-size:13px;">Ingresa tu número de pedido de Shopify (ejemplo: <strong>#1001</strong> o <strong>1001</strong>) para generar tu código QR al instante.</p>
    <form method="GET" action="{base_esc}/pay">
      <input name="order" type="text" placeholder="#1003" required />
      <button type="submit">Ver QR CoDi® / Comprobante</button>
    </form>
    <div style="margin-top:12px;display:flex;flex-wrap:wrap;justify-content:center;gap:6px;">
      <a href="{base_esc}/pay?order=%231003" style="padding:5px 10px;border-radius:999px;border:1px solid #A7F3D0;background:#ECFDF5;color:#065F46;font-size:11px;font-weight:700;text-decoration:none;">#1003 · Liquidado</a>
      <a href="{base_esc}/pay?order=%231001" style="padding:5px 10px;border-radius:999px;border:1px solid #D6D3CD;background:#FAF9F6;color:#111827;font-size:11px;font-weight:700;text-decoration:none;">#1001</a>
      <a href="{base_esc}/pay?order=%231002" style="padding:5px 10px;border-radius:999px;border:1px solid #D6D3CD;background:#FAF9F6;color:#111827;font-size:11px;font-weight:700;text-decoration:none;">#1002</a>
    </div>
    {err_html}
    <div style="margin-top:16px;">
      <a href="{base_esc}/" style="font-size:12px;font-weight:700;color:#008060;text-decoration:none;">← Volver a la Demo AWS</a>
    </div>
    <footer style="margin-top:18px;padding-top:12px;border-top:1px solid #E7E5E0;font-size:11px;color:#57534E;line-height:1.5;">
      <strong>Hackatón México 2026</strong> · Creado por <strong>Kelpie Alcalá</strong> · Aviso de Privacidad (LFPDPPP): Sin custodia de fondos; cobros vía Banxico CoDi® / pey. No es producto oficial de pey ni de Banxico.
    </footer>
  </div>
</body>
</html>"""
