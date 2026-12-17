import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

import { createHarnessApp } from '../src/server.mjs';

function makeTempDir() {
  return fs.mkdtempSync(path.join(os.tmpdir(), 'jp-harness-test-'));
}

test('Multi-account pool rotates same-provider account first, then next model, preserving full conversation', async () => {
  const dir = makeTempDir();
  const app = createHarnessApp({ dataDir: dir });

  const claudeAccounts = app.accountPool.listAccounts({ provider: 'claude' });
  assert.ok(claudeAccounts.length >= 2, 'Debe tener al menos 2 cuentas de Claude por defecto');
  const [claude1, claude2] = claudeAccounts;

  const thread = app.threadStore.createThread({
    botId: 'bot-alpha',
    title: 'Test Fallback',
    accountId: claude1.id,
    provider: claude1.provider,
    model: claude1.model,
  });

  // Turn 1 succeeds on Claude #1
  const t1 = await app.executor.sendTurn({
    threadId: thread.id,
    userMessage: 'Paso 1: Diseñar arquitectura de monetización.',
  });
  assert.equal(t1.ok, true);
  assert.equal(t1.usedAccount.id, claude1.id);

  // Turn 2 simulates 429 limit on Claude #1 -> must rotate automatically to Claude #2 (same provider first!)
  let receivedHandoff = null;
  const t2 = await app.executor.sendTurn({
    threadId: thread.id,
    userMessage: 'Paso 2: Continuar con pricing.',
    simulateLimitOnAccountIds: [claude1.id],
    customTransport: async ({ account, handoffPacket }) => {
      receivedHandoff = handoffPacket;
      return `Continuado en ${account.label} sin perder contexto`;
    },
  });
  assert.equal(t2.ok, true);
  assert.equal(t2.usedAccount.id, claude2.id);
  assert.equal(t2.fallbacks.length, 1);
  assert.equal(t2.fallbacks[0].sameProviderRotation, true);
  assert.ok(receivedHandoff, 'Debe generar Context Handoff Packet en el fallback');
  assert.ok(receivedHandoff.totalPreservedTurns >= 3, 'Debe preservar todos los turnos anteriores');

  // Turn 3 simulates limit on Claude #2 -> must fall back to Antigravity (next provider) without losing history
  const t3 = await app.executor.sendTurn({
    threadId: thread.id,
    userMessage: 'Paso 3: Lanzar MVP.',
    simulateLimitOnAccountIds: [claude2.id],
  });
  assert.equal(t3.ok, true);
  assert.equal(t3.usedAccount.provider, 'antigravity');
  const persisted = app.threadStore.getThread(thread.id);
  assert.ok(persisted.messages.length >= 6, 'El historial completo debe permanecer intacto');
  assert.equal(persisted.handoffs.length, 2);
});

test('In-chat /model command switches model live without losing conversation', async () => {
  const dir = makeTempDir();
  const app = createHarnessApp({ dataDir: dir });
  const thread = app.threadStore.listThreads()[0];

  await app.executor.sendTurn({ threadId: thread.id, userMessage: 'Hola, iniciamos proyecto.' });
  const switched = await app.executor.sendTurn({ threadId: thread.id, userMessage: '/model gemini-4-neon' });
  assert.equal(switched.ok, true);
  assert.equal(switched.switched, true);

  const after = app.threadStore.getThread(thread.id);
  assert.equal(after.activeModel, 'gemini-4-neon');
  assert.ok(after.messages.some((m) => m.content.includes('Hola, iniciamos proyecto.')));
});

test('Multi-LLM Council includes mandatory Monetization Strategist and enforces Peer Approval Gate', () => {
  const dir = makeTempDir();
  const app = createHarnessApp({ dataDir: dir });

  const council = app.councilEngine.startCouncil({
    topic: 'App SaaS de Automatización B2B',
    participantRoles: ['developer', 'reviewer'],
  });

  // Monetization Strategist must be auto-included even if omitted
  assert.ok(council.participants.some((p) => p.roleId === 'monetization-strategist'));
  assert.ok(council.monetizationPlan, 'Debe generar plan de monetización obligatorio');

  const prop = council.proposals[0];
  // Author cannot approve own proposal
  assert.throws(() => {
    app.councilEngine.reviewProposal(council.id, prop.id, {
      reviewerAgentId: prop.authorAgentId,
      decision: 'APPROVE',
    });
  });

  // Independent agents approve -> reaches APPROVED
  app.councilEngine.reviewProposal(council.id, prop.id, {
    reviewerAgentId: 'ag_reviewer',
    decision: 'APPROVE',
    comment: 'Arquitectura limpia',
  });
  const approved = app.councilEngine.reviewProposal(council.id, prop.id, {
    reviewerAgentId: 'ag_monetization-strategist',
    decision: 'APPROVE',
    comment: 'ROI excelente',
  });
  assert.equal(approved.status, 'APPROVED');
});

test('Karpathy Ratchet Loop (KEEP/ROLLBACK), OrgChart & SkillHub synthesis work end-to-end', () => {
  const dir = makeTempDir();
  const app = createHarnessApp({ dataDir: dir });

  const loop = app.loopSwarmSkills.createLoop({ name: 'Optimize Conversion', baselineScore: 50, targetScore: 80 });
  const r1 = app.loopSwarmSkills.recordLoopIteration(loop.id, { hypothesis: 'Nuevo CTA', candidateScore: 68 });
  assert.equal(r1.iteration.decision, 'KEEP');
  const r2 = app.loopSwarmSkills.recordLoopIteration(loop.id, { hypothesis: 'Color malo', candidateScore: 60 });
  assert.equal(r2.iteration.decision, 'ROLLBACK');
  assert.equal(r2.loop.bestScore, 68);

  const chart = app.orgChart.autoAssemble({ name: 'Venture Org', objective: 'Monetizar rápido' });
  assert.ok(chart.nodes.some((n) => n.roleId === 'monetization-strategist'));

  const skill = app.loopSwarmSkills.synthesizeSkill({
    name: 'stripe-checkout-fast',
    description: 'Configura pagos rápidos con Stripe',
    instructions: '1. Crear producto. 2. Activar webhook.',
  });
  assert.ok(fs.existsSync(skill.path));
});
