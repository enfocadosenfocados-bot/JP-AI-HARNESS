import { describe, expect, it, vi } from 'vitest'
import { OrchestrationError } from '../../../../../orchestration/orchestration-error'
import { tryQueueOntoActiveWorker } from './jp-concurrent-worker-queue'

describe('JP AI HARNESS — tryQueueOntoActiveWorker', () => {
  it('queues a second task onto an active local dispatch instead of throwing terminal_busy', () => {
    const insertMessage = vi.fn(() => ({
      id: 'msg-queued-1',
      to_handle: 'dispatch:ctx-active-1',
      type: 'status' as const
    }))
    const notifyMessageArrived = vi.fn()
    const error = new OrchestrationError('terminal_busy', 'Terminal is busy', {
      effectsApplied: false,
      dispatchId: 'ctx-active-1',
      taskId: 'task-44'
    })

    const receipt = tryQueueOntoActiveWorker({
      error,
      db: {
        getDispatchContextById: vi.fn(() => ({
          id: 'ctx-active-1',
          task_id: 'task-44',
          run_id: 'run-1',
          status: 'dispatched'
        })) as never,
        insertMessage: insertMessage as never
      },
      runtime: { notifyMessageArrived },
      from: 'bot:clipping',
      spec: 'Continua el item 44 y revisa que preparo Instagram',
      taskTitle: 'Reporte Instagram item 44'
    })

    expect(receipt).toMatchObject({
      ok: true,
      state: 'queued',
      delivery: 'queued_on_active_worker',
      queuedOntoActiveWorker: true,
      dispatchId: 'ctx-active-1',
      taskId: 'task-44',
      messageId: 'msg-queued-1'
    })
    expect(insertMessage).toHaveBeenCalledWith(
      expect.objectContaining({
        from: 'bot:clipping',
        to: 'dispatch:ctx-active-1',
        subject: 'Reporte Instagram item 44',
        body: 'Continua el item 44 y revisa que preparo Instagram',
        runId: 'run-1'
      })
    )
    expect(notifyMessageArrived).toHaveBeenCalledWith('dispatch:ctx-active-1', 'status')
  })

  it('returns null when the error is not terminal_busy or the dispatch is not active', () => {
    const nonBusy = new OrchestrationError('invalid_argument', 'Bad arg')
    expect(
      tryQueueOntoActiveWorker({
        error: nonBusy,
        db: { getDispatchContextById: vi.fn(), insertMessage: vi.fn() } as never,
        runtime: {},
        spec: 'task'
      })
    ).toBeNull()

    const busySettled = new OrchestrationError('terminal_busy', 'busy', {
      dispatchId: 'ctx-old',
      taskId: 't-old'
    })
    expect(
      tryQueueOntoActiveWorker({
        error: busySettled,
        db: {
          getDispatchContextById: vi.fn(() => ({
            id: 'ctx-old',
            task_id: 't-old',
            run_id: 'run-1',
            status: 'completed'
          })),
          insertMessage: vi.fn()
        } as never,
        runtime: {},
        spec: 'task'
      })
    ).toBeNull()
  })

  it('returns null for remote starting dispatches not stored locally', () => {
    const remoteBusy = new OrchestrationError('terminal_busy', 'busy', {
      dispatchId: 'ctx-remote-1',
      taskId: 't-remote'
    })
    expect(
      tryQueueOntoActiveWorker({
        error: remoteBusy,
        db: { getDispatchContextById: vi.fn(() => undefined), insertMessage: vi.fn() } as never,
        runtime: {},
        spec: 'task'
      })
    ).toBeNull()
  })
})
