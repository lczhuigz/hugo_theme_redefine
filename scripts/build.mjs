import { spawnSync } from "child_process";
import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";
import esbuild from "esbuild";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const args = new Set(process.argv.slice(2));
const cssOnly = args.has("--css-only");
const jsOnly = args.has("--js-only");

function buildCSS() {
  const tailwind = path.join(
    root,
    "node_modules",
    ".bin",
    process.platform === "win32" ? "tailwindcss.cmd" : "tailwindcss",
  );
  const pluginSource = path.join(root, "styles", "plugins");
  const buildOutput = path.join(root, "static", "css", "build");
  const pluginOutput = path.join(buildOutput, "plugins");

  fs.rmSync(buildOutput, { force: true, recursive: true });
  fs.mkdirSync(buildOutput, { recursive: true });
  fs.cpSync(pluginSource, pluginOutput, { recursive: true });

  const result = spawnSync(
    tailwind,
    ["-i", "styles/theme.css", "-o", "static/css/build/theme.css", "--minify"],
    { cwd: root, stdio: "inherit", shell: process.platform === "win32" },
  );

  if (result.error) throw result.error;
  if (result.status !== 0) process.exit(result.status ?? 1);
  console.log("✓ Built static/css/build/theme.css and plugins");
}

async function buildJS() {
  const jsSource = path.join(root, "assets", "js");
  const jsOutput = path.join(root, "static", "js", "build");

  fs.mkdirSync(jsOutput, { recursive: true });

  await esbuild.build({
    bundle: true,
    chunkNames: "chunks/[name]-[hash]",
    entryPoints: [path.join(jsSource, "main.js")],
    entryNames: "[name]",
    format: "esm",
    logLevel: "info",
    minify: true,
    outdir: jsOutput,
    platform: "browser",
    sourcemap: true,
    splitting: true,
    target: "es2020",
  });

  // Copy runtime libs and standalone plugin scripts
  const libsSrc = path.join(jsSource, "libs");
  const libsDst = path.join(jsOutput, "libs");
  fs.rmSync(libsDst, { force: true, recursive: true });
  fs.cpSync(libsSrc, libsDst, { recursive: true });

  const pluginsDst = path.join(jsOutput, "plugins");
  fs.mkdirSync(pluginsDst, { recursive: true });
  fs.copyFileSync(
    path.join(jsSource, "plugins", "aplayer.js"),
    path.join(pluginsDst, "aplayer.js"),
  );
  // Ensure optional-chain on lrc button inside aplayer.js
  const aplayerPath = path.join(pluginsDst, "aplayer.js");
  const aplayerSrc = fs.readFileSync(aplayerPath, "utf8");
  fs.writeFileSync(
    aplayerPath,
    aplayerSrc.replace(
      'document.querySelector(".aplayer-icon-lrc").click();',
      'document.querySelector(".aplayer-icon-lrc")?.click();',
    ),
  );

  console.log("✓ Built static/js/build/main.js and libs");
}

async function run() {
  if (!jsOnly) buildCSS();
  if (!cssOnly) await buildJS();
}

run().catch((err) => {
  console.error("× Build failed:", err);
  process.exit(1);
});
