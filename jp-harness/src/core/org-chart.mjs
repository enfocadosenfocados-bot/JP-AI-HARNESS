import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { getRoleById } from './roles-catalog.mjs';

/**
 * Autonomous Org Chart Engine.
 * Lets bots assemble into hierarchical organizations (CEO -> Leads -> Swarm Workers -> QA),
 * delegate objectives down the tree, and roll up status & revenue KPIs upward.
 */
export class AutonomousOrgChart {
  constructor(dataDir, accountPool) {
    this.filePath = path.join(dataDir, 'org-charts.json');
    this.accountPool = accountPool;
    fs.mkdirSync(dataDir, { recursive: true });
    this.charts = this.#load();
    if (this.charts.length === 0) {
      this.autoAssemble({
        name: 'JP AI Ventures — Organigrama Autónomo Principal',
        objective: 'Construir, evolucionar y monetizar productos de IA de forma autónoma con aprobación mutua.',
      });
    }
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
    fs.writeFileSync(this.filePath, JSON.stringify(this.charts, null, 2), 'utf8');
  }

  listCharts() {
    return [...this.charts];
  }

  getChart(id) {
    return this.charts.find((c) => c.id === id) || null;
  }

  /**
   * Automatically assembles a complete autonomous org chart for a given objective,
   * assigning healthy accounts from AccountPool to each role node.
   */
  autoAssemble({ name, objective, includeMedia = true, includeLeadHunter = true }) {
    const accounts = this.accountPool.listAccounts();
    const pickAccount = (provider, idx) =>
      accounts.find((a) => a.provider === provider && a.status === 'healthy') ||
      accounts[idx % Math.max(1, accounts.length)] ||
      null;

    const makeNode = (id, roleId, parentId, idx, kpi) => {
      const role = getRoleById(roleId);
      const acc = pickAccount(role?.defaultProvider || 'antigravity', idx);
      return {
        id,
        roleId,
        title: role?.name || roleId,
        department: role?.department || 'General',
        parentId,
        accountId: acc?.id || null,
        provider: acc?.provider || role?.defaultProvider || 'antigravity',
        model: acc?.model || 'default',
        kpi,
        status: 'active',
        worktree: parentId ? `wt-${roleId}` : 'main',
      };
    };

    const nodes = [
      makeNode('n_ceo', 'coordinator-ceo', null, 0, 'Entrega end-to-end y ROI global'),
      makeNode('n_monetization', 'monetization-strategist', 'n_ceo', 1, 'MRR / Pricing / Tiempo al primer ingreso'),
      makeNode('n_ux', 'product-ux-architect', 'n_ceo', 2, 'UX oscura cero fricción y conversión'),
      makeNode('n_evolution', 'loop-evolution-engineer', 'n_ceo', 3, 'Mejora continua (Karpathy Ratchet KEEP)'),
      makeNode('n_skills', 'skill-hunter-synthesizer', 'n_evolution', 4, 'Cobertura de skills y MCPs'),
      makeNode('n_dev1', 'developer', 'n_ux', 5, 'Velocidad de implementación en worktree'),
      makeNode('n_reviewer', 'reviewer', 'n_ux', 6, 'Calidad y Peer Approval Gate'),
      makeNode('n_tester', 'tester', 'n_reviewer', 7, 'Tests en verde y cero regresiones'),
      makeNode('n_security', 'security-cost-auditor', 'n_ceo', 8, 'Cero fugas de secretos y control de costos'),
    ];

    if (includeLeadHunter) {
      nodes.push(makeNode('n_growth', 'growth-b2b-lead-hunter', 'n_monetization', 9, 'Leads B2B calificados y demos'));
    }
    if (includeMedia) {
      nodes.push(makeNode('n_media', 'viral-media-producer', 'n_monetization', 10, 'Tráfico orgánico y CTR'));
    }

    const chart = {
      id: `org_${crypto.randomBytes(4).toString('hex')}`,
      name: String(name || 'Organigrama Autónomo').trim(),
      objective: String(objective || '').trim(),
      nodes,
      createdAt: new Date().toISOString(),
    };

    this.charts.unshift(chart);
    this.#save();
    return chart;
  }

  addNode(chartId, { roleId, parentId, kpi = 'Ejecución autónoma' }) {
    const chart = this.getChart(chartId);
    if (!chart) throw new Error(`Organigrama no encontrado: ${chartId}`);
    const role = getRoleById(roleId);
    const accounts = this.accountPool.listAccounts();
    const acc =
      accounts.find((a) => a.provider === (role?.defaultProvider || 'antigravity') && a.status === 'healthy') ||
      accounts[0] ||
      null;

    const node = {
      id: `n_${crypto.randomBytes(3).toString('hex')}`,
      roleId,
      title: role?.name || roleId,
      department: role?.department || 'Custom',
      parentId: parentId || chart.nodes[0]?.id || null,
      accountId: acc?.id || null,
      provider: acc?.provider || 'antigravity',
      model: acc?.model || 'default',
      kpi,
      status: 'active',
      worktree: `wt-${roleId}-${crypto.randomBytes(2).toString('hex')}`,
    };

    chart.nodes.push(node);
    this.#save();
    return node;
  }
}
