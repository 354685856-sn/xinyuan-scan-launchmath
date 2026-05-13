#!/usr/bin/env node
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync } from "node:fs";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";

export const SERVER_VERSION = "0.1.0";
const PROTOCOL_VERSION = "2024-11-05";
const MAX_TAIL_LINES = 200;
const jobs = new Map();

function nowIso() {
  return new Date().toISOString();
}

function makeJobId(seed) {
  return `job_${createHash("sha256").update(`${Date.now()}:${Math.random()}:${seed}`).digest("hex").slice(0, 16)}`;
}

function normalizeCwd(cwd) {
  if (!cwd || typeof cwd !== "string") {
    throw new Error("cwd is required");
  }
  return path.resolve(cwd);
}

function ensureInside(base, candidate) {
  const relative = path.relative(base, candidate);
  return relative === "" || (!relative.startsWith("..") && !path.isAbsolute(relative));
}

function normalizePaths(cwd, values, field) {
  if (values === undefined) return [];
  if (!Array.isArray(values) || values.some((value) => typeof value !== "string")) {
    throw new Error(`${field} must be an array of strings`);
  }
  return values.map((value) => path.resolve(cwd, value));
}

function validateStartArgs(args) {
  if (!args || typeof args !== "object") {
    throw new Error("arguments object is required");
  }
  const cwd = normalizeCwd(args.cwd);
  if (!existsSync(cwd)) {
    throw new Error(`cwd does not exist: ${cwd}`);
  }
  if (!args.task || typeof args.task !== "string") {
    throw new Error("task is required");
  }
  const workerProfile = args.worker_profile ?? "implementation";
  const allowedProfiles = new Set(["implementation", "scoped_patch", "review", "debug_loop"]);
  if (!allowedProfiles.has(workerProfile)) {
    throw new Error("worker_profile must be implementation, scoped_patch, review, or debug_loop");
  }
  const allowedDirs = normalizePaths(cwd, args.allowed_dirs, "allowed_dirs");
  if (workerProfile === "scoped_patch" && allowedDirs.length === 0) {
    throw new Error("allowed_dirs is required when worker_profile is scoped_patch");
  }
  for (const dir of allowedDirs) {
    if (!ensureInside(cwd, dir)) {
      throw new Error(`allowed_dirs must stay inside cwd: ${dir}`);
    }
  }
  const forbiddenPaths = normalizePaths(cwd, args.forbidden_paths, "forbidden_paths");
  const checks = args.checks === undefined ? [] : args.checks;
  if (!Array.isArray(checks) || checks.some((check) => typeof check !== "string")) {
    throw new Error("checks must be an array of strings");
  }
  return {
    cwd,
    task: args.task,
    worker_profile: workerProfile,
    allowed_dirs: allowedDirs,
    forbidden_paths: forbiddenPaths,
    checks,
    claude_deepseek_bin: args.claude_deepseek_bin || process.env.CLAUDE_DEEPSEEK_BIN || "claude-deepseek",
    output_format: args.output_format || "stream-json",
    permission_mode: args.permission_mode || "default",
    model: args.model,
    timeout_ms: Number.isFinite(args.timeout_ms) ? Number(args.timeout_ms) : undefined,
    check_timeout_ms: Number.isFinite(args.check_timeout_ms) ? Number(args.check_timeout_ms) : 600000,
    env: args.env && typeof args.env === "object" ? args.env : {},
  };
}

function buildWorkerPrompt(config) {
  const profileText = {
    implementation: "Implement the requested code change directly in the workspace.",
    scoped_patch: "Implement the requested code change only within the allowed directories.",
    review: "Review the workspace and return concrete findings. Avoid file edits unless the user explicitly requested them.",
    debug_loop: "Reproduce, fix, and verify the bug with a focused debug loop.",
  }[config.worker_profile];
  const allowed = config.allowed_dirs.length
    ? config.allowed_dirs.map((dir) => `- ${path.relative(config.cwd, dir) || "."}`).join("\n")
    : "- full workspace, subject to Claude Code permissions";
  const forbidden = config.forbidden_paths.length
    ? config.forbidden_paths.map((item) => `- ${path.relative(config.cwd, item) || "."}`).join("\n")
    : "- none";
  const checks = config.checks.length ? config.checks.map((check) => `- ${check}`).join("\n") : "- none requested";
  return [
    "You are a bounded code worker launched by a Codex Desktop MCP server.",
    profileText,
    "",
    "Important execution rules:",
    "- You are not alone in this repository; preserve unrelated user changes.",
    "- Do not run destructive commands such as git reset --hard, git checkout --, or broad rm.",
    "- Do not bypass permissions unless the caller explicitly set that mode.",
    "- If a task requires long reasoning, keep working and report final status clearly.",
    "- Return a concise final summary with changed files and verification results.",
    "",
    "Allowed write scope:",
    allowed,
    "",
    "Forbidden paths:",
    forbidden,
    "",
    "Requested validation checks:",
    checks,
    "",
    "Task:",
    config.task,
  ].join("\n");
}

function buildClaudeArgs(config, prompt) {
  const args = ["-p", prompt, "--output-format", config.output_format];
  if (config.output_format === "stream-json") {
    args.push("--verbose", "--include-partial-messages");
  }
  if (config.permission_mode && config.permission_mode !== "bypassPermissions") {
    args.push("--permission-mode", config.permission_mode);
  }
  if (config.permission_mode === "bypassPermissions") {
    args.push("--permission-mode", "bypassPermissions");
  }
  if (config.model) {
    args.push("--model", config.model);
  }
  return args;
}

function ringPush(target, line) {
  target.push(line);
  while (target.length > MAX_TAIL_LINES) {
    target.shift();
  }
}

function summarizeJob(job, includeTail = false) {
  return {
    server_version: SERVER_VERSION,
    job_id: job.id,
    status: job.status,
    cwd: job.cwd,
    created_at: job.created_at,
    started_at: job.started_at,
    finished_at: job.finished_at,
    worker_profile: job.worker_profile,
    permission_mode: job.permission_mode,
    changed_files: job.changed_files,
    checks: job.checks,
    diff: job.diff,
    exit_code: job.exit_code,
    signal: job.signal,
    error: job.error,
    tail: includeTail ? job.tail : undefined,
  };
}

async function runCommand(command, args, options) {
  return new Promise((resolve) => {
    const useShell = args.length === 0;
    const child = spawn(command, args, {
      cwd: options.cwd,
      shell: useShell,
      env: { ...process.env, ...options.env },
      stdio: ["ignore", "pipe", "pipe"],
    });
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", (chunk) => {
      stdout += chunk.toString();
    });
    child.stderr.on("data", (chunk) => {
      stderr += chunk.toString();
    });
    child.on("error", (error) => {
      resolve({ code: 127, signal: null, stdout, stderr: `${stderr}${error.message}` });
    });
    const timer = options.timeout_ms
      ? setTimeout(() => {
          stderr += `\ncommand timed out after ${options.timeout_ms}ms`;
          child.kill("SIGTERM");
        }, options.timeout_ms)
      : undefined;
    child.on("close", (code, signal) => {
      if (timer) clearTimeout(timer);
      resolve({ code, signal, stdout, stderr });
    });
  });
}

async function collectGitResult(cwd, checks) {
  const changed = await runCommand("git", ["diff", "--name-only"], { cwd, env: {} });
  const status = await runCommand("git", ["status", "--porcelain"], { cwd, env: {} });
  const diff = await runCommand("git", ["diff", "--", "."], { cwd, env: {} });
  const files = new Set(changed.stdout.split(/\r?\n/).map((line) => line.trim()).filter(Boolean));
  for (const line of status.stdout.split(/\r?\n/)) {
    if (!line.trim()) continue;
    const file = line.slice(3).trim().split(" -> ").pop();
    if (file) files.add(file);
  }
  return {
    changed_files: [...files].sort(),
    diff: diff.stdout || diff.stderr,
    checks,
  };
}

async function runChecks(job) {
  const results = [];
  for (const command of job.requested_checks) {
    if (job.status === "canceling" || job.status === "canceled") break;
    const started = nowIso();
    const result = await runCommand(command, [], { cwd: job.cwd, env: {}, timeout_ms: job.check_timeout_ms });
    results.push({
      command,
      status: result.code === 0 ? "passed" : "failed",
      exit_code: result.code,
      signal: result.signal,
      started_at: started,
      finished_at: nowIso(),
      stdout_tail: result.stdout.split(/\r?\n/).slice(-40).join("\n"),
      stderr_tail: result.stderr.split(/\r?\n/).slice(-40).join("\n"),
    });
  }
  return results;
}

function startWorker(args) {
  const config = validateStartArgs(args);
  const id = makeJobId(config.task);
  const prompt = buildWorkerPrompt(config);
  const claudeArgs = buildClaudeArgs(config, prompt);
  const job = {
    id,
    status: "running",
    cwd: config.cwd,
    created_at: nowIso(),
    started_at: nowIso(),
    finished_at: undefined,
    worker_profile: config.worker_profile,
    permission_mode: config.permission_mode,
    requested_checks: config.checks,
    check_timeout_ms: config.check_timeout_ms,
    checks: [],
    changed_files: [],
    diff: "",
    exit_code: undefined,
    signal: undefined,
    error: undefined,
    tail: [],
    events: [],
    child: undefined,
    timeout: undefined,
  };
  jobs.set(id, job);
  const child = spawn(config.claude_deepseek_bin, claudeArgs, {
    cwd: config.cwd,
    shell: false,
    env: { ...process.env, ...config.env },
    stdio: ["ignore", "pipe", "pipe"],
  });
  job.child = child;
  const handleData = (stream, chunk) => {
    const text = chunk.toString();
    for (const line of text.split(/\r?\n/)) {
      if (!line) continue;
      ringPush(job.tail, `[${stream}] ${line}`);
      if (config.output_format === "stream-json") {
        try {
          job.events.push(JSON.parse(line));
          while (job.events.length > MAX_TAIL_LINES) job.events.shift();
        } catch {
          // Claude Code may emit non-JSON diagnostics on stderr.
        }
      }
    }
  };
  child.stdout.on("data", (chunk) => handleData("stdout", chunk));
  child.stderr.on("data", (chunk) => handleData("stderr", chunk));
  child.on("error", (error) => {
    job.error = error.message;
    ringPush(job.tail, `[error] ${error.message}`);
  });
  child.on("close", async (code, signal) => {
    job.exit_code = code;
    job.signal = signal;
    if (job.timeout) clearTimeout(job.timeout);
    let finalStatus;
    if (job.status === "canceling") {
      finalStatus = "canceled";
    } else if (code === 0) {
      job.status = "checking";
      job.checks = await runChecks(job);
      const failed = job.checks.some((check) => check.status !== "passed");
      finalStatus = failed ? "failed" : "succeeded";
    } else {
      finalStatus = "failed";
    }
    const gitResult = await collectGitResult(job.cwd, job.checks);
    job.changed_files = gitResult.changed_files;
    job.diff = gitResult.diff;
    job.status = finalStatus;
    job.finished_at = nowIso();
    job.child = undefined;
  });
  if (config.timeout_ms) {
    job.timeout = setTimeout(() => {
      if (job.child && job.status === "running") {
        job.status = "failed";
        job.error = `timeout_ms reached: ${config.timeout_ms}`;
        ringPush(job.tail, `[timeout] ${job.error}`);
        job.child.kill("SIGTERM");
      }
    }, config.timeout_ms);
  }
  return summarizeJob(job, true);
}

function getJob(jobId, includeTail = false) {
  const job = jobs.get(jobId);
  if (!job) throw new Error(`unknown job_id: ${jobId}`);
  return summarizeJob(job, includeTail);
}

async function waitJob(args) {
  const jobId = args?.job_id;
  const timeoutMs = Number.isFinite(args?.timeout_ms) ? Number(args.timeout_ms) : 30000;
  const intervalMs = Number.isFinite(args?.poll_interval_ms) ? Number(args.poll_interval_ms) : 1000;
  const deadline = Date.now() + Math.min(Math.max(timeoutMs, 100), 3600000);
  while (Date.now() < deadline) {
    const job = jobs.get(jobId);
    if (!job) throw new Error(`unknown job_id: ${jobId}`);
    if (!["running", "checking", "canceling"].includes(job.status)) {
      return summarizeJob(job, true);
    }
    await new Promise((resolve) => setTimeout(resolve, Math.min(intervalMs, deadline - Date.now())));
  }
  return summarizeJob(jobs.get(jobId), true);
}

function cancelJob(jobId) {
  const job = jobs.get(jobId);
  if (!job) throw new Error(`unknown job_id: ${jobId}`);
  if (job.child && ["running", "checking"].includes(job.status)) {
    job.status = "canceling";
    job.child.kill("SIGTERM");
  }
  return summarizeJob(job, true);
}

function textResult(value) {
  return {
    content: [{ type: "text", text: JSON.stringify(value, null, 2) }],
  };
}

const tools = [
  {
    name: "deepseek_start_implementation",
    description: "Start an async Claude Code worker through a DeepSeek-backed claude-deepseek command.",
    inputSchema: {
      type: "object",
      required: ["cwd", "task"],
      properties: {
        cwd: { type: "string" },
        task: { type: "string" },
        worker_profile: { type: "string", enum: ["implementation", "scoped_patch", "review", "debug_loop"] },
        allowed_dirs: { type: "array", items: { type: "string" } },
        forbidden_paths: { type: "array", items: { type: "string" } },
        checks: { type: "array", items: { type: "string" } },
        claude_deepseek_bin: { type: "string" },
        output_format: { type: "string", enum: ["stream-json", "json", "text"] },
        permission_mode: { type: "string" },
        model: { type: "string" },
        timeout_ms: { type: "number" },
        check_timeout_ms: { type: "number" },
        env: { type: "object" },
      },
    },
  },
  {
    name: "deepseek_get_job",
    description: "Get compact status and final result for a worker job.",
    inputSchema: {
      type: "object",
      required: ["job_id"],
      properties: {
        job_id: { type: "string" },
        include_tail: { type: "boolean" },
      },
    },
  },
  {
    name: "deepseek_tail_job",
    description: "Return recent stdout/stderr lines for a running or completed worker job.",
    inputSchema: {
      type: "object",
      required: ["job_id"],
      properties: {
        job_id: { type: "string" },
      },
    },
  },
  {
    name: "deepseek_wait_for_job",
    description: "Wait for a worker to finish for a bounded foreground window without killing long-running work.",
    inputSchema: {
      type: "object",
      required: ["job_id"],
      properties: {
        job_id: { type: "string" },
        timeout_ms: { type: "number" },
        poll_interval_ms: { type: "number" },
      },
    },
  },
  {
    name: "deepseek_cancel_job",
    description: "Request graceful cancellation of a worker job.",
    inputSchema: {
      type: "object",
      required: ["job_id"],
      properties: {
        job_id: { type: "string" },
      },
    },
  },
  {
    name: "deepseek_doctor",
    description: "Report server version and local command availability.",
    inputSchema: {
      type: "object",
      properties: {
        cwd: { type: "string" },
        claude_deepseek_bin: { type: "string" },
      },
    },
  },
];

async function doctor(args = {}) {
  const cwd = args.cwd ? normalizeCwd(args.cwd) : process.cwd();
  const bin = args.claude_deepseek_bin || process.env.CLAUDE_DEEPSEEK_BIN || "claude-deepseek";
  const node = await runCommand("node", ["--version"], { cwd, env: {} });
  const claude = await runCommand("claude", ["--version"], { cwd, env: {} });
  const deepseek = await runCommand(bin, ["--version"], { cwd, env: {} });
  const git = await runCommand("git", ["rev-parse", "--is-inside-work-tree"], { cwd, env: {} });
  return {
    server_version: SERVER_VERSION,
    cwd,
    node: { ok: node.code === 0, output: node.stdout.trim() || node.stderr.trim() },
    claude: { ok: claude.code === 0, output: claude.stdout.trim() || claude.stderr.trim() },
    claude_deepseek: { ok: deepseek.code === 0, command: bin, output: deepseek.stdout.trim() || deepseek.stderr.trim() },
    git_worktree: { ok: git.code === 0, output: git.stdout.trim() || git.stderr.trim() },
  };
}

async function callTool(name, args) {
  switch (name) {
    case "deepseek_start_implementation":
      return textResult(startWorker(args));
    case "deepseek_get_job":
      return textResult(getJob(args.job_id, Boolean(args.include_tail)));
    case "deepseek_tail_job":
      return textResult(getJob(args.job_id, true));
    case "deepseek_wait_for_job":
      return textResult(await waitJob(args));
    case "deepseek_cancel_job":
      return textResult(cancelJob(args.job_id));
    case "deepseek_doctor":
      return textResult(await doctor(args));
    default:
      throw new Error(`unknown tool: ${name}`);
  }
}

async function handleRequest(message) {
  if (message.method === "initialize") {
    return {
      jsonrpc: "2.0",
      id: message.id,
      result: {
        protocolVersion: PROTOCOL_VERSION,
        capabilities: { tools: {} },
        serverInfo: { name: "deepseek-code-worker-mcp", version: SERVER_VERSION },
      },
    };
  }
  if (message.method === "tools/list") {
    return { jsonrpc: "2.0", id: message.id, result: { tools } };
  }
  if (message.method === "tools/call") {
    const result = await callTool(message.params?.name, message.params?.arguments ?? {});
    return { jsonrpc: "2.0", id: message.id, result };
  }
  if (message.id === undefined) return undefined;
  throw new Error(`unsupported method: ${message.method}`);
}

function send(payload) {
  process.stdout.write(`${JSON.stringify(payload)}\n`);
}

export async function runServer(input = process.stdin) {
  const rl = readline.createInterface({ input });
  for await (const line of rl) {
    if (!line.trim()) continue;
    let message;
    try {
      message = JSON.parse(line);
      const response = await handleRequest(message);
      if (response) send(response);
    } catch (error) {
      send({
        jsonrpc: "2.0",
        id: message?.id ?? null,
        error: { code: -32000, message: error instanceof Error ? error.message : String(error) },
      });
    }
  }
}

if (fileURLToPath(import.meta.url) === process.argv[1]) {
  runServer().catch((error) => {
    console.error(error);
    process.exit(1);
  });
}

export async function createTempWorkspace() {
  const dir = await mkdtemp(path.join(tmpdir(), "deepseek-code-worker-"));
  return {
    dir,
    cleanup: () => rm(dir, { recursive: true, force: true }),
  };
}
