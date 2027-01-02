"""ANDROMEDA OS — Enterprise Design System, Multi-Column Footer & Legal/Company Pages.

Implements Modern Web Guidance patterns (in oklab / in oklch gradient interpolation
with @supports fallback, layered ambient shadows, architectural CSS grid texture,
WCAG AA contrast, forced-colors, prefers-reduced-motion, strict CSP nonce,
zero raw @ emails in HTML to prevent Cloudflare email-decode.min.js).
"""

from __future__ import annotations

import html as html_lib
import json

GITHUB_RELEASES = "https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS/releases"

ENTERPRISE_PAGE_SLUGS = {
    "/privacy",
    "/terms",
    "/refunds",
    "/acceptable-use",
    "/security",
    "/about",
    "/careers",
    "/contact",
    "/changelog",
}

ENTERPRISE_CSS = """
:root{
  color-scheme:dark;
  --in-oklab: ;
  --in-oklch: ;
  --surface-elevated:rgba(15,24,46,.92);
  --shadow-ambient:0 1px 0 rgba(255,255,255,.06) inset,0 12px 32px -12px rgba(0,0,0,.65),0 28px 64px -24px rgba(2,8,23,.85);
  --shadow-glow:0 0 0 1px rgba(52,211,153,.28),0 18px 44px -16px rgba(56,189,248,.28);
}
@supports (background: linear-gradient(in oklab, white, black)){
  :root{
    --in-oklab: in oklab;
    --in-oklch: in oklch;
  }
}
body{
  background:
    radial-gradient(ellipse 85% 48% at 18% -8%,rgba(56,189,248,.20),transparent 58%),
    radial-gradient(ellipse 70% 42% at 86% 2%,rgba(52,211,153,.15),transparent 55%),
    radial-gradient(circle at 50% 0%,rgba(129,140,248,.10),transparent 42%),
    radial-gradient(rgba(148,163,184,.085) 1px,transparent 1px),
    var(--bg);
  background-size:auto,auto,auto,28px 28px,auto;
}
.card{
  position:relative;
  background:linear-gradient(to bottom var(--in-oklab),rgba(16,26,50,.88),rgba(9,15,30,.92));
  box-shadow:var(--shadow-ambient);
}
.card::before{
  content:"";
  position:absolute;
  inset:0 18px auto 18px;
  height:1px;
  background:linear-gradient(to right var(--in-oklab),transparent,rgba(148,163,184,.28),transparent);
  pointer-events:none;
}
.card:hover{
  border-color:rgba(56,189,248,.42);
  box-shadow:var(--shadow-glow);
}
.btn-primary{
  background:linear-gradient(90deg var(--in-oklch),#34d399,#38bdf8);
  color:#031016;
  box-shadow:0 8px 24px -8px rgba(52,211,153,.55);
}
.trust-strip{
  max-width:1180px;
  margin:14px auto 0;
  padding:0 20px;
}
.trust-bar{
  display:flex;
  flex-wrap:wrap;
  align-items:center;
  justify-content:space-between;
  gap:12px 22px;
  padding:14px 22px;
  border-radius:14px;
  background:rgba(10,17,34,.74);
  border:1px solid rgba(56,189,248,.15);
  font-size:12.5px;
  color:#cbd5e1;
}
.trust-item{
  display:inline-flex;
  align-items:center;
  gap:8px;
  font-weight:600;
  white-space:nowrap;
}
.trust-dot{
  width:7px;
  height:7px;
  border-radius:50%;
  background:var(--accent);
  box-shadow:0 0 10px rgba(52,211,153,.75);
  flex-shrink:0;
}
.cta-banner{
  max-width:1180px;
  margin:56px auto 0;
  padding:0 20px;
}
.cta-inner{
  position:relative;
  overflow:hidden;
  border-radius:24px;
  padding:44px 36px;
  border:1px solid rgba(52,211,153,.32);
  background:
    radial-gradient(ellipse 70% 90% at 15% 0%,rgba(52,211,153,.16),transparent 62%),
    radial-gradient(ellipse 60% 80% at 90% 100%,rgba(56,189,248,.18),transparent 60%),
    linear-gradient(to bottom var(--in-oklab),rgba(13,22,43,.95),rgba(7,12,25,.98));
  box-shadow:var(--shadow-ambient);
  display:flex;
  flex-wrap:wrap;
  align-items:center;
  justify-content:space-between;
  gap:24px;
}
.cta-inner h2{
  font-family:'Space Grotesk',sans-serif;
  font-size:clamp(24px,3vw,34px);
  margin:0 0 8px;
  letter-spacing:-.02em;
}
.cta-inner p{
  margin:0;
  color:var(--muted);
  max-width:560px;
  font-size:15px;
}
.cta-actions{display:flex;flex-wrap:wrap;gap:10px;align-items:center}

/* Enterprise Multi-Column Footer */
.site-footer{
  text-align:left;
  margin-top:76px;
  padding:56px 20px 32px;
  border-top:1px solid rgba(56,189,248,.16);
  background:linear-gradient(to bottom var(--in-oklab),rgba(6,11,23,.92),#03060e);
  color:var(--muted);
  font-size:13.5px;
}
.footer-grid{
  max-width:1180px;
  margin:0 auto;
  display:grid;
  grid-template-columns:minmax(220px,1.65fr) repeat(4,minmax(130px,1fr));
  gap:36px 28px;
}
@media(max-width:960px){
  .footer-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:28px 20px}
  .footer-brand{grid-column:1 / -1}
}
@media(max-width:540px){
  .footer-grid{grid-template-columns:1fr;gap:24px}
}
.footer-brand-logo{
  display:inline-flex;
  align-items:center;
  gap:10px;
  text-decoration:none;
  margin-bottom:12px;
}
.footer-brand-logo span{
  font-family:'Space Grotesk',sans-serif;
  font-weight:700;
  font-size:17px;
  letter-spacing:1.1px;
  background:linear-gradient(90deg var(--in-oklch),#38bdf8,#34d399,#a5b4fc);
  -webkit-background-clip:text;
  -webkit-text-fill-color:transparent;
}
.footer-tagline{
  margin:0 0 16px;
  color:#94a3b8;
  font-size:13px;
  line-height:1.6;
  max-width:300px;
}
.status-pill{
  display:inline-flex;
  align-items:center;
  gap:8px;
  padding:5px 11px;
  border-radius:999px;
  background:rgba(52,211,153,.10);
  border:1px solid rgba(52,211,153,.32);
  color:#a7f3d0;
  font-size:11.5px;
  font-weight:600;
}
.footer-col h3{
  margin:0 0 12px;
  font-size:12px;
  font-weight:800;
  letter-spacing:.9px;
  text-transform:uppercase;
  color:#e2e8f0;
}
.footer-col ul{
  list-style:none;
  margin:0;
  padding:0;
  display:flex;
  flex-direction:column;
  gap:9px;
}
.footer-col a{
  color:#94a3b8;
  text-decoration:none;
  font-size:13px;
  display:inline-flex;
  align-items:center;
  gap:7px;
  transition:color .15s ease;
}
.footer-col a:hover{color:#fff}
.hiring-badge{
  display:inline-block;
  padding:2px 7px;
  border-radius:999px;
  background:rgba(52,211,153,.18);
  border:1px solid rgba(52,211,153,.4);
  color:#34d399;
  font-size:10px;
  font-weight:800;
  letter-spacing:.4px;
  text-transform:uppercase;
}
.footer-bottom{
  max-width:1180px;
  margin:38px auto 0;
  padding-top:22px;
  border-top:1px solid rgba(255,255,255,.07);
  display:flex;
  flex-wrap:wrap;
  align-items:center;
  justify-content:space-between;
  gap:14px;
  font-size:12.5px;
  color:#64748b;
}
.footer-bottom-links{
  display:flex;
  flex-wrap:wrap;
  align-items:center;
  gap:16px;
}
.footer-bottom a{color:#94a3b8;text-decoration:none}
.footer-bottom a:hover{color:#38bdf8}

/* Legal & Company Document Pages */
.doc-shell{
  max-width:920px;
  margin:0 auto;
  padding:44px 20px 20px;
}
.doc-hero{
  margin-bottom:28px;
  padding-bottom:24px;
  border-bottom:1px solid rgba(56,189,248,.16);
}
.doc-hero h1{
  font-family:'Space Grotesk',sans-serif;
  font-size:clamp(30px,4vw,44px);
  margin:8px 0 10px;
  line-height:1.1;
}
.doc-meta{color:var(--muted);font-size:13px}
.doc-prose{
  display:flex;
  flex-direction:column;
  gap:18px;
}
.doc-section{
  background:linear-gradient(to bottom var(--in-oklab),rgba(14,22,42,.86),rgba(9,15,29,.90));
  border:1px solid rgba(56,189,248,.16);
  border-radius:16px;
  padding:22px 24px;
  box-shadow:var(--shadow-ambient);
}
.doc-section h2{
  font-family:'Space Grotesk',sans-serif;
  font-size:19px;
  margin:0 0 10px;
  color:#f8fafc;
}
.doc-section p,.doc-section li{
  color:#cbd5e1;
  font-size:14.5px;
  line-height:1.68;
}
.doc-section ul{margin:8px 0 0;padding-left:20px;display:flex;flex-direction:column;gap:6px}
.role-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px;margin-top:10px}
.role-card{
  background:rgba(8,14,28,.85);
  border:1px solid rgba(56,189,248,.2);
  border-radius:14px;
  padding:18px;
  display:flex;
  flex-direction:column;
  gap:8px;
}
.role-card h3{margin:0;font-size:16px;color:#fff}
.role-meta{font-size:12px;color:#38bdf8;font-weight:700}
.contact-grid{display:grid;grid-template-columns:1.1fr .9fr;gap:20px;margin-top:12px}
@media(max-width:820px){.contact-grid{grid-template-columns:1fr}}
"""


def render_trust_strip(lang: str = "en") -> str:
    is_es = lang == "es"
    items = (
        [
            "55 Herramientas IA · 9 Comandos Slash",
            "Enjambre 6 Etapas (0 trabajo duplicado)",
            "App Nativa Win / macOS / Linux",
            "Vault AES-256 & Cloud 24/7 Aislado",
            "Pagos Seguros PCI-DSS vía Stripe",
        ]
        if is_es
        else [
            "55 AI Tools · 9 Slash Workflows",
            "6-Stage Massive Swarm (0 Duplicate Work)",
            "Native Win / macOS / Linux App",
            "AES-256 Vault & Isolated 24/7 Cloud",
            "PCI-DSS Billing via Stripe",
        ]
    )
    chips = "".join(f'<div class="trust-item"><span class="trust-dot" aria-hidden="true"></span>{html_lib.escape(it)}</div>' for it in items)
    return f'<div class="trust-strip"><div class="trust-bar" aria-label="Platform highlights">{chips}</div></div>'


def render_pre_footer_cta(lang: str = "en", ver: str = "2.1.9") -> str:
    is_es = lang == "es"
    v = html_lib.escape(ver)
    if is_es:
        h2 = "Despliega tu organización autónoma de IA hoy"
        p = "Empieza gratis en tu escritorio con modelos locales Ollama ($0) o escala a Cloud 24/7 y equipos Agency multi-tenant en un clic."
        b1 = f"Descargar Gratis v{v}"
        b2 = "Ver Planes Cloud"
        b3 = "Hablar con Ventas"
    else:
        h2 = "Deploy your autonomous AI organization today"
        p = "Start free on desktop with local Ollama models ($0) or scale to isolated 24/7 Cloud and multi-tenant Agency seats in one click."
        b1 = f"Download Free v{v}"
        b2 = "Explore Cloud Plans"
        b3 = "Contact Sales"
    return f"""
<section class="cta-banner" aria-label="Get started">
  <div class="cta-inner">
    <div>
      <span class="badge">ANDROMEDA OS v{v}</span>
      <h2>{h2}</h2>
      <p>{p}</p>
    </div>
    <div class="cta-actions">
      <a class="btn btn-primary" href="/download">{b1}</a>
      <a class="btn btn-ghost" href="/#pricing">{b2}</a>
      <a class="btn btn-ghost" href="/contact">{b3}</a>
    </div>
  </div>
</section>"""


def render_enterprise_footer(lang: str = "en", ver: str = "2.1.9") -> str:
    is_es = lang == "es"
    v = html_lib.escape(ver)
    if is_es:
        t = {
            "tag": "El Sistema Operativo Multi-Agente para construir Super Empresas autónomas, laboratorios científicos multi-país y flujos de ingeniería con 0 trabajo duplicado.",
            "status": "Todos los sistemas operativos",
            "c_prod": "Producto",
            "c_comp": "Empresa",
            "c_res": "Recursos",
            "c_leg": "Legal",
            "m_mod": "Módulos (55 Tools)",
            "m_ben": "Benchmarks",
            "m_pri": "Planes y Precios",
            "m_hub": "Plugins & Skills Hub",
            "m_dl": f"Descargar App v{v}",
            "m_mob": "App Móvil PWA",
            "m_por": "Portal de Clientes",
            "co_ab": "Acerca de",
            "co_ca": "Carreras",
            "co_hi": "Contratando",
            "co_se": "Seguridad y Confianza",
            "co_ct": "Contacto y Ventas",
            "co_en": "Enterprise & Agency",
            "re_gh": "GitHub Releases",
            "re_cl": "Cloud Hosted 24/7",
            "re_ch": "Historial de Versiones",
            "re_cm": "Community Open Source",
            "le_pr": "Política de Privacidad",
            "le_tm": "Términos de Servicio",
            "le_rf": "Reembolsos y Cancelación",
            "le_au": "Uso Aceptable",
            "copy": f"© 2026 ANDROMEDA OS Inc. Todos los derechos reservados · v{v}",
            "sup": "Soporte",
        }
    else:
        t = {
            "tag": "The Multi-Agent Operating System for building autonomous AI companies, multi-country scientific research labs, and zero-duplicate engineering swarms.",
            "status": "All systems operational",
            "c_prod": "Product",
            "c_comp": "Company",
            "c_res": "Resources",
            "c_leg": "Legal",
            "m_mod": "Modules (55 Tools)",
            "m_ben": "Benchmarks",
            "m_pri": "Pricing",
            "m_hub": "Plugins & Skills Hub",
            "m_dl": f"Download App v{v}",
            "m_mob": "Mobile Voice PWA",
            "m_por": "Customer Portal",
            "co_ab": "About Us",
            "co_ca": "Careers",
            "co_hi": "We're hiring",
            "co_se": "Security & Trust",
            "co_ct": "Contact & Sales",
            "co_en": "Enterprise & Agency",
            "re_gh": "GitHub Releases",
            "re_cl": "Cloud Hosted 24/7",
            "re_ch": "Changelog",
            "re_cm": "Open Source Community",
            "le_pr": "Privacy Policy",
            "le_tm": "Terms of Service",
            "le_rf": "Refund Policy",
            "le_au": "Acceptable Use",
            "copy": f"© 2026 ANDROMEDA OS Inc. All rights reserved · v{v}",
            "sup": "Support",
        }

    return f"""
<footer class="site-footer" aria-label="Site footer">
  <div class="footer-grid">
    <div class="footer-brand">
      <a class="footer-brand-logo" href="/">
        <svg width="26" height="26" viewBox="0 0 32 32" fill="none" aria-hidden="true">
          <rect width="32" height="32" rx="8" fill="#0b1326" stroke="#38bdf8" stroke-opacity=".45"/>
          <ellipse cx="16" cy="16" rx="11" ry="5.2" transform="rotate(-22 16 16)" stroke="#38bdf8" stroke-width="2"/>
          <circle cx="16" cy="16" r="4.2" fill="#34d399"/>
          <circle cx="23.5" cy="11.5" r="2" fill="#a5b4fc"/>
        </svg>
        <span>ANDROMEDA OS</span>
      </a>
      <p class="footer-tagline">{t['tag']}</p>
      <div class="status-pill"><span class="trust-dot" aria-hidden="true"></span>{t['status']}</div>
    </div>

    <div class="footer-col">
      <h3>{t['c_prod']}</h3>
      <ul>
        <li><a href="/#modules">{t['m_mod']}</a></li>
        <li><a href="/#benchmarks">{t['m_ben']}</a></li>
        <li><a href="/#pricing">{t['m_pri']}</a></li>
        <li><a href="/#hub">{t['m_hub']}</a></li>
        <li><a href="/download">{t['m_dl']}</a></li>
        <li><a href="https://app.andromeda-os.com/mobile" target="_blank" rel="noreferrer">{t['m_mob']}</a></li>
        <li><a href="/portal">{t['m_por']}</a></li>
      </ul>
    </div>

    <div class="footer-col">
      <h3>{t['c_comp']}</h3>
      <ul>
        <li><a href="/about">{t['co_ab']}</a></li>
        <li><a href="/careers">{t['co_ca']} <span class="hiring-badge">{t['co_hi']}</span></a></li>
        <li><a href="/security">{t['co_se']}</a></li>
        <li><a href="/contact">{t['co_ct']}</a></li>
        <li><a href="/contact#enterprise">{t['co_en']}</a></li>
      </ul>
    </div>

    <div class="footer-col">
      <h3>{t['c_res']}</h3>
      <ul>
        <li><a href="{GITHUB_RELEASES}" target="_blank" rel="noreferrer">{t['re_gh']}</a></li>
        <li><a href="/download">{t['re_cl']}</a></li>
        <li><a href="/changelog">{t['re_ch']}</a></li>
        <li><a href="/#pricing">{t['re_cm']}</a></li>
      </ul>
    </div>

    <div class="footer-col">
      <h3>{t['c_leg']}</h3>
      <ul>
        <li><a href="/privacy">{t['le_pr']}</a></li>
        <li><a href="/terms">{t['le_tm']}</a></li>
        <li><a href="/refunds">{t['le_rf']}</a></li>
        <li><a href="/acceptable-use">{t['le_au']}</a></li>
      </ul>
    </div>
  </div>

  <div class="footer-bottom">
    <div>{t['copy']}</div>
    <div class="footer-bottom-links">
      <span>{t['sup']}: <a id="supportEmailLink" data-support-email="1" href="/contact">Contact Support</a></span>
      <a href="/privacy">{t['le_pr']}</a>
      <a href="/terms">{t['le_tm']}</a>
      <a href="/refunds">{t['le_rf']}</a>
    </div>
  </div>
</footer>"""


def _page_content(slug: str, lang: str, ver: str) -> dict[str, str]:
    is_es = lang == "es"
    updated = "Última actualización: 29 de diciembre de 2026" if is_es else "Last updated: December 29, 2026"

    if slug == "/privacy":
        if is_es:
            return {
                "badge": "LEGAL · PRIVACIDAD",
                "title": "Política de Privacidad",
                "meta": f"{updated} · ANDROMEDA OS Inc.",
                "body": """
<section class="doc-section"><h2>1. Datos que recopilamos</h2>
<p>ANDROMEDA OS está diseñado bajo una arquitectura <strong>local-first</strong>. Tus archivos, repositorios Git, bases SQLite locales, secretos de Andromeda Vault (AES-256) y modelos Ollama permanecen en tu dispositivo o en tu instancia dedicada.</p>
<ul>
  <li><strong>Cuenta y licencias</strong>: nombre, correo electrónico, plan contratado, estado de suscripción y token de acceso al Portal.</li>
  <li><strong>Protección anti-piratería</strong>: huella criptográfica anónima SHA-256 del dispositivo (<code>deviceId</code>) para validar el cupo de equipos por licencia (2 Pro, 3 Cloud, 5 Agency).</li>
  <li><strong>Pagos</strong>: procesados íntegramente por <strong>Stripe, Inc.</strong> (PCI-DSS Nivel 1). Nunca almacenamos números completos de tarjeta ni códigos CVV en nuestros servidores.</li>
  <li><strong>Formularios de contacto</strong>: datos enviados voluntariamente en <a href="/contact" style="color:#38bdf8">/contact</a> para soporte o ventas Enterprise.</li>
</ul></section>
<section class="doc-section"><h2>2. Cómo usamos la información</h2>
<ul>
  <li>Emitir, validar, rotar y revocar licencias comerciales <code>ANDR-...</code> y sub-licencias Agency.</li>
  <li>Provisionar, monitorear y despertar bajo demanda instancias <strong>Cloud Hosted 24/7</strong>.</li>
  <li>Enviar correos transaccionales críticos (activación de licencia, Magic Link del portal y alertas de rotación) vía Resend.</li>
  <li>Prevenir fraude, abuso de APIs y uso no autorizado de credenciales.</li>
</ul></section>
<section class="doc-section"><h2>3. Subprocesadores y transferencia</h2>
<p>Utilizamos únicamente proveedores de infraestructura de primer nivel: <strong>Stripe</strong> (facturación), <strong>Cloudflare</strong> (DNS, Zero-Trust TLS y mitigación DDoS) y <strong>Resend</strong> (correo transaccional). Nunca vendemos ni alquilamos datos personales a terceros.</p></section>
<section class="doc-section"><h2>4. Tus derechos (GDPR / CCPA) y contacto</h2>
<p>Puedes solicitar acceso, rectificación, exportación o eliminación de tus datos de cuenta y licencias en cualquier momento escribiendo a <a data-support-email="1" href="/contact" style="color:#38bdf8">Soporte</a> o desde <a href="/contact" style="color:#38bdf8">/contact</a>.</p></section>""",
            }
        return {
            "badge": "LEGAL · PRIVACY",
            "title": "Privacy Policy",
            "meta": f"{updated} · ANDROMEDA OS Inc.",
            "body": """
<section class="doc-section"><h2>1. Information We Collect</h2>
<p>ANDROMEDA OS is engineered with a <strong>local-first</strong> privacy model. Your local files, Git worktrees, SQLite memory databases, AES-256 Vault secrets, and local Ollama inference stay on your hardware or dedicated Cloud instance.</p>
<ul>
  <li><strong>Account &amp; Licensing</strong>: name, work email address, subscription tier, license status, and Customer Portal token.</li>
  <li><strong>Anti-Piracy Seat Binding</strong>: an anonymous one-way SHA-256 hardware identifier (<code>deviceId</code>) used strictly to enforce plan seat limits (2 Pro, 3 Cloud, 5 Agency).</li>
  <li><strong>Payment Processing</strong>: handled directly by <strong>Stripe, Inc.</strong> (PCI-DSS Level 1). We never store raw credit card numbers or CVV codes.</li>
  <li><strong>Support &amp; Sales Inquiries</strong>: messages voluntarily submitted through <a href="/contact" style="color:#38bdf8">/contact</a>.</li>
</ul></section>
<section class="doc-section"><h2>2. How We Use Information</h2>
<ul>
  <li>Issue, verify, rotate, and revoke <code>ANDR-...</code> software licenses and Agency client sub-licenses.</li>
  <li>Provision, isolate, and wake on demand <strong>Cloud Hosted 24/7</strong> instances.</li>
  <li>Deliver essential transactional emails (license keys, portal Magic Links, and key-rotation alerts).</li>
  <li>Prevent unauthorized sharing, brute-force abuse, and billing fraud.</li>
</ul></section>
<section class="doc-section"><h2>3. Subprocessors &amp; Data Sharing</h2>
<p>We rely strictly on trusted infrastructure partners: <strong>Stripe</strong> (payments), <strong>Cloudflare</strong> (DNS, TLS &amp; DDoS protection), and <strong>Resend</strong> (transactional email). We never sell, rent, or broker personal data.</p></section>
<section class="doc-section"><h2>4. Retention, GDPR/CCPA Rights &amp; Contact</h2>
<p>You may request access, correction, portability, or deletion of your account data at any time by contacting <a data-support-email="1" href="/contact" style="color:#38bdf8">Support</a> or submitting a request via <a href="/contact" style="color:#38bdf8">/contact</a>.</p></section>""",
        }

    if slug == "/terms":
        if is_es:
            return {
                "badge": "LEGAL · TÉRMINOS",
                "title": "Términos de Servicio",
                "meta": f"{updated} · ANDROMEDA OS Inc.",
                "body": """
<section class="doc-section"><h2>1. Aceptación y Licencia de Software</h2>
<p>Al descargar o utilizar ANDROMEDA OS aceptas estos Términos. La edición <strong>Community</strong> se ofrece gratuitamente bajo licencia abierta; los planes <strong>Pro ($29/mes)</strong>, <strong>Cloud Hosted 24/7 ($79/mes)</strong> y <strong>Agency Multi-Tenant ($199/mes)</strong> otorgan una licencia comercial no transferible sujeta a suscripción activa.</p></section>
<section class="doc-section"><h2>2. Límites de Dispositivos y Anti-Piratería</h2>
<ul>
  <li><strong>Pro</strong>: hasta 2 dispositivos activos simultáneos.</li>
  <li><strong>Cloud</strong>: hasta 3 dispositivos + 1 instancia Cloud 24/7 aislada.</li>
  <li><strong>Agency</strong>: hasta 5 dispositivos administrativos + hasta 25 sub-licencias de clientes (2 dispositivos por cliente).</li>
</ul>
<p>Compartir públicamente o revender claves individuales está prohibido. Puedes revocar equipos o rotar tu clave filtrada en cualquier momento desde <a href="/portal" style="color:#38bdf8">/portal</a>.</p></section>
<section class="doc-section"><h2>3. Propiedad Intelectual y Salidas de IA</h2>
<p>Conservas el <strong>100 % de la propiedad</strong> sobre el código, documentos, investigaciones, skills y empresas generadas con tus modelos y claves API dentro de ANDROMEDA OS.</p></section>
<section class="doc-section"><h2>4. Facturación, Renovación y Disponibilidad</h2>
<p>Las suscripciones se cobran de forma mensual o anual vía Stripe y se renuevan automáticamente hasta su cancelación. Si una suscripción se cancela o impaga, la licencia pasa a estado suspendido al finalizar el periodo facturado. Consulta nuestra <a href="/refunds" style="color:#38bdf8">Política de Reembolsos</a>.</p></section>""",
            }
        return {
            "badge": "LEGAL · TERMS",
            "title": "Terms of Service",
            "meta": f"{updated} · ANDROMEDA OS Inc.",
            "body": """
<section class="doc-section"><h2>1. Agreement &amp; Software License</h2>
<p>By downloading or using ANDROMEDA OS, you agree to these Terms. The <strong>Community</strong> edition is free and open-source; <strong>Pro ($29/mo)</strong>, <strong>Cloud Hosted 24/7 ($79/mo)</strong>, and <strong>Agency Multi-Tenant ($199/mo)</strong> grant a non-transferable commercial license while your subscription remains active.</p></section>
<section class="doc-section"><h2>2. Seat Limits &amp; License Integrity</h2>
<ul>
  <li><strong>Pro</strong>: up to 2 bound hardware devices.</li>
  <li><strong>Cloud</strong>: up to 3 devices + 1 isolated 24/7 Cloud instance.</li>
  <li><strong>Agency</strong>: up to 5 admin devices + up to 25 isolated client sub-licenses (2 devices per client).</li>
</ul>
<p>Publicly sharing or reselling single-tenant keys is prohibited. You may self-manage active devices or rotate a leaked key anytime in the <a href="/portal" style="color:#38bdf8">Customer Portal</a>.</p></section>
<section class="doc-section"><h2>3. Ownership of Outputs</h2>
<p>You retain <strong>100% ownership</strong> of all code, workflows, research dossiers, SKILL.md modules, and deliverables produced using ANDROMEDA OS with your local models or API keys.</p></section>
<section class="doc-section"><h2>4. Billing, Cancellation &amp; Liability</h2>
<p>Subscriptions are billed via Stripe on a monthly or annual cycle and renew automatically until canceled. Services are provided "as is" to the maximum extent permitted by law. See our <a href="/refunds" style="color:#38bdf8">Refund &amp; Cancellation Policy</a> for billing protections.</p></section>""",
        }

    if slug == "/refunds":
        if is_es:
            return {
                "badge": "LEGAL · FACTURACIÓN",
                "title": "Política de Reembolsos y Cancelación",
                "meta": f"{updated} · Garantía transparente de 14 días",
                "body": """
<section class="doc-section"><h2>1. Garantía de Reembolso de 14 Días</h2>
<p>Ofrecemos una <strong>garantía de reembolso completo de 14 días</strong> en tu primera suscripción a los planes <strong>Pro</strong>, <strong>Cloud Hosted 24/7</strong> o <strong>Agency</strong> si la plataforma no cumple con tus expectativas técnicas.</p></section>
<section class="doc-section"><h2>2. Cancelación en Cualquier Momento (Sin Permanencia)</h2>
<p>Puedes cancelar tu suscripción antes de la siguiente fecha de renovación sin penalizaciones. Mantendrás acceso completo hasta el final del ciclo ya pagado y podrás seguir usando la edición gratuita <strong>Community ($0)</strong> indefinidamente.</p></section>
<section class="doc-section"><h2>3. Cómo Solicitar un Reembolso</h2>
<p>Envía tu correo de compra y número de factura de Stripe a <a data-support-email="1" href="/contact" style="color:#38bdf8">Soporte</a> o mediante <a href="/contact" style="color:#38bdf8">/contact</a>. Procesamos los reembolsos aprobados en un plazo de <strong>3 a 5 días hábiles</strong> directamente al método de pago original vía Stripe.</p></section>""",
            }
        return {
            "badge": "LEGAL · BILLING",
            "title": "Refund &amp; Cancellation Policy",
            "meta": f"{updated} · Transparent 14-day guarantee",
            "body": """
<section class="doc-section"><h2>1. 14-Day Money-Back Guarantee</h2>
<p>We offer a <strong>14-day full refund guarantee</strong> on first-time subscriptions to <strong>Pro</strong>, <strong>Cloud Hosted 24/7</strong>, or <strong>Agency</strong> if ANDROMEDA OS does not meet your technical workflow requirements.</p></section>
<section class="doc-section"><h2>2. Cancel Anytime — Zero Lock-In</h2>
<p>You may cancel your subscription at any time before your next billing date with zero cancellation fees. Access continues through the end of the paid billing cycle, and you may continue using the <strong>Community ($0)</strong> edition permanently.</p></section>
<section class="doc-section"><h2>3. How to Request a Refund</h2>
<p>Contact <a data-support-email="1" href="/contact" style="color:#38bdf8">Support</a> or submit a request via <a href="/contact" style="color:#38bdf8">/contact</a> with your billing email and Stripe receipt ID. Approved refunds are returned to your original payment method via Stripe within <strong>3–5 business days</strong>.</p></section>""",
        }

    if slug == "/acceptable-use":
        if is_es:
            return {
                "badge": "LEGAL · USO ACEPTABLE",
                "title": "Política de Uso Aceptable",
                "meta": f"{updated} · Investigación ética y seguridad responsable",
                "body": """
<section class="doc-section"><h2>1. Uso Autorizado del Módulo Cybersecurity Lab</h2>
<p>Las herramientas de auditoría AppSec, SAST y análisis de repositorios de seguridad están diseñadas <strong>exclusivamente para entornos propios o sistemas con autorización escrita explícita</strong> (pruebas defensivas, bug bounties autorizados y laboratorios educativos).</p></section>
<section class="doc-section"><h2>2. Conductas Prohibidas</h2>
<ul>
  <li>Acceso no autorizado a sistemas, redes o cuentas de terceros.</li>
  <li>Creación o distribución de malware, ransomware o herramientas de abuso masivo.</li>
  <li>Explotación de instancias Cloud 24/7 para minería de criptomonedas, spam o ataques DDoS.</li>
</ul>
<p>El incumplimiento conlleva la suspensión inmediata de la instancia Cloud y revocación de licencia.</p></section>""",
            }
        return {
            "badge": "LEGAL · ACCEPTABLE USE",
            "title": "Acceptable Use Policy",
            "meta": f"{updated} · Responsible engineering &amp; authorized security research",
            "body": """
<section class="doc-section"><h2>1. Authorized Security Research Only</h2>
<p>ANDROMEDA OS AppSec, SAST, and Cybersecurity Lab modules are built strictly for <strong>defensive auditing, authorized penetration testing, bug bounty programs, and educational labs</strong> where you hold explicit written permission.</p></section>
<section class="doc-section"><h2>2. Prohibited Activities</h2>
<ul>
  <li>Unauthorized access, intrusion, or credential harvesting against third-party systems.</li>
  <li>Creation or distribution of malware, ransomware, or automated abuse campaigns.</li>
  <li>Using Cloud Hosted 24/7 instances for cryptomining, spam, proxy abuse, or DDoS attacks.</li>
</ul>
<p>Violations result in immediate suspension of Cloud instances and commercial license revocation.</p></section>""",
        }

    if slug == "/security":
        if is_es:
            return {
                "badge": "TRUST CENTER · SEGURIDAD",
                "title": "Seguridad y Confianza en ANDROMEDA OS",
                "meta": f"Arquitectura verificada · v{html_lib.escape(ver)}",
                "body": """
<section class="doc-section"><h2>Controles de Seguridad por Diseño</h2>
<ul>
  <li><strong>Andromeda Vault AES-256</strong>: cifrado local para claves API y secretos operativos.</li>
  <li><strong>Aislamiento Cloud 24/7 (cgroups + Auto-Sleep)</strong>: cada cliente Cloud corre en su propia unidad systemd con límites de RAM/CPU, variables <code>0600</code> estrictamente filtradas (allow-list) y suspensión automática en inactividad.</li>
  <li><strong>Zero-Trust HTTPS &amp; CSP Nonce</strong>: todo el tráfico web y móvil corre sobre TLS vía Cloudflare con Content-Security-Policy estricta por nonce y protección anti fuerza bruta (<code>HTTP 429</code>).</li>
  <li><strong>Anti-Piratería con Privacidad</strong>: validación por huella SHA-256 anónima y rotación inmediata de claves filtradas desde el Portal.</li>
</ul></section>
<section class="doc-section"><h2>Divulgación Responsable</h2>
<p>Si detectas una vulnerabilidad en ANDROMEDA OS o en <code>andromeda-os.com</code>, repórtala directamente a <a data-support-email="1" href="/contact" style="color:#38bdf8">nuestro equipo de seguridad</a> para revisión prioritaria.</p></section>""",
            }
        return {
            "badge": "TRUST CENTER · SECURITY",
            "title": "Security &amp; Trust Center",
            "meta": f"Verified security architecture · v{html_lib.escape(ver)}",
            "body": """
<section class="doc-section"><h2>Security by Design</h2>
<ul>
  <li><strong>AES-256 Local Vault</strong>: encrypted local secret storage for LLM keys and operational credentials.</li>
  <li><strong>Isolated 24/7 Cloud Tenants (cgroups + Auto-Sleep)</strong>: dedicated per-tenant runtime with memory/CPU caps, allow-listed <code>0600</code> environment files, and automatic idle suspension.</li>
  <li><strong>Zero-Trust HTTPS &amp; Strict Nonce CSP</strong>: end-to-end TLS via Cloudflare, per-request cryptographic CSP nonces, host-isolated administration, and brute-force rate limiting (<code>HTTP 429</code>).</li>
  <li><strong>Privacy-Preserving License Binding</strong>: anonymous SHA-256 hardware binding with instant self-service key rotation.</li>
</ul></section>
<section class="doc-section"><h2>Responsible Disclosure</h2>
<p>Found a security issue? Report it confidentially to <a data-support-email="1" href="/contact" style="color:#38bdf8">our security team</a> for prioritized remediation.</p></section>""",
        }

    if slug == "/about":
        if is_es:
            return {
                "badge": "EMPRESA · ACERCA DE",
                "title": "Construyendo el Sistema Operativo de las Organizaciones Autónomas",
                "meta": "ANDROMEDA OS Inc. · Remote-First · Global",
                "body": """
<section class="doc-section"><h2>Nuestra Misión</h2>
<p>Creemos que cualquier fundador, investigador o agencia debería poder coordinar decenas de agentes especialistas con la misma precisión que una gran organización tecnológica — sin amarrarse a una sola nube ni pagar facturas descontroladas de tokens.</p></section>
<section class="doc-section"><h2>Ingeniería de Vanguardia</h2>
<ul>
  <li><strong>Compresión nativa Rust (<code>lean-ctx</code>)</strong>: reduce entre 60 % y 95 % el consumo de tokens desde el primer arranque.</li>
  <li><strong>Massive Swarm 6 Etapas + Git Worktrees</strong>: 5 tablas SQL compartidas, cola atómica con lease/requeue y verificación real antes de hacer merge.</li>
  <li><strong>Research Lab Multi-País</strong>: consulta bases reales abiertas (PubMed, arXiv, OpenAlex, Europe PMC, Baidu) en múltiples idiomas y sintetiza conocimiento accionable.</li>
  <li><strong>Soberanía de Modelos</strong>: ejecuta Ollama local ($0), FreeLLMAPI, OpenRouter, DeepSeek, Claude o tu propio servidor GPU <code>vLLM 0.36.0</code>.</li>
</ul></section>""",
            }
        return {
            "badge": "COMPANY · ABOUT US",
            "title": "Building the Operating System for Autonomous Organizations",
            "meta": "ANDROMEDA OS Inc. · Remote-First · Global",
            "body": """
<section class="doc-section"><h2>Our Mission</h2>
<p>We believe every founder, scientific lab, and agency should be able to coordinate specialized AI teams with zero duplicate work, full hardware sovereignty, and predictable economics — without vendor lock-in.</p></section>
<section class="doc-section"><h2>Engineering Pillars</h2>
<ul>
  <li><strong>Bundled Rust <code>lean-ctx</code></strong>: 60–95% context token savings out of the box.</li>
  <li><strong>6-Stage Massive Swarm + Parallel Git Worktrees</strong>: 5 shared SQL tables, atomic lease queue with work stealing, and verified branch integration.</li>
  <li><strong>Multi-Country Scientific Research Lab</strong>: parallel synthesis across PubMed, arXiv, OpenAlex, Europe PMC, and multilingual web sources.</li>
  <li><strong>Model Sovereignty</strong>: run local Ollama ($0), FreeLLMAPI, OpenRouter, DeepSeek, Claude, or your own remote <code>vLLM 0.36.0</code> GPU cluster.</li>
</ul></section>""",
        }

    if slug == "/careers":
        if is_es:
            return {
                "badge": "EMPRESA · CARRERAS · CONTRATANDO",
                "title": "Únete al equipo de ANDROMEDA OS",
                "meta": "100 % Remoto · Alto impacto · Ingeniería de sistemas e IA",
                "body": """
<section class="doc-section"><h2>Posiciones Abiertas</h2>
<p>Buscamos ingenieros e investigadores obsesionados con el rendimiento, la autonomía confiable y las herramientas de desarrollo de clase mundial.</p>
<div class="role-grid">
  <div class="role-card"><div class="role-meta">Ingeniería · Remoto Global</div><h3>Founding Systems Engineer (Rust / Electron)</h3><p>Optimización del runtime nativo 3-SO, compresión <code>lean-ctx</code> y sandboxes de alta densidad.</p></div>
  <div class="role-card"><div class="role-meta">IA Aplicada · Remoto Global</div><h3>AI Agent Orchestration Engineer</h3><p>Escalamiento del motor Massive Swarm 6-Etapas, memoria episódica FTS5 y evaluación RL.</p></div>
  <div class="role-card"><div class="role-meta">Seguridad · Remoto Global</div><h3>Applied Security &amp; AppSec Engineer</h3><p>Hardening multi-tenant, aislamiento Cloud 24/7 y auditoría continua de conectores MCP.</p></div>
  <div class="role-card"><div class="role-meta">Crecimiento · Remoto Global</div><h3>Developer Relations &amp; Enterprise Growth</h3><p>Documentación técnica, comunidad Open Source, alianzas con agencias y casos de éxito.</p></div>
</div>
<p style="margin-top:16px">¿Te interesa alguna posición? Envía tu GitHub o portafolio a <a data-support-email="1" href="/contact" style="color:#38bdf8">nuestro equipo</a> o usa el formulario en <a href="/contact" style="color:#38bdf8">/contact</a>.</p></section>""",
            }
        return {
            "badge": "COMPANY · CAREERS · WE'RE HIRING",
            "title": "Build the Future of Autonomous AI at ANDROMEDA OS",
            "meta": "100% Remote-First · High-Ownership Engineering &amp; Research",
            "body": """
<section class="doc-section"><h2>Open Roles</h2>
<p>We are hiring builders obsessed with systems performance, verifiable multi-agent coordination, and rock-solid developer infrastructure.</p>
<div class="role-grid">
  <div class="role-card"><div class="role-meta">Engineering · Remote Global</div><h3>Founding Systems Engineer (Rust / Electron)</h3><p>Own native 3-OS packaging, Rust <code>lean-ctx</code> performance, and high-density sandbox runtimes.</p></div>
  <div class="role-card"><div class="role-meta">Applied AI · Remote Global</div><h3>AI Agent Orchestration Engineer</h3><p>Scale our 6-Stage Massive Swarm engine, FTS5 episodic memory, and RL trajectory tooling.</p></div>
  <div class="role-card"><div class="role-meta">Security · Remote Global</div><h3>Applied Security &amp; AppSec Engineer</h3><p>Lead multi-tenant Cloud isolation, Vault cryptography, and continuous MCP connector auditing.</p></div>
  <div class="role-card"><div class="role-meta">Growth · Remote Global</div><h3>Developer Relations &amp; Enterprise Growth</h3><p>Grow the open-source ecosystem, publish technical benchmarks, and partner with global agencies.</p></div>
</div>
<p style="margin-top:16px">Interested? Send your GitHub and brief intro to <a data-support-email="1" href="/contact" style="color:#38bdf8">our hiring team</a> or reach out via <a href="/contact" style="color:#38bdf8">/contact</a>.</p></section>""",
        }

    if slug == "/changelog":
        if is_es:
            return {
                "badge": "RECURSOS · CHANGELOG",
                "title": "Historial de Versiones",
                "meta": f"Última versión estable: v{html_lib.escape(ver)} · Windows, macOS y Linux",
                "body": f"""
<section class="doc-section"><h2>v2.1.9 — Selector Unificado de Modelos (Codex, Claude, Ollama Uncensored, OpenCode &amp; APIs)</h2><ul><li><strong>Selector Buscable con Filtros (51 modelos)</strong>: Nuevo <code>AndromedaModelPicker</code> en la cabecera de la Suite Autónoma con búsqueda instantánea, botón <strong>Actualizar</strong> (<code>/models/catalog?refresh=1</code>) y pestañas: <code>Todos</code>, <code>Conectados</code>, <code>Uncensored</code>, <code>Codex/Claude</code>, <code>Ollama</code>, <code>Gratis ($0)</code> y <code>APIs</code>.</li><li><strong>Despacho Real Multi-CLI y API</strong>: Integración directa de <strong>Codex CLI</strong> (<code>GPT-6.3-Astra</code>, <code>GPT-6.2-Sol</code>, etc.), <strong>Claude Code CLI</strong>, <strong>OpenCode Free</strong> (<code>iceman-free</code>, <code>mimo-v2.6-flash-free</code>, etc.), <strong>Antigravity CLI</strong>, <strong>Ollama Local y Uncensored</strong> (<code>qwen2.5-abliterate</code>, <code>dolphin-llama3</code>), <strong>vLLM</strong> y APIs directas (OpenAI, Anthropic, Gemini, DeepSeek, Groq, OpenRouter).</li><li><strong>Corrección de Persistencia y Sin Emojis Rotos</strong>: Arreglado el import de <code>select_default_model</code> (<code>get_models_catalog</code>) para aceptar los 51 modelos, prueba real en <code>test_openmodel</code>, acceso 1-clic a modelos descargables desde <strong>OpenModel &amp; Ollama</strong> y cero cuadros <code>□</code> en Linux.</li></ul></section>
<section class="doc-section"><h2>v2.1.8 — Centro de Control en Vivo, Acordeón Instantáneo de Grupos, Cloud 24/7 Directo &amp; Auditoría AppSec/UI</h2><ul><li><strong>Centro de Control en Vivo (<code>GET /activity/live</code>)</strong>: Nuevo botón <strong>Control</strong> en la barra superior con telemetría RAM/CPU/uptime, tareas activas, próximas ejecuciones 24/7, historial reciente y progreso en vivo con barra/ETA/logs en <strong>Auto-Mejora Periódica de Skills</strong> (<code>/super-company/refresh-start</code>).</li><li><strong>Grupos de Bots Instantáneos (0 ms) y Filtro Real</strong>: Clic en cualquier grupo despliega al instante solo sus bots miembros y un segundo clic los repliega (chevron verde <code>⌄</code> / <code>&gt;</code>), además de filtrado estricto por grupo y tema oscuro limpio en el <strong>Gestor Rápido de Bots y Grupos</strong>.</li><li><strong>Conexión Directa Cloud 24/7 y −80 % CPU</strong>: Opción expandible <code>URL + Token</code> con test de latencia junto a la activación 1-clic por licencia, para correr la app nativa a 60 FPS GPU conectada a <code>https://app.andromeda-os.com</code>. Optimización noVNC/Electron (<code>0</code> animaciones continuas en reposo).</li><li><strong>Auditoría AppSec, UI y PWA</strong>: Protección anti-SSRF en Blood Browser y MCP, autenticación fail-closed (<code>401</code>) en MCP/OpenAI Gateway, compuerta ética reforzada en Cyber Lab, fixes en PWA Móvil, QR local sin terceros, <code>bridgeFetch</code> en 45 endpoints y tema oscuro unificado en las 27 pestañas.</li></ul></section>
<section class="doc-section"><h2>v2.1.7 — Grabar y Enseñar Tarea (1 clic), Super Empresa en Vivo, Benchmark 6 Plataformas &amp; 55 Herramientas</h2><ul><li><strong>Grabar y Enseñar Tarea (1 clic)</strong>: Nuevo estudio visual en Popup Flotante y Móvil PWA (<code>/teach-task/*</code>). Compila pasos en <code>workflow.json</code> + <code>SKILL.md</code> permanente, auto-redacta secretos (<code>[REDACTED_BY_ANDROMEDA]</code>), bloquea SSRF, pausa en HITL 2FA y programa ejecución 24/7.</li><li><strong>App Factory → Super Empresa en Vivo</strong>: Handoff directo de <code>jobId</code> con progreso en tiempo real, auto-despliegue de bots en disco, <code>GET /super-company/jobs</code>, reutilización de Outcomes, botón <strong>Eliminar</strong> en Auto-Mejora de Skills y UI 100 % en español sin recortes.</li><li><strong>Comparativa Benchmark (6 plataformas)</strong>: <code>ANDROMEDA OS</code> vs <code>Grok Bot (xAI)</code> vs <code>Meta Muse</code> vs <code>OpenClaw</code> vs <code>Orca</code> vs <code>Hermes</code> (14 dimensiones) en <code>/#benchmarks</code> y Guía Práctica, más unificación total a <strong>55 herramientas</strong>.</li></ul></section>
<section class="doc-section"><h2>v2.1.6 — Creación de Apps (App Factory), Agentes Móviles, Outcome Engine &amp; 55 Herramientas</h2><p><strong>1 de enero de 2027</strong></p><ul><li><strong>ANDROMEDA App Factory</strong>: radar global de apps ganadoras (EE. UU., Europa, Asia-China-Japón y LATAM) con filtro anti-gigantes, 22 fuentes de inteligencia, importador CSV/JSON, arbitraje legal diferenciado, minería de dolores en foros, arquitecto de meta financiera ($/mes), directorio de 34 APIs abiertas y generación multi-plataforma (Andromeda iOS Native Builder, Expo React Native, Flutter y PWA).</li><li><strong>Andromeda Mobile Agents, Motion Studio &amp; Outcome Engine</strong>: planes QA móviles determinísticos (Android/iOS), anuncios de video 9:16 con MP4 real y metas MRR conectadas a Memoria Episódica y Super Empresas.</li><li><strong>Andromeda API Synthesizer</strong>: redacción automática de cookies/tokens/contraseñas, modo batch con presupuesto + anti-SSRF y generación de clientes TS/Python + schemas MCP.</li><li><strong>Guía Maestro &amp; Popup Flotante (55/55 herramientas) + Guía Práctica de 14 Capítulos</strong>: buscador de 55 herramientas con presets JSON, planner inteligente en lenguaje natural, 10 acciones rápidas, 3 apps showcase listas y actualización completa en 7 idiomas.</li></ul></section>
<section class="doc-section"><h2>v2.1.5 — Marketplace Certificado A2A (70/30), Guía Práctica 7 Idiomas &amp; 52 Herramientas</h2><p><strong>30 de diciembre de 2026</strong></p><ul><li><strong>Certified Human &amp; A2A Marketplace (70/30 · Pago Único)</strong>: tienda integrada en <code>/marketplace</code> y pestaña nativa en escritorio con 14 productos oficiales certificados (6 gratis, 8 de pago en 7 categorías), escáner SAST/anti-prompt-injection, firma digital HMAC-SHA256, Wallet 70/30 con hold de 14 días y retiros desde $50 vía PayPal, Transferencia Bancaria, USDC o USDT.</li><li><strong>Discovery Agent-to-Agent &amp; MCP</strong>: <code>/.well-known/andromeda-marketplace.json</code>, herramienta #52 <code>marketplace_store</code> en Guía Maestro y 2 nuevas herramientas MCP (<code>andromeda_marketplace_discover</code> y <code>andromeda_marketplace_install</code>).</li><li><strong>Guía Práctica Integrada en 7 Idiomas</strong>: botón y pestaña dedicada en el harness (ES/EN/PT/FR/DE/ZH/JA) con 12 capítulos, 10 FAQs oficiales, 9 comandos slash, índice de herramientas y descarga en Markdown.</li><li><strong>Endurecimiento de Seguridad &amp; Auditoría 0 FAIL</strong>: ventana anti-replay Stripe (±300s), auth admin en publicación, aislamiento cross-tenant en Cloud, soporte Bearer <code>ANDR-API-...</code> en OpenAI Gateway/MCP y 10 FAQs bilingües en la web.</li></ul></section>
<section class="doc-section"><h2>v2.1.4 — Massive Swarm 6 Etapas, Heretic, vLLM 0.36.0 &amp; Auto-Sleep</h2>
<ul>
  <li>Motor <strong>Massive Swarm 6 Etapas</strong> (<code>/swarm-scale</code>, 5 tablas SQL, cola atómica, work stealing y Git Worktrees paralelos).</li>
  <li>Íconos 100 % ANDROMEDA OS en barra de tareas, dock y bandeja del sistema (3 SO).</li>
  <li>Catálogo pre-abliterado + recetas <strong>Heretic</strong> en Cybersecurity Lab, conector <strong>vLLM 0.36.0</strong> (OpenAI + Anthropic <code>/v1/messages</code>), <code>Ling-3.3-flash</code> (Cloud API), BYO Proxy en Blood Browser y Auto-Sleep estilo Sandstorm.</li>
</ul></section>
<section class="doc-section"><h2>v2.1.3 — 8 Comandos Slash, Memoria Episódica FTS5 + RL &amp; Benchmarks</h2>
<ul><li>Comandos <code>/grill-me</code>, <code>/plan</code>, <code>/boost</code>, <code>/goal</code>, <code>/teamwork</code>, <code>/schedule</code>, <code>/learn</code>, <code>/compact</code>, exportador RL (Atropos/ShareGPT/OpenAI) y Git Worktrees en Org &amp; Swarm.</li></ul></section>
<section class="doc-section"><h2>v2.1.2 — Seguridad Admin, Magic Link &amp; Hardening Cloud 24/7</h2>
<ul><li>Subdominio administrativo aislado con rate-limit <code>429</code>, Magic Link en Portal de Clientes y respaldo OpenModel/Ollama en tareas Cron Cloud.</li></ul>
<p style="margin-top:12px"><a class="btn btn-primary btn-sm" href="{GITHUB_RELEASES}" target="_blank" rel="noreferrer">Ver todas las releases en GitHub →</a></p></section>""",
            }
        return {
            "badge": "RESOURCES · CHANGELOG",
            "title": "Release Changelog",
            "meta": f"Latest stable release: v{html_lib.escape(ver)} · Windows, macOS &amp; Linux",
            "body": f"""
<section class="doc-section"><h2>v2.1.9 — Unified Searchable Model Picker (Codex, Claude, Ollama Uncensored, OpenCode &amp; APIs)</h2><ul><li><strong>Searchable Categorized Picker (51 models)</strong>: New <code>AndromedaModelPicker</code> in the Autonomous Suite header with instant search, live <strong>Refresh</strong> (<code>/models/catalog?refresh=1</code>), and quick filters: <code>All</code>, <code>Connected</code>, <code>Uncensored</code>, <code>Codex/Claude</code>, <code>Ollama</code>, <code>Free ($0)</code>, and <code>APIs</code>.</li><li><strong>Real Multi-CLI &amp; Direct API Dispatch</strong>: Direct routing for <strong>Codex CLI</strong> (<code>GPT-6.3-Astra</code>, <code>GPT-6.2-Sol</code>, etc.), <strong>Claude Code CLI</strong>, <strong>OpenCode Free</strong>, <strong>Antigravity CLI</strong>, <strong>Ollama Local &amp; Uncensored</strong> (<code>qwen2.5-abliterate</code>, <code>dolphin-llama3</code>), <strong>vLLM</strong>, and direct OpenAI/Anthropic/Gemini/DeepSeek/OpenRouter APIs with fallback and semantic cache.</li><li><strong>Persistence Fix &amp; Zero Emoji Tofu</strong>: Fixed <code>select_default_model</code> import (<code>get_models_catalog</code>) so all 51 catalog IDs persist cleanly, unified <code>test_openmodel</code> routing, 1-click jump to downloadable models in <strong>OpenModel &amp; Ollama</strong>, and clean Lucide-only labels.</li></ul></section>
<section class="doc-section"><h2>v2.1.8 — Live Mission Control, Instant Group Accordion, Direct Cloud 24/7 &amp; AppSec/UI Hardening</h2><ul><li><strong>Live Mission Control (<code>GET /activity/live</code>)</strong>: New TopBar <strong>Monitor</strong> pill &amp; drawer tracking 8 live/recent task collectors, 24/7 schedules, RAM/CPU/uptime telemetry, and non-blocking async progress/ETA/logs on <strong>Scheduled Skills Auto-Refresh</strong> (<code>/super-company/refresh-start</code>).</li><li><strong>Instant 0ms Bot Group Accordion &amp; Strict Group Filter</strong>: Clicking a bot group expands only its member bots immediately and clicking again collapses it back (with <code>&gt;</code> / <code>⌄</code> chevron), plus strict group filtering and clean dark styling inside the <strong>Bulk Bot &amp; Group Manager</strong>.</li><li><strong>Direct Cloud 24/7 Connect &amp; −80% Idle CPU</strong>: Expandable <code>URL + Token</code> panel with live latency check alongside 1-click License Key activation so the native 60 FPS GPU Desktop app connects directly to <code>https://app.andromeda-os.com</code>. Removed continuous idle compositor burn (<code>0</code> idle animations).</li><li><strong>AppSec, UI &amp; Mobile PWA Audit Fixes</strong>: Anti-SSRF guards on Blood Browser &amp; MCP, fail-closed MCP/OpenAI <code>401</code> auth, Cyber Lab offensive policy gate, Mobile PWA payload &amp; iOS audio fixes, local QR generation, <code>bridgeFetch</code> across 45 endpoints, and unified dark theme across all 27 tabs.</li></ul></section>
<section class="doc-section"><h2>v2.1.7 — 1-Click Teach-a-Task, Live Super Company Handoff, 6-Platform Benchmark &amp; 55 Tools</h2><ul><li><strong>1-Click Visual Teach-a-Task</strong>: New visual studio inside the Floating Popup and Mobile PWA (<code>/teach-task/*</code>). Compiles steps into <code>workflow.json</code> + permanent <code>SKILL.md</code>, redacts secrets (<code>[REDACTED_BY_ANDROMEDA]</code>), enforces anti-SSRF, supports persistent HITL 2FA pause/resume, and schedules 24/7 runs.</li><li><strong>App Factory → Super Company Live Handoff</strong>: Live <code>jobId</code> progress attachment, automatic on-disk bot deployment, <code>GET /super-company/jobs</code>, Outcome deduplication, high-contrast <strong>Delete</strong> button on scheduled skill refreshes, and full ES/EN polish with zero horizontal clipping.</li><li><strong>6-Platform Benchmark Matrix</strong>: <code>ANDROMEDA OS</code> vs <code>Grok Bot (xAI)</code> vs <code>Meta Muse</code> vs <code>OpenClaw</code> vs <code>Orca</code> vs <code>Hermes</code> (14 verified dimensions) on <code>/#benchmarks</code> and inside the Practical Guide (<code>Benchmark (6)</code> tab), plus unified <strong>55-tool</strong> counts everywhere.</li></ul></section>
<section class="doc-section"><h2>v2.1.6 — App Factory, Mobile Agents, Motion Studio, Outcome Engine &amp; 55 Tools</h2><p><strong>January 1, 2027</strong></p><ul><li><strong>ANDROMEDA App Factory</strong>: global winning-app radar (US, EU, Asia-CN-JP, LATAM) with mega-publisher filter, 22 market intelligence sources, CSV/JSON import, legal differentiation blueprints, live forum pain-point mining, $/month Unit Economics architect, 34 Open APIs directory, and multi-platform scaffolding (Andromeda iOS Native Builder, Expo React Native, Flutter, PWA).</li><li><strong>Andromeda Mobile Agents, Motion Studio &amp; Outcome Engine</strong>: deterministic Android/iOS QA plans, programmatic 9:16 ad scenes with real MP4 rendering, and MRR outcome tracking synced to Episodic Memory and Super Companies.</li><li><strong>Andromeda API Synthesizer</strong>: default secret redaction (cookies/tokens/Authorization/passwords), budgeted batch capture with SSRF protection, and typed TS/Python + MCP synthesis.</li><li><strong>Master Guide &amp; Floating Popup (55/55 tools) + 14-Chapter Practical Guide</strong>: searchable 55-tool picker with auto JSON presets, NL fallback planner, 10 quick chips, 3 ready showcase apps, and 7-language documentation update.</li></ul></section>
<section class="doc-section"><h2>v2.1.5 — Certified A2A Marketplace (70/30), 7-Language Practical Guide &amp; 52 Tools</h2><p><strong>December 30, 2026</strong></p><ul><li><strong>Certified Human &amp; A2A Marketplace (70/30 · One-Time)</strong>: integrated storefront at <code>/marketplace</code> and native desktop tab shipping with 14 official certified assets (6 free, 8 paid across 7 categories), automated SAST/prompt-injection scanning, HMAC-SHA256 certification signatures, 70/30 Wallet with 14-day hold, and $50+ payouts via PayPal, Bank Transfer, USDC, or USDT.</li><li><strong>Agent-to-Agent Discovery &amp; MCP</strong>: live <code>/.well-known/andromeda-marketplace.json</code>, Master Guide tool #52 <code>marketplace_store</code>, and 2 new MCP tools (<code>andromeda_marketplace_discover</code> and <code>andromeda_marketplace_install</code>).</li><li><strong>Built-In 7-Language Practical Guide</strong>: top-bar button &amp; dedicated tab (ES/EN/PT/FR/DE/ZH/JA) with 12 chapters, 10 official FAQs, 9 slash commands, full tool index, and Markdown export.</li><li><strong>Security Hardening &amp; 0-FAIL Audit</strong>: Stripe webhook replay tolerance (±300s), admin-guarded publishing, cross-tenant Cloud isolation, Bearer <code>ANDR-API-...</code> support on OpenAI Gateway/MCP, and 10 bilingual FAQs on the landing page.</li></ul></section>
<section class="doc-section"><h2>v2.1.4 — 6-Stage Massive Swarm, Heretic Cyber Lab, vLLM 0.36.0 &amp; Auto-Sleep</h2>
<ul>
  <li><strong>6-Stage Massive Swarm Harness</strong> (<code>/swarm-scale</code>, 5 shared SQL tables, atomic lease queue, work stealing, and parallel Git Worktrees; 51 total tools).</li>
  <li>100% unified ANDROMEDA OS icons across taskbar, dock, and system tray.</li>
  <li>Pre-abliterated model catalog + <strong>Heretic</strong> recipes, remote <strong>vLLM 0.36.0</strong> connector (OpenAI + Anthropic <code>/v1/messages</code>), <code>Ling-3.3-flash</code> Cloud API entry, BYO Proxy in Blood Browser, and Sandstorm-style Cloud Auto-Sleep/Wake-on-Demand.</li>
</ul></section>
<section class="doc-section"><h2>v2.1.3 — 8 Power Slash Workflows, FTS5 Episodic RL Memory &amp; Benchmarks</h2>
<ul><li>Added <code>/grill-me</code>, <code>/plan</code>, <code>/boost</code>, <code>/goal</code>, <code>/teamwork</code>, <code>/schedule</code>, <code>/learn</code>, <code>/compact</code>, 3-format RL trajectory exporter (Atropos, ShareGPT, OpenAI), and parallel Git Worktrees.</li></ul></section>
<section class="doc-section"><h2>v2.1.2 — Isolated Admin Console, Portal Magic Link &amp; Cloud Hardening</h2>
<ul><li>Host-isolated administration with <code>429</code> brute-force protection, passwordless Customer Portal Magic Links, and resilient Cloud 24/7 daemons.</li></ul>
<p style="margin-top:12px"><a class="btn btn-primary btn-sm" href="{GITHUB_RELEASES}" target="_blank" rel="noreferrer">View all releases on GitHub →</a></p></section>""",
        }

    # Default: /contact
    if is_es:
        return {
            "badge": "EMPRESA · CONTACTO Y VENTAS",
            "title": "Hablemos de tu despliegue de ANDROMEDA OS",
            "meta": "Soporte Técnico · Ventas Enterprise & Agency · Seguridad · Alianzas",
            "body": """
<div class="contact-grid">
  <section class="doc-section">
    <h2>Envíanos un mensaje</h2>
    <form id="contactForm" novalidate>
      <div class="field"><label for="ctName">Nombre completo</label><input id="ctName" required minlength="2" autocomplete="name" placeholder="Tu nombre o empresa"></div>
      <div class="field"><label for="ctEmail">Correo corporativo</label><input id="ctEmail" type="email" required autocomplete="email" placeholder="nombre en tu empresa"></div>
      <div class="field"><label for="ctTopic">Motivo</label>
        <select id="ctTopic">
          <option value="enterprise">Ventas Enterprise / Agency (25+ asientos)</option>
          <option value="support">Soporte Técnico / Licencias</option>
          <option value="billing">Facturación y Reembolsos</option>
          <option value="careers">Carreras / Aplicaciones</option>
          <option value="security">Seguridad / Divulgación Responsable</option>
        </select>
      </div>
      <div class="field"><label for="ctMsg">Mensaje</label><textarea id="ctMsg" rows="4" required minlength="10" placeholder="Cuéntanos sobre tu equipo, caso de uso o consulta..."></textarea></div>
      <button type="submit" id="ctBtn" class="btn btn-primary">Enviar consulta</button>
      <div id="ctStatus" role="status" aria-live="polite" style="margin-top:10px;font-size:13px"></div>
    </form>
  </section>
  <section class="doc-section" id="enterprise">
    <h2>Canales Directos</h2>
    <ul>
      <li><strong>Soporte y Licencias</strong>: <a data-support-email="1" href="#contactForm" style="color:#38bdf8">Soporte Directo</a> (respuesta &lt; 24 h).</li>
      <li><strong>Enterprise &amp; White-Label</strong>: despliegues dedicados, nodos Hetzner KVM, RBAC avanzado y SLA personalizado.</li>
      <li><strong>Portal de Autoservicio</strong>: gestiona tus dispositivos, claves y descargas en <a href="/portal" style="color:#38bdf8">/portal</a>.</li>
      <li><strong>Políticas</strong>: revisa <a href="/privacy" style="color:#38bdf8">Privacidad</a>, <a href="/terms" style="color:#38bdf8">Términos</a> y <a href="/refunds" style="color:#38bdf8">Reembolsos</a>.</li>
    </ul>
  </section>
</div>""",
        }
    return {
        "badge": "COMPANY · CONTACT & SALES",
        "title": "Talk to the ANDROMEDA OS Team",
        "meta": "Technical Support · Enterprise &amp; Agency Sales · Security · Partnerships",
        "body": """
<div class="contact-grid">
  <section class="doc-section">
    <h2>Send us a message</h2>
    <form id="contactForm" novalidate>
      <div class="field"><label for="ctName">Full name</label><input id="ctName" required minlength="2" autocomplete="name" placeholder="Your name or organization"></div>
      <div class="field"><label for="ctEmail">Work email</label><input id="ctEmail" type="email" required autocomplete="email" placeholder="Your work email address"></div>
      <div class="field"><label for="ctTopic">Topic</label>
        <select id="ctTopic">
          <option value="enterprise">Enterprise / Agency Sales (25+ seats)</option>
          <option value="support">Technical Support &amp; Licensing</option>
          <option value="billing">Billing &amp; Refunds</option>
          <option value="careers">Careers &amp; Hiring</option>
          <option value="security">Security &amp; Responsible Disclosure</option>
        </select>
      </div>
      <div class="field"><label for="ctMsg">Message</label><textarea id="ctMsg" rows="4" required minlength="10" placeholder="Tell us about your team, deployment goals, or question..."></textarea></div>
      <button type="submit" id="ctBtn" class="btn btn-primary">Send Message</button>
      <div id="ctStatus" role="status" aria-live="polite" style="margin-top:10px;font-size:13px"></div>
    </form>
  </section>
  <section class="doc-section" id="enterprise">
    <h2>Direct Channels</h2>
    <ul>
      <li><strong>Support &amp; Licensing</strong>: <a data-support-email="1" href="#contactForm" style="color:#38bdf8">Direct Support</a> (&lt; 24h response).</li>
      <li><strong>Enterprise &amp; White-Label</strong>: dedicated Cloud clusters, custom seat tiers, RBAC, and tailored SLAs.</li>
      <li><strong>Self-Service Portal</strong>: manage active devices, keys, and downloads at <a href="/portal" style="color:#38bdf8">/portal</a>.</li>
      <li><strong>Compliance Docs</strong>: review our <a href="/privacy" style="color:#38bdf8">Privacy Policy</a>, <a href="/terms" style="color:#38bdf8">Terms</a>, and <a href="/refunds" style="color:#38bdf8">Refund Policy</a>.</li>
    </ul>
  </section>
</div>""",
    }


def render_enterprise_page(
    slug: str,
    nonce: str,
    lang: str,
    ver: str,
    common_css: str,
    header_html: str,
    a11y_js: str,
) -> str:
    pg = _page_content(slug, lang, ver)
    is_es = lang == "es"
    skip_lbl = "Saltar al contenido principal" if is_es else "Skip to main content"
    contact_js = ""
    if slug == "/contact":
        msg_ok = "Mensaje recibido. Nuestro equipo te responderá pronto." if is_es else "Message received. Our team will respond shortly."
        msg_err = "Revisa tu nombre, correo y mensaje (mín. 10 caracteres)." if is_es else "Please check your name, valid email, and message (min 10 chars)."
        contact_js = f"""
const cForm = document.getElementById('contactForm');
const cStat = document.getElementById('ctStatus');
const cBtn = document.getElementById('ctBtn');
cForm?.addEventListener('submit', async (ev) => {{
  ev.preventDefault();
  const name = document.getElementById('ctName').value.trim();
  const email = document.getElementById('ctEmail').value.trim();
  const topic = document.getElementById('ctTopic').value;
  const message = document.getElementById('ctMsg').value.trim();
  if (name.length < 2 || !email.includes('@') || message.length < 10) {{
    cStat.style.color = '#fca5a5';
    cStat.textContent = {json.dumps(msg_err, ensure_ascii=False)};
    return;
  }}
  cBtn.disabled = true;
  try {{
    const r = await fetch('/api/contact', {{
      method: 'POST',
      headers: {{ 'Content-Type': 'application/json' }},
      body: JSON.stringify({{ name, email, topic, message }})
    }});
    const d = await r.json();
    if (r.ok && d.ok) {{
      cStat.style.color = '#34d399';
      cStat.textContent = {json.dumps(msg_ok, ensure_ascii=False)};
      cForm.reset();
    }} else {{
      cStat.style.color = '#fca5a5';
      cStat.textContent = d.error || 'Error';
    }}
  }} catch (e) {{
    cStat.style.color = '#fca5a5';
    cStat.textContent = String(e);
  }} finally {{
    cBtn.disabled = false;
  }}
}});"""

    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{pg['title']} — ANDROMEDA OS</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
<style>{common_css}</style></head>
<body>
{header_html}
<main id="main" class="doc-shell">
  <div class="doc-hero">
    <span class="badge">{pg['badge']}</span>
    <h1>{pg['title']}</h1>
    <div class="doc-meta">{pg['meta']}</div>
  </div>
  <div class="doc-prose">{pg['body']}</div>
</main>
{render_enterprise_footer(lang, ver)}
<script nonce="{nonce}">
{a11y_js}
{contact_js}
</script></body></html>"""
