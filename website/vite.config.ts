import { defineConfig, type Plugin } from "vite";
import { fileURLToPath } from "node:url";
import trimKitCss from "./build/trim-kit-css.mjs";

const root = fileURLToPath(new URL(".", import.meta.url)).replace(/\/$/, "");

// SITE_BASE: the path the host serves the site under. SITE_URL: the production origin, for an absolute og:image,
// canonical link (unset keeps relative links). The bundle goes to static/ beside public/assets.
const siteUrl = (process.env.SITE_URL ?? "").replace(/\/?$/, "/");

function productionUrl(): Plugin {
  return {
    name: "production-url",
    transformIndexHtml(html, ctx) {
      if (siteUrl === "/" || !ctx.filename.endsWith("index.html")) return html;
      return html
        .replace('content="share.png"', `content="${siteUrl}share.png"`)
        .replace("</head>", `<link rel="canonical" href="${siteUrl}">\n</head>`);
    },

  };
}

// Preload the one Manrope file the first screen uses (latin, variable weight), so the hero's entrance, which waits up
// to 250 ms for the web fonts, starts sooner (perf.md: preload the regular and the display weight; here one file).
function preloadFont(): Plugin {
  return {
    name: "preload-font",
    enforce: "post",
    transformIndexHtml(html, ctx) {
      const file = Object.keys(ctx.bundle ?? {}).find((f) => /manrope-latin-wght-normal-[\w-]+\.woff2$/.test(f));
      if (!file || !ctx.filename.endsWith("index.html")) return html;
      return html.replace("</title>", `</title>\n<link rel="preload" href="${process.env.SITE_BASE ?? "/"}${file}" as="font" type="font/woff2" crossorigin>`);
    },
  };
}

export default defineConfig({
  base: process.env.SITE_BASE ?? "/",
  plugins: [productionUrl(), preloadFont()],
  // Kit CSS keeps only selectors the page can match (build/trim-kit-css.mjs); TRIM_LOG names a size log.
  css: { postcss: { plugins: [trimKitCss({ root, log: process.env.TRIM_LOG })] } },
  build: { outDir: "dist", emptyOutDir: true, assetsDir: "static", assetsInlineLimit: 0, rollupOptions: { input: { main: "index.html", notfound: "404.html" } } },
});
