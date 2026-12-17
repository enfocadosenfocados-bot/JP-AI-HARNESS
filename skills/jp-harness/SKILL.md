---
name: jp-harness
description: Controla JP AI HARNESS desde cualquier bot de Orca: fallback automático multi-cuenta sin pérdida de conversación, cambio de modelo en vivo, Consejo Multi-LLM con Monetization Strategist y Peer Approval, Organigramas Autónomos, Loop Engineering (Karpathy/GEPA), Swarm, SkillHub y Freefall Windows Computer Use.
---

# JP AI HARNESS Skill

Usa esta skill cuando trabajes dentro de **JP AI HARNESS** (`http://127.0.0.1:4848`):

1. **Multi-cuenta y Fallback Automático**:
   - `GET /api/accounts` — Lista cuentas por proveedor (`claude`, `antigravity`, `gemini`, `codex`, `openrouter`, etc.).
   - `POST /api/fallback/trigger` — Rota automáticamente a otra cuenta del mismo proveedor o al siguiente modelo sin perder el hilo.
2. **Cambio de modelo en vivo sin perder conversación**:
   - En el chat usa `/model <modelo>` o `/account <alias>`, o `POST /api/threads/:id/switch`.
3. **Consejo Multi-LLM con Monetization Strategist obligatorio**:
   - `POST /api/councils` — Inicia un debate multi-LLM con análisis de monetización y propuestas sujetas a *Peer Approval Gate*.
   - `POST /api/councils/:id/proposals/:proposalId/review` — Aprueba (`APPROVE`) o solicita cambios (`REQUEST_CHANGES`) entre agentes.
4. **Organigramas Autónomos, Loop Engineering, Swarm y SkillHub**:
   - `POST /api/org-charts/auto-assemble` — Ensambla un organigrama autónomo para cualquier objetivo.
   - `POST /api/loops` y `POST /api/loops/:id/iterate` — Ejecuta Karpathy Ratchet Loop (`KEEP` / `ROLLBACK`) + reflexión GEPA.
   - `POST /api/skills/synthesize` — Crea y guarda una nueva skill reutilizable si falta una capacidad.
5. **Computer Use Windows (Freefall Windows Edition)**:
   - `GET /api/freefall/status` y `GET /api/freefall/windows` — Inspecciona pantalla y ventanas activas en Windows 10/11.
