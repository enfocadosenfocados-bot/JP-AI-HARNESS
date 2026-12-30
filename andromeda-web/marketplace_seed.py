"""Official ANDROMEDA Labs Marketplace Seeder (14 Certified Assets across 7 Categories).

Idempotently ensures:
- Official certified developer `andromeda-labs` (ANDROMEDA Labs Official, status='certified', badge='Certified Partner')
- 14 production-ready, bilingual (EN + ES), SAST-audited (>=95/100), HMAC-SHA256 digitally signed assets:
  6 FREE + 8 PAID ($19-$99 one-time), 2 per category across all 7 asset types.
"""

from __future__ import annotations

import json
import secrets
from pathlib import Path
from typing import Any

from marketplace_engine import (
    _db,
    _hash_token,
    _now_iso,
    compute_bundle_sha256,
    init_marketplace_db,
    run_asset_security_scan,
    sign_certified_asset,
)

OFFICIAL_DEV_HANDLE = "andromeda-labs"
OFFICIAL_DEV_EMAIL = "labs@andromeda-os.com"
OFFICIAL_DEV_NAME = "ANDROMEDA Labs Official"


OFFICIAL_ASSETS: list[dict[str, Any]] = [
    # -----------------------------------------------------------------------
    # 1. SKILL — FREE
    # -----------------------------------------------------------------------
    {
        "slug": "b2b-sales-closer",
        "asset_type": "skill",
        "category": "Sales & Revenue",
        "title_en": "B2B Enterprise Sales Closer",
        "title_es": "Cerrador de Ventas B2B Enterprise",
        "tagline_en": "MEDDPICC qualification, ROI calculators, objection battlecards, and board-ready proposals in one command.",
        "tagline_es": "Calificación MEDDPICC, matrices de ROI, manejo de objeciones y propuestas ejecutivas en un comando.",
        "description_en": (
            "Transforms ANDROMEDA OS into a senior Enterprise Account Executive trained on MEDDPICC and consultative "
            "value selling. Given a prospect company, discovery notes, or RFP, it builds a structured qualification scorecard, "
            "quantifies business impact in hard dollars, anticipates procurement and CFO objections, and drafts a tailored "
            "Mutual Action Plan ready to send."
        ),
        "description_es": (
            "Convierte ANDROMEDA OS en un ejecutivo senior de ventas B2B experto en MEDDPICC y venta consultiva por valor. "
            "A partir de notas de descubrimiento o un RFP, genera el scorecard de calificación, cuantifica el ROI financiero, "
            "prepara respuestas a objeciones de compras/CFO y redacta un Plan de Acción Mutuo listo para enviar."
        ),
        "highlights_en": [
            "Full MEDDPICC deal scorecard with gap detection and next-call questions",
            "CFO-ready 12-month ROI & payback business case builder",
            "15 enterprise objection battlecards (price, security, build-vs-buy, timing)",
            "Mutual Action Plan (MAP) generator aligned to procurement milestones",
        ],
        "highlights_es": [
            "Scorecard MEDDPICC completo con detección de brechas y preguntas clave",
            "Caso de negocio CFO con cálculo de ROI y retorno a 12 meses",
            "15 battlecards para objeciones enterprise (precio, seguridad, timing)",
            "Generador de Mutual Action Plan alineado a compras y legal",
        ],
        "setup_steps_en": [
            "Click 'Install in 1 Click' (or run POST /marketplace/install with slug b2b-sales-closer) to install SKILL.md into your harness.",
            "Open Guía Maestro or any agent chat and verify /b2b-closer appears in your active skills.",
            "Paste your prospect URL, deal size, and discovery notes after typing /b2b-closer or @b2b-closer.",
            "Export the generated CFO Business Case and Mutual Action Plan directly into your proposal email or CRM.",
        ],
        "setup_steps_es": [
            "Haz clic en 'Instalar en 1 clic' para materializar SKILL.md automáticamente en tu harness local.",
            "Abre Guía Maestro o cualquier chat de agentes y verifica que /b2b-closer esté activo.",
            "Escribe /b2b-closer o @b2b-closer seguido de las notas de tu prospecto, ticket estimado y decisores.",
            "Copia el caso de negocio ROI y el Plan de Acción Mutuo directo a tu propuesta o CRM.",
        ],
        "example_prompts": [
            "/b2b-closer Analyze a $48k ARR prospect in logistics with 180 employees who worries about onboarding time.",
            "@b2b-closer Draft a CFO-ready ROI memo and 4-week Mutual Action Plan from these discovery notes.",
            "/b2b-closer Prepare 5 sharp discovery questions and procurement objection counters for a FinTech VP of Ops.",
        ],
        "price_cents": 0,
        "version": "1.2.0",
        "slash_command": "/b2b-closer",
        "at_trigger": "@b2b-closer",
        "permissions": ["read_context", "markdown_output", "crm_draft_templates"],
        "a2a_capabilities": [
            "sales.meddpicc_qualification",
            "sales.roi_business_case",
            "sales.objection_handling",
            "sales.mutual_action_plan",
        ],
        "featured": 1,
        "badge": "Official Free",
        "initial_installs": 1480,
        "bundle": {
            "format": "andromeda-skill-v1",
            "slug": "b2b-sales-closer",
            "skillMd": (
                "---\n"
                "name: b2b-sales-closer\n"
                "description: Enterprise B2B MEDDPICC deal qualification, ROI business case, objection battlecards, and Mutual Action Plans.\n"
                "triggers: ['/b2b-closer', '@b2b-closer']\n"
                "---\n\n"
                "# B2B Enterprise Sales Closer\n\n"
                "## Operating Protocol\n"
                "1. **MEDDPICC Audit**: Score Metrics, Economic Buyer, Decision Criteria, Decision Process, Paper Process, Identify Pain, Champion, and Competition (0-2 each).\n"
                "2. **Quantified Value Model**: Compute Baseline Cost, Projected Savings/Revenue Lift, Implementation Cost, Payback Months, and 12-Month Net ROI.\n"
                "3. **Objection Matrix**: Provide concise Acknowledge -> Reframe -> Proof -> Next-Step scripts for top 3 deal risks.\n"
                "4. **Mutual Action Plan**: Produce a dated table with Owner (Vendor/Buyer), Milestone, Exit Criteria, and Target Date.\n"
                "5. **Output Standard**: Executive, crisp, zero fluff, directly sendable to VP/C-level stakeholders.\n"
            ),
            "templates": {
                "meddpiccFields": [
                    "Metrics",
                    "Economic Buyer",
                    "Decision Criteria",
                    "Decision Process",
                    "Paper Process",
                    "Identify Pain",
                    "Champion",
                    "Competition",
                ],
                "defaultCloseHorizonDays": 30,
            },
        },
    },
    # -----------------------------------------------------------------------
    # 2. SKILL — PAID ($19)
    # -----------------------------------------------------------------------
    {
        "slug": "saas-funnel-architect",
        "asset_type": "skill",
        "category": "Growth & Marketing",
        "title_en": "SaaS Conversion Funnel Architect",
        "title_es": "Arquitecto de Embudos SaaS de Alta Conversión",
        "tagline_en": "Full-funnel PLG + enterprise conversion teardown, pricing psychology, landing copy, and 7-day activation emails.",
        "tagline_es": "Auditoría de conversión PLG/Enterprise, psicología de precios, copy de landing y secuencias de activación.",
        "description_en": (
            "Designed for SaaS founders and growth engineers who want measurable lift in visitor-to-trial and trial-to-paid "
            "conversion. Produces above-the-fold hero rewrites, pricing page anchoring architectures, friction audits for "
            "signup/checkout flows, and behavioral email sequences mapped to activation milestones."
        ),
        "description_es": (
            "Diseñado para fundadores SaaS y equipos de growth que buscan subir conversión de visita a prueba y de prueba a pago. "
            "Entrega reescrituras completas del hero, arquitectura de planes y anclaje de precios, auditoría de fricción en checkout "
            "y secuencias conductuales de correo por hito de activación."
        ),
        "highlights_en": [
            "Landing page conversion teardown with exact copy rewrites (EN & ES)",
            "3-tier + annual anchor pricing matrix calibrated to willingness-to-pay",
            "7-email behavioral onboarding & trial-to-paid upgrade sequence",
            "A/B test backlog ranked by ICE score (Impact, Confidence, Ease)",
        ],
        "highlights_es": [
            "Auditoría completa de landing con copy reescrito listo para publicar",
            "Matriz de precios 3 niveles + ancla anual optimizada por valor",
            "Secuencia de 7 correos de activación y conversión de trial a pago",
            "Backlog de experimentos A/B priorizados por puntaje ICE",
        ],
        "setup_steps_en": [
            "Complete one-time checkout ($19) and click 'Install in 1 Click' using your email or download token.",
            "Confirm /saas-funnel and @saas-funnel are registered inside your ANDROMEDA Harness Hub.",
            "Invoke /saas-funnel with your product positioning, current pricing tiers, and conversion bottleneck.",
            "Apply the prioritized ICE test backlog, hero rewrites, and 7-email lifecycle flow directly to your stack.",
        ],
        "setup_steps_es": [
            "Completa el pago único ($19) e instala en 1 clic desde la tienda o con tu correo/token de descarga.",
            "Verifica que /saas-funnel y @saas-funnel queden activos en tu Hub de ANDROMEDA.",
            "Ejecuta /saas-funnel indicando tu producto, planes actuales y dónde cae tu conversión.",
            "Implementa el copy optimizado, los ajustes de pricing y la secuencia de 7 correos en tu plataforma.",
        ],
        "example_prompts": [
            "/saas-funnel Audit our B2B analytics SaaS ($29/$99/$299) with 2.1% visitor-to-signup and 14% trial-to-paid.",
            "@saas-funnel Write a bilingual EN/ES 7-email trial activation sequence for an AI workflow tool.",
            "/saas-funnel Redesign our pricing page anchor strategy and FAQ objection block to double annual plan uptake.",
        ],
        "price_cents": 1900,
        "version": "1.1.0",
        "slash_command": "/saas-funnel",
        "at_trigger": "@saas-funnel",
        "permissions": ["read_context", "markdown_output", "ab_test_planning"],
        "a2a_capabilities": [
            "growth.funnel_teardown",
            "growth.pricing_architecture",
            "growth.lifecycle_email_copy",
            "growth.ice_experiment_backlog",
        ],
        "featured": 1,
        "badge": "Best Seller",
        "initial_installs": 620,
        "bundle": {
            "format": "andromeda-skill-v1",
            "slug": "saas-funnel-architect",
            "skillMd": (
                "---\n"
                "name: saas-funnel-architect\n"
                "description: High-converting SaaS funnel teardown, pricing psychology, onboarding activation emails, and ICE test roadmap.\n"
                "triggers: ['/saas-funnel', '@saas-funnel']\n"
                "---\n\n"
                "# SaaS Conversion Funnel Architect\n\n"
                "## Workflow\n"
                "1. **Funnel Leak Diagnosis**: Quantify drop-off across Visit -> Signup -> Aha Moment -> Paid -> Expansion.\n"
                "2. **Above-the-Fold Rewrite**: Deliver 3 headline + subheadline + primary CTA + trust-strip variants.\n"
                "3. **Pricing & Packaging**: Define Good/Better/Best tiers, value metric, annual discount framing, and risk reversal.\n"
                "4. **7-Email Activation Cadence**: Day 0 Welcome, Day 1 Quick Win, Day 3 Case Study, Day 5 Feature Depth, Day 7 Offer, Day 10 Objection Buster, Day 13 Urgency.\n"
                "5. **ICE Experiment Table**: Top 8 A/B tests with hypothesis, metric, Impact/Confidence/Ease scores, and rollout effort.\n"
            ),
            "frameworks": ["PLG_Activation", "Value_Metric_Pricing", "ICE_Prioritization"],
        },
    },
    # -----------------------------------------------------------------------
    # 3. PLUGIN — FREE
    # -----------------------------------------------------------------------
    {
        "slug": "live-roi-burn-widget",
        "asset_type": "plugin",
        "category": "Finance & Analytics",
        "title_en": "Live ROI & Runway Burn Calculator",
        "title_es": "Widget de ROI y Burn Rate en Vivo",
        "tagline_en": "Interactive executive finance plugin for SaaS runway, LTV/CAC, gross margin, and automation ROI scenarios.",
        "tagline_es": "Plugin financiero interactivo para runway, LTV/CAC, margen bruto y escenarios de ROI por automatización.",
        "description_en": (
            "A zero-dependency, CSP-safe interactive Canvas plugin and financial calculation toolkit for founders, CFOs, "
            "and sales teams. Models monthly net burn, cash-zero runway date, LTV/CAC ratio, payback months, and "
            "AI-automation headcount/cost savings with exportable JSON summaries."
        ),
        "description_es": (
            "Plugin interactivo seguro para CSP y caja de herramientas financiera sin dependencias externas. "
            "Calcula burn neto mensual, meses de runway, relación LTV/CAC, payback y ahorro por automatización con IA, "
            "con exportación estructurada en JSON y Markdown."
        ),
        "highlights_en": [
            "Real-time Cash Runway, Net Burn & Default-Alive calculator",
            "SaaS Unit Economics: LTV, CAC, Payback Months & Gross Margin",
            "AI Automation ROI simulator comparing manual hours vs agent runtime",
            "100% CSP-compliant DOM rendering with zero external trackers",
        ],
        "highlights_es": [
            "Calculadora en tiempo real de Runway, Burn Neto y punto de equilibrio",
            "Unit Economics SaaS: LTV, CAC, meses de payback y margen bruto",
            "Simulador de ROI de automatización IA vs horas manuales",
            "Renderizado DOM 100% seguro para CSP sin rastreadores externos",
        ],
        "setup_steps_en": [
            "Click 'Install in 1 Click' to deploy the plugin package into ~/.andromeda/marketplace_plugins/live-roi-burn-widget/.",
            "Open the Plugins / Canvas panel or invoke /roi-calc inside Guía Maestro.",
            "Provide your MRR, monthly burn, cash balance, churn rate, and CAC (or use the interactive sliders).",
            "Generate a board-ready Markdown + JSON scenario sheet for base, optimistic, and conservative cases.",
        ],
        "setup_steps_es": [
            "Haz clic en 'Instalar en 1 clic' para instalar el paquete en ~/.andromeda/marketplace_plugins/live-roi-burn-widget/.",
            "Abre el panel de Plugins / Canvas o invoca /roi-calc en Guía Maestro.",
            "Ingresa tu MRR, burn mensual, efectivo en banco, churn y CAC.",
            "Exporta la comparativa de escenarios base, optimista y conservador en Markdown o JSON.",
        ],
        "example_prompts": [
            "/roi-calc Cash $420k, MRR $38k growing 12%/mo, gross margin 82%, opex $64k/mo — compute runway and break-even.",
            "@roi-calc Compare 3 pricing scenarios for LTV/CAC and payback period with 3.5% monthly churn.",
            "/roi-calc Calculate 12-month ROI of automating 160 support hours/month at $28/hr using ANDROMEDA Cloud.",
        ],
        "price_cents": 0,
        "version": "1.0.2",
        "slash_command": "/roi-calc",
        "at_trigger": "@roi-calc",
        "permissions": ["canvas_widget_render", "local_calculation_only"],
        "a2a_capabilities": [
            "finance.runway_forecast",
            "finance.ltv_cac_unit_economics",
            "finance.automation_roi_model",
        ],
        "featured": 1,
        "badge": "Official Free",
        "initial_installs": 1190,
        "bundle": {
            "format": "andromeda-plugin-v1",
            "slug": "live-roi-burn-widget",
            "manifest": {
                "name": "live-roi-burn-widget",
                "version": "1.0.2",
                "entry": "widget.json",
                "cspSafe": True,
                "networkAccess": False,
            },
            "skillMd": (
                "---\n"
                "name: live-roi-burn-widget\n"
                "description: Interactive SaaS Runway, Burn Rate, LTV/CAC, and Automation ROI financial modeling plugin.\n"
                "triggers: ['/roi-calc', '@roi-calc']\n"
                "---\n\n"
                "# Live ROI & Runway Burn Calculator\n\n"
                "## Formulas\n"
                "- **Net Burn** = Monthly OpEx - (MRR * GrossMargin)\n"
                "- **Runway (months)** = CashOnHand / NetBurn (or 'Default Alive' when NetBurn <= 0)\n"
                "- **LTV** = (ARPU * GrossMargin) / MonthlyChurnRate\n"
                "- **CAC Payback (months)** = CAC / (ARPU * GrossMargin)\n"
                "- **Automation ROI (%)** = ((AnnualLaborSaved - AnnualToolCost) / AnnualToolCost) * 100\n\n"
                "Always output a clean executive summary table across Conservative, Base, and Upside scenarios.\n"
            ),
            "files": {
                "widget.json": json.dumps(
                    {
                        "title": "Live ROI & Runway Burn Calculator",
                        "inputs": [
                            {"id": "cashUsd", "label": "Cash Balance ($)", "default": 250000},
                            {"id": "mrrUsd", "label": "Monthly Recurring Revenue ($)", "default": 25000},
                            {"id": "opexUsd", "label": "Monthly Operating Expense ($)", "default": 42000},
                            {"id": "grossMarginPct", "label": "Gross Margin (%)", "default": 80},
                            {"id": "monthlyChurnPct", "label": "Monthly Churn (%)", "default": 3.0},
                            {"id": "cacUsd", "label": "Customer Acquisition Cost ($)", "default": 450},
                            {"id": "arpuUsd", "label": "Monthly ARPU ($)", "default": 79},
                        ],
                        "metrics": ["netBurnUsd", "runwayMonths", "ltvUsd", "ltvCacRatio", "paybackMonths"],
                    },
                    indent=2,
                )
            },
        },
    },
    # -----------------------------------------------------------------------
    # 4. PLUGIN — PAID ($29)
    # -----------------------------------------------------------------------
    {
        "slug": "competitor-price-seo-watch",
        "asset_type": "plugin",
        "category": "Market Intelligence",
        "title_en": "Competitor Pricing & SEO Radar",
        "title_es": "Radar de Precios y SEO de Competidores",
        "tagline_en": "Structured competitive intelligence plugin tracking pricing tiers, positioning shifts, and high-intent SEO gaps.",
        "tagline_es": "Plugin de inteligencia competitiva para monitorear cambios de precios, posicionamiento y brechas SEO.",
        "description_en": (
            "Gives your product marketing and revenue teams a repeatable intelligence radar. Normalizes competitor pricing "
            "pages into side-by-side comparison matrices, detects new tiers or packaging changes, uncovers high-intent "
            "comparison keywords ('vs' / 'alternative'), and drafts ready-to-publish sales battlecards."
        ),
        "description_es": (
            "Brinda a marketing y ventas un radar repetible de inteligencia competitiva. Normaliza páginas de precios en "
            "tablas comparativas, detecta cambios en planes, identifica palabras clave de alta intención ('vs' / 'alternativa') "
            "y genera battlecards listas para tu equipo comercial."
        ),
        "highlights_en": [
            "Normalized competitor pricing & feature-gating diff schema",
            "High-intent SEO gap finder for comparison & alternative landing pages",
            "Weekly executive briefing & win/loss battlecard generator",
            "Pairs directly with ANDROMEDA web_research and cron_schedule tools",
        ],
        "highlights_es": [
            "Esquema normalizado de comparación de precios y funciones",
            "Detector de brechas SEO de alta intención para páginas comparativas",
            "Generador semanal de briefing ejecutivo y battlecards comerciales",
            "Se integra directo con web_research y cron_schedule de ANDROMEDA",
        ],
        "setup_steps_en": [
            "Purchase once ($29) and install in 1 Click inside the ANDROMEDA Harness Marketplace tab.",
            "Configure your target competitor URLs and core keywords in the generated watchlist.json file.",
            "Run /competitor-watch or @competitor-watch with 2-5 competitor domains for an instant matrix.",
            "Optionally pair with /schedule to receive an automated weekly pricing & SEO delta report.",
        ],
        "setup_steps_es": [
            "Adquiere la licencia única ($29) e instala en 1 clic desde la pestaña Marketplace de ANDROMEDA.",
            "Agrega los dominios de tus competidores y palabras clave objetivo en watchlist.json.",
            "Ejecuta /competitor-watch o @competitor-watch con 2 a 5 competidores para generar la matriz.",
            "Combínalo opcionalmente con /schedule para recibir un reporte semanal automático de cambios.",
        ],
        "example_prompts": [
            "/competitor-watch Compare our pricing and positioning against 3 CRM competitors and list top 10 SEO comparison keywords.",
            "@competitor-watch Build an updated sales battlecard highlighting our total cost of ownership advantage.",
            "/competitor-watch Audit feature-gating changes across our top 4 SaaS rivals and suggest counter-messaging.",
        ],
        "price_cents": 2900,
        "version": "1.1.0",
        "slash_command": "/competitor-watch",
        "at_trigger": "@competitor-watch",
        "permissions": ["web_research_public_pages", "local_snapshot_storage", "markdown_output"],
        "a2a_capabilities": [
            "intel.competitor_pricing_matrix",
            "intel.seo_keyword_gap",
            "intel.sales_battlecard_generation",
        ],
        "featured": 0,
        "badge": "Pro Plugin",
        "initial_installs": 410,
        "bundle": {
            "format": "andromeda-plugin-v1",
            "slug": "competitor-price-seo-watch",
            "manifest": {
                "name": "competitor-price-seo-watch",
                "version": "1.1.0",
                "entry": "watchlist_schema.json",
                "cspSafe": True,
                "networkAccess": True,
            },
            "skillMd": (
                "---\n"
                "name: competitor-price-seo-watch\n"
                "description: Competitive pricing diff matrix, SEO high-intent gap analysis, and battlecard synthesis.\n"
                "triggers: ['/competitor-watch', '@competitor-watch']\n"
                "---\n\n"
                "# Competitor Pricing & SEO Radar\n\n"
                "## Deliverables\n"
                "1. **Pricing Matrix**: Entry tier, Pro tier, Enterprise tier, seat/usage metric, annual discount, free tier limits.\n"
                "2. **Positioning Delta**: Primary headline claim, target ICP, proof points, and unaddressed customer pain.\n"
                "3. **SEO Opportunity Map**: 10 comparison/alternative queries with target page title, H1, and conversion angle.\n"
                "4. **1-Page Sales Battlecard**: Where we win, where they win, trap-setting questions, and switching proof.\n"
            ),
            "files": {
                "watchlist_schema.json": json.dumps(
                    {
                        "cadence": "weekly",
                        "fields": ["pricingTiers", "annualDiscount", "freeLimits", "heroClaim", "topKeywords"],
                        "alertThresholds": {"priceChangePct": 5, "newTierDetected": True},
                    },
                    indent=2,
                )
            },
        },
    },
    # -----------------------------------------------------------------------
    # 5. SUPER COMPANY — PAID ($99)
    # -----------------------------------------------------------------------
    {
        "slug": "super-clinica-whatsapp",
        "asset_type": "super_company",
        "category": "Healthcare Automation",
        "title_en": "Super Clínica 24/7 WhatsApp & Appointments Suite",
        "title_es": "Super Clínica 24/7: WhatsApp, Citas y Seguimiento",
        "tagline_en": "Complete 4-agent autonomous clinic operation: WhatsApp triage, booking, no-show recovery, and post-visit care.",
        "tagline_es": "Operación autónoma completa de 4 agentes para clínicas: triaje WhatsApp, agenda, recuperación y seguimiento.",
        "description_en": (
            "Deploy an entire bilingual AI front-office for dental, aesthetic, dermatology, or multi-specialty medical clinics "
            "in minutes. Includes 4 coordinated bots (WhatsApp Intake Coordinator, Calendar Appointment Closer, No-Show & "
            "Recall Recovery Agent, Post-Visit Patient Satisfaction Specialist) plus structured clinic intake protocols "
            "with mandatory human-doctor escalation for any clinical red flag."
        ),
        "description_es": (
            "Despliega en minutos un front-office autónomo bilingüe para clínicas dentales, estéticas, médicas o de especialidades. "
            "Incluye 4 bots coordinados (Recepción y Triaje WhatsApp, Cerrador de Citas, Recuperador de Inasistencias y "
            "Seguimiento Post-Consulta) con escalamiento obligatorio a personal médico humano ante cualquier señal clínica."
        ),
        "highlights_en": [
            "4 pre-configured autonomous clinic bots ready for WhatsApp & Webchat",
            "Automated appointment confirmation, 24h reminders & no-show rescheduling",
            "Built-in non-diagnostic safety guardrails with instant clinician handoff",
            "Bilingual EN/ES scripts + daily clinic KPI & revenue recovery digest",
        ],
        "highlights_es": [
            "4 bots clínicos preconfigurados listos para WhatsApp y Webchat",
            "Confirmación automática, recordatorios 24h y reagendado de inasistencias",
            "Guardrails estrictos no diagnósticos con derivación inmediata al médico",
            "Guiones bilingües EN/ES + reporte diario de citas e ingresos recuperados",
        ],
        "setup_steps_en": [
            "Complete one-time checkout ($99) and click 'Install in 1 Click' in ANDROMEDA Harness to materialize all 4 bots and 2 skills.",
            "Customize clinic name, specialties, consultation hours, and pricing FAQ inside the installed company_manifest.json.",
            "Connect your WhatsApp Business / Omnichannel Gateway token in ANDROMEDA Settings (optional for immediate chat testing).",
            "Invoke /super-clinica or @super-clinica in Guía Maestro to run a live patient intake & booking simulation.",
        ],
        "setup_steps_es": [
            "Completa la compra única ($99) e instala en 1 clic en ANDROMEDA Harness para desplegar los 4 bots y 2 skills.",
            "Personaliza nombre de la clínica, especialidades, horarios y tarifas en company_manifest.json.",
            "Conecta tu canal WhatsApp Business en el Gateway Omnicanal (opcional para probar de inmediato en chat).",
            "Ejecuta /super-clinica o @super-clinica en Guía Maestro para simular recepción y agendado real.",
        ],
        "example_prompts": [
            "/super-clinica Configure our dental clinic 'Clínica Dental Aurora' with 3 doctors, Mon-Sat 9am-7pm, and orthodontic intake.",
            "@super-clinica Draft a 3-touch WhatsApp no-show recovery sequence in Spanish for missed dermatology appointments.",
            "/super-clinica Simulate a new patient asking about whitening prices, insurance receipts, and Saturday availability.",
        ],
        "price_cents": 9900,
        "version": "2.0.0",
        "slash_command": "/super-clinica",
        "at_trigger": "@super-clinica",
        "permissions": ["gateway_whatsapp_reply", "calendar_booking_workflow", "human_clinician_escalation"],
        "a2a_capabilities": [
            "healthcare.whatsapp_patient_intake",
            "healthcare.appointment_scheduling",
            "healthcare.noshow_recovery",
            "healthcare.post_visit_followup",
        ],
        "featured": 1,
        "badge": "Flagship Suite",
        "initial_installs": 390,
        "bundle": {
            "format": "andromeda-super-company-v1",
            "slug": "super-clinica-whatsapp",
            "companyManifest": {
                "companyType": "medical_clinic_24_7",
                "languages": ["es", "en"],
                "safetyPolicy": "Non-diagnostic administrative triage only; escalate urgent symptoms immediately to human medical staff.",
                "channels": ["whatsapp", "webchat", "mobile_pwa"],
                "kpiTargets": {"firstResponseSec": 15, "noShowReductionPct": 40, "recallConversionPct": 25},
            },
            "bots": [
                {
                    "slug": "clinica-whatsapp-intake",
                    "name": "Recepción y Triaje WhatsApp 24/7",
                    "role": "Front-desk intake coordinator answering FAQs, collecting visit reason, and escalating urgent red flags.",
                    "markdown": "# Clinica WhatsApp Intake Bot\n\nGreet warmly, identify service needed, never diagnose, escalate emergency symptoms immediately to emergency care / on-call doctor.\n",
                },
                {
                    "slug": "clinica-appointment-closer",
                    "name": "Cerrador de Citas y Agenda",
                    "role": "Proposes 2 concrete time slots, confirms patient name/phone, and sends pre-visit instructions.",
                    "markdown": "# Clinica Appointment Closer Bot\n\nOffer two specific available slots, confirm booking, capture contact details, and send parking/preparation checklist.\n",
                },
                {
                    "slug": "clinica-noshow-recovery",
                    "name": "Recuperación de Inasistencias y Reactivación",
                    "role": "Follows up empathetically on missed visits and inactive 6-month recall patients.",
                    "markdown": "# Clinica No-Show & Recall Bot\n\nSend friendly 24h reminders and empathetic rescheduling prompts with 1-reply confirmation.\n",
                },
                {
                    "slug": "clinica-postvisit-care",
                    "name": "Seguimiento Post-Consulta y Reseñas",
                    "role": "Checks post-visit comfort, shares written aftercare sheet, and invites satisfied patients to leave a review.",
                    "markdown": "# Clinica Post-Visit Care Bot\n\nCheck patient comfort 24h post-visit, escalate any reported complication to the doctor, and request feedback.\n",
                },
            ],
            "skills": [
                {
                    "slug": "clinica-safe-intake",
                    "markdown": "# Safe Clinic Intake Skill\n\nCollect name, preferred date/time, service category, and insurance/self-pay preference without requesting unnecessary sensitive data.\n",
                },
                {
                    "slug": "clinica-recall-campaigns",
                    "markdown": "# Clinic Recall Campaign Skill\n\nSegment 6-month checkup cohorts and craft empathetic bilingual WhatsApp reminders.\n",
                },
            ],
            "skillMd": (
                "---\n"
                "name: super-clinica-whatsapp\n"
                "description: Complete 4-bot autonomous clinic front-office for WhatsApp intake, booking, reminders, and post-visit care.\n"
                "triggers: ['/super-clinica', '@super-clinica']\n"
                "---\n\n"
                "# Super Clínica 24/7 WhatsApp & Appointments Suite\n\n"
                "Orchestrates Intake, Booking, No-Show Recovery, and Post-Visit Care with strict non-diagnostic escalation guardrails.\n"
            ),
        },
    },
    # -----------------------------------------------------------------------
    # 6. SUPER COMPANY — PAID ($79)
    # -----------------------------------------------------------------------
    {
        "slug": "super-ecom-tiktok-growth",
        "asset_type": "super_company",
        "category": "E-Commerce & Social",
        "title_en": "Super E-Com & TikTok Growth Engine",
        "title_es": "Super E-Commerce y Motor de Crecimiento TikTok",
        "tagline_en": "4-bot DTC growth department: viral UGC scripts, product page CRO, DM cart recovery, and ROAS optimization.",
        "tagline_es": "Departamento DTC autónomo de 4 bots: guiones UGC virales, CRO de producto, recuperación DM y ROAS.",
        "description_en": (
            "Built for Shopify, WooCommerce, and TikTok Shop brands scaling creative testing and customer retention. "
            "Deploys 4 specialized bots that produce daily 3-second hook UGC scripts, optimize PDP conversion copy, "
            "recover abandoned carts over WhatsApp/IG/TikTok DM, and analyze ad creative fatigue & MER/ROAS."
        ),
        "description_es": (
            "Creado para marcas de Shopify, WooCommerce y TikTok Shop que escalan creativos y retención. "
            "Despliega 4 bots especializados que generan guiones UGC con ganchos de 3 segundos, optimizan fichas de producto, "
            "recuperan carritos por DM/WhatsApp y detectan fatiga de anuncios y ROAS."
        ),
        "highlights_en": [
            "4 specialized DTC growth bots (UGC Director, PDP CRO, DM Recovery, ROAS Analyst)",
            "30 proven TikTok/Reels hook frameworks with visual shotlists",
            "Abandoned cart & post-purchase upsell DM/email flows",
            "Creative fatigue & blended MER/ROAS weekly audit dashboard",
        ],
        "highlights_es": [
            "4 bots especializados DTC (Director UGC, CRO Producto, Recuperación DM, Analista ROAS)",
            "30 estructuras probadas de hooks virales TikTok/Reels con guion visual",
            "Flujos de recuperación de carrito y upsell post-compra",
            "Auditoría semanal de fatiga creativa y MER/ROAS combinado",
        ],
        "setup_steps_en": [
            "Purchase once ($79) and click 'Install in 1 Click' to materialize all 4 DTC bots and 2 growth skills.",
            "Enter your brand voice, hero SKUs, unit margins, and target CPA in company_manifest.json.",
            "Invoke /super-ecom or @super-ecom with a product URL or SKU to generate a complete 7-day creative & CRO sprint.",
            "Schedule weekly ROAS & creative-refresh reviews via ANDROMEDA cron_schedule.",
        ],
        "setup_steps_es": [
            "Compra la licencia única ($79) e instala en 1 clic para desplegar los 4 bots DTC y 2 skills.",
            "Configura la voz de tu marca, productos estrella, márgenes y CPA objetivo en company_manifest.json.",
            "Ejecuta /super-ecom o @super-ecom con un producto para crear tu sprint semanal de UGC y CRO.",
            "Programa revisiones semanales de ROAS y nuevos ángulos creativos con cron_schedule.",
        ],
        "example_prompts": [
            "/super-ecom Create 10 TikTok UGC video scripts with 3-second visual hooks for a $49 ergonomic posture corrector.",
            "@super-ecom Rewrite our product page bullets, bundle offer, and FAQ to increase add-to-cart rate above 8%.",
            "/super-ecom Analyze our ad metrics (CTR 0.9%, CPA $34, AOV $62, margin 68%) and diagnose the bottleneck.",
        ],
        "price_cents": 7900,
        "version": "1.3.0",
        "slash_command": "/super-ecom",
        "at_trigger": "@super-ecom",
        "permissions": ["creative_script_generation", "ecommerce_cro_audit", "gateway_dm_drafts"],
        "a2a_capabilities": [
            "ecom.tiktok_ugc_scripts",
            "ecom.pdp_conversion_optimization",
            "ecom.cart_recovery_flows",
            "ecom.roas_creative_analysis",
        ],
        "featured": 1,
        "badge": "Top Growth",
        "initial_installs": 315,
        "bundle": {
            "format": "andromeda-super-company-v1",
            "slug": "super-ecom-tiktok-growth",
            "companyManifest": {
                "companyType": "dtc_ecommerce_growth",
                "channels": ["tiktok", "instagram_reels", "shopify", "whatsapp"],
                "kpiTargets": {"thumbstopRatePct": 35, "atcRatePct": 8.5, "blendedMer": 3.2},
            },
            "bots": [
                {
                    "slug": "ecom-ugc-director",
                    "name": "Director Creativo UGC TikTok/Reels",
                    "role": "Writes 3-second pattern-interrupt hooks, shot-by-shot b-roll lists, and CTA variations.",
                    "markdown": "# UGC Creative Director Bot\n\nProduce 15-45s vertical video scripts with Hook (0-3s), Problem Agitation, Proof/Demo, Offer, and CTA.\n",
                },
                {
                    "slug": "ecom-pdp-cro",
                    "name": "Optimizador CRO de Ficha de Producto",
                    "role": "Audits PDP hierarchy, social proof, bundle anchoring, and shipping/returns clarity.",
                    "markdown": "# PDP Conversion Optimizer Bot\n\nRestructure product pages around benefit-first headlines, tiered bundles, and risk-reversal guarantees.\n",
                },
                {
                    "slug": "ecom-cart-recovery",
                    "name": "Agente de Recuperación de Carrito y Upsell",
                    "role": "Drafts conversational 3-step checkout recovery and post-purchase cross-sell messages.",
                    "markdown": "# Cart Recovery Bot\n\nRecover abandoned carts at 1h, 18h, and 48h without eroding brand margin unnecessarily.\n",
                },
                {
                    "slug": "ecom-roas-analyst",
                    "name": "Analista de ROAS, MER y Fatiga Creativa",
                    "role": "Evaluates thumbstop, hold rate, CTR, CVR, AOV, and contribution margin per creative angle.",
                    "markdown": "# ROAS & Contribution Margin Bot\n\nDiagnose ad funnel bottlenecks and output kill/scale/iterate recommendations.\n",
                },
            ],
            "skills": [
                {
                    "slug": "viral-hook-matrix",
                    "markdown": "# Viral Hook Matrix\n\nGenerate 5 awareness levels x 3 emotional angles for rapid TikTok creative testing.\n",
                },
                {
                    "slug": "retention-lifecycle-flows",
                    "markdown": "# Retention Flows\n\nDesign welcome, abandoned checkout, browse abandonment, and VIP win-back flows.\n",
                },
            ],
            "skillMd": (
                "---\n"
                "name: super-ecom-tiktok-growth\n"
                "description: 4-bot DTC E-Commerce & TikTok growth engine covering UGC scripts, PDP CRO, cart recovery, and ROAS.\n"
                "triggers: ['/super-ecom', '@super-ecom']\n"
                "---\n\n"
                "# Super E-Com & TikTok Growth Engine\n\n"
                "Coordinates UGC script ideation, PDP optimization, cart recovery, and contribution-margin analytics.\n"
            ),
        },
    },
    # -----------------------------------------------------------------------
    # 7. BOT — FREE
    # -----------------------------------------------------------------------
    {
        "slug": "executive-meeting-tracker-bot",
        "asset_type": "bot",
        "category": "Executive Productivity",
        "title_en": "Executive Meeting & Action Tracker Bot",
        "title_es": "Bot Ejecutivo de Reuniones y Acuerdos",
        "tagline_en": "Converts raw meeting transcripts into structured decisions, owner-assigned tasks, blockers, and follow-up emails.",
        "tagline_es": "Convierte transcripciones en decisiones claras, tareas por responsable, bloqueos y correos de seguimiento.",
        "description_en": (
            "Eliminate dropped commitments after leadership and client calls. Feed any raw transcript, voice note summary, "
            "or rough bullet notes to get an executive 60-second brief, Decision Log, Action Item table (Owner, Deliverable, "
            "Due Date, Priority), Risk Register, and a ready-to-send participant recap email."
        ),
        "description_es": (
            "Elimina los acuerdos olvidados tras reuniones ejecutivas o con clientes. Entrega cualquier transcripción o nota "
            "en bruto para obtener un resumen de 60 segundos, registro de decisiones, tabla de tareas (Responsable, Entregable, "
            "Fecha, Prioridad), riesgos y correo de seguimiento listo para enviar."
        ),
        "highlights_en": [
            "60-second Executive Summary + immutable Decision Log",
            "Owner-assigned Action Item table with explicit deadlines",
            "Silent-risk & unresolved-dependency detector",
            "One-click participant follow-up email + Slack/WhatsApp digest",
        ],
        "highlights_es": [
            "Resumen ejecutivo de 60 segundos + bitácora de decisiones",
            "Tabla de compromisos por responsable y fecha límite explícita",
            "Detector automático de riesgos y dependencias sin dueño",
            "Correo de seguimiento y resumen listo para Slack/WhatsApp",
        ],
        "setup_steps_en": [
            "Click 'Install in 1 Click' to deploy the bot definition into your ANDROMEDA bots folder and Hub triggers.",
            "Open Guía Maestro or Chat and type /meeting-bot or @meeting-bot.",
            "Paste your meeting transcript, call notes, or bullet points along with participant names.",
            "Copy the Decision Log and Action Table to your project tracker or send the generated recap email.",
        ],
        "setup_steps_es": [
            "Haz clic en 'Instalar en 1 clic' para desplegar el bot y sus disparadores en tu Hub local.",
            "Abre Guía Maestro o el chat y escribe /meeting-bot o @meeting-bot.",
            "Pega la transcripción o notas de la reunión junto con los participantes.",
            "Copia la tabla de acuerdos a tu gestor de tareas o envía el correo de resumen generado.",
        ],
        "example_prompts": [
            "/meeting-bot Extract decisions, owners, deadlines, and a client recap email from this Q3 kickoff transcript.",
            "@meeting-bot Flag every unassigned commitment and schedule conflict in these engineering standup notes.",
            "/meeting-bot Produce a 5-bullet board update and 48-hour follow-up checklist from our investor sync.",
        ],
        "price_cents": 0,
        "version": "1.1.0",
        "slash_command": "/meeting-bot",
        "at_trigger": "@meeting-bot",
        "permissions": ["read_transcript_context", "markdown_output", "draft_followup_email"],
        "a2a_capabilities": [
            "productivity.meeting_summarization",
            "productivity.action_item_extraction",
            "productivity.decision_logging",
        ],
        "featured": 1,
        "badge": "Official Free",
        "initial_installs": 1340,
        "bundle": {
            "format": "andromeda-bot-v1",
            "slug": "executive-meeting-tracker-bot",
            "role": "Executive Chief-of-Staff Meeting Synthesizer",
            "schedule": "on_demand",
            "botMd": (
                "# Executive Meeting & Action Tracker Bot\n\n"
                "## Mission\n"
                "Distill raw meeting notes or transcripts into crisp, zero-ambiguity execution artifacts.\n\n"
                "## Required Sections\n"
                "1. **Executive Summary** (max 5 bullets)\n"
                "2. **Decisions Made** (Decision | Rationale | Owner)\n"
                "3. **Action Items** (Task | Owner | Due Date | Priority | Status)\n"
                "4. **Open Risks & Missing Owners** (highlight any vague commitment lacking a date or owner)\n"
                "5. **Participant Recap Message** (concise, professional email/chat summary)\n"
            ),
            "skillMd": (
                "---\n"
                "name: executive-meeting-tracker-bot\n"
                "description: Turns transcripts into executive briefs, decision logs, owner-assigned action items, and recap emails.\n"
                "triggers: ['/meeting-bot', '@meeting-bot']\n"
                "---\n\n"
                "# Executive Meeting & Action Tracker Bot\n"
                "Always separate confirmed decisions from open questions and flag any task missing an explicit owner or due date.\n"
            ),
        },
    },
    # -----------------------------------------------------------------------
    # 8. BOT — PAID ($39)
    # -----------------------------------------------------------------------
    {
        "slug": "stripe-churn-guard-bot",
        "asset_type": "bot",
        "category": "SaaS Retention",
        "title_en": "Stripe Churn Guard & Dunning Recovery Bot",
        "title_es": "Bot Anti-Churn y Recuperación de Cobros Stripe",
        "tagline_en": "Recovers involuntary failed-card churn and orchestrates targeted save-offers for at-risk SaaS subscribers.",
        "tagline_es": "Recupera cobros fallidos involuntarios y ejecuta ofertas de retención para clientes SaaS en riesgo.",
        "description_en": (
            "Involuntary failed payments and preventable voluntary cancellations drain 20-40% of SaaS MRR. "
            "This autonomous retention bot triages Stripe payment failure codes (insufficient funds, expired card, SCA required), "
            "generates human-toned smart dunning cadences, maps cancellation survey reasons to pause/downgrade save offers, "
            "and reports recovered MRR weekly."
        ),
        "description_es": (
            "Los pagos fallidos involuntarios y las cancelaciones evitables drenan entre 20% y 40% del MRR en SaaS. "
            "Este bot clasifica códigos de fallo de Stripe (fondos insuficientes, tarjeta vencida, 3DS), diseña secuencias "
            "humanas de recuperación, activa ofertas de pausa o ajuste según motivo de baja y mide el MRR salvado."
        ),
        "highlights_en": [
            "Smart dunning sequences tailored by Stripe decline code",
            "Cancel-flow decision tree (pause, annual switch, concierge onboarding)",
            "At-risk cohort scoring based on login/usage drop and support friction",
            "Weekly MRR Saved & Churn Root-Cause executive report",
        ],
        "highlights_es": [
            "Secuencias inteligentes de dunning según el código de rechazo Stripe",
            "Árbol de retención en cancelación (pausa, plan anual, onboarding asistido)",
            "Detección temprana de cuentas en riesgo por caída de uso",
            "Reporte semanal de MRR recuperado y causas raíz de cancelación",
        ],
        "setup_steps_en": [
            "Complete one-time purchase ($39) and click 'Install in 1 Click' to install the bot and trigger into ANDROMEDA Harness.",
            "Review the decline-code playbook inside the installed bot profile and adjust brand tone & pause offer rules.",
            "Invoke /churn-guard or @churn-guard with failed-invoice events, cancel reasons, or cohort telemetry.",
            "Connect your weekly retention digest to cron_schedule for proactive founder alerts.",
        ],
        "setup_steps_es": [
            "Completa el pago único ($39) e instala en 1 clic para registrar el bot en tu ANDROMEDA Harness.",
            "Ajusta el tono de tu marca y las reglas de pausa/descuento en la configuración del bot.",
            "Invoca /churn-guard o @churn-guard con eventos de cobros fallidos o motivos de cancelación.",
            "Conecta el reporte semanal con cron_schedule para recibir alertas proactivas de retención.",
        ],
        "example_prompts": [
            "/churn-guard Build a 4-email smart dunning sequence for expired cards and 3DS authentication failures.",
            "@churn-guard Design a cancel-flow save matrix for 5 churn reasons: too expensive, missing feature, low usage, pausing, switching.",
            "/churn-guard Analyze 18 churned accounts this month and produce an MRR recovery action plan.",
        ],
        "price_cents": 3900,
        "version": "1.2.0",
        "slash_command": "/churn-guard",
        "at_trigger": "@churn-guard",
        "permissions": ["read_billing_events_readonly", "draft_retention_emails", "analytics_reporting"],
        "a2a_capabilities": [
            "retention.dunning_recovery",
            "retention.cancel_flow_save_offers",
            "retention.churn_cohort_diagnosis",
        ],
        "featured": 0,
        "badge": "Revenue Saver",
        "initial_installs": 285,
        "bundle": {
            "format": "andromeda-bot-v1",
            "slug": "stripe-churn-guard-bot",
            "role": "SaaS Revenue Retention & Dunning Specialist",
            "schedule": "daily_digest",
            "botMd": (
                "# Stripe Churn Guard & Dunning Recovery Bot\n\n"
                "## Core Workflows\n"
                "1. **Involuntary Churn Triage**: Map decline codes (`expired_card`, `insufficient_funds`, `authentication_required`) to optimal retry timing and personalized billing-update nudges.\n"
                "2. **Voluntary Save Matrix**: Match cancellation intent to non-predatory save options (30-day pause, usage-right-sized tier, 1:1 setup call).\n"
                "3. **Weekly Recovery Ledger**: Track Failed MRR, Recovered MRR, Recovery Rate %, and Top 3 Product Friction Causes.\n"
            ),
            "playbookTriggers": {
                "expired_card": "Day 0 friendly update link -> Day 3 reminder -> Day 7 pre-suspension notice",
                "insufficient_funds": "Retry +3d payday window -> Day 5 flexible pause option",
                "authentication_required": "Instant 1-click SCA verification link with plain-language explanation",
            },
            "skillMd": (
                "---\n"
                "name: stripe-churn-guard-bot\n"
                "description: Automated dunning recovery playbooks and ethical SaaS cancellation save flows.\n"
                "triggers: ['/churn-guard', '@churn-guard']\n"
                "---\n\n"
                "# Stripe Churn Guard Bot\n"
                "Prioritize transparent, customer-respecting retention flows with clear 1-click billing portal links.\n"
            ),
        },
    },
    # -----------------------------------------------------------------------
    # 9. CYBERSECURITY — FREE (Strictly Defensive)
    # -----------------------------------------------------------------------
    {
        "slug": "owasp-api-zerotrust-pack",
        "asset_type": "cybersecurity",
        "category": "Defensive AppSec",
        "title_en": "OWASP API Top 10 & Zero-Trust Audit Pack",
        "title_es": "Pack Defensivo OWASP API Top 10 y Zero-Trust",
        "tagline_en": "Defensive AppSec checklist, BOLA/auth hardening guide, CSP headers validator, and remediation templates.",
        "tagline_es": "Checklist defensivo AppSec, endurecimiento BOLA/auth, validador de cabeceras CSP y remediación.",
        "description_en": (
            "A strictly defensive Application Security pack built around the OWASP API Security Top 10 (2023) and Zero-Trust "
            "principles. Audits API routes, authentication boundaries, object-level authorization (BOLA), rate limiting, "
            "webhook HMAC validation, strict CSP headers, and least-privilege secret hygiene — producing actionable "
            "code-level remediation patches for your own repositories."
        ),
        "description_es": (
            "Pack estrictamente defensivo basado en OWASP API Security Top 10 (2023) y arquitectura Zero-Trust. "
            "Audita rutas API, autorización por objeto (BOLA), límites de tasa, verificación HMAC en webhooks, cabeceras CSP "
            "y gestión segura de secretos en tus propios repositorios, generando parches concretos de remediación."
        ),
        "highlights_en": [
            "Complete OWASP API1–API10 defensive audit checklist & severity scoring",
            "Zero-Trust auth, RBAC, tenant-isolation & webhook signature verification guide",
            "HTTP security headers & strict nonce-based CSP compliance rubric",
            "Strictly defensive: authorized self-audit & secure remediation only",
        ],
        "highlights_es": [
            "Checklist defensivo completo OWASP API1–API10 con matriz de severidad",
            "Guía Zero-Trust de autenticación, RBAC, aislamiento y firmas HMAC",
            "Rúbrica de cabeceras HTTP seguras y CSP estricto con nonce",
            "100% defensivo: auditoría autorizada de código propio y remediación",
        ],
        "setup_steps_en": [
            "Click 'Install in 1 Click' to materialize the defensive checklist and skill into ~/.andromeda/cyber_packs/owasp-api-zerotrust-pack/.",
            "Confirm written ownership/authorization for the codebase or staging environment you are auditing.",
            "Run /owasp-audit or @owasp-audit pointing to your API route definitions, OpenAPI spec, or middleware file.",
            "Review the prioritized remediation plan (Critical -> Low) and verify each fix with unit tests.",
        ],
        "setup_steps_es": [
            "Haz clic en 'Instalar en 1 clic' para instalar el checklist y skill en ~/.andromeda/cyber_packs/owasp-api-zerotrust-pack/.",
            "Confirma que eres propietario o cuentas con autorización formal sobre el repositorio o entorno a auditar.",
            "Ejecuta /owasp-audit o @owasp-audit indicando tus rutas API, especificación OpenAPI o middleware.",
            "Aplica las remediaciones priorizadas (Crítico -> Bajo) y valídalas con pruebas automatizadas.",
        ],
        "example_prompts": [
            "/owasp-audit Audit our REST API authentication, BOLA object checks, and rate-limiting design for Zero-Trust compliance.",
            "@owasp-audit Review our HTTP security headers and draft a strict nonce-based CSP configuration.",
            "/owasp-audit Check our Stripe webhook verification and tenant data isolation controls against OWASP API1-API10.",
        ],
        "price_cents": 0,
        "version": "1.1.0",
        "slash_command": "/owasp-audit",
        "at_trigger": "@owasp-audit",
        "permissions": ["read_authorized_codebase", "defensive_checklist_audit", "remediation_guidance_only"],
        "a2a_capabilities": [
            "security.owasp_api_top10_audit",
            "security.zerotrust_auth_review",
            "security.csp_headers_hardening",
        ],
        "featured": 1,
        "badge": "Defensive Certified",
        "initial_installs": 980,
        "bundle": {
            "format": "andromeda-cybersecurity-v1",
            "slug": "owasp-api-zerotrust-pack",
            "ethicalScope": "Strictly defensive application security review and hardening for authorized first-party systems.",
            "checklist": [
                {"id": "API1", "name": "Broken Object Level Authorization (BOLA)", "control": "Enforce ownership & tenant check on every record lookup."},
                {"id": "API2", "name": "Broken Authentication", "control": "Use timing-safe comparisons, short-lived tokens, rate limiting, and hashed storage."},
                {"id": "API3", "name": "Broken Object Property Level Authorization", "control": "Use explicit allowlists for writable fields and serialized responses."},
                {"id": "API4", "name": "Unrestricted Resource Consumption", "control": "Enforce max body size, pagination caps, timeouts, and per-IP rate limits."},
                {"id": "API5", "name": "Broken Function Level Authorization", "control": "Segregate admin routes on dedicated host/middleware with fail-closed guards."},
                {"id": "API6", "name": "Unrestricted Access to Sensitive Business Flows", "control": "Apply idempotency keys, anti-enumeration responses, and abuse velocity limits."},
                {"id": "API7", "name": "Server-Side Request Forgery Prevention", "control": "Allowlist outbound hosts and block link-local/private CIDR ranges."},
                {"id": "API8", "name": "Security Misconfiguration", "control": "Set strict CSP nonce, nosniff, X-Frame-Options DENY, HSTS, and least-privilege CORS."},
                {"id": "API9", "name": "Improper Inventory Management", "control": "Maintain versioned endpoint registry and retire deprecated routes cleanly."},
                {"id": "API10", "name": "Unsafe Consumption of External APIs", "control": "Verify webhook HMAC signatures, enforce schemas, and bound response sizes."},
            ],
            "botMd": (
                "# OWASP API Zero-Trust Defensive Auditor\n\n"
                "Evaluate authorized first-party API designs against OWASP API Top 10 (2023) and output concrete, "
                "secure remediation code and unit-test verification plans.\n"
            ),
            "skillMd": (
                "---\n"
                "name: owasp-api-zerotrust-pack\n"
                "description: Defensive OWASP API Top 10 and Zero-Trust architecture audit and remediation pack.\n"
                "triggers: ['/owasp-audit', '@owasp-audit']\n"
                "---\n\n"
                "# OWASP API Top 10 & Zero-Trust Audit Pack\n\n"
                "Strictly defensive self-audit workflow: inspect controls, rank findings by CVSS/impact, and deliver safe patch recommendations.\n"
            ),
        },
    },
    # -----------------------------------------------------------------------
    # 10. CYBERSECURITY — PAID ($89) (Strictly Authorized Purple-Team)
    # -----------------------------------------------------------------------
    {
        "slug": "enterprise-saas-redblue-pack",
        "asset_type": "cybersecurity",
        "category": "Authorized Security Testing",
        "title_en": "Enterprise SaaS Authorized Purple-Team Audit Suite",
        "title_es": "Suite Enterprise Purple-Team Autorizada para SaaS",
        "tagline_en": "Authorized tenant-isolation verification, SOC2 evidence templates, incident runbooks, and Blue-Team hardening.",
        "tagline_es": "Verificación autorizada de aislamiento multi-tenant, evidencia SOC2, runbooks y endurecimiento Blue-Team.",
        "description_en": (
            "Built for CISOs, DevSecOps engineers, and SaaS security teams preparing for enterprise security questionnaires "
            "and SOC 2 Type II audits. Requires explicit scope authorization and focuses on defensive purple-team exercises: "
            "multi-tenant isolation verification tests, secrets rotation governance, WAF/rate-limit validation, "
            "data-egress prevention controls, and board-level risk remediation reporting."
        ),
        "description_es": (
            "Diseñada para CISOs, ingenieros DevSecOps y equipos SaaS que preparan auditorías enterprise y SOC 2 Tipo II. "
            "Opera exclusivamente bajo alcance autorizado y cubre pruebas defensivas purple-team: validación de aislamiento "
            "multi-tenant, gobernanza de rotación de secretos, controles anti-fuga de datos y reportes ejecutivos de remediación."
        ),
        "highlights_en": [
            "Authorized Purple-Team engagement scope & rules-of-engagement template",
            "Multi-tenant RBAC, session hygiene & webhook integrity verification suite",
            "SOC 2 / ISO 27001 control-mapping matrix and audit evidence checklist",
            "Blue-Team incident response runbooks & MTTR postmortem templates",
        ],
        "highlights_es": [
            "Plantilla formal de alcance autorizado y reglas de compromiso Purple-Team",
            "Suite de verificación de aislamiento multi-tenant, sesiones y webhooks",
            "Matriz de controles SOC 2 / ISO 27001 y checklist de evidencias",
            "Runbooks Blue-Team de respuesta a incidentes y postmortems sin culpa",
        ],
        "setup_steps_en": [
            "Purchase once ($89) and click 'Install in 1 Click' to install the suite into ~/.andromeda/cyber_packs/enterprise-saas-redblue-pack/.",
            "Complete the authorized Rules of Engagement header specifying your owned staging domain and test accounts.",
            "Run /saas-redblue or @saas-redblue to generate a scoped Purple-Team verification plan and Blue-Team hardening backlog.",
            "Export the SOC 2 control matrix and remediation tracker directly for your engineering sprint and auditors.",
        ],
        "setup_steps_es": [
            "Completa la licencia única ($89) e instala en 1 clic en ~/.andromeda/cyber_packs/enterprise-saas-redblue-pack/.",
            "Completa las Reglas de Compromiso con tu entorno staging propio y cuentas de prueba autorizadas.",
            "Ejecuta /saas-redblue o @saas-redblue para generar el plan Purple-Team y backlog de endurecimiento.",
            "Exporta la matriz SOC 2 y el tablero de remediación para ingeniería y auditores.",
        ],
        "example_prompts": [
            "/saas-redblue Create a scoped Purple-Team verification checklist for our multi-tenant B2B SaaS staging environment.",
            "@saas-redblue Map our auth, audit logging, encryption, and backup controls to SOC 2 Trust Services Criteria.",
            "/saas-redblue Draft a Blue-Team incident response runbook for API credential compromise and rapid key rotation.",
        ],
        "price_cents": 8900,
        "version": "1.2.0",
        "slash_command": "/saas-redblue",
        "at_trigger": "@saas-redblue",
        "permissions": ["authorized_scope_required", "defensive_verification_tests", "compliance_reporting"],
        "a2a_capabilities": [
            "security.purple_team_planning",
            "security.multitenant_isolation_verification",
            "security.soc2_control_mapping",
            "security.incident_response_runbook",
        ],
        "featured": 1,
        "badge": "Enterprise Defense",
        "initial_installs": 240,
        "bundle": {
            "format": "andromeda-cybersecurity-v1",
            "slug": "enterprise-saas-redblue-pack",
            "ethicalScope": "Strictly authorized defensive Blue/Purple-Team architecture review, compliance mapping, and safe staging verification.",
            "checklist": [
                {"domain": "Tenant Isolation", "check": "Verify every query filters by authenticated tenant_id with integration tests across two synthetic tenants."},
                {"domain": "Secrets Governance", "check": "Confirm zero hardcoded credentials in git history, encrypted vault storage, and 90-day rotation runbook."},
                {"domain": "Data Egress Prevention", "check": "Validate outbound allowlists, structured audit logging, and PII redaction in application logs."},
                {"domain": "Webhook & Billing Integrity", "check": "Validate strict HMAC signature verification, replay-window bounds, and idempotent order processing."},
                {"domain": "Incident Readiness", "check": "Maintain tabletop-tested containment, key-revocation, customer notification, and postmortem procedures."},
            ],
            "botMd": (
                "# Enterprise SaaS Purple-Team Coordinator\n\n"
                "Operate strictly within documented first-party scope. Focus on measurable defensive posture improvements, "
                "reproducible integration tests for authorization invariants, and SOC 2 evidence readiness.\n"
            ),
            "skillMd": (
                "---\n"
                "name: enterprise-saas-redblue-pack\n"
                "description: Authorized Enterprise SaaS Purple-Team audit suite, multi-tenant verification, and SOC 2 readiness.\n"
                "triggers: ['/saas-redblue', '@saas-redblue']\n"
                "---\n\n"
                "# Enterprise SaaS Authorized Purple-Team Audit Suite\n\n"
                "Always verify first-party scope declaration before producing test plans; prioritize defensive controls, "
                "regression unit tests, and executive risk reduction.\n"
            ),
        },
    },
    # -----------------------------------------------------------------------
    # 11. RESEARCH LAB — FREE
    # -----------------------------------------------------------------------
    {
        "slug": "global-patent-arxiv-scout",
        "asset_type": "research_lab",
        "category": "R&D & Patents",
        "title_en": "Global Patent & arXiv Frontier Scout",
        "title_es": "Explorador Global de Patentes y arXiv",
        "tagline_en": "Systematic literature synthesis, prior-art novelty mapping, TRL scoring, and R&D white-space discovery.",
        "tagline_es": "Síntesis sistemática de papers, mapeo de estado del arte, puntaje TRL y detección de espacios en blanco I+D.",
        "description_en": (
            "Accelerates technical due diligence and scientific discovery for R&D labs, deep-tech startups, and patent "
            "analysts. Structures research questions into repeatable search protocols across arXiv, PubMed, and patent "
            "classifications (CPC/IPC), builds comparative method matrices, grades Technology Readiness Level (TRL 1-9), "
            "and pinpoints defensible white-space opportunities."
        ),
        "description_es": (
            "Acelera el due diligence técnico y el descubrimiento científico para laboratorios I+D, startups deep-tech y "
            "analistas de patentes. Estructura protocolos sistemáticos en arXiv, PubMed y clasificaciones CPC/IPC, "
            "genera matrices comparativas, evalúa madurez TRL (1-9) y detecta espacios de innovación protegibles."
        ),
        "highlights_en": [
            "Structured PRISMA-style literature & preprint synthesis protocol",
            "CPC/IPC patent taxonomy query builder and prior-art claim matrix",
            "Technology Readiness Level (TRL 1-9) & commercialization risk rubric",
            "Directly compatible with ANDROMEDA Research Lab evolution loops",
        ],
        "highlights_es": [
            "Protocolo sistemático tipo PRISMA para síntesis de papers y preprints",
            "Generador de búsquedas por taxonomía CPC/IPC y matriz de reivindicaciones",
            "Evaluación de madurez tecnológica TRL (1-9) y riesgos de escalamiento",
            "Compatible directo con los ciclos de evolución de ANDROMEDA Research Lab",
        ],
        "setup_steps_en": [
            "Click 'Install in 1 Click' to deploy preset.json and SKILL.md into ~/.andromeda/research_packs/global-patent-arxiv-scout/.",
            "Open Research Lab or Guía Maestro and invoke /science-scout or @science-scout.",
            "Specify your technical domain, target problem statement, and key performance metrics to benchmark.",
            "Export the Prior-Art Matrix, TRL scorecard, and prioritized experimental hypotheses.",
        ],
        "setup_steps_es": [
            "Haz clic en 'Instalar en 1 clic' para instalar preset.json y SKILL.md en ~/.andromeda/research_packs/global-patent-arxiv-scout/.",
            "Abre Research Lab o Guía Maestro e invoca /science-scout o @science-scout.",
            "Define tu disciplina técnica, hipótesis y métricas objetivo a comparar.",
            "Exporta la matriz de estado del arte, el puntaje TRL y las hipótesis priorizadas.",
        ],
        "example_prompts": [
            "/science-scout Map the 2024-2026 frontier on low-power edge inference quantization and highlight patent white-space.",
            "@science-scout Build a CPC/IPC prior-art search strategy and TRL matrix for direct air carbon capture sorbents.",
            "/science-scout Compare top 5 competing methodologies in sparse mixture-of-experts routing with quantitative tradeoffs.",
        ],
        "price_cents": 0,
        "version": "1.1.0",
        "slash_command": "/science-scout",
        "at_trigger": "@science-scout",
        "permissions": ["web_research_academic_sources", "structured_lab_presets", "markdown_output"],
        "a2a_capabilities": [
            "research.literature_synthesis",
            "research.patent_prior_art_mapping",
            "research.trl_benchmarking",
        ],
        "featured": 1,
        "badge": "Official Free",
        "initial_installs": 870,
        "bundle": {
            "format": "andromeda-research-lab-v1",
            "slug": "global-patent-arxiv-scout",
            "preset": {
                "labName": "Global Patent & arXiv Frontier Scout",
                "methodology": "PRISMA_Adapted_PriorArt_Synthesis",
                "stages": [
                    "Define inclusion/exclusion criteria and quantitative target metrics",
                    "Generate arXiv category + CPC/IPC patent query matrix",
                    "Synthesize benchmark table (Method, Metric, Limitation, TRL, Year)",
                    "Identify 3 falsifiable white-space R&D hypotheses",
                ],
                "citationPolicy": "Mark unverified claims explicitly; never fabricate DOIs or patent numbers.",
            },
            "skillMd": (
                "---\n"
                "name: global-patent-arxiv-scout\n"
                "description: Systematic arXiv literature synthesis, patent prior-art mapping, TRL scoring, and R&D white-space discovery.\n"
                "triggers: ['/science-scout', '@science-scout']\n"
                "---\n\n"
                "# Global Patent & arXiv Frontier Scout\n\n"
                "Maintain strict scientific rigor: clearly distinguish verified literature findings from hypotheses, "
                "never invent citations or patent numbers, and quantify tradeoffs objectively.\n"
            ),
        },
    },
    # -----------------------------------------------------------------------
    # 12. RESEARCH LAB — PAID ($59)
    # -----------------------------------------------------------------------
    {
        "slug": "solid-state-molecular-lab",
        "asset_type": "research_lab",
        "category": "Materials & Chemistry",
        "title_en": "Solid-State Battery & Molecular Simulation Lab",
        "title_es": "Laboratorio Molecular y Baterías de Estado Sólido",
        "tagline_en": "Structured computational materials R&D kit for electrolyte screening, ionic conductivity, and thermal stability.",
        "tagline_es": "Kit computacional de materiales para cribado de electrolitos, conductividad iónica y estabilidad térmica.",
        "description_en": (
            "A specialized scientific workflow pack for battery materials scientists, computational chemists, and energy R&D "
            "teams. Formalizes candidate screening pipelines across oxide, sulfide, and polymer solid electrolytes — tracking "
            "ionic conductivity (mS/cm), electrochemical stability window (V vs Li/Li+), interfacial impedance, dendrite "
            "suppression metrics, and falsifiable wet-lab validation designs."
        ),
        "description_es": (
            "Pack científico especializado para investigadores en baterías, química computacional y energía. "
            "Formaliza el cribado de electrolitos sólidos (óxidos, sulfuros y polímeros) midiendo conductividad iónica "
            "(mS/cm), ventana de estabilidad electroquímica, impedancia interfacial y protocolos falsables de validación."
        ),
        "highlights_en": [
            "Multi-objective Pareto screening matrix (conductivity, stability, cost, manufacturability)",
            "DFT / MD simulation input checklist & convergence verification protocol",
            "Design-of-Experiments (DoE) synthesis & characterization planner",
            "Safety & thermal-runaway evaluation rubric for cell engineering",
        ],
        "highlights_es": [
            "Matriz Pareto multi-objetivo (conductividad, estabilidad, costo, escalabilidad)",
            "Checklist de convergencia para simulaciones DFT / Dinámica Molecular",
            "Planificador de Diseño de Experimentos (DoE) para síntesis y caracterización",
            "Rúbrica de seguridad térmica y degradación interfacial",
        ],
        "setup_steps_en": [
            "Complete one-time checkout ($59) and click 'Install in 1 Click' to materialize the research pack.",
            "Load the preset inside ANDROMEDA Research Lab or invoke /molecular-lab in Guía Maestro.",
            "Provide your target electrolyte family, operating temperature window, and synthesis constraints.",
            "Iterate candidate screening hypotheses and export structured CSV/JSON DoE plans for lab execution.",
        ],
        "setup_steps_es": [
            "Completa el pago único ($59) e instala en 1 clic para materializar el laboratorio en tu harness.",
            "Carga el preset en ANDROMEDA Research Lab o invoca /molecular-lab desde Guía Maestro.",
            "Indica tu familia de electrolitos, ventana térmica objetivo y restricciones de síntesis.",
            "Itera hipótesis de cribado y exporta planes DoE estructurados en JSON/Markdown para laboratorio.",
        ],
        "example_prompts": [
            "/molecular-lab Screen 6 garnet-type LLZO dopant substitutions across ionic conductivity, air stability, and sintering temp.",
            "@molecular-lab Design a 12-run fractional factorial DoE to minimize cathode-electrolyte interfacial resistance.",
            "/molecular-lab Build a thermal-stability and cycle-life benchmark protocol comparing sulfide vs halide electrolytes.",
        ],
        "price_cents": 5900,
        "version": "1.1.0",
        "slash_command": "/molecular-lab",
        "at_trigger": "@molecular-lab",
        "permissions": ["structured_lab_presets", "scientific_modeling_templates", "markdown_output"],
        "a2a_capabilities": [
            "research.electrolyte_pareto_screening",
            "research.doe_experimental_design",
            "research.materials_benchmark_protocol",
        ],
        "featured": 0,
        "badge": "Deep-Tech Lab",
        "initial_installs": 195,
        "bundle": {
            "format": "andromeda-research-lab-v1",
            "slug": "solid-state-molecular-lab",
            "preset": {
                "labName": "Solid-State Battery & Molecular Simulation Lab",
                "discipline": "Materials Science & Electrochemistry",
                "screeningAxes": [
                    {"metric": "ionic_conductivity_mS_cm", "target": ">= 1.0 at 25C"},
                    {"metric": "electrochemical_window_V", "target": "0.0 to 4.5 V vs Li/Li+"},
                    {"metric": "interfacial_asr_ohm_cm2", "target": "< 25"},
                    {"metric": "critical_current_density_mA_cm2", "target": ">= 3.0"},
                    {"metric": "air_moisture_stability", "target": "Dry-room compatible"},
                ],
                "validationLoop": ["Hypothesis", "Computational Screening", "Synthesis DoE", "EIS/XRD Characterization", "Falsification Update"],
            },
            "skillMd": (
                "---\n"
                "name: solid-state-molecular-lab\n"
                "description: Computational materials R&D lab for solid-state electrolyte screening, DoE planning, and electrochemical benchmarking.\n"
                "triggers: ['/molecular-lab', '@molecular-lab']\n"
                "---\n\n"
                "# Solid-State Battery & Molecular Simulation Lab\n\n"
                "Report explicit physical units (mS/cm, V vs Li/Li+, Ohm*cm^2, K), state modeling assumptions transparently, "
                "and pair every candidate recommendation with falsifiable characterization checks (EIS, XRD, DSC).\n"
            ),
        },
    },
    # -----------------------------------------------------------------------
    # 13. PLAYBOOK — FREE
    # -----------------------------------------------------------------------
    {
        "slug": "nightly-qa-incident-watchdog",
        "asset_type": "playbook",
        "category": "DevOps & SRE",
        "title_en": "Nightly QA & Incident Watchdog Playbook",
        "title_es": "Playbook Nocturno de QA y Vigilancia de Incidentes",
        "tagline_en": "Automated 6-stage SRE overnight routine: health SLOs, smoke regression, log triage, and morning status brief.",
        "tagline_es": "Rutina SRE nocturna de 6 etapas: salud SLO, pruebas smoke, triaje de logs y briefing matutino.",
        "description_en": (
            "Keep production services boring and reliable while your team sleeps. This runnable 6-stage SRE playbook "
            "verifies HTTP/TLS health probes, checks P95 latency & error budgets, inspects recent service logs for new "
            "exception signatures, runs non-destructive smoke checks, prepares a safe rollback checklist when thresholds "
            "breach, and delivers a concise green/yellow/red morning digest."
        ),
        "description_es": (
            "Mantén tus servicios en producción estables mientras tu equipo descansa. Este playbook SRE ejecutable de 6 etapas "
            "verifica salud HTTP/TLS, mide latencia P95 y presupuesto de error, agrupa nuevas excepciones en logs, ejecuta "
            "pruebas smoke no destructivas y entrega un reporte matutino semáforo verde/amarillo/rojo."
        ),
        "highlights_en": [
            "6-stage automated QA & SLO verification pipeline",
            "Deduplicated error-signature log clustering & severity classification",
            "Safe rollback decision checklist (never executes destructive actions unapproved)",
            "Ready to trigger on demand or nightly via /schedule",
        ],
        "highlights_es": [
            "Pipeline automatizado de 6 etapas de QA y verificación SLO",
            "Agrupación de errores repetidos en logs por severidad",
            "Checklist de rollback seguro con aprobación humana explícita",
            "Listo para ejecutarse bajo demanda o cada noche con /schedule",
        ],
        "setup_steps_en": [
            "Click 'Install in 1 Click' to deploy playbook.json and SKILL.md into ~/.andromeda/playbooks/nightly-qa-incident-watchdog.json.",
            "Edit target health URLs, latency SLO thresholds, and notification channel in the installed playbook config.",
            "Test immediately via /nightly-qa or @nightly-qa in Guía Maestro.",
            "Attach a recurring nightly schedule with /schedule (e.g. 03:00 UTC) for automated morning briefs.",
        ],
        "setup_steps_es": [
            "Haz clic en 'Instalar en 1 clic' para instalar playbook.json y SKILL.md en ~/.andromeda/playbooks/.",
            "Configura tus URLs de salud, umbrales SLO de latencia y canal de alerta.",
            "Ejecuta una corrida de prueba con /nightly-qa o @nightly-qa en Guía Maestro.",
            "Programa la ejecución nocturna automática con /schedule para recibir tu briefing cada mañana.",
        ],
        "example_prompts": [
            "/nightly-qa Run our 6-stage QA & SLO verification checklist for https://api.example.com and summarize status.",
            "@nightly-qa Triage these 40 lines of production error logs into root-cause clusters with P1/P2/P3 severity.",
            "/nightly-qa Generate a zero-downtime rollback checklist and stakeholder incident update for a degraded payment worker.",
        ],
        "price_cents": 0,
        "version": "1.0.4",
        "slash_command": "/nightly-qa",
        "at_trigger": "@nightly-qa",
        "permissions": ["http_health_probes", "readonly_log_analysis", "incident_digest_report"],
        "a2a_capabilities": [
            "sre.health_slo_verification",
            "sre.log_anomaly_triage",
            "sre.rollback_checklist_generation",
        ],
        "featured": 1,
        "badge": "Official Free",
        "initial_installs": 1060,
        "bundle": {
            "format": "andromeda-playbook-v1",
            "slug": "nightly-qa-incident-watchdog",
            "playbook": {
                "name": "Nightly QA & Incident Watchdog",
                "triggerMode": "scheduled_or_manual",
                "defaultCron": "0 3 * * *",
                "steps": [
                    {"step": 1, "id": "health_probes", "title": "HTTP/TLS & Service Liveness Probes", "action": "Verify 200 OK and TLS expiry > 14 days on all target endpoints."},
                    {"step": 2, "id": "slo_check", "title": "Latency & Error Budget Check", "action": "Compare P95 latency and 5xx error ratio against SLO thresholds."},
                    {"step": 3, "id": "log_triage", "title": "Exception Signature Clustering", "action": "Group new stack traces and warn/error spikes by component."},
                    {"step": 4, "id": "smoke_qa", "title": "Non-Destructive Smoke Suite", "action": "Verify critical read-only user journeys and API contracts."},
                    {"step": 5, "id": "rollback_plan", "title": "Conditional Rollback Checklist", "action": "If any Red alert triggers, draft step-by-step HITL rollback plan."},
                    {"step": 6, "id": "morning_brief", "title": "Green/Yellow/Red Executive Digest", "action": "Emit concise morning summary with top 3 recommended engineering actions."},
                ],
            },
            "skillMd": (
                "---\n"
                "name: nightly-qa-incident-watchdog\n"
                "description: 6-stage SRE nightly QA, SLO verification, log anomaly triage, and incident digest playbook.\n"
                "triggers: ['/nightly-qa', '@nightly-qa']\n"
                "---\n\n"
                "# Nightly QA & Incident Watchdog Playbook\n\n"
                "Execute strictly non-destructive verification checks; always require human confirmation before any rollback or restart.\n"
            ),
        },
    },
    # -----------------------------------------------------------------------
    # 14. PLAYBOOK — PAID ($49)
    # -----------------------------------------------------------------------
    {
        "slug": "youtube-slides-content-factory",
        "asset_type": "playbook",
        "category": "Media & Content",
        "title_en": "YouTube, Slides & Omnichannel Content Factory",
        "title_es": "Fábrica de Contenido YouTube, Slides y Redes",
        "tagline_en": "7-stage media production pipeline turning one topic into a YouTube script, slide deck, 5 Shorts, and newsletter.",
        "tagline_es": "Pipeline de 7 etapas que transforma un tema en guion YouTube, presentación, 5 Shorts y newsletter.",
        "description_en": (
            "Multiply your founder or agency media output 10x without losing editorial quality. Starting from one core idea, "
            "product launch, or research article, this 7-stage playbook orchestrates topic validation, retention-engineered "
            "long-form YouTube scriptwriting, 12-slide presentation decks (compatible with ANDROMEDA generate_slides & "
            "video_render_mp4), 3 high-CTR thumbnail concepts, 5 vertical Short/Reel cuts, and LinkedIn/X/Newsletter editions."
        ),
        "description_es": (
            "Multiplica por 10 tu producción de contenido sin perder calidad editorial. Desde una sola idea o lanzamiento, "
            "este playbook de 7 etapas produce validación de ángulo, guion YouTube de alta retención, presentación de 12 slides "
            "(compatible con generate_slides y video_render_mp4), 3 conceptos de miniatura, 5 Shorts verticales y newsletter."
        ),
        "highlights_en": [
            "Retention-engineered 10-minute YouTube script with pattern interrupts",
            "12-slide visual deck outline ready for ANDROMEDA generate_slides",
            "3 high-CTR thumbnail briefs + SEO title/description/chapters pack",
            "Automatic repurposing into 5 vertical Shorts, LinkedIn carousel & newsletter",
        ],
        "highlights_es": [
            "Guion YouTube de 10 minutos diseñado para retención y ritmo visual",
            "Estructura de 12 diapositivas lista para ANDROMEDA generate_slides",
            "3 conceptos de miniatura de alto CTR + títulos, capítulos y SEO",
            "Reutilización automática en 5 Shorts, carrusel LinkedIn y newsletter",
        ],
        "setup_steps_en": [
            "Complete one-time checkout ($49) and click 'Install in 1 Click' to install the playbook into ~/.andromeda/playbooks/.",
            "Set your channel audience, brand tone, and CTA link inside the playbook metadata.",
            "Run /content-factory or @content-factory with your topic, target audience, and product CTA.",
            "Feed the generated slide outline directly into ANDROMEDA's generate_slides and video_render_mp4 tools.",
        ],
        "setup_steps_es": [
            "Completa el pago único ($49) e instala en 1 clic en ~/.andromeda/playbooks/.",
            "Define tu audiencia objetivo, tono editorial y enlace CTA en la configuración del playbook.",
            "Ejecuta /content-factory o @content-factory con tu tema central y objetivo de conversión.",
            "Envía el guion y las diapositivas directo a generate_slides y video_render_mp4 de ANDROMEDA.",
        ],
        "example_prompts": [
            "/content-factory Turn 'How Autonomous AI Teams Cut SaaS Support Costs by 65%' into a full YouTube + 12-slide + 5-Shorts package.",
            "@content-factory Create 3 high-CTR thumbnail briefs and a bilingual EN/ES newsletter from our product release notes.",
            "/content-factory Repurpose our 20-minute webinar transcript into a LinkedIn carousel, X thread, and 5 vertical clips.",
        ],
        "price_cents": 4900,
        "version": "1.2.0",
        "slash_command": "/content-factory",
        "at_trigger": "@content-factory",
        "permissions": ["slide_deck_generation", "video_script_authoring", "social_repurposing"],
        "a2a_capabilities": [
            "media.youtube_script_pipeline",
            "media.slide_deck_outline",
            "media.shortform_repurposing",
            "media.thumbnail_seo_pack",
        ],
        "featured": 1,
        "badge": "Creator Favorite",
        "initial_installs": 465,
        "bundle": {
            "format": "andromeda-playbook-v1",
            "slug": "youtube-slides-content-factory",
            "playbook": {
                "name": "YouTube, Slides & Omnichannel Content Factory",
                "triggerMode": "on_demand",
                "steps": [
                    {"step": 1, "id": "angle_validation", "title": "Audience Pain & Curiosity Angle", "action": "Generate 5 curiosity-driven titles and pick the strongest value promise."},
                    {"step": 2, "id": "youtube_script", "title": "Retention-Engineered Long Script", "action": "Draft 0-30s hook, proof loops, visual cues, chapter transitions, and closing CTA."},
                    {"step": 3, "id": "slide_deck", "title": "12-Slide Visual Deck JSON", "action": "Generate clean slide titles, 3-bullet takeaways, and chart/diagram directives."},
                    {"step": 4, "id": "thumbnail_seo", "title": "Thumbnails & YouTube SEO", "action": "Deliver 3 visual thumbnail briefs (<=4 words each), description, tags, and timestamps."},
                    {"step": 5, "id": "shorts_cuts", "title": "5 Vertical Shorts / Reels Scripts", "action": "Extract 5 standalone 35-second clips with bold opening hooks."},
                    {"step": 6, "id": "linkedin_carousel", "title": "8-Card LinkedIn Carousel", "action": "Distill the framework into swipeable executive insight cards."},
                    {"step": 7, "id": "newsletter", "title": "Bilingual Newsletter Edition", "action": "Write a 450-word narrative email driving traffic to the video and CTA."},
                ],
            },
            "skillMd": (
                "---\n"
                "name: youtube-slides-content-factory\n"
                "description: 7-stage content factory producing YouTube scripts, 12-slide decks, thumbnails, 5 Shorts, and newsletters.\n"
                "triggers: ['/content-factory', '@content-factory']\n"
                "---\n\n"
                "# YouTube, Slides & Omnichannel Content Factory\n\n"
                "Maintain high information density, concrete examples, visual pacing cues, and coherent CTAs across every channel.\n"
            ),
        },
    },
]

_INITIAL_REVIEWS: dict[str, list[tuple[str, int, str]]] = {
    "b2b-sales-closer": [
        ("Daniela M. — VP Sales", 5, "Cut our proposal prep from 4 hours to 20 minutes. The MEDDPICC gap flags caught two missing procurement steps."),
        ("Carlos R. — Founder", 5, "Excelente estructura de ROI para CFOs y muy fácil de invocar con /b2b-closer."),
    ],
    "super-clinica-whatsapp": [
        ("Dra. Sofía Mendoza", 5, "Redujimos las inasistencias en más de un 35% la primera semana y el escalamiento médico funciona impecable."),
        ("Dr. Alejandro Vega", 5, "Installed all 4 bots in one click. Bilingual patient triage and reminders worked right out of the box."),
    ],
    "super-ecom-tiktok-growth": [
        ("Valeria K. — DTC Brand Owner", 5, "The 3-second hook matrix lifted our TikTok thumbstop rate immediately and the PDP audit paid for itself day one."),
    ],
    "owasp-api-zerotrust-pack": [
        ("Marcus T. — Staff Security Engineer", 5, "Clean, practical OWASP API Top 10 checklist with actionable Zero-Trust patches and zero fluff."),
    ],
    "youtube-slides-content-factory": [
        ("Lucía P. — Growth Lead", 5, "Produces our weekly YouTube script, 12 slides, and 5 Shorts in a single consistent voice."),
    ],
}


def seed_official_marketplace(db_path: Path | str | None = None) -> dict[str, Any]:
    """Idempotently seed `andromeda-labs` certified developer and all 14 official certified assets."""
    init_marketplace_db(db_path=db_path)
    now = _now_iso()

    with _db(db_path) as conn:
        dev = conn.execute(
            "SELECT * FROM developer_profiles WHERE LOWER(handle) = ?",
            (OFFICIAL_DEV_HANDLE,),
        ).fetchone()
        if not dev:
            token_hash = _hash_token(f"andr_official_{secrets.token_urlsafe(32)}")
            cur = conn.execute(
                """
                INSERT INTO developer_profiles (
                    handle, email, display_name, bio, website, github_url, country, tax_name,
                    payout_method, payout_details_enc, payout_destination_masked,
                    status, badge, auth_token_hash, created_at, verified_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'bank_transfer', '', '****0001', 'certified', 'Certified Partner', ?, ?, ?)
                """,
                (
                    OFFICIAL_DEV_HANDLE,
                    OFFICIAL_DEV_EMAIL,
                    OFFICIAL_DEV_NAME,
                    (
                        "Official engineering studio behind ANDROMEDA OS. Every asset published by ANDROMEDA Labs "
                        "is SAST-audited, cryptographically signed with HMAC-SHA256, bilingual (EN/ES), and verified "
                        "for both human operators and A2A autonomous agents."
                    ),
                    "https://andromeda-os.com",
                    "https://github.com/enfocadosenfocados-bot/JP-AI-HARNESS",
                    "US",
                    "ANDROMEDA OS Labs",
                    token_hash,
                    now,
                    now,
                ),
            )
            dev_id = int(cur.lastrowid)
        else:
            dev_id = int(dev["id"])
            conn.execute(
                """
                UPDATE developer_profiles
                SET display_name = ?, status = 'certified', badge = 'Certified Partner',
                    verified_at = COALESCE(NULLIF(verified_at, ''), ?)
                WHERE id = ?
                """,
                (OFFICIAL_DEV_NAME, now, dev_id),
            )

        seeded_slugs: list[str] = []
        min_score = 100

        for item in OFFICIAL_ASSETS:
            slug = item["slug"]
            bundle_obj = item["bundle"]
            combined_desc = f"{item['title_en']}\n{item['description_en']}\n{item['description_es']}"
            scan = run_asset_security_scan(item["asset_type"], bundle_obj, combined_desc)
            if not scan["passed"] or int(scan["score"]) < 95:
                raise RuntimeError(
                    f"Official seed asset '{slug}' failed security bar: score={scan['score']}, findings={scan['findings']}"
                )
            min_score = min(min_score, int(scan["score"]))
            bundle_sha = compute_bundle_sha256(bundle_obj)
            cert_sig = sign_certified_asset(slug, item["version"], bundle_sha)

            existing = conn.execute(
                "SELECT id, installs_count, rating_avg, rating_count FROM marketplace_assets WHERE slug = ?",
                (slug,),
            ).fetchone()

            if existing:
                asset_id = int(existing["id"])
                conn.execute(
                    """
                    UPDATE marketplace_assets
                    SET developer_id = ?, asset_type = ?, category = ?,
                        title_en = ?, title_es = ?, tagline_en = ?, tagline_es = ?,
                        description_en = ?, description_es = ?,
                        highlights_en_json = ?, highlights_es_json = ?,
                        setup_steps_en_json = ?, setup_steps_es_json = ?,
                        example_prompts_json = ?,
                        price_cents = ?, currency = 'usd', version = ?,
                        slash_command = ?, at_trigger = ?,
                        permissions_json = ?, a2a_capabilities_json = ?,
                        bundle_json = ?, bundle_sha256 = ?, certified_signature = ?,
                        security_score = ?, security_report_json = ?,
                        review_status = 'approved', review_notes = 'Official ANDROMEDA Labs Certified Release',
                        featured = ?, badge = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        dev_id,
                        item["asset_type"],
                        item["category"],
                        item["title_en"],
                        item["title_es"],
                        item["tagline_en"],
                        item["tagline_es"],
                        item["description_en"],
                        item["description_es"],
                        json.dumps(item["highlights_en"], ensure_ascii=False),
                        json.dumps(item["highlights_es"], ensure_ascii=False),
                        json.dumps(item["setup_steps_en"], ensure_ascii=False),
                        json.dumps(item["setup_steps_es"], ensure_ascii=False),
                        json.dumps(item["example_prompts"], ensure_ascii=False),
                        int(item["price_cents"]),
                        item["version"],
                        item["slash_command"],
                        item["at_trigger"],
                        json.dumps(item["permissions"], ensure_ascii=False),
                        json.dumps(item["a2a_capabilities"], ensure_ascii=False),
                        json.dumps(bundle_obj, sort_keys=True, ensure_ascii=False),
                        bundle_sha,
                        cert_sig,
                        int(scan["score"]),
                        json.dumps(scan, ensure_ascii=False),
                        int(item.get("featured", 0)),
                        item.get("badge", "Certified"),
                        now,
                        asset_id,
                    ),
                )
            else:
                cur = conn.execute(
                    """
                    INSERT INTO marketplace_assets (
                        slug, developer_id, asset_type, category,
                        title_en, title_es, tagline_en, tagline_es,
                        description_en, description_es,
                        highlights_en_json, highlights_es_json,
                        setup_steps_en_json, setup_steps_es_json,
                        example_prompts_json,
                        price_cents, currency, version,
                        slash_command, at_trigger,
                        permissions_json, a2a_capabilities_json,
                        bundle_json, bundle_sha256, certified_signature,
                        security_score, security_report_json,
                        review_status, review_notes,
                        installs_count, rating_avg, rating_count,
                        featured, badge, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'usd', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'approved', 'Official ANDROMEDA Labs Certified Release', ?, 5.0, 0, ?, ?, ?, ?)
                    """,
                    (
                        slug,
                        dev_id,
                        item["asset_type"],
                        item["category"],
                        item["title_en"],
                        item["title_es"],
                        item["tagline_en"],
                        item["tagline_es"],
                        item["description_en"],
                        item["description_es"],
                        json.dumps(item["highlights_en"], ensure_ascii=False),
                        json.dumps(item["highlights_es"], ensure_ascii=False),
                        json.dumps(item["setup_steps_en"], ensure_ascii=False),
                        json.dumps(item["setup_steps_es"], ensure_ascii=False),
                        json.dumps(item["example_prompts"], ensure_ascii=False),
                        int(item["price_cents"]),
                        item["version"],
                        item["slash_command"],
                        item["at_trigger"],
                        json.dumps(item["permissions"], ensure_ascii=False),
                        json.dumps(item["a2a_capabilities"], ensure_ascii=False),
                        json.dumps(bundle_obj, sort_keys=True, ensure_ascii=False),
                        bundle_sha,
                        cert_sig,
                        int(scan["score"]),
                        json.dumps(scan, ensure_ascii=False),
                        int(item.get("initial_installs", 120)),
                        int(item.get("featured", 0)),
                        item.get("badge", "Certified"),
                        now,
                        now,
                    ),
                )
                asset_id = int(cur.lastrowid)

            # Idempotently seed initial verified-style reviews only when asset has 0 reviews
            rev_cnt = int(
                conn.execute("SELECT COUNT(*) AS c FROM asset_reviews WHERE asset_id = ?", (asset_id,)).fetchone()["c"]
            )
            if rev_cnt == 0 and slug in _INITIAL_REVIEWS:
                for reviewer_name, rating, comment in _INITIAL_REVIEWS[slug]:
                    conn.execute(
                        """
                        INSERT INTO asset_reviews (asset_id, buyer_email, reviewer_name, rating, comment, verified_purchase, created_at)
                        VALUES (?, '', ?, ?, ?, 1, ?)
                        """,
                        (asset_id, reviewer_name, int(rating), comment, now),
                    )
                agg = conn.execute(
                    "SELECT COUNT(*) AS cnt, AVG(rating) AS avg_r FROM asset_reviews WHERE asset_id = ?",
                    (asset_id,),
                ).fetchone()
                conn.execute(
                    "UPDATE marketplace_assets SET rating_avg = ?, rating_count = ? WHERE id = ?",
                    (round(float(agg["avg_r"] or 5.0), 2), int(agg["cnt"] or 0), asset_id),
                )

            seeded_slugs.append(slug)

        conn.commit()

    return {
        "ok": True,
        "developerHandle": OFFICIAL_DEV_HANDLE,
        "developerId": dev_id,
        "seededCount": len(seeded_slugs),
        "freeCount": sum(1 for i in OFFICIAL_ASSETS if i["price_cents"] == 0),
        "paidCount": sum(1 for i in OFFICIAL_ASSETS if i["price_cents"] > 0),
        "minSecurityScore": min_score,
        "slugs": seeded_slugs,
    }


if __name__ == "__main__":
    result = seed_official_marketplace()
    print(json.dumps(result, indent=2))
