// le-skills terse-writing gate for Pi: runs scripts/terse-writing-gate.sh on
// each bash tool call. Pi blocks the call when a tool_call handler throws, so
// every failure here allows instead, matching the gate's contract.

import { spawn } from "node:child_process";
import { realpathSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const TIMEOUT_MS = Number(process.env.LE_TERSE_GATE_TIMEOUT_MS) || 30000;

// realpath: a symlinked copy still finds the package's scripts/.
let gate = null;
try {
  gate = join(dirname(dirname(realpathSync(fileURLToPath(import.meta.url)))), "scripts", "terse-writing-gate.sh");
} catch {}

function runGate(payload) {
  return new Promise((resolve) => {
    let out = "";
    // Own process group: a hung grandchild (vale) holds stdout open past bash's death.
    const child = spawn("bash", [gate], { stdio: ["pipe", "pipe", "ignore"], detached: true });
    const timer = setTimeout(() => {
      try {
        process.kill(-child.pid, "SIGKILL");
      } catch {}
      resolve("");
    }, TIMEOUT_MS);
    const done = (value) => {
      clearTimeout(timer);
      resolve(value);
    };
    child.on("error", () => done(""));
    child.stdin.on("error", () => {});
    child.stdout.on("data", (chunk) => (out += chunk));
    child.on("close", (code) => done(code === 0 ? out : ""));
    child.stdin.end(payload);
  });
}

export default function (pi) {
  pi.on("tool_call", async (event, ctx) => {
    // The gate judges only gh commands; skip the spawn for everything else.
    if (event.toolName !== "bash" || !gate || !/\bgh\s/.test(event.input?.command ?? "")) return undefined;
    try {
      const payload = JSON.stringify({
        tool_name: "Bash",
        tool_input: { command: event.input.command },
        cwd: ctx.cwd,
        session_id: ctx.sessionManager?.getSessionId?.(),
      });
      const out = await runGate(payload);
      if (!out.trim()) return undefined;
      const verdict = JSON.parse(out);
      if (verdict.systemMessage) ctx.ui?.notify?.(verdict.systemMessage, "warning");
      const hook = verdict.hookSpecificOutput;
      if (hook?.permissionDecision === "deny") return { block: true, reason: hook.permissionDecisionReason };
    } catch {}
    return undefined;
  });
}
