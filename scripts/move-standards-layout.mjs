import { existsSync, mkdirSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const repositoryRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const manifestPath = resolve(
  repositoryRoot,
  "scripts/standards-layout-moves.json",
);
const [, , batchName, ...options] = process.argv;
const dryRun = options.includes("--dry-run");

if (!batchName || options.some((option) => option !== "--dry-run")) {
  console.error(
    "Usage: node scripts/move-standards-layout.mjs <batch> [--dry-run]",
  );
  process.exit(2);
}

const manifest = JSON.parse(readFileSync(manifestPath, "utf8"));
const moves = manifest[batchName];
if (!Array.isArray(moves) || moves.length === 0) {
  console.error(`Unknown or empty move batch: ${batchName}`);
  process.exit(2);
}

const sources = new Set();
const destinations = new Set();
for (const move of moves) {
  const source = resolve(repositoryRoot, move.source);
  const destination = resolve(repositoryRoot, move.destination);
  if (sources.has(source)) throw new Error(`Duplicate source: ${move.source}`);
  if (destinations.has(destination))
    throw new Error(`Duplicate destination: ${move.destination}`);
  if (!existsSync(source)) throw new Error(`Missing source: ${move.source}`);
  if (existsSync(destination))
    throw new Error(`Occupied destination: ${move.destination}`);
  sources.add(source);
  destinations.add(destination);
}

for (const move of moves) {
  console.log(
    `${dryRun ? "Would move" : "Moving"} ${move.source} -> ${move.destination}`,
  );
  if (dryRun) continue;
  mkdirSync(dirname(resolve(repositoryRoot, move.destination)), {
    recursive: true,
  });
  const result = spawnSync("git", ["mv", move.source, move.destination], {
    cwd: repositoryRoot,
    encoding: "utf8",
  });
  if (result.status !== 0) {
    if (result.stderr) console.error(result.stderr.trim());
    process.exit(result.status ?? 1);
  }
}
