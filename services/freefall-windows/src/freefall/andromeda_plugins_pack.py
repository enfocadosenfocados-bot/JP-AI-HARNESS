"""ANDROMEDA OS — Curated Pack of 6 Downloadable Interactive Plugins.

Auto-seeds 6 production-ready, self-contained HTML/CSS/JS plugins into downloads/andromeda_plugins/
so every user immediately has useful tools they can run in Canvas or download as standalone .html files.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from freefall.andromeda_openclaw_dsh import PLUGINS_DIR


BASE_CSS = """
*{box-sizing:border-box}body{margin:0;background:#070b14;color:#e6eefc;font-family:system-ui,sans-serif;padding:18px}
.card{background:#0d1424;border:1px solid rgba(56,189,248,.22);border-radius:12px;padding:16px;max-width:760px;margin:auto}
h2{margin:0 0 10px;color:#34d399;font-size:18px}
input,select,textarea{background:#060a14;border:1px solid #1e293b;color:#fff;padding:8px;border-radius:8px;width:100%;margin-bottom:8px}
button{background:#34d399;color:#041016;border:0;border-radius:8px;padding:8px 14px;font-weight:700;cursor:pointer}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:10px 0}
.kpi{background:#060a14;border:1px solid rgba(255,255,255,.08);border-radius:8px;padding:10px}.kpi small{color:#94a3b8;display:block}.kpi b{font-size:18px;color:#38bdf8}
"""

CURATED_PLUGINS: list[dict[str, str]] = [
    {
        "slug": "roi-pnl-cockpit",
        "name": "📊 ROI & Break-Even Cockpit",
        "description": "Calcula margen neto, CPA máximo, Break-Even ROAS y utilidad proyectada en tiempo real.",
        "html": f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>ROI Cockpit — Andromeda</title><style>{BASE_CSS}</style></head><body>
<div class="card"><h2>📊 ROI &amp; Break-Even Cockpit</h2>
<div class="grid"><div><small>Precio Venta ($)</small><input id="p" type="number" value="99" oninput="calc()"></div>
<div><small>Costo Directo ($)</small><input id="c" type="number" value="22" oninput="calc()"></div>
<div><small>Ads / Adquisición ($)</small><input id="a" type="number" value="25" oninput="calc()"></div>
<div><small>Ventas / Mes</small><input id="v" type="number" value="250" oninput="calc()"></div></div>
<div class="grid"><div class="kpi"><small>Utilidad Unitaria</small><b id="u">$0</b></div>
<div class="kpi"><small>Margen Neto</small><b id="m">0%</b></div>
<div class="kpi"><small>Break-Even ROAS</small><b id="r">0x</b></div>
<div class="kpi"><small>Utilidad Mensual</small><b id="tot">$0</b></div></div></div>
<script>function calc(){{const p=+document.getElementById('p').value||0,c=+document.getElementById('c').value||0,a=+document.getElementById('a').value||0,v=+document.getElementById('v').value||0;const u=p-c-a,m=p?((u/p)*100):0,be=(p-c)>0?(p/(p-c)):0;document.getElementById('u').textContent='$'+u.toFixed(2);document.getElementById('m').textContent=m.toFixed(1)+'%';document.getElementById('r').textContent=be.toFixed(2)+'x';document.getElementById('tot').textContent='$'+(u*v).toLocaleString();}}calc();</script></body></html>""",
    },
    {
        "slug": "youtube-ctr-analyzer",
        "name": "🎬 YouTube CTR & Hook Analyzer",
        "description": "Evalúa longitud, curiosidad, números y truncado móvil de tus títulos de YouTube antes de publicar.",
        "html": f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>YouTube CTR Analyzer</title><style>{BASE_CSS}</style></head><body>
<div class="card"><h2>🎬 YouTube CTR &amp; Hook Analyzer</h2>
<input id="t" value="Construí una Empresa Autónoma con IA en 24 Horas (Sin Programar)" oninput="check()" placeholder="Escribe tu título de YouTube...">
<div class="grid"><div class="kpi"><small>Caracteres (Ideal 45-62)</small><b id="len">0</b></div>
<div class="kpi"><small>Score CTR</small><b id="sc">0/100</b></div>
<div class="kpi"><small>Truncado Móvil</small><b id="tr">OK</b></div></div>
<div id="tips" style="font-size:13px;color:#cbd5e1"></div></div>
<script>function check(){{const t=document.getElementById('t').value.trim();let s=50;const tips=[];if(t.length>=42&&t.length<=65)s+=20;else tips.push('Ajusta entre 42 y 65 caracteres para evitar cortes.');if(/\\d/.test(t))s+=15;else tips.push('Agrega un número concreto (ej. 24h, $10k, 5 pasos).');if(/[?!()]/.test(t))s+=15;else tips.push('Usa paréntesis o signo de impacto para elevar CTR.');document.getElementById('len').textContent=t.length;document.getElementById('sc').textContent=Math.min(100,s)+'/100';document.getElementById('tr').textContent=t.length>65?'⚠️ Se corta':'✅ Limpio';document.getElementById('tips').innerHTML=tips.length?tips.map(x=>'• '+x).join('<br>'):'✅ Título optimizado para alto CTR.';}}check();</script></body></html>""",
    },
    {
        "slug": "prompt-ab-lab",
        "name": "🧪 Prompt A/B & Token Estimator",
        "description": "Compara 2 versiones de un prompt, estima tokens y calcula el ahorro estimado con lean-ctx.",
        "html": f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Prompt A/B Lab</title><style>{BASE_CSS}</style></head><body>
<div class="card"><h2>🧪 Prompt A/B &amp; Token Estimator</h2>
<div class="grid"><div><small>Prompt A</small><textarea id="a" rows="4" oninput="est()">Eres un experto en ventas B2B. Redacta un correo corto y directo.</textarea></div>
<div><small>Prompt B</small><textarea id="b" rows="4" oninput="est()">Actúa como Director Comercial SaaS. Escribe un cold email de 4 líneas con gancho de ROI y CTA de 15 min.</textarea></div></div>
<div class="grid"><div class="kpi"><small>Tokens A</small><b id="ta">0</b></div><div class="kpi"><small>Tokens B</small><b id="tb">0</b></div><div class="kpi"><small>Con lean-ctx (-85%)</small><b id="tl">0</b></div></div></div>
<script>function est(){{const ta=Math.ceil(document.getElementById('a').value.length/4),tb=Math.ceil(document.getElementById('b').value.length/4);document.getElementById('ta').textContent=ta;document.getElementById('tb').textContent=tb;document.getElementById('tl').textContent=Math.max(1,Math.round((ta+tb)*0.15));}}est();</script></body></html>""",
    },
    {
        "slug": "lead-crm-kanban",
        "name": "📋 Mini-CRM Kanban & Export CSV",
        "description": "Gestiona leads y prospectos con estado (Nuevo, Calificado, Cerrado) y descarga en CSV.",
        "html": f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Mini-CRM Kanban</title><style>{BASE_CSS}</style></head><body>
<div class="card"><h2>📋 Mini-CRM Kanban de Leads</h2>
<div class="grid"><input id="n" placeholder="Nombre / Empresa"><input id="v" type="number" placeholder="Valor USD"><select id="s"><option>Nuevo</option><option>Calificado</option><option>Cerrado</option></select><button onclick="add()">+ Agregar</button></div>
<div id="list" style="margin:10px 0;font-size:13px"></div><button onclick="exp()">⬇ Exportar CSV</button></div>
<script>let rows=[{{n:'Cliente Demo',v:2500,s:'Calificado'}}];function render(){{document.getElementById('list').innerHTML=rows.map((r,i)=>`<div style="padding:6px;border-bottom:1px solid #1e293b"><b>${{r.n}}</b> · $${{r.v}} · <span style="color:#34d399">${{r.s}}</span></div>`).join('');}}function add(){{const n=document.getElementById('n').value.trim();if(!n)return;rows.push({{n,v:+document.getElementById('v').value||0,s:document.getElementById('s').value}});document.getElementById('n').value='';render();}}function exp(){{const csv='Nombre,Valor,Estado\\n'+rows.map(r=>`${{r.n}},${{r.v}},${{r.s}}`).join('\\n');const a=document.createElement('a');a.href='data:text/csv;charset=utf-8,'+encodeURIComponent(csv);a.download='andromeda_leads.csv';a.click();}}render();</script></body></html>""",
    },
    {
        "slug": "api-webhook-tester",
        "name": "🔌 API & Webhook Tester",
        "description": "Prueba endpoints HTTP/JSON y webhooks de Andromeda con Idempotency-Key en vivo.",
        "html": f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>API Tester</title><style>{BASE_CSS}</style></head><body>
<div class="card"><h2>🔌 API &amp; Webhook Tester</h2>
<input id="u" value="http://127.0.0.1:4849/health"><button onclick="run()">▶ Probar GET</button>
<pre id="o" style="background:#060a14;padding:10px;border-radius:8px;overflow:auto;max-height:180px;margin-top:10px"></pre></div>
<script>async function run(){{try{{const r=await fetch(document.getElementById('u').value);document.getElementById('o').textContent=await r.text();}}catch(e){{document.getElementById('o').textContent=String(e);}}}}</script></body></html>""",
    },
    {
        "slug": "voice-command-pad",
        "name": "🎤 Voice Command Pad",
        "description": "Botones de comandos rápidos por voz o texto directo hacia el Guía Maestro de Andromeda.",
        "html": f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Voice Command Pad</title><style>{BASE_CSS}</style></head><body>
<div class="card"><h2>🎤 Andromeda Voice &amp; Quick Command Pad</h2>
<div class="grid">
<button onclick="send('Muestra el estado de ahorro de tokens lean-ctx')">⚡ Ver Ahorro Tokens</button>
<button onclick="send('Haz una auditoria AppSec de mi proyecto')">🛡️ Auditar Seguridad</button>
<button onclick="send('Genera 5 slides ejecutivas de Andromeda OS')">📊 Crear Slides</button>
<button onclick="send('Explicame paso a paso como conectar mi celular')">📱 Conectar Celular</button>
</div><pre id="o" style="background:#060a14;padding:10px;border-radius:8px;max-height:180px;overflow:auto"></pre></div>
<script>async function send(m){{document.getElementById('o').textContent='⏳ Enviando al Guía Maestro...';const r=await fetch('http://127.0.0.1:4849/guide/chat',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{message:m}})}});const d=await r.json();const msgs=d.state?.messages||[];document.getElementById('o').textContent=msgs[msgs.length-1]?.text||JSON.stringify(d);}}</script></body></html>""",
    },
]


def ensure_curated_plugins_seeded() -> list[dict[str, Any]]:
    PLUGINS_DIR.mkdir(parents=True, exist_ok=True)
    seeded = []
    for p in CURATED_PLUGINS:
        p_dir = PLUGINS_DIR / p["slug"]
        p_dir.mkdir(parents=True, exist_ok=True)
        html_p = p_dir / "index.html"
        meta_p = p_dir / "plugin.json"
        if not html_p.exists():
            html_p.write_text(p["html"], encoding="utf-8")
        if not meta_p.exists():
            meta = {
                "slug": p["slug"],
                "name": p["name"],
                "description": p["description"],
                "curated": True,
                "downloadUrl": f"/plugins/download/{p['slug']}",
                "createdAt": datetime.now(timezone.utc).isoformat(),
            }
            meta_p.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
        seeded.append({"slug": p["slug"], "name": p["name"], "downloadUrl": f"/plugins/download/{p['slug']}"})
    return seeded
