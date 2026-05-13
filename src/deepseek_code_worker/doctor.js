#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { SERVER_VERSION } from "./server.js";

function run(command, args) {
  const result = spawnSync(command, args, { encoding: "utf8", shell: false });
  return {
    ok: result.status === 0,
    command: [command, ...args].join(" "),
    output: (result.stdout || result.stderr || result.error?.message || "").trim(),
  };
}

const claudeDeepseekBin = process.env.CLAUDE_DEEPSEEK_BIN || process.argv[2] || "claude-deepseek";
const report = {
  server_version: SERVER_VERSION,
  node: run("node", ["--version"]),
  git: run("git", ["--version"]),
  claude: run("claude", ["--version"]),
  claude_deepseek: run(claudeDeepseekBin, ["--version"]),
  notes: [
    "Codex Desktop should launch this server with stdio.",
    "Default permission_mode is default, not bypassPermissions.",
    "Use worker_profile=scoped_patch with allowed_dirs to restrict write scope.",
  ],
};

console.log(JSON.stringify(report, null, 2));
