import { isLimitError } from './fallback-router.mjs';

/**
 * Executes a turn on a bot thread with:
 * - Automatic multi-account + multi-provider fallback on rate/usage limits
 * - Lossless Context Handoff via CanonicalThreadStore
 * - Real HTTP adapters (OpenAI/OpenRouter/Anthropic/Gemini compatible) when API keys are set,
 *   plus a structured local harness responder when running offline/without keys.
 */
export class ProviderExecutor {
  constructor({ accountPool, fallbackRouter, threadStore, onEvent = () => {} }) {
    this.accountPool = accountPool;
    this.fallbackRouter = fallbackRouter;
    this.threadStore = threadStore;
    this.onEvent = onEvent;
  }

  /**
   * Sends a user message to a thread, handling in-chat slash commands (/model, /account)
   * and automatic fallback if the active account/model hits its limit.
   */
  async sendTurn({ threadId, userMessage, simulateLimitOnAccountIds = [], customTransport = null }) {
    let thread = this.threadStore.getThread(threadId);
    if (!thread) throw new Error(`Thread no encontrado: ${threadId}`);

    const trimmed = String(userMessage || '').trim();

    // In-chat quick slash commands: /model <modelName> or /account <accountIdOrLabel>
    if (trimmed.startsWith('/model ')) {
      const targetModel = trimmed.slice(7).trim();
      return this.#handleInlineModelSwitch(thread, targetModel);
    }
    if (trimmed.startsWith('/account ')) {
      const targetAcc = trimmed.slice(9).trim();
      return this.#handleInlineAccountSwitch(thread, targetAcc);
    }

    this.threadStore.appendMessage(threadId, { role: 'user', content: trimmed });
    thread = this.threadStore.getThread(threadId);

    const triedIds = [];
    const fallbackChainExecuted = [];
    let currentAccount =
      this.accountPool.getAccount(thread.activeAccountId, { includeSecrets: true }) ||
      this.fallbackRouter.resolveCandidates({ botId: thread.botId })[0];

    if (!currentAccount) {
      throw new Error('No hay cuentas saludables disponibles en el AccountPool.');
    }

    let handoffPacket = null;

    while (currentAccount) {
      triedIds.push(currentAccount.id);
      const activeModel =
        thread.activeAccountId === currentAccount.id && thread.activeModel
          ? thread.activeModel
          : currentAccount.model;

      this.onEvent({
        type: 'turn_attempt',
        threadId,
        accountId: currentAccount.id,
        provider: currentAccount.provider,
        model: activeModel,
      });

      try {
        if (simulateLimitOnAccountIds.includes(currentAccount.id)) {
          const err = new Error(`429 Too Many Requests: usage limit reached on ${currentAccount.label}`);
          err.status = 429;
          throw err;
        }

        const replyText = customTransport
          ? await customTransport({ account: currentAccount, model: activeModel, thread, handoffPacket })
          : await this.#invokeModel({ account: currentAccount, model: activeModel, thread, handoffPacket });

        this.accountPool.recordUsage(currentAccount.id);
        const assistantMsg = this.threadStore.appendMessage(threadId, {
          role: 'assistant',
          content: replyText,
          accountId: currentAccount.id,
          provider: currentAccount.provider,
          model: activeModel,
          meta: {
            fallbackCount: fallbackChainExecuted.length,
            handoffUsed: Boolean(handoffPacket),
          },
        });

        return {
          ok: true,
          thread: this.threadStore.getThread(threadId),
          message: assistantMsg,
          usedAccount: {
            id: currentAccount.id,
            label: currentAccount.label,
            provider: currentAccount.provider,
            model: activeModel,
          },
          fallbacks: fallbackChainExecuted,
        };
      } catch (err) {
        if (!isLimitError(err)) {
          throw err;
        }

        const fb = this.fallbackRouter.selectFallback({
          botId: thread.botId,
          failedAccountId: currentAccount.id,
          reason: err.message || 'Rate limit reached',
          triedIds,
        });

        fallbackChainExecuted.push(fb.event);
        this.onEvent({ type: 'auto_fallback', threadId, ...fb.event });

        if (!fb.switched || !fb.nextAccount) {
          throw new Error(
            `Todas las cuentas/modelos de fallback alcanzaron su límite. Último error: ${err.message}`
          );
        }

        const switched = this.threadStore.switchModelInThread(threadId, {
          accountId: fb.nextAccount.id,
          provider: fb.nextAccount.provider,
          model: fb.nextAccount.model,
          reason: fb.event.sameProviderRotation ? 'auto_fallback_same_provider_account' : 'auto_fallback_next_model',
        });

        thread = switched.thread;
        handoffPacket = switched.handoffPacket;
        currentAccount = this.accountPool.getAccount(fb.nextAccount.id, { includeSecrets: true });
      }
    }

    throw new Error('No se pudo completar el turno en ninguna cuenta.');
  }

  #handleInlineModelSwitch(thread, targetModel) {
    const choices = this.accountPool.listModelChoices();
    const match =
      choices.find((c) => c.model.toLowerCase() === targetModel.toLowerCase()) ||
      choices.find((c) => c.availableModels.some((m) => m.toLowerCase() === targetModel.toLowerCase()));

    if (!match) {
      throw new Error(`Modelo no encontrado en tus cuentas agregadas: ${targetModel}`);
    }
    const res = this.threadStore.switchModelInThread(thread.id, {
      accountId: match.accountId,
      provider: match.provider,
      model: targetModel,
      reason: 'in_chat_model_command',
    });
    return { ok: true, switched: true, thread: res.thread, handoff: res.handoffRecord };
  }

  #handleInlineAccountSwitch(thread, query) {
    const q = query.toLowerCase();
    const accounts = this.accountPool.listAccounts();
    const match = accounts.find((a) => a.id.toLowerCase() === q || a.label.toLowerCase().includes(q));
    if (!match) {
      throw new Error(`Cuenta no encontrada: ${query}`);
    }
    const res = this.threadStore.switchModelInThread(thread.id, {
      accountId: match.id,
      provider: match.provider,
      model: match.model,
      reason: 'in_chat_account_command',
    });
    return { ok: true, switched: true, thread: res.thread, handoff: res.handoffRecord };
  }

  async #invokeModel({ account, model, thread, handoffPacket }) {
    const messages = [];
    if (thread.systemPrompt) {
      messages.push({ role: 'system', content: thread.systemPrompt });
    }
    if (handoffPacket?.systemInstruction) {
      messages.push({ role: 'system', content: handoffPacket.systemInstruction });
    }
    const recent = thread.messages
      .filter((m) => m.role === 'user' || m.role === 'assistant')
      .slice(-16)
      .map((m) => ({ role: m.role, content: m.content }));
    messages.push(...recent);

    // Real OpenRouter / OpenAI-compatible live call when API key is configured
    if (account.apiKey && (account.provider === 'openrouter' || account.provider === 'openai' || account.baseUrl)) {
      const endpoint =
        account.baseUrl ||
        (account.provider === 'openrouter'
          ? 'https://openrouter.ai/api/v1/chat/completions'
          : 'https://api.openai.com/v1/chat/completions');
      const res = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${account.apiKey}`,
        },
        body: JSON.stringify({ model, messages }),
      });
      if (res.status === 429) {
        const err = new Error(`HTTP 429 rate limit on ${account.label}`);
        err.status = 429;
        throw err;
      }
      if (!res.ok) {
        const body = await res.text();
        const err = new Error(`Provider HTTP ${res.status}: ${body.slice(0, 200)}`);
        err.status = res.status;
        throw err;
      }
      const data = await res.json();
      return data?.choices?.[0]?.message?.content || '(Sin contenido devuelto por el proveedor)';
    }

    // Real Anthropic call when API key is configured
    if (account.apiKey && account.provider === 'claude') {
      const res = await fetch(account.baseUrl || 'https://api.anthropic.com/v1/messages', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-api-key': account.apiKey,
          'anthropic-version': '2023-06-01',
        },
        body: JSON.stringify({
          model,
          max_tokens: 1024,
          system: messages
            .filter((m) => m.role === 'system')
            .map((m) => m.content)
            .join('\n\n'),
          messages: messages.filter((m) => m.role !== 'system'),
        }),
      });
      if (res.status === 429) {
        const err = new Error(`HTTP 429 rate limit on ${account.label}`);
        err.status = 429;
        throw err;
      }
      if (!res.ok) {
        const body = await res.text();
        const err = new Error(`Anthropic HTTP ${res.status}: ${body.slice(0, 200)}`);
        err.status = res.status;
        throw err;
      }
      const data = await res.json();
      return data?.content?.[0]?.text || '(Sin contenido devuelto por Claude)';
    }

    // Local Harness Responder (preserves full context & shows active routing when using subscription CLI / no raw API key yet)
    const lastUser = [...recent].reverse().find((m) => m.role === 'user')?.content || '';
    const preserved = recent.length;
    const handoffNote = handoffPacket
      ? `\n> Context Handoff activo: ${handoffPacket.totalPreservedTurns} turnos preservados tras cambiar desde ${handoffPacket.previous?.provider}/${handoffPacket.previous?.model}.`
      : '';
    return `[${account.label} | ${account.provider}/${model}] Respuesta con contexto intacto (${preserved} turnos en hilo).\nRecibido: "${lastUser.slice(0, 220)}"${handoffNote}\n\n*(Conecta una API key o perfil CLI en la pestaña "Cuentas y Fallback" para ejecutar inferencia remota directa con esta cuenta.)*`;
  }
}
