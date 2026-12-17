import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { getRoleById } from './roles-catalog.mjs';

/**
 * Multi-LLM Council Room & Peer Approval Gate.
 * Allows multiple LLM bots (Claude, Antigravity, Gemini, Codex, etc.) to:
 * 1. Debate ideas together in structured rounds.
 * 2. Always run the mandatory Monetization Strategist lens (ROI, pricing, revenue path).
 * 3. Propose concrete changes/artifacts and require Peer Approval (APPROVE / REQUEST_CHANGES)
 *    from independent reviewer agents before merging or shipping.
 */
export class CouncilEngine {
  constructor(dataDir, accountPool, onEvent = () => {}) {
    this.filePath = path.join(dataDir, 'councils.json');
    this.accountPool = accountPool;
    this.onEvent = onEvent;
    fs.mkdirSync(dataDir, { recursive: true });
    this.sessions = this.#load();
  }

  #load() {
    if (!fs.existsSync(this.filePath)) return [];
    try {
      const data = JSON.parse(fs.readFileSync(this.filePath, 'utf8'));
      return Array.isArray(data) ? data : [];
    } catch {
      return [];
    }
  }

  #save() {
    fs.writeFileSync(this.filePath, JSON.stringify(this.sessions, null, 2), 'utf8');
  }

  listSessions() {
    return this.sessions.map((s) => ({
      id: s.id,
      topic: s.topic,
      status: s.status,
      participants: s.participants.length,
      rounds: s.messages.length,
      proposals: s.proposals.length,
      approvedProposals: s.proposals.filter((p) => p.status === 'APPROVED').length,
      createdAt: s.createdAt,
    }));
  }

  getSession(id) {
    return this.sessions.find((s) => s.id === id) || null;
  }

  /**
   * Starts a Multi-LLM Council debate with mandatory Monetization Strategist & Reviewer.
   */
  startCouncil({ topic, goal, participantRoles = ['coordinator-ceo', 'monetization-strategist', 'developer', 'reviewer', 'growth-b2b-lead-hunter'] }) {
    const uniqueRoles = [...new Set(['monetization-strategist', ...participantRoles])];
    const accounts = this.accountPool.listAccounts();

    const participants = uniqueRoles.map((roleId, idx) => {
      const role = getRoleById(roleId) || {
        id: roleId,
        name: roleId,
        defaultProvider: 'antigravity',
        mission: 'Colaborador autónomo del consejo.',
      };
      const matchedAccount =
        accounts.find((a) => a.provider === role.defaultProvider && a.status === 'healthy') ||
        accounts[idx % Math.max(1, accounts.length)] ||
        null;

      return {
        agentId: `ag_${role.id}`,
        roleId: role.id,
        roleName: role.name,
        mandatory: Boolean(role.mandatory),
        accountId: matchedAccount?.id || null,
        provider: matchedAccount?.provider || role.defaultProvider,
        model: matchedAccount?.model || 'default',
        mission: role.mission,
      };
    });

    const session = {
      id: `cnc_${crypto.randomBytes(4).toString('hex')}`,
      topic: String(topic || 'Proyecto sin título').trim(),
      goal: String(goal || topic || '').trim(),
      status: 'active',
      participants,
      messages: [],
      proposals: [],
      monetizationPlan: null,
      createdAt: new Date().toISOString(),
    };

    // Execute initial structured debate round automatically so bots start collaborating right away
    this.#runInitialDebateRound(session);

    this.sessions.unshift(session);
    this.#save();
    this.onEvent({ type: 'council_started', councilId: session.id, topic: session.topic });
    return session;
  }

  #runInitialDebateRound(session) {
    const now = () => new Date().toISOString();

    for (const p of session.participants) {
      let content = '';
      if (p.roleId === 'coordinator-ceo') {
        content = `Objetivo recibido: "${session.topic}". Divido la ejecución en 3 carriles paralelos (Producto, Monetización y QA) y activo el Peer Approval Gate para que ningún cambio avance sin aprobación cruzada.`;
      } else if (p.roleId === 'monetization-strategist') {
        content = `Análisis de Monetización obligatorio para "${session.topic}": recomiendo lanzar en 7 días con modelo híbrido (Plan Pro \$29-\$99/mes + setup B2B/Done-For-You \$500-\$1,500), enfocando el MVP en una métrica vendible clara y checkout inmediato.`;
        session.monetizationPlan = {
          model: 'SaaS + Servicio B2B High-Ticket',
          suggestedPricing: ['Starter $29/mes', 'Pro $99/mes', 'Agency / DFY $997'],
          fastestRevenuePath: 'Demo funcional + outreach B2B automatizado + contenido viral orgánico',
          owner: p.agentId,
          updatedAt: now(),
        };
      } else if (p.roleId === 'developer') {
        content = `Propongo arquitectura modular con worktrees paralelos, fallback multi-cuenta sin pérdida de estado y pruebas automatizadas. Listo para abrir la Propuesta #1 de implementación.`;
      } else if (p.roleId === 'reviewer') {
        content = `Establezco criterios de aprobación mutua: (1) cero pérdida de contexto en fallback, (2) tests en verde, (3) validación de retorno económico con Monetization Strategist.`;
      } else {
        content = `[${p.roleName}] Aporto mi especialidad (${p.mission.slice(0, 120)}...) para acelerar "${session.topic}" y maximizar tracción e ingresos.`;
      }

      session.messages.push({
        id: `cmsg_${crypto.randomBytes(4).toString('hex')}`,
        agentId: p.agentId,
        roleId: p.roleId,
        roleName: p.roleName,
        provider: p.provider,
        model: p.model,
        content,
        timestamp: now(),
      });
    }

    // Auto-create initial actionable proposal ready for Peer Approval
    session.proposals.push({
      id: `prop_${crypto.randomBytes(4).toString('hex')}`,
      title: `MVP Monetizable: ${session.topic}`,
      summary: 'Arquitectura modular + flujo de cobro rápido + validación automática de calidad.',
      authorAgentId: session.participants.find((p) => p.roleId === 'developer')?.agentId || session.participants[0].agentId,
      requiredApprovals: 2,
      reviews: [],
      status: 'PENDING_REVIEW', // PENDING_REVIEW | APPROVED | CHANGES_REQUESTED
      createdAt: now(),
    });
  }

  /**
   * Adds a new debate message from a specific agent (or broadcasts a user directive).
   */
  postMessage(councilId, { agentId, roleName, content }) {
    const session = this.getSession(councilId);
    if (!session) throw new Error(`Council no encontrado: ${councilId}`);
    const participant = session.participants.find((p) => p.agentId === agentId);
    const msg = {
      id: `cmsg_${crypto.randomBytes(4).toString('hex')}`,
      agentId: agentId || 'user',
      roleId: participant?.roleId || 'owner',
      roleName: roleName || participant?.roleName || 'Usuario',
      provider: participant?.provider || 'human',
      model: participant?.model || 'directive',
      content: String(content || '').trim(),
      timestamp: new Date().toISOString(),
    };
    session.messages.push(msg);
    this.#save();
    this.onEvent({ type: 'council_message', councilId, message: msg });
    return msg;
  }

  /**
   * Creates a new change/feature proposal inside the Council for peer review.
   */
  createProposal(councilId, { title, summary, authorAgentId, requiredApprovals = 2 }) {
    const session = this.getSession(councilId);
    if (!session) throw new Error(`Council no encontrado: ${councilId}`);
    const proposal = {
      id: `prop_${crypto.randomBytes(4).toString('hex')}`,
      title: String(title || '').trim(),
      summary: String(summary || '').trim(),
      authorAgentId: authorAgentId || 'ag_developer',
      requiredApprovals: Math.max(1, Number(requiredApprovals) || 2),
      reviews: [],
      status: 'PENDING_REVIEW',
      createdAt: new Date().toISOString(),
    };
    session.proposals.unshift(proposal);
    this.#save();
    this.onEvent({ type: 'council_proposal', councilId, proposal });
    return proposal;
  }

  /**
   * Peer Approval Gate: an agent (cannot be the author) reviews a proposal with
   * APPROVE or REQUEST_CHANGES. Once approvals >= requiredApprovals (and no unresolved blocker),
   * the proposal transitions to APPROVED.
   */
  reviewProposal(councilId, proposalId, { reviewerAgentId, decision, comment = '' }) {
    const session = this.getSession(councilId);
    if (!session) throw new Error(`Council no encontrado: ${councilId}`);
    const proposal = session.proposals.find((p) => p.id === proposalId);
    if (!proposal) throw new Error(`Propuesta no encontrada: ${proposalId}`);

    if (reviewerAgentId === proposal.authorAgentId) {
      throw new Error('Peer Approval Gate: un agente no puede aprobar su propia propuesta.');
    }

    const normDecision = String(decision || '').toUpperCase();
    if (!['APPROVE', 'REQUEST_CHANGES'].includes(normDecision)) {
      throw new Error('Decision debe ser APPROVE o REQUEST_CHANGES');
    }

    // Replace previous review by same reviewer if re-reviewing
    proposal.reviews = proposal.reviews.filter((r) => r.reviewerAgentId !== reviewerAgentId);
    proposal.reviews.push({
      reviewerAgentId,
      decision: normDecision,
      comment: String(comment || '').trim(),
      timestamp: new Date().toISOString(),
    });

    const hasBlocker = proposal.reviews.some((r) => r.decision === 'REQUEST_CHANGES');
    const approvals = proposal.reviews.filter((r) => r.decision === 'APPROVE').length;

    if (hasBlocker) {
      proposal.status = 'CHANGES_REQUESTED';
    } else if (approvals >= proposal.requiredApprovals) {
      proposal.status = 'APPROVED';
    } else {
      proposal.status = 'PENDING_REVIEW';
    }

    this.#save();
    this.onEvent({ type: 'council_review', councilId, proposalId, status: proposal.status });
    return proposal;
  }
}
