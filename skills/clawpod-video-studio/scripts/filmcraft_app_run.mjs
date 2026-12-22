// Run a FilmCraft script through the installed app, for macOS where the app has no filmcraft-cli inside.
//   node filmcraft_app_run.mjs edit.jsonl
// Same input as `filmcraft-cli run`: one {"id","params"} per line, stops at the first line that fails.
import { spawn } from "node:child_process";
import { randomBytes } from "node:crypto";
import { readFileSync } from "node:fs";
import { connect, createServer } from "node:net";
import { dirname, resolve } from "node:path";
import { createInterface } from "node:readline";
import { setTimeout as sleep } from "node:timers/promises";

const app = process.env.FILMCRAFT_APP ?? "/Applications/FilmCraft.app/Contents/MacOS/FilmCraft";
const script = resolve(process.argv[2]);
const lines = readFileSync(script, "utf8").split("\n").filter((line) => line.trim() && !line.startsWith("#"));
const token = randomBytes(32).toString("hex");
const port = await new Promise((done) => {
  const probe = createServer().listen(0, "127.0.0.1", () => {
    const free = probe.address().port;
    probe.close(() => done(free));
  });
});

const child = spawn(
  app,
  ["--control", String(port), "--empty", "--no-recover", "--data-dir", resolve(dirname(script), "filmcraft-data")],
  { env: { ...process.env, FILMCRAFT_CONTROL_TOKEN: token }, stdio: "ignore" },
);
process.on("exit", () => child.kill());
child.on("error", (error) => {
  console.error(`FilmCraft did not start: ${error.message}`);
  process.exit(1);
});
child.on("exit", (code) => {
  console.error(`FilmCraft closed (exit ${code})`);
  process.exit(1);
});

let socket;
while (!socket) {
  await sleep(500);
  socket = await new Promise((done) => {
    const attempt = connect(port, "127.0.0.1", () => done(attempt)).once("error", () => done(undefined));
  });
}
const replies = createInterface({ input: socket })[Symbol.asyncIterator]();
const execute = async (command, params) => {
  for (;;) {
    const request = { id: command, token, method: "engine.execute", params: { command, params } };
    socket.write(`${JSON.stringify(request)}\n`);
    const reply = JSON.parse((await replies.next()).value);
    if (reply.ok || !JSON.stringify(reply).includes("still starting")) {
      return reply;
    }
    await sleep(500);
  }
};

for (const [index, line] of lines.entries()) {
  const { id, params = {} } = JSON.parse(line);
  const reply = await execute(id, params);
  if (reply.ok && reply.result?.poll) {
    // An export runs as a job, and the next line may need its file.
    let job;
    do {
      await sleep(500);
      job = (await execute("jobs.list", {})).result.find((entry) => entry.id === reply.result.job);
    } while (!job.finished);
    reply.result = job.result;
    reply.ok = !job.result?.error;
    reply.status = job.status;
  }
  console.log(JSON.stringify({ line: index + 1, ...reply }));
  if (!reply.ok) {
    process.exit(1);
  }
}
process.exit(0);
