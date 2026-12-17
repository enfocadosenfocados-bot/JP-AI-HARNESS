import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import { AccountPoolService, SUPPORTED_PROVIDERS, DEFAULT_MODELS_BY_PROVIDER } from './core/account-pool.mjs';
import { FallbackRouter } from './core/fallback-router.mjs';
import { CanonicalThreadStore } from './core/thread-store.mjs';
import { ProviderExecutor } from './core/provider-executor.mjs';
import { listRoles } from './core/roles-catalog.mjs';
import { CouncilEngine } from './core/council-engine.mjs';
import { AutonomousOrgChart } from './core/org-chart.mjs';
import { LoopSwarmSkillHub } from './core/loop-swarm-skillhub.mjs';
import { FreefallWindowsBridge } from './core/freefall-bridge.mjs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const HARNESS_ROOT = path.resolve(__dirname, '..');
const REPO_ROOT = path.resolve(HARNESS_ROOT, '..');
const WORKSPACE_ROOT = path.resolve(REPO_ROOT, '..');

function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    let raw = '';
    req.on('data', (chunk) => {
      raw += chunk;
      if (raw.length > 2_000_000) {
        reject(new Error('Payload demasiado grande'));
        req.destroy();
      }
    });
    req.on('end', () => {
      if (!raw.trim()) return resolve({});
      try {
        resolve(JSON.parse(raw));
      } catch (err) {
        reject(new Error(`JSON inválido: ${err.message}`));
      }
    });
    req.on('error', reject);
  });
}

function sendJson(res, status, payload) {
  const body = JSON.stringify(payload);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  });
  res.end(body);
}

export function createHarnessApp({ dataDir = path.join(HARNESS_ROOT, 'data') } = {}) {
  const sseClients = new Set();
  const broadcast = (event) => {
    const payload = `data: ${JSON.stringify({ timestamp: new Date().toISOString(), ...event })}\n\n`;
    for (const client of sseClients) {
      try {
        client.write(payload);
      } catch {
        sseClients.delete(client);
      }
    }
  };

  const accountPool = new AccountPoolService(dataDir);
  const fallbackRouter = new FallbackRouter(accountPool, dataDir);
  const threadStore = new CanonicalThreadStore(dataDir);
  const executor = new ProviderExecutor({
    accountPool,
    fallbackRouter,
    threadStore,
    onEvent: broadcast,
  });
  const councilEngine = new CouncilEngine(dataDir, accountPool, broadcast);
  const orgChart = new AutonomousOrgChart(dataDir, accountPool);
  const loopSwarmSkills = new LoopSwarmSkillHub({
    dataDir,
    repoRoot: REPO_ROOT,
    workspaceRoot: WORKSPACE_ROOT,
    onEvent: broadcast,
  });
  const freefall = new FreefallWindowsBridge({ repoRoot: REPO_ROOT });

  // Ensure at least one starter bot thread exists for zero-friction first launch
  if (threadStore.listThreads().length === 0) {
    const firstAcc = accountPool.listAccounts()[0];
    threadStore.createThread({
      botId: 'jp-main-bot',
      title: 'Bot Principal JP AI HARNESS',
      accountId: firstAcc?.id,
      provider: firstAcc?.provider,
      model: firstAcc?.model,
      systemPrompt:
        'Eres un bot autónomo dentro de JP AI HARNESS con fallback multi-cuenta sin pérdida de contexto y enfoque en monetización.',
    });
  }

  const indexHtmlPath = path.join(HARNESS_ROOT, 'public', 'index.html');

  const server = http.createServer(async (req, res) => {
    const url = new URL(req.url || '/', `http://${req.headers.host || '127.0.0.1'}`);
    const pathname = url.pathname;
    const method = req.method || 'GET';

    try {
      // Serve Dark-Mode Web UI
      if (method === 'GET' && (pathname === '/' || pathname === '/index.html')) {
        const html = fs.readFileSync(indexHtmlPath, 'utf8');
        res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
        res.end(html);
        return;
      }

      // Real-time SSE Event Stream
      if (method === 'GET' && pathname === '/api/events') {
        res.writeHead(200, {
          'Content-Type': 'text/event-stream; charset=utf-8',
          'Cache-Control': 'no-cache',
          Connection: 'keep-alive',
        });
        res.write(`data: ${JSON.stringify({ type: 'connected', timestamp: new Date().toISOString() })}\n\n`);
        sseClients.add(res);
        req.on('close', () => sseClients.delete(res));
        return;
      }

      // Health & Overview
      if (method === 'GET' && pathname === '/api/health') {
        return sendJson(res, 200, {
          ok: true,
          name: 'JP AI HARNESS',
          version: '1.0.0',
          accounts: accountPool.listAccounts().length,
          threads: threadStore.listThreads().length,
          roles: listRoles().length,
          stacks: loopSwarmSkills.inspectConnectedStacks(),
        });
      }

      // --- Accounts & Multi-Provider Pool ---
      if (method === 'GET' && pathname === '/api/accounts') {
        return sendJson(res, 200, {
          ok: true,
          providers: SUPPORTED_PROVIDERS,
          defaultModels: DEFAULT_MODELS_BY_PROVIDER,
          accounts: accountPool.listAccounts(),
          modelChoices: accountPool.listModelChoices(),
        });
      }
      if (method === 'POST' && pathname === '/api/accounts') {
        const body = await readJsonBody(req);
        const created = accountPool.addAccount(body);
        broadcast({ type: 'account_added', account: created });
        return sendJson(res, 201, { ok: true, account: created });
      }
      if (method === 'POST' && pathname.match(/^\/api\/accounts\/([^/]+)\/reset$/)) {
        const id = decodeURIComponent(pathname.split('/')[3]);
        const updated = accountPool.markHealthy(id);
        return sendJson(res, 200, { ok: true, account: updated });
      }
      if (method === 'DELETE' && pathname.match(/^\/api\/accounts\/([^/]+)$/)) {
        const id = decodeURIComponent(pathname.split('/')[3]);
        return sendJson(res, 200, { ok: accountPool.removeAccount(id) });
      }

      // --- Fallback Router ---
      if (method === 'GET' && pathname === '/api/fallback') {
        return sendJson(res, 200, { ok: true, config: fallbackRouter.getConfig() });
      }
      if (method === 'POST' && pathname === '/api/fallback/config') {
        const body = await readJsonBody(req);
        return sendJson(res, 200, { ok: true, config: fallbackRouter.updateConfig(body) });
      }
      if (method === 'POST' && pathname === '/api/fallback/trigger') {
        const body = await readJsonBody(req);
        const resFb = fallbackRouter.selectFallback(body);
        broadcast({ type: 'fallback_triggered', ...resFb.event });
        return sendJson(res, 200, { ok: true, ...resFb });
      }

      // --- Persistent Bot Threads & In-Chat Model Switcher ---
      if (method === 'GET' && pathname === '/api/threads') {
        return sendJson(res, 200, { ok: true, threads: threadStore.listThreads() });
      }
      if (method === 'POST' && pathname === '/api/threads') {
        const body = await readJsonBody(req);
        const firstAcc = accountPool.getAccount(body.accountId) || accountPool.listAccounts()[0];
        const thread = threadStore.createThread({
          botId: body.botId || 'jp-main-bot',
          title: body.title || 'Nuevo Chat Bot',
          accountId: firstAcc?.id,
          provider: body.provider || firstAcc?.provider,
          model: body.model || firstAcc?.model,
          systemPrompt: body.systemPrompt || '',
        });
        return sendJson(res, 201, { ok: true, thread });
      }
      if (method === 'GET' && pathname.match(/^\/api\/threads\/([^/]+)$/)) {
        const id = decodeURIComponent(pathname.split('/')[3]);
        const thread = threadStore.getThread(id);
        return thread ? sendJson(res, 200, { ok: true, thread }) : sendJson(res, 404, { ok: false, error: 'Thread no encontrado' });
      }
      if (method === 'POST' && pathname.match(/^\/api\/threads\/([^/]+)\/switch$/)) {
        const id = decodeURIComponent(pathname.split('/')[3]);
        const body = await readJsonBody(req);
        const acc = accountPool.getAccount(body.accountId);
        const result = threadStore.switchModelInThread(id, {
          accountId: body.accountId || acc?.id,
          provider: body.provider || acc?.provider,
          model: body.model || acc?.model,
          reason: body.reason || 'in_chat_manual_switch',
        });
        broadcast({ type: 'thread_model_switched', threadId: id, to: result.handoffRecord.to });
        return sendJson(res, 200, { ok: true, ...result });
      }
      if (method === 'POST' && pathname.match(/^\/api\/threads\/([^/]+)\/message$/)) {
        const id = decodeURIComponent(pathname.split('/')[3]);
        const body = await readJsonBody(req);
        const result = await executor.sendTurn({
          threadId: id,
          userMessage: body.message,
          simulateLimitOnAccountIds: Array.isArray(body.simulateLimitOnAccountIds) ? body.simulateLimitOnAccountIds : [],
        });
        return sendJson(res, 200, result);
      }

      // --- Roles, Multi-LLM Council & Peer Approval ---
      if (method === 'GET' && pathname === '/api/roles') {
        return sendJson(res, 200, { ok: true, roles: listRoles() });
      }
      if (method === 'GET' && pathname === '/api/councils') {
        return sendJson(res, 200, { ok: true, councils: councilEngine.listSessions() });
      }
      if (method === 'POST' && pathname === '/api/councils') {
        const body = await readJsonBody(req);
        const session = councilEngine.startCouncil(body);
        return sendJson(res, 201, { ok: true, council: session });
      }
      if (method === 'GET' && pathname.match(/^\/api\/councils\/([^/]+)$/)) {
        const id = decodeURIComponent(pathname.split('/')[3]);
        const council = councilEngine.getSession(id);
        return council ? sendJson(res, 200, { ok: true, council }) : sendJson(res, 404, { ok: false, error: 'Council no encontrado' });
      }
      if (method === 'POST' && pathname.match(/^\/api\/councils\/([^/]+)\/messages$/)) {
        const id = decodeURIComponent(pathname.split('/')[3]);
        const body = await readJsonBody(req);
        const msg = councilEngine.postMessage(id, body);
        return sendJson(res, 201, { ok: true, message: msg });
      }
      if (method === 'POST' && pathname.match(/^\/api\/councils\/([^/]+)\/proposals$/)) {
        const id = decodeURIComponent(pathname.split('/')[3]);
        const body = await readJsonBody(req);
        const proposal = councilEngine.createProposal(id, body);
        return sendJson(res, 201, { ok: true, proposal });
      }
      if (method === 'POST' && pathname.match(/^\/api\/councils\/([^/]+)\/proposals\/([^/]+)\/review$/)) {
        const parts = pathname.split('/');
        const councilId = decodeURIComponent(parts[3]);
        const proposalId = decodeURIComponent(parts[5]);
        const body = await readJsonBody(req);
        const proposal = councilEngine.reviewProposal(councilId, proposalId, body);
        return sendJson(res, 200, { ok: true, proposal });
      }

      // --- Autonomous Org Charts ---
      if (method === 'GET' && pathname === '/api/org-charts') {
        return sendJson(res, 200, { ok: true, charts: orgChart.listCharts() });
      }
      if (method === 'POST' && pathname === '/api/org-charts/auto-assemble') {
        const body = await readJsonBody(req);
        const chart = orgChart.autoAssemble(body);
        return sendJson(res, 201, { ok: true, chart });
      }
      if (method === 'POST' && pathname.match(/^\/api\/org-charts\/([^/]+)\/nodes$/)) {
        const id = decodeURIComponent(pathname.split('/')[3]);
        const body = await readJsonBody(req);
        const node = orgChart.addNode(id, body);
        return sendJson(res, 201, { ok: true, node });
      }

      // --- Loop Engineering, Swarm & SkillHub ---
      if (method === 'GET' && pathname === '/api/loops') {
        return sendJson(res, 200, { ok: true, loops: loopSwarmSkills.listLoops() });
      }
      if (method === 'POST' && pathname === '/api/loops') {
        const body = await readJsonBody(req);
        return sendJson(res, 201, { ok: true, loop: loopSwarmSkills.createLoop(body) });
      }
      if (method === 'POST' && pathname.match(/^\/api\/loops\/([^/]+)\/iterate$/)) {
        const id = decodeURIComponent(pathname.split('/')[3]);
        const body = await readJsonBody(req);
        return sendJson(res, 200, { ok: true, ...loopSwarmSkills.recordLoopIteration(id, body) });
      }
      if (method === 'GET' && pathname === '/api/swarms') {
        return sendJson(res, 200, { ok: true, swarms: loopSwarmSkills.listSwarms() });
      }
      if (method === 'POST' && pathname === '/api/swarms') {
        const body = await readJsonBody(req);
        return sendJson(res, 201, { ok: true, swarm: loopSwarmSkills.launchSwarm(body) });
      }
      if (method === 'GET' && pathname === '/api/skills') {
        const q = url.searchParams.get('q') || '';
        return sendJson(res, 200, { ok: true, skills: loopSwarmSkills.listAllSkills({ query: q }) });
      }
      if (method === 'POST' && pathname === '/api/skills/synthesize') {
        const body = await readJsonBody(req);
        return sendJson(res, 201, { ok: true, skill: loopSwarmSkills.synthesizeSkill(body) });
      }

      // --- Freefall Windows Computer Use ---
      if (method === 'GET' && pathname === '/api/freefall/status') {
        return sendJson(res, 200, await freefall.getStatus());
      }
      if (method === 'GET' && pathname === '/api/freefall/windows') {
        return sendJson(res, 200, await freefall.listWindows());
      }

      return sendJson(res, 404, { ok: false, error: `Ruta no encontrada: ${method} ${pathname}` });
    } catch (err) {
      return sendJson(res, 400, { ok: false, error: err.message || String(err) });
    }
  });

  return {
    server,
    accountPool,
    fallbackRouter,
    threadStore,
    executor,
    councilEngine,
    orgChart,
    loopSwarmSkills,
    freefall,
  };
}

if (process.argv[1] && path.resolve(process.argv[1]) === __filename) {
  const port = Number(process.env.JP_HARNESS_PORT || 4848);
  const { server } = createHarnessApp();
  server.listen(port, '127.0.0.1', () => {
    console.log(`JP AI HARNESS Studio corriendo en http://127.0.0.1:${port}`);
  });
}
