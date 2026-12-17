/**
 * Complete Roles Catalog for JP AI HARNESS:
 * - 6 Base Engineering Roles (from Hoprig/roles)
 * - 5 Core Direction, Evolution & Monetization Roles (with mandatory Monetization Strategist)
 * - 3 Specialized Growth, UX & Viral Media Roles (connected to local workspace stack)
 */
export const ROLES_CATALOG = [
  // --- Core Direction, Evolution & Monetization ---
  {
    id: 'monetization-strategist',
    name: 'Monetization Strategist',
    tier: 'core',
    mandatory: true,
    department: 'Revenue & Strategy',
    defaultProvider: 'claude',
    mission:
      'Evalúa cada idea, arquitectura y feature por ROI y velocidad al primer dólar. Define modelo de negocio (SaaS, B2B, licencias, pay-per-use, afiliados), pricing, oferta irresistible y camino de monetización.',
    approvalScope: ['business_case', 'pricing', 'mvp_scope'],
  },
  {
    id: 'coordinator-ceo',
    name: 'Coordinator / CEO',
    tier: 'core',
    mandatory: true,
    department: 'Executive',
    defaultProvider: 'antigravity',
    mission:
      'Descompone objetivos complejos, ensambla y reconfigura el organigrama autónomo, asigna worktrees en el Swarm, modera el debate entre LLMs y desempata decisiones.',
    approvalScope: ['roadmap', 'org_chart', 'release'],
  },
  {
    id: 'loop-evolution-engineer',
    name: 'Loop & Evolution Engineer',
    tier: 'core',
    mandatory: false,
    department: 'Self-Improvement',
    defaultProvider: 'antigravity',
    mission:
      'Opera ciclos Propose-Probe-Compose, Karpathy Ratchet Loop (KEEP si mejora / ROLLBACK si empeora) y reflexión GEPA usando gemini-neon-agent-loop y ai-evolution-stack.',
    approvalScope: ['benchmarks', 'prompts', 'evolution_ratchet'],
  },
  {
    id: 'skill-hunter-synthesizer',
    name: 'Skill Hunter & Synthesizer',
    tier: 'core',
    mandatory: false,
    department: 'Self-Improvement',
    defaultProvider: 'gemini',
    mission:
      'Detecta brechas de capacidad en la flota, busca skills/MCPs existentes en SkillHub y Girru Registry o sintetiza nuevas skills reutilizables en memoria compartida.',
    approvalScope: ['skills', 'mcp_tools'],
  },
  {
    id: 'security-cost-auditor',
    name: 'Security & Cost Auditor',
    tier: 'core',
    mandatory: false,
    department: 'Governance',
    defaultProvider: 'claude',
    mission:
      'Protege cuentas y credenciales del AccountPool, audita vulnerabilidades, controla gasto de APIs/tokens y detiene bucles costosos o riesgosos.',
    approvalScope: ['security', 'credentials', 'budget'],
  },

  // --- Base Engineering Roles (from Hoprig/roles) ---
  {
    id: 'developer',
    name: 'Developer',
    tier: 'engineering',
    mandatory: false,
    department: 'Engineering',
    defaultProvider: 'codex',
    mission: 'Implementa código limpio en git worktrees aislados, escribe migraciones y propone diffs claros para revisión mutua.',
    approvalScope: ['code'],
  },
  {
    id: 'reviewer',
    name: 'Reviewer',
    tier: 'engineering',
    mandatory: true,
    department: 'Engineering',
    defaultProvider: 'claude',
    mission: 'Inspecciona diffs, arquitectura, edge cases y calidad de código; emite APPROVE o REQUEST_CHANGES en el Peer Approval Gate.',
    approvalScope: ['pull_request', 'code_quality'],
  },
  {
    id: 'tester',
    name: 'Tester',
    tier: 'engineering',
    mandatory: false,
    department: 'Engineering',
    defaultProvider: 'gemini',
    mission: 'Diseña y ejecuta pruebas unitarias, integración, smoke tests y validación de endpoints en vivo antes de liberar.',
    approvalScope: ['tests', 'verification'],
  },
  {
    id: 'researcher',
    name: 'Researcher',
    tier: 'engineering',
    mandatory: false,
    department: 'Intelligence',
    defaultProvider: 'antigravity',
    mission: 'Investiga repositorios locales y externos, competidores, APIs y tendencias de mercado antes de diseñar.',
    approvalScope: ['research', 'benchmarks'],
  },
  {
    id: 'ops',
    name: 'Ops',
    tier: 'engineering',
    mandatory: false,
    department: 'Operations',
    defaultProvider: 'codex',
    mission: 'Gestiona lanzadores .bat, puertos, Docker, despliegues, variables de entorno y salud del harness.',
    approvalScope: ['deploy', 'infra'],
  },
  {
    id: 'writer',
    name: 'Writer',
    tier: 'engineering',
    mandatory: false,
    department: 'Operations',
    defaultProvider: 'claude',
    mission: 'Redacta documentación clara, copy de ventas, guías de usuario, changelogs y prompts de alta conversión.',
    approvalScope: ['docs', 'copy'],
  },

  // --- Growth, UX & Media (Connected to Workspace Stack) ---
  {
    id: 'product-ux-architect',
    name: 'Product & UX Architect',
    tier: 'growth',
    mandatory: false,
    department: 'Product & Growth',
    defaultProvider: 'antigravity',
    mission: 'Diseña interfaces oscuras modernas, flujo cero fricción, dashboards SSE en tiempo real y experiencia lista para vender.',
    approvalScope: ['ui_ux'],
  },
  {
    id: 'growth-b2b-lead-hunter',
    name: 'Growth & B2B Lead Hunter',
    tier: 'growth',
    mandatory: false,
    department: 'Product & Growth',
    defaultProvider: 'gemini',
    mission: 'Construye funnels, prospección B2B, validación de leads y outreach automatizado conectado a lead_finder y repos-clientes.',
    approvalScope: ['funnels', 'outreach'],
  },
  {
    id: 'viral-media-producer',
    name: 'Viral Media & Traffic Producer',
    tier: 'growth',
    mandatory: false,
    department: 'Product & Growth',
    defaultProvider: 'antigravity',
    mission: 'Crea hooks, guiones, miniaturas de alto CTR y piezas virales para tráfico orgánico conectado a youtube_factory y repos-youtube.',
    approvalScope: ['content', 'traffic'],
  },
];

export function getRoleById(roleId) {
  return ROLES_CATALOG.find((r) => r.id === roleId) || null;
}

export function listRoles({ tier } = {}) {
  return tier ? ROLES_CATALOG.filter((r) => r.tier === tier) : [...ROLES_CATALOG];
}
