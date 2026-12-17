import { LOCAL_EXECUTION_HOST_ID } from '../../shared/execution-host/execution-host'
import type { AgentSessionExecutionLocation } from '../../shared/agent-session/lifecycle/agent-session-record'
import { isWindowsProcessStartTimeAvailable } from '../windows/windows-process-table'

/** Local non-WSL only; JP AI HARNESS allows ACP agents (Antigravity, OpenCode, etc.) on Windows even without optional windows-security.node. */
export function supportsSupervisedProviderChildLocation(
  location: AgentSessionExecutionLocation,
  _hasWindowsProcessStartTimeProof: () => boolean = isWindowsProcessStartTimeAvailable
): boolean {
  return location.executionHostId === LOCAL_EXECUTION_HOST_ID && location.wslDistro === null
}
