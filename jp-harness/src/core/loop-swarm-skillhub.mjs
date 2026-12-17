import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

/**
 * Loop Engineering (Karpathy Ratchet Loop KEEP/ROLLBACK + GEPA Reflection + Harness²),
 * Swarm Coordinator, and Self-Improving SkillHub.
 * Connects natively with local workspace stacks (`../gemini-neon-agent-loop`, `../ai-evolution-stack`,
 * `skills/`, `vendor/hoprig/skills`, and `vendor/Girru`).
 */
export class LoopSwarmSkillHub {
  constructor({ dataDir, repoRoot, workspaceRoot, onEvent = () => {} }) {
    this.dataDir = dataDir;
    this.repoRoot = repoRoot;
    this.workspaceRoot = workspaceRoot;
    this.onEvent = onEvent;
    this.loopsPath = path.join(dataDir, 'loops.json');
    this.swarmPath = path.join(dataDir, 'swarm.json');
    this.learnedSkillsDir = path.join(dataDir, 'learned-skills');
    fs.mkdirSync(this.learnedSkillsDir, { recursive: true });
    this.loops = this.#loadJson(this.loopsPath, []);
    this.swarms = this.#loadJson(this.swarmPath, []);
  }

  #loadJson(fp, fallback) {
    if (!fs.existsSync(fp)) return fallback;
    try {
      return JSON.parse(fs.readFileSync(fp, 'utf8'));
    } catch {
      return fallback;
    }
  }

  #saveJson(fp, data) {
    fs.writeFileSync(fp, JSON.stringify(data, null, 2), 'utf8');
  }

  /**
   * Lists connected local stack repositories & evolution engines.
   */
  inspectConnectedStacks() {
    const check = (rel) => {
      const full = path.resolve(this.workspaceRoot, rel);
      return { path: full, available: fs.existsSync(full) };
    };
    const aiEvoRoot = path.resolve(this.workspaceRoot, 'ai-evolution-stack');
    const aiEvoRepos = fs.existsSync(aiEvoRoot)
      ? fs
          .readdirSync(aiEvoRoot, { withFileTypes: true })
          .filter((d) => d.isDirectory())
          .map((d) => d.name)
      : [];

    return {
      geminiNeonAgentLoop: check('gemini-neon-agent-loop'),
      aiEvolutionStack: { path: aiEvoRoot, available: aiEvoRepos.length > 0, repos: aiEvoRepos },
      orcaNativeSkills: { path: path.join(this.repoRoot, 'skills'), available: fs.existsSync(path.join(this.repoRoot, 'skills')) },
      hoprigVendor: { path: path.join(this.repoRoot, 'vendor', 'hoprig'), available: fs.existsSync(path.join(this.repoRoot, 'vendor', 'hoprig')) },
      girruVendor: { path: path.join(this.repoRoot, 'vendor', 'Girru'), available: fs.existsSync(path.join(this.repoRoot, 'vendor', 'Girru')) },
      freefallWindows: {
        path: path.join(this.repoRoot, 'services', 'freefall-windows'),
        available: fs.existsSync(path.join(this.repoRoot, 'services', 'freefall-windows')),
      },
    };
  }

  // --- Loop Engineering (Karpathy Ratchet Loop: KEEP / ROLLBACK + GEPA) ---

  listLoops() {
    return [...this.loops];
  }

  createLoop({ name, metricName = 'score', baselineScore = 0, targetScore = 100, strategy = 'karpathy-ratchet-gepa' }) {
    const loop = {
      id: `loop_${crypto.randomBytes(4).toString('hex')}`,
      name: String(name || 'Loop Evolutivo').trim(),
      metricName,
      strategy,
      baselineScore: Number(baselineScore) || 0,
      bestScore: Number(baselineScore) || 0,
      targetScore: Number(targetScore) || 100,
      iterations: [],
      lessons: [],
      status: 'running',
      createdAt: new Date().toISOString(),
    };
    this.loops.unshift(loop);
    this.#saveJson(this.loopsPath, this.loops);
    this.onEvent({ type: 'loop_created', loopId: loop.id, name: loop.name });
    return loop;
  }

  recordLoopIteration(loopId, { hypothesis, candidateScore, reflection = '' }) {
    const loop = this.loops.find((l) => l.id === loopId);
    if (!loop) throw new Error(`Loop no encontrado: ${loopId}`);
    const score = Number(candidateScore);
    const decision = score > loop.bestScore ? 'KEEP' : 'ROLLBACK';
    const delta = Number((score - loop.bestScore).toFixed(4));
    if (decision === 'KEEP') {
      loop.bestScore = score;
    }
    const iteration = {
      step: loop.iterations.length + 1,
      hypothesis: String(hypothesis || '').trim(),
      candidateScore: score,
      bestScoreAfter: loop.bestScore,
      delta,
      decision,
      gepaReflection: String(reflection || (decision === 'KEEP' ? 'Mejora verificada; promover patrón.' : 'Sin mejora; revertir y ajustar hipótesis.')),
      timestamp: new Date().toISOString(),
    };
    loop.iterations.push(iteration);
    loop.lessons.push(`[${decision}] Paso ${iteration.step}: ${iteration.gepaReflection}`);
    if (loop.bestScore >= loop.targetScore) {
      loop.status = 'target_reached';
    }
    this.#saveJson(this.loopsPath, this.loops);
    this.onEvent({ type: 'loop_iteration', loopId, iteration });
    return { loop, iteration };
  }

  // --- Swarm Coordinator ---

  listSwarms() {
    return [...this.swarms];
  }

  launchSwarm({ goal, workers = ['developer', 'monetization-strategist', 'reviewer', 'tester'] }) {
    const swarm = {
      id: `swm_${crypto.randomBytes(4).toString('hex')}`,
      goal: String(goal || 'Misión Swarm').trim(),
      status: 'active',
      workers: workers.map((role, idx) => ({
        id: `w_${idx + 1}_${role}`,
        role,
        worktree: `wt-swarm-${idx + 1}-${role}`,
        status: 'running',
        output: `Worker ${role} asignado al objetivo "${goal}" en worktree aislado.`,
      })),
      board: [
        {
          from: 'coordinator-ceo',
          message: `Swarm lanzado con ${workers.length} agentes paralelos para: ${goal}`,
          timestamp: new Date().toISOString(),
        },
      ],
      createdAt: new Date().toISOString(),
    };
    this.swarms.unshift(swarm);
    this.#saveJson(this.swarmPath, this.swarms);
    this.onEvent({ type: 'swarm_launched', swarmId: swarm.id, goal: swarm.goal });
    return swarm;
  }

  // --- Self-Improving SkillHub ---

  listAllSkills({ query = '' } = {}) {
    const sources = [
      { source: 'orca-native', dir: path.join(this.repoRoot, 'skills') },
      { source: 'hoprig-skillhub', dir: path.join(this.repoRoot, 'vendor', 'hoprig', 'skills') },
      { source: 'jp-learned', dir: this.learnedSkillsDir },
    ];
    const results = [];
    for (const src of sources) {
      if (!fs.existsSync(src.dir)) continue;
      for (const entry of fs.readdirSync(src.dir, { withFileTypes: true })) {
        if (entry.isDirectory()) {
          const skillMd = path.join(src.dir, entry.name, 'SKILL.md');
          if (fs.existsSync(skillMd)) {
            const raw = fs.readFileSync(skillMd, 'utf8');
            const firstLine = raw.split(/\r?\n/).find((l) => l.trim() && !l.startsWith('---')) || entry.name;
            results.push({
              name: entry.name,
              source: src.source,
              path: skillMd,
              preview: firstLine.slice(0, 140),
            });
          }
        }
      }
    }
    const q = String(query || '').trim().toLowerCase();
    return q ? results.filter((s) => s.name.toLowerCase().includes(q) || s.preview.toLowerCase().includes(q)) : results;
  }

  /**
   * Auto-synthesizes a new reusable skill when a bot detects a missing capability.
   */
  synthesizeSkill({ name, description, instructions }) {
    const slug = String(name || 'custom-skill')
      .toLowerCase()
      .replace(/[^a-z0-9-]+/g, '-')
      .replace(/^-|-$/g, '');
    const dir = path.join(this.learnedSkillsDir, slug);
    fs.mkdirSync(dir, { recursive: true });
    const skillPath = path.join(dir, 'SKILL.md');
    const content = `---\nname: ${slug}\ndescription: ${description || 'Skill sintetizada automáticamente por JP AI HARNESS'}\n---\n\n# ${slug}\n\n${instructions || 'Procedimiento aprendido y reutilizable para la flota de agentes.'}\n`;
    fs.writeFileSync(skillPath, content, 'utf8');
    this.onEvent({ type: 'skill_synthesized', name: slug, path: skillPath });
    return { name: slug, source: 'jp-learned', path: skillPath };
  }
}
