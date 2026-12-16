#!/usr/bin/env node
// Fetch one file from bmad-code-org/BMAD-METHOD at a pinned commit, for a gate that needs a
// BMad core tool (validate_manifests.py) without this package bundling it. Prints the cached
// file's absolute path on stdout.
//
// Usage: node scripts/fetch-bmad-tool.mjs <pin> <path>
//   <pin>   a full 40-hex commit SHA (a branch or tag can move under us; a commit cannot)
//   <path>  the file's path inside BMAD-METHOD, e.g. skills/core-tools/bmad/scripts/setup.py
//
// Every file is verified against a SHA-256 recorded below in KNOWN_TOOLS, so a tampered or
// corrupted fetch fails instead of running. A (pin, path) with no recorded hash is refused before
// any network call: adding a file, or moving the pin, means fetching it once by hand, reading it,
// and recording its hash here in the same diff that starts using it.
//
// The cache sits OUTSIDE the repository — `$BMAD_TOOL_CACHE`, else `$XDG_CACHE_HOME/l3io-bmad-tools`,
// else `~/.cache/l3io-bmad-tools` — at `<cache>/<pin>/<path>`, so files fetched from one
// directory land beside each other (validate_manifests.py loads setup.py, knowledge.py and their
// own imports from its own directory). A cached copy is re-verified on every use and re-fetched if it no longer
// matches. Nothing fetched is ever written under this repository, so nothing fetched can be
// committed or shipped.
//
// Exit: 0 success, 1 fetch or verification failure, 2 usage or a refused (pin, path).
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";
import { writeAllSync } from "./write-all-sync.mjs";

// The BMAD-METHOD commit this package's v7 work is pinned to: v7.2.1 (2026-12-06). It moved here
// from the preview pin e435a22 (docs/superpowers/plans/2026-12-16-v7.2.1-alignment.md, task A).
export const PIN = "5b9138e610fb5f9d16e302b4be3f5f031f440864";

const SCRIPTS = "skills/core-tools/bmad/scripts";
export const KNOWN_TOOLS = {
  [PIN]: {
    // validate_manifests.py and every file it loads from its own directory: setup.py and
    // knowledge.py by path, frontmatter.py by import; setup.py and knowledge.py import
    // bmod_utils.py, knowledge.py list_templates.py, and list_templates.py config_utils.py.
    [`${SCRIPTS}/validate_manifests.py`]: "115ad1e3e3e9cadb27c4d564486a0bee2e73ddbfffc01837faf83d5c8cfc1a36",
    [`${SCRIPTS}/setup.py`]: "953014be3a5b20809e40345c0d99fa94e401913e8a47709fefc7fb940d7dac1b",
    [`${SCRIPTS}/knowledge.py`]: "6cca3bfbdf3dd37979adc67ecd52cb210599d595af0518d2d88a7f5b4bbdf7c7",
    [`${SCRIPTS}/list_templates.py`]: "046622eac111b89d40159ee236b3eb71060a6de0761106764c3bc2ed947cbc92",
    [`${SCRIPTS}/bmod_utils.py`]: "14401267ef21545eac124764ca3ef85bfa5ea6dfedb656710639e7acfa270e67",
    [`${SCRIPTS}/frontmatter.py`]: "8fde5bcdae46eb172a06face521b23b8cc883db1a56e71533efa5572154620ec",
    // v7's own customization merge and render-time type check, which the lens suite
    // (tests/l3io-doctor/test-lenses.py) runs over a wired project to prove R6.
    [`${SCRIPTS}/config_utils.py`]: "2b3509a3e0875be146a5b2791a4eee30919abe2bf11856f2556aba2d84cdbbed",
    [`${SCRIPTS}/render_skill.py`]: "802b9f8f4ebce0e80b2b51ffe2bdda7a4d36d40dbfa7a5d847571647518bd7db",
    // The host skills' shipped customization defaults, which check:bmod judges every
    // wire-in entry against (a key a host does not declare halts its every render).
    "skills/method/bmad-agent-po/customize.toml": "e887cbe7e32fee20bade8e2435767c3520008d8653c935aca82ba8b1e40e9960",
    "skills/method/bmad-build/customize.toml": "40701a57cfa896a4573f23639c5426fda681b54d203be83c6f93970ac1d46740",
    "skills/method/bmad-build-auto/customize.toml": "d6ef8502d369d60d18c0bf87b25e4ef5f586eb803bdb335208920c4096b0cc13",
    "skills/method/bmad-retrospective/customize.toml": "4e954664043e193f874f3e8bd090afd65a2d221668c827efbbb9acaab4683f92",
    "skills/core-tools/bmad-review/customize.toml": "36666ad3517e89177bdafbca7c50b3acf9e6e6d720885e3309e605e7c7b9a21b",
    "skills/method/bmad-code-review/customize.toml": "3ec8552dfbedb251ec2e3079add2fa2d1a39fb4eb1cf693443582563f6aafadc",
    // The architecture hosts after bmad-architecture's retirement (method retired.toml):
    // facilitate carries finalize_reviewers/external_sources/doc_standards, Winston persistent_facts.
    "skills/core-tools/bmad-facilitate/customize.toml": "acd34eced894cac89b037ede29ff180a814747b02aad00cce7d9546d39741ac1",
    "skills/method/bmad-agent-architect/customize.toml": "423c7072de6f09b1c2c9a4591cfac6b9fa11463a1adc6e765a965c8a2e78b41d",
    // method's document templates the l3io-arch facilitate entries are scoped by (D1): the
    // architecture templates they name, and three they must leave alone (PRD, UX, brief).
    // tests/l3io-doctor/test-lenses.py reads each one's `template:` id and `agents:`.
    "skills/method/bmod-method/doc-templates/template-arch-spine.md": "618b1004f48dd4b48cfd84bc0baca21896c6b45e74613c53071921707e5269c3",
    "skills/method/bmod-method/doc-templates/template-arch-epic.md": "66efdee99c83be7cfd52f49272796c39b3d37f7de3341be3d99f32afee0b5744",
    "skills/method/bmod-method/doc-templates/template-arch-enterprise.md": "15d914f0e98edbf24c838ac37cbe86248c75114132d045463485ba1026f8b195",
    "skills/method/bmod-method/doc-templates/template-solution-design.md": "5f075dbb1de05066e53c93cc235e1f5195dce30dd3b05cf07356290d2b3b54c8",
    "skills/method/bmod-method/doc-templates/template-api-design.md": "9c079a07e335599721fff937dc47a2f500e85f20f080f9ffa5c378f816a5a909",
    "skills/method/bmod-method/doc-templates/template-tech-evaluation.md": "3bb352e116fd4cb8a5d69c3d5c618137e4c32ee86887ede4bdc630739209fe5e",
    "skills/method/bmod-method/doc-templates/template-migration-plan.md": "e6f69ff99ca64a284061769426ee4dc0c9d6cef08038567782bf863d658e4cc9",
    "skills/method/bmod-method/doc-templates/template-production-readiness.md": "22926be65eb8fdfe8ccb18daee6e66e86cd4ccb953c7213bbc94bd98db7b0a29",
    "skills/method/bmod-method/doc-templates/template-decision-record.md": "12821310242ca0d36b04880679477d3d0633df9547b8c16e53acbbc3131fbd2b",
    "skills/method/bmod-method/doc-templates/template-prd.md": "f1378b02ce143693e4c00267565cdd9510954efd6e60523e9116ee56539295f7",
    "skills/method/bmod-method/doc-templates/template-ux-epic.md": "efc39acff3d13987b632cd2fc0fb27afb4a5783cb7147ce4145fbe31e7bdacac",
    "skills/method/bmod-method/doc-templates/template-brief.md": "83629ca753557d784e5fee078c5ef468857a4f96089cd841d7ccc728943e7d8a",
    // method's own v6 -> v7 migration, which l3io-pm's migration-1 must follow: the engine
    // suite lists both through knowledge.py to show the order `bmad migrate` offers them in.
    "skills/method/bmod-method/migration-1.toml": "14aa75b4e4f720ee67882f2719b6b0df4e3522f6dbec0d8fba23cafa783ff6ce",
  },
};

const RAW_BASE = "https://raw.githubusercontent.com/bmad-code-org/BMAD-METHOD";

export function defaultCacheDir(env = process.env) {
  if (env.BMAD_TOOL_CACHE) return path.resolve(env.BMAD_TOOL_CACHE);
  const base = env.XDG_CACHE_HOME || path.join(os.homedir(), ".cache");
  return path.join(base, "l3io-bmad-tools");
}

class Refusal extends Error {}

const sha256 = (buf) => createHash("sha256").update(buf).digest("hex");

export async function fetchBmadTool(pin, rel, {
  cacheDir = defaultCacheDir(),
  known = KNOWN_TOOLS,
  fetchImpl = globalThis.fetch,
} = {}) {
  if (!/^[0-9a-f]{40}$/.test(pin ?? "")) {
    throw new Refusal(`refusing pin '${pin}': a full 40-hex commit SHA is required, never a branch or tag`);
  }
  const posix = path.posix.normalize(rel ?? "");
  if (!rel || path.posix.isAbsolute(rel) || posix.startsWith("..") || posix !== rel) {
    throw new Refusal(`refusing path '${rel}': it must be a normalised path inside BMAD-METHOD`);
  }
  const want = known[pin]?.[rel];
  if (!want) {
    throw new Refusal(`no SHA-256 recorded for ${rel} at ${pin} in scripts/fetch-bmad-tool.mjs ` +
      `(KNOWN_TOOLS) — read the file at that commit and record its hash before using it`);
  }

  const dest = path.join(cacheDir, pin, ...rel.split("/"));
  if (fs.existsSync(dest) && sha256(fs.readFileSync(dest)) === want) return dest;

  const url = `${RAW_BASE}/${pin}/${rel}`;
  const res = await fetchImpl(url);
  if (!res.ok) throw new Error(`fetching ${url}: HTTP ${res.status}`);
  const body = Buffer.from(await res.arrayBuffer());
  const got = sha256(body);
  if (got !== want) {
    throw new Error(`SHA-256 mismatch for ${url}: expected ${want}, got ${got} — not cached, not run`);
  }
  // Write beside the destination and rename, so an interrupted run never leaves a partial file
  // where a later run would find it.
  fs.mkdirSync(path.dirname(dest), { recursive: true });
  const tmp = `${dest}.${process.pid}.tmp`;
  fs.writeFileSync(tmp, body);
  fs.renameSync(tmp, dest);
  return dest;
}

async function main(argv) {
  const [pin, rel] = argv;
  if (!pin || !rel) {
    writeAllSync(2, "usage: fetch-bmad-tool.mjs <pin> <path>\n");
    return 2;
  }
  try {
    const out = await fetchBmadTool(pin, rel);
    writeAllSync(1, `${out}\n`);
    return 0;
  } catch (e) {
    writeAllSync(2, `fetch-bmad-tool: ${e.message}\n`);
    return e instanceof Refusal ? 2 : 1;
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  process.exitCode = await main(process.argv.slice(2));
}
