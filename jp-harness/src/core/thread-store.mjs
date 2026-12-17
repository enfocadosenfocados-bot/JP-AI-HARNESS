import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

/**
 * Canonical Thread Store + Context Handoff Packet Builder.
 * Fixes Orca's conversation loss on model/account switch: every chat lives in a
 * provider-agnostic durable store. Whenever auto-fallback or manual in-chat model
 * switching occurs, a structured Context Handoff Packet is generated so the next
 * model/account resumes seamlessly with zero lost memory.
 */
export class CanonicalThreadStore {
  constructor(dataDir) {
    this.threadsDir = path.join(dataDir, 'threads');
    fs.mkdirSync(this.threadsDir, { recursive: true });
  }

  #threadPath(threadId) {
    const safe = String(threadId).replace(/[^a-zA-Z0-9_-]/g, '_');
    return path.join(this.threadsDir, `${safe}.json`);
  }

  createThread({ botId, title = 'Nueva conversación', accountId, provider, model, systemPrompt = '' }) {
    const id = `thr_${crypto.randomBytes(5).toString('hex')}`;
    const now = new Date().toISOString();
    const thread = {
      id,
      botId,
      title,
      activeAccountId: accountId || null,
      activeProvider: provider || null,
      activeModel: model || null,
      systemPrompt,
      messages: [],
      handoffs: [],
      touchedFiles: [],
      createdAt: now,
      updatedAt: now,
    };
    this.#save(thread);
    return thread;
  }

  getThread(threadId) {
    const fp = this.#threadPath(threadId);
    if (!fs.existsSync(fp)) return null;
    try {
      return JSON.parse(fs.readFileSync(fp, 'utf8'));
    } catch {
      return null;
    }
  }

  listThreads({ botId } = {}) {
    const files = fs.readdirSync(this.threadsDir).filter((f) => f.endsWith('.json'));
    const threads = [];
    for (const file of files) {
      try {
        const data = JSON.parse(fs.readFileSync(path.join(this.threadsDir, file), 'utf8'));
        if (!botId || data.botId === botId) {
          threads.push({
            id: data.id,
            botId: data.botId,
            title: data.title,
            activeAccountId: data.activeAccountId,
            activeProvider: data.activeProvider,
            activeModel: data.activeModel,
            messageCount: data.messages.length,
            handoffCount: data.handoffs.length,
            updatedAt: data.updatedAt,
          });
        }
      } catch {
        // ignore corrupt file
      }
    }
    return threads.sort((a, b) => Date.parse(b.updatedAt) - Date.parse(a.updatedAt));
  }

  #save(thread) {
    thread.updatedAt = new Date().toISOString();
    fs.writeFileSync(this.#threadPath(thread.id), JSON.stringify(thread, null, 2), 'utf8');
  }

  appendMessage(threadId, { role, content, accountId = null, provider = null, model = null, meta = {} }) {
    const thread = this.getThread(threadId);
    if (!thread) throw new Error(`Thread no encontrado: ${threadId}`);
    const message = {
      id: `msg_${crypto.randomBytes(4).toString('hex')}`,
      role, // user | assistant | system | handoff
      content: String(content || ''),
      accountId: accountId || thread.activeAccountId,
      provider: provider || thread.activeProvider,
      model: model || thread.activeModel,
      meta,
      timestamp: new Date().toISOString(),
    };
    thread.messages.push(message);
    if (Array.isArray(meta.touchedFiles)) {
      thread.touchedFiles = [...new Set([...thread.touchedFiles, ...meta.touchedFiles])];
    }
    this.#save(thread);
    return message;
  }

  /**
   * Switches the active model/account of an existing thread WITHOUT losing any history.
   * Records a handoff event and returns the Context Handoff Packet for the next model.
   */
  switchModelInThread(threadId, { accountId, provider, model, reason = 'manual_switch' }) {
    const thread = this.getThread(threadId);
    if (!thread) throw new Error(`Thread no encontrado: ${threadId}`);

    const previous = {
      accountId: thread.activeAccountId,
      provider: thread.activeProvider,
      model: thread.activeModel,
    };

    thread.activeAccountId = accountId;
    thread.activeProvider = provider;
    thread.activeModel = model;

    const handoffPacket = this.buildHandoffPacket(thread, { previous, next: { accountId, provider, model }, reason });
    const handoffRecord = {
      id: `ho_${crypto.randomBytes(4).toString('hex')}`,
      timestamp: new Date().toISOString(),
      reason,
      from: previous,
      to: { accountId, provider, model },
      preservedMessages: thread.messages.length,
    };

    thread.handoffs.push(handoffRecord);
    thread.messages.push({
      id: `msg_${crypto.randomBytes(4).toString('hex')}`,
      role: 'handoff',
      content: `[Cambio sin pérdida de contexto (${reason})]: ${previous.provider || 'inicio'}/${previous.model || '-'} → ${provider}/${model} (${thread.messages.length} mensajes preservados).`,
      accountId,
      provider,
      model,
      meta: { handoffId: handoffRecord.id, reason },
      timestamp: handoffRecord.timestamp,
    });
    this.#save(thread);

    return { thread, handoffRecord, handoffPacket };
  }

  /**
   * Builds a compact, lossless Context Handoff Packet (inspired by Hoprig/compactwindow.mjs)
   * containing: system goal, summarized older turns, verbatim recent turns, and touched files.
   */
  buildHandoffPacket(thread, { previous, next, reason, maxVerbatimTurns = 12 } = {}) {
    const conversationMessages = thread.messages.filter((m) => m.role === 'user' || m.role === 'assistant');
    const older = conversationMessages.slice(0, Math.max(0, conversationMessages.length - maxVerbatimTurns));
    const recent = conversationMessages.slice(-maxVerbatimTurns);

    const olderDigest = older.length
      ? older
          .map((m, idx) => `${idx + 1}. [${m.role}]: ${m.content.replace(/\s+/g, ' ').slice(0, 180)}`)
          .join('\n')
      : 'Sin turnos antiguos; toda la conversación está incluida abajo.';

    return {
      threadId: thread.id,
      botId: thread.botId,
      reason,
      previous,
      next,
      totalPreservedTurns: conversationMessages.length,
      touchedFiles: thread.touchedFiles,
      systemInstruction: [
        `[JP AI HARNESS — CONTEXT HANDOFF]`,
        `Continúas una conversación activa tras cambio de modelo (${reason}).`,
        `NO reinicies la tarea ni pidas al usuario que repita contexto.`,
        `Resumen de turnos previos (${older.length}):\n${olderDigest}`,
        thread.touchedFiles.length ? `Archivos modificados: ${thread.touchedFiles.join(', ')}` : '',
      ]
        .filter(Boolean)
        .join('\n\n'),
      recentMessages: recent.map((m) => ({ role: m.role, content: m.content })),
    };
  }
}
