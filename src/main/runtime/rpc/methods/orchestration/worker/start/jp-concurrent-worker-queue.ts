import type { OrchestrationError } from '../../../../../orchestration/orchestration-error'
import type { OrchestrationDb } from '../../../../../orchestration/db/orchestration-db'
import type { OrcaRuntimeService } from '../../../../../orca-runtime'

export type QueuedActiveWorkerReceipt = {
  ok: true
  state: 'queued'
  delivery: 'queued_on_active_worker'
  queuedOntoActiveWorker: true
  dispatchId: string
  taskId: string
  messageId: string
  note: string
}

function readBusyData(error: unknown): { dispatchId: string; taskId: string } | null {
  if (!error || typeof error !== 'object') {
    return null
  }
  const err = error as Partial<OrchestrationError> & { data?: unknown }
  if (err.code !== 'terminal_busy' || !err.data || typeof err.data !== 'object') {
    return null
  }
  const data = err.data as Record<string, unknown>
  if (typeof data.dispatchId !== 'string' || !data.dispatchId) {
    return null
  }
  return {
    dispatchId: data.dispatchId,
    taskId: typeof data.taskId === 'string' ? data.taskId : ''
  }
}

/**
 * JP AI HARNESS — Non-blocking Concurrent Worker Queue.
 *
 * When a caller sends a second `worker-start` to a terminal/chat that already holds
 * an active local Dispatch (`terminal_busy`), instead of rejecting with
 * "No effects were applied" and blocking the workflow, deliver the new task/spec
 * directly into the active worker's mailbox queue and wake it.
 *
 * For simultaneous parallel execution on a separate branch/folder, callers can pass
 * `--worktree new-child`.
 */
export function tryQueueOntoActiveWorker(args: {
  error: unknown
  db: Pick<OrchestrationDb, 'getDispatchContextById' | 'insertMessage'>
  runtime: Partial<Pick<OrcaRuntimeService, 'notifyMessageArrived'>>
  from?: string
  spec: string
  taskTitle?: string
  linkedItem?: unknown
}): QueuedActiveWorkerReceipt | null {
  const busy = readBusyData(args.error)
  if (!busy) {
    return null
  }
  const dispatch = args.db.getDispatchContextById(busy.dispatchId)
  if (!dispatch || (dispatch.status !== 'pending' && dispatch.status !== 'dispatched')) {
    return null
  }
  const subject =
    args.taskTitle?.trim() ||
    args.spec.split('\n')[0]?.trim().slice(0, 80) ||
    `Queued follow-up for ${dispatch.id}`
  const msg = args.db.insertMessage({
    from: args.from?.trim() || 'coordinator',
    to: `dispatch:${dispatch.id}`,
    subject,
    body: args.spec,
    type: 'status',
    priority: 'normal',
    runId: dispatch.run_id,
    payload: JSON.stringify({
      queuedOntoActiveWorker: true,
      activeDispatchId: dispatch.id,
      activeTaskId: dispatch.task_id,
      ...(args.linkedItem !== undefined ? { linkedItem: args.linkedItem } : {})
    })
  })
  try {
    args.runtime.notifyMessageArrived?.(msg.to_handle, msg.type)
  } catch {
    // Mail is already durably stored in the worker's mailbox queue.
  }
  return {
    ok: true,
    state: 'queued',
    delivery: 'queued_on_active_worker',
    queuedOntoActiveWorker: true,
    dispatchId: dispatch.id,
    taskId: dispatch.task_id,
    messageId: msg.id,
    note: `JP AI HARNESS: worker ${dispatch.id} is active, so this second task was queued directly into its mailbox (message ${msg.id}) instead of being blocked. To run in parallel simultaneously, use --worktree new-child.`
  }
}
