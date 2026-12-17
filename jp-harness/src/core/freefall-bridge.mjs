import path from 'node:path';
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';

const execFileAsync = promisify(execFile);

/**
 * Bridge from JP AI HARNESS to Freefall Windows Edition (`services/freefall-windows`).
 * Queries the local Freefall Windows HTTP bridge if running, or runs on-demand
 * Python/Win32 diagnostics via `uv run` so bots can inspect Windows screens & windows.
 */
export class FreefallWindowsBridge {
  constructor({ repoRoot, bridgeUrl = 'http://127.0.0.1:4849' }) {
    this.repoRoot = repoRoot;
    this.serviceDir = path.join(repoRoot, 'services', 'freefall-windows');
    this.bridgeUrl = bridgeUrl;
  }

  async getStatus() {
    try {
      const res = await fetch(`${this.bridgeUrl}/health`, { signal: AbortSignal.timeout(1500) });
      if (res.ok) {
        const data = await res.json();
        return { mode: 'live_http_bridge', url: this.bridgeUrl, ...data };
      }
    } catch {
      // Fall back to direct selftest via uv run
    }

    try {
      const { stdout } = await execFileAsync(
        'uv',
        ['run', '--no-project', 'python', '-m', 'freefall.win_bridge_api', '--selftest'],
        {
          cwd: this.serviceDir,
          env: { ...process.env, PYTHONPATH: path.join(this.serviceDir, 'src') },
          timeout: 8000,
        }
      );
      const parsed = JSON.parse(stdout.trim());
      return { mode: 'on_demand_win32', serviceDir: this.serviceDir, ...parsed };
    } catch (err) {
      return {
        ok: false,
        mode: 'offline',
        serviceDir: this.serviceDir,
        error: err.message,
      };
    }
  }

  async listWindows() {
    try {
      const res = await fetch(`${this.bridgeUrl}/windows`, { signal: AbortSignal.timeout(2000) });
      if (res.ok) return await res.json();
    } catch {
      // fallback via python one-liner
    }
    const { stdout } = await execFileAsync(
      'uv',
      [
        'run',
        '--no-project',
        'python',
        '-c',
        'import json; from freefall.win_bridge_api import list_visible_windows; print(json.dumps({"ok": True, "windows": list_visible_windows(20)}))',
      ],
      {
        cwd: this.serviceDir,
        env: { ...process.env, PYTHONPATH: path.join(this.serviceDir, 'src') },
        timeout: 8000,
      }
    );
    return JSON.parse(stdout.trim());
  }
}
