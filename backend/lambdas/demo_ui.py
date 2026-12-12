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
    .wrap {{ max-width: 1020px; margin: 0 auto; padding: 0 18px 48px; }}
    header {{
      position: sticky; top: 0; z-index: 20;
      background: rgba(250,249,246,0.92); backdrop-filter: blur(8px);
      border-bottom: 1px solid var(--border);
    }}
    .nav {{
      max-width: 1020px; margin: 0 auto; padding: 12px 18px;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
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
      display: inline-flex; align-items: center; gap: 6px;
      padding: 5px 11px; border-radius: 999px; font-size: 11px; font-weight: 700;
      background: var(--shop-soft); color: #065F46; border: 1px solid #A7F3D0;
    }}
    .dot {{ width: 7px; height: 7px; border-radius: 50%; background: var(--shop); }}
    .btn-ghost {{
      border: 1px solid var(--border); background: #fff; color: var(--ink);
      padding: 7px 12px; border-radius: 999px; font-size: 12px; font-weight: 600;
      cursor: pointer; text-decoration: none;
    }}
    .btn-dark {{
      background: #111827; color: #6EE7B7; border: none;
      padding: 7px 14px; border-radius: 999px; font-size: 12px; font-weight: 600;
      text-decoration: none;
    }}
    .hero {{ padding: 26px 0 18px; }}
    .hero h1 {{ margin: 0 0 6px; font-size: 28px; letter-spacing: -0.02em; }}
    .hero p {{ margin: 0; color: var(--muted); font-size: 14px; max-width: 720px; }}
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
        Simula un pedido de <code>demo-store.myshopify.com</code> y págalo con <strong>$0.01 MXN</strong> vía CoDi®.
      </p>
    </section>

    <div class="grid">
      <section class="card">
        <h2>1. Pedido Shopify</h2>
        <div class="prod-list">
          <button type="button" class="prod active" onclick="pickProduct(0, this)">
            <div>
              <div class="prod-name">Tenis Urbanos Oaxaca</div>
              <div class="prod-desc">Pedido Shopify #2041 · demo-store.myshopify.com</div>
            </div>
            <div class="prod-price">$1,290.00 MXN</div>
          </button>
          <button type="button" class="prod" onclick="pickProduct(1, this)">
            <div>
              <div class="prod-name">Mochila Minimalista Impermeable</div>
              <div class="prod-desc">Pedido Shopify #2042 · demo-store.myshopify.com</div>
            </div>
            <div class="prod-price">$890.00 MXN</div>
          </button>
          <button type="button" class="prod" onclick="pickProduct(2, this)">
            <div>
              <div class="prod-name">Gorra Edición México 2026</div>
              <div class="prod-desc">Pedido Shopify #2043 · demo-store.myshopify.com</div>
            </div>
            <div class="prod-price">$350.00 MXN</div>
          </button>
        </div>

        <div class="demo-bar">
          <span>Modo Demo $0.01 MXN (Activo)</span>
          <span>Cobra $0.01 real</span>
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
            shopDomain: 'demo-store.myshopify.com',
            amount: prod.amount,
            paymentMethod: method,
            phoneNumber: method === 'push' ? phone : '',
            demoMode: true
          }})
        }});
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || 'Error creando cobro');

        setSteps('done', 'active', '');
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
            </div>`;
        }}

        pollTimer = setInterval(async () => {{
          try {{
            const stRes = await fetch(API_BASE + '/charges/' + encodeURIComponent(data.orderRef));
            const st = await stRes.json();
            if (st && st.status === 'PAID') {{
              clearInterval(pollTimer);
              setSteps('done', 'done', 'done');
              box.className = 'paid-box';
              box.innerHTML = `
                <div style="font-size:18px; font-weight:800; margin-bottom:6px;">¡Pedido pagado y conciliado en Shopify!</div>
                <div style="font-size:13px; margin-bottom:10px;">Orden guardada en DynamoDB como <strong>PAID</strong> con <strong>$0.00 comisión</strong>.</div>
                <div class="meta" style="color:#111827;">
                  <div><strong>orderRef:</strong> ${{st.orderRef}}</div>
                  <div><strong>peyRef:</strong> ${{st.peyRef}}</div>
                  <div><strong>shopDomain:</strong> ${{st.shopDomain}}</div>
                </div>`;
            }}
          }} catch (_) {{}}
        }}, 3000);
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
