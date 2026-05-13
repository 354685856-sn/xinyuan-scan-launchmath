#!/usr/bin/env node
import { spawn, spawnSync } from "node:child_process";
import { once } from "node:events";
import { chmod, mkdtemp, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import readline from "node:readline";

const child = spawn("node", ["src/deepseek_code_worker/server.js"], {
  stdio: ["pipe", "pipe", "pipe"],
});
const rl = readline.createInterface({ input: child.stdout });
const errors = [];
const pending = new Map();
child.stderr.on("data", (chunk) => errors.push(chunk.toString()));
rl.on("line", (line) => {
  const message = JSON.parse(line);
  const waiter = pending.get(message.id);
  if (waiter) {
    pending.delete(message.id);
    waiter(message);
  }
});

let nextId = 1;
async function request(method, params) {
  const id = nextId++;
  child.stdin.write(`${JSON.stringify({ jsonrpc: "2.0", id, method, params })}\n`);
  const message = await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error("timed out waiting for server response")), 5000);
    pending.set(id, (value) => {
      clearTimeout(timer);
      resolve(value);
    });
  });
  if (message.error) throw new Error(message.error.message);
  return message.result;
}

const init = await request("initialize", {
  protocolVersion: "2024-11-05",
  capabilities: {},
  clientInfo: { name: "smoke", version: "0.1.0" },
});
if (init.serverInfo?.name !== "deepseek-code-worker-mcp") {
  throw new Error("unexpected server name");
}

const listed = await request("tools/list", {});
const names = new Set(listed.tools.map((tool) => tool.name));
for (const name of [
  "deepseek_start_implementation",
  "deepseek_get_job",
  "deepseek_tail_job",
  "deepseek_wait_for_job",
  "deepseek_cancel_job",
  "deepseek_doctor",
]) {
  if (!names.has(name)) throw new Error(`missing tool: ${name}`);
}

const doctor = await request("tools/call", {
  name: "deepseek_doctor",
  arguments: { cwd: process.cwd(), claude_deepseek_bin: "claude-deepseek" },
});
const parsed = JSON.parse(doctor.content[0].text);
if (!parsed.server_version) throw new Error("doctor missing server_version");

const tmp = await mkdtemp(path.join(tmpdir(), "deepseek-worker-smoke-"));
try {
  await writeFile(path.join(tmp, "README.md"), "before\n");
  spawnSync("git", ["init"], { cwd: tmp, stdio: "ignore" });
  spawnSync("git", ["add", "README.md"], { cwd: tmp, stdio: "ignore" });
  const fakeBin = path.join(tmp, "claude-deepseek");
  await writeFile(
    fakeBin,
    [
      "#!/usr/bin/env node",
      "const { appendFileSync } = require('node:fs');",
      "appendFileSync('README.md', 'after\\n');",
      "console.log(JSON.stringify({ type: 'result', result: 'ok' }));",
    ].join("\n"),
  );
  await chmod(fakeBin, 0o755);
  const started = await request("tools/call", {
    name: "deepseek_start_implementation",
    arguments: {
      cwd: tmp,
      task: "append text",
      claude_deepseek_bin: fakeBin,
      checks: ["node --version"],
    },
  });
  const startedJob = JSON.parse(started.content[0].text);
  const waited = await request("tools/call", {
    name: "deepseek_wait_for_job",
    arguments: { job_id: startedJob.job_id, timeout_ms: 10000, poll_interval_ms: 100 },
  });
  const waitedJob = JSON.parse(waited.content[0].text);
  if (waitedJob.status !== "succeeded") throw new Error(`job did not succeed: ${waitedJob.status}`);
  if (!waitedJob.changed_files.includes("README.md")) {
    throw new Error(`changed_files missing README.md: ${JSON.stringify(waitedJob)}`);
  }
  if (!waitedJob.diff.includes("after")) {
    throw new Error(`diff missing fake worker change: ${JSON.stringify(waitedJob)}`);
  }
  if (waitedJob.checks[0]?.status !== "passed") throw new Error("check did not pass");
} finally {
  await rm(tmp, { recursive: true, force: true });
}

child.kill("SIGTERM");
await once(child, "close");
if (errors.join("").trim()) {
  console.error(errors.join(""));
}
console.log("smoke ok");
