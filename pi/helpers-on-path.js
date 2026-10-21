// le-skills helpers for Pi: puts scripts/ on PATH so skills can call the
// helpers by name, as session-init.sh does for Claude Code. Pi's bash tool
// passes process.env to every command it runs.

import { realpathSync } from "node:fs";
import { delimiter, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

export default function () {
  let scripts;
  try {
    scripts = join(dirname(dirname(realpathSync(fileURLToPath(import.meta.url)))), "scripts");
  } catch {
    return;
  }
  const key = Object.keys(process.env).find((k) => k.toLowerCase() === "path") ?? "PATH";
  const dirs = (process.env[key] ?? "").split(delimiter).filter(Boolean);
  // /reload runs this again; keep one entry.
  if (!dirs.includes(scripts)) process.env[key] = [scripts, ...dirs].join(delimiter);
}
