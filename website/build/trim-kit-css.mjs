// PostCSS plugin for the vendored kit stylesheets (kit/*.css only).
// Drops selectors whose class names never appear in the page sources, so the
// render-blocking bundle carries only rules the page can match. The kit files
// themselves stay as vendored. Rules are kept when in doubt: element and
// attribute selectors, escaped class names, :not() contents, and :is()/:where()/
// :has() groups with at least one live alternative.
import fs from "node:fs";
import path from "node:path";

function walk(dir, out) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out);
    else if (/\.(html|ts|js|mjs)$/.test(e.name)) out.push(p);
  }
  return out;
}

export function usedTokens(root) {
  const files = [path.join(root, "index.html"), path.join(root, "404.html")];
  walk(path.join(root, "src"), files);
  walk(path.join(root, "public", "assets"), files);
  const set = new Set();
  for (const f of files) {
    for (const m of fs.readFileSync(f, "utf8").matchAll(/[A-Za-z_][A-Za-z0-9_-]*/g)) set.add(m[0]);
  }
  return set;
}

// Split on commas at paren depth 0.
function splitTop(s) {
  const parts = [];
  let depth = 0, start = 0, quote = null;
  for (let i = 0; i < s.length; i++) {
    const c = s[i];
    if (quote) { if (c === "\\") i++; else if (c === quote) quote = null; continue; }
    if (c === '"' || c === "'") quote = c;
    else if (c === "(" || c === "[") depth++;
    else if (c === ")" || c === "]") depth--;
    else if (c === "," && depth === 0) { parts.push(s.slice(start, i)); start = i + 1; }
  }
  parts.push(s.slice(start));
  return parts;
}

// True when the selector could match something on the page.
function live(sel, used) {
  if (sel.includes("\\")) return true;
  let s = sel.replace(/\[[^\]]*\]/g, "[]");
  const fn = /:(not|is|where|has|matches)\(/;
  let m;
  while ((m = fn.exec(s))) {
    const open = m.index + m[0].length;
    let depth = 1, i = open;
    for (; i < s.length && depth; i++) {
      if (s[i] === "(") depth++;
      else if (s[i] === ")") depth--;
    }
    const inner = s.slice(open, i - 1);
    if (m[1] !== "not" && !splitTop(inner).some((alt) => live(alt, used))) return false;
    s = s.slice(0, m.index) + s.slice(i);
  }
  for (const c of s.matchAll(/[.#]([A-Za-z_-][A-Za-z0-9_-]*)/g)) {
    if (!used.has(c[1])) return false;
  }
  return true;
}

export default function trimKitCss({ root, log }) {
  const used = usedTokens(root);
  const kitDir = path.join(root, "kit") + path.sep;
  return {
    postcssPlugin: "trim-kit-css",
    Once(css) {
      const file = css.source?.input?.file ?? "";
      if (!file.startsWith(kitDir)) return;
      const before = css.toString().length;
      let dropped = 0;
      css.walkRules((rule) => {
        const parent = rule.parent;
        if (parent?.type === "atrule" && /keyframes$/i.test(parent.name)) return;
        const kept = splitTop(rule.selector).filter((s) => live(s.trim(), used));
        if (kept.length === 0) { rule.remove(); dropped++; }
        else if (kept.length < splitTop(rule.selector).length) rule.selector = kept.map((s) => s.trim()).join(",\n");
      });
      let again = true;
      while (again) {
        again = false;
        css.walkAtRules((at) => {
          if (at.nodes && at.nodes.length === 0) { at.remove(); again = true; }
        });
      }
      const after = css.toString().length;
      if (log) fs.appendFileSync(log, `${path.basename(file)}: ${before} -> ${after} bytes, ${dropped} rules dropped\n`);
    },
  };
}
