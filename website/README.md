# website

Static site for this study (Vite and TypeScript). It shows the exact re-scoring of the released outputs and the Table 7 erratum, Table 1 under a tightness budget (AMENDMENT-3: per cell, the share of draws sound and within c times the true cost, and the crossover c*), the exploratory regret diagnostic (AMENDMENT-5 and AMENDMENT-6, with m and the signed margin per mode) and its delete-one influence table, the sealed held-out rule reported as a null, the second amendment's soundness and slack per benchmark, the checks (with the AMENDMENT-7 chain layout and draw-retention check) and the limits. The application compares one of the 14 two-mode cells and exports it with provenance (BayesWC: claims C48, C51, C62, C67, C78, C79; BayesPC: C63, C65).

- `npm ci`, then `SITE_URL=<production origin> npm run build` (SITE_URL makes og:image and the canonical link absolute; runs `build/project_data.py`, which projects `results/` and `claims.json` into `dist/data.json`, then `vite build`).
- `npm run check`: `build/check_projection.py` compares every shown field with `claims.json` and `results/`.
- `python3 tools/check_export.py <record.json>`: checks an exported cell record against the data hash, claims and cell values, and checks its counts and shares for internal consistency.
- `npm run preview`: local preview on 127.0.0.1.
- Kit CSS trim: `build/trim-kit-css.mjs` (a PostCSS step in `vite.config.ts`) drops kit selectors whose class names appear nowhere in `index.html`, `404.html`, `src/` or `public/assets/`; the files in `kit/` stay verbatim. Set `TRIM_LOG=<file>` to log the sizes.
- `SITE_BASE`: the base path the host serves the site under (default `./`).

Design notes: UI-SPEC.md, TASTE_REVIEW.md, UNSLOP_REVIEW.md. Verbatim kit files are listed in `../deployment/THIRD_PARTY_FILES.txt`.
