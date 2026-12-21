# UI design contract: Hybrid AARA reproduction study site

This is the contract for the page as built. The working history of earlier builds is kept out of the public files.

## Audience and job

A programming-languages researcher (first reader: one of the paper's authors) opens the link from a short email. In under a minute they should see the question, what the paper showed, how exactly the released outputs re-score, the appendix Table 7 erratum, and then our exploratory diagnostics, each named as exploratory. The page's single job: let them pick one of the 14 two-mode cells (7 benchmarks, BayesWC or BayesPC), inspect each mode's draws against a tightness budget, the regret of the calibrated quantile rule with its m and signed margin, and the delete-one fold, then export a record that the bundled checker accepts.

Primary action: "Compare the two modes". Category line for the taste gate: "Hybrid AARA reproduction study".

Because LOCAL_STATUS.json carries sensitive_finding true, the first screen leads with the question and the paper's own results (the Table 1 rails for QuickSort BayesWC, the match counts 51 of 51, 54 of 54 and 351 of 351, and the printed Table 9 gaps on a log rule). The erratum, the tightness contrast, the regret diagnostic and the influence table sit in the study sections, framed as differences in what is measured or in setup.

## Deal and direction

Kind tech (page type product). The taste deal: hero `triptych` (from `deal.mjs --type software --has ui`; the first deal, `photo`, needs a photograph and the study has none that is evidence), palette through `start.mjs brand` from the claimed registry accent, pairing `manrope` (Manrope with JetBrains Mono), moment `liquid-type` on the closing headline (pointer only, at rest under reduced motion and on touch), rhythm `dark-band`, buttons `solid`, mark `ring`, nav `nav-centre`, close `close-type`, footer `footer-columns`. No shader effect, scene or photograph: none of them is evidence from this study.

An earlier comparison of two first-screen directions (the taste deal against a concept drawn from the paper's object) kept the triptych; it holds the paper's three results beside the question on one screen at 1440.

## Token plan

| Token | Light | Dark | Use |
|---|---|---|---|
| Ground | `#e4e6e1` stone | `#1f2629` | page |
| Surface | `#d8dbd4` | `#2b3134` | cards and application boxes |
| Ink | `#1f2629` blue-charcoal | `#e4e6e1` | text, primary button in light |
| Muted | `#4c565a` | `#989d9b` | labels, axis text |
| Accent | `#bfb088` brass (registry, claimed) | `#bfb088` | dark-band and dark-mode actions, focus in dark, interval marks; light mode uses `#716136` for rules only |
| Sound | `#416c4a` mark, `#34563b` text | `#8cb794` | sound draws, the hybrid mode |
| Unsound | `#914841` mark, `#743934` text | `#e1938a` | unsound or unsafe reports |

Every pair is in `palette.json` and checked (27 of 27 pass; lowest text pair 4.79, lowest UI pair 3.46). `python3 $UI/resources/palette.py "#bfb088" --out design/tokens` wrote the scale and its contrast report. No violet, neon, cream with terracotta, or pure black.

Type: Manrope variable for everything (400 and 500, the kit's 600 only on the ring mark tile), JetBrains Mono variable for benchmark names, fold names and |R|. Both self-hosted through @fontsource (SIL OFL 1.1). Sizes in rem on the 1.25 scale (16, 20, 25, 31, 39, 48 at the default root). Body line height 1.6, headings 1.04 to 1.3.

Spacing: 8, 16, 24, 32, 48, 64 and 96 in page CSS; the kit's 4, 12 and 128 steps stay inside kit classes.

## Layout concept

The page reads the paper first and our work second, one idea per section, text left and its one visual right on the column-7 line; the dark band holds the regret diagnostic, the strongest visual of our half.

```
+---------------------------------------------------------------------------+
| ring Hybrid AARA study   Paper Reproduction Regret Influence Checks [Compare the two modes] |
+---------------------------------------------------------------------------+
| h1 + question + 2 buttons | [QuickSort Table 1 rails: 4.0% vs 96.0% sound]  |
|  (span-5)                 | [match: 51 of 51, 54 of 54, 351 of 351]        |
|                           | [printed Table 9 gaps 5.07 / 60.66 / 610.58]   |
+---------------------------------------------------------------------------+
| #paper          method steps, both soundness definitions | method diagram  |
| #reproduction   Table 1 bars | Table 9 row, Table 7 erratum, pinned copies  |
| #budget         QuickSort tightness, nominal ranges     | c* chart         |
| #regret (DARK)  lead definition first, then n = 1000, failure state, safety | regret lane |
| #influence      folds, sensitivity ranges, lead with QuickSelect dropped | fold lane |
| #rule, #slack   the sealed rule as a disclosed output; second-amendment slack |
| #compare        picker 7 x 2 | two mode boxes | ladder | fold line | export |
| #checks         validators and reruns, secondaries, limits, sources       |
| footer.closing  close-type headline, links, the two footer lines           |
+---------------------------------------------------------------------------+
```

Alignment: everything on the `.wrap` lines (80 and 1360 at 1440), every split on the 732 line, columns top-aligned, no centred blocks.

## Signature element

Marks on a rail read against a fixed line, drawn from the study's own data: the quantile track in the hero (draws ordered by leading coefficient, the sound part shaded, QuickSort data-driven 4.0% of 1596 against hybrid 96.0% of 1562), the regret lane in #regret (each rule's report against its own best sampled sound draw at 0), and the fold lane in #influence (each benchmark set's contrast, the conditional draws-only range filled inside the dashed sensitivity range, the leading-coefficient point as an open ring).

## Critique against the defaults and the five AI-default looks

- First idea: a big-number hero ("51 of 51" set huge). That is the default stat hero; replaced by three short rows inside one piece, each naming its table and denominator.
- First idea: lead the regret band with the coverage-at-n = 1000 contrast. It is a definition named after the counts were seen; the band now leads with the paper's leading-coefficient result (-1.18, inconclusive over the 7 benchmarks as units, sign undetermined with QuickSelect dropped), then the post hoc one, then the failure state and the safety count.
- First idea: a safety row saying both modes are safe on 6 of 7, so the difference is slack. The count is fixed by max-u calibration and m differs by mode; the row now says so and reports safe slack and unsafe shortfall separately, and the note prints m per mode.
- First idea: show the influence table as a 9-column HTML table. At 390 it would scroll sideways; the fold lane carries three numbers per row and the note holds the rest in words.
- Cream ground with a serif display and terracotta (look 1): replaced by stone, a sans display and brass on small marks only. Near-black with an acid accent (look 2): not used; light is the default and dark follows the system. Broadsheet hairline columns (look 3): one ruled list per section, rounded boxes elsewhere. Identical card rows (look 4): each section has a different visual. Mono labels on every number (look 5): mono only for code identifiers and |R|.
- Accessory removed: a hover tooltip on the fold lane; every value already prints beside its row.

## Copy

Voice: technical-dry; exact, not cold; sure, not loud. "We" for the work, the authors by surname. House words: posterior samples of bounds, sound, unsound, held-out, quantile, data-driven, hybrid, released-output replay, conditional draws-only range, sensitivity range, signed margin, coverage at n = 1000, leading coefficient. Every number comes from claims.json with its denominator, and every row names its definition. Ranges from block bootstraps are called nominal or conditional ranges; no Holm p is shown.

Buttons: "Compare the two modes", "See the Table 1 match", "Download this record", "Step through all 14", "Retry". Error: "The saved results did not load (HTTP 503). Check the connection and press Retry."

## States

Loading (`aria-busy` status line), error with its reason and Retry, success, storage denied and corrupt preferences (fall back to QuickSort BayesWC), a BayesPC cell (described only: no c*, regret, margin or fold line), 200% and 250% text, reduced motion (stepping hidden), hidden tab during stepping (pauses), dark scheme, keyboard only. Empty is not reachable (14 fixed cells). Each is exercised by the toolkit QA run.

## Redaction

No model-generated or scraped text is shown: every string is our own copy or a benchmark name from the paper, so no redaction note is needed.

## Final pass (12 Dec): chain layout and draw retention

- New row in #checks, "Chain layout and draw retention in 17 BayesWC cells", with the Lucide `layers` icon like the other rows: the summary line holds the two results a reader needs (4 chains stored interleaved, 90 of 90 earlier draws-only ranges kept by a bootstrap inside each chain; Table 1 divides by kept draws and 7 of 17 cells keep fewer than 1,600), and the note holds the layout rule, ZAlgorithm hybrid, split R-hat, per-chain fractions and the retention ranges (C84 to C91, C94).
- Retention is worded as a denominator of kept draws against configured draws, not as an error in Table 1, and sits under #checks, not on the first screen.
- "Reruns and validators" now covers 5 amendments (C92, C93); the #budget, #regret and Limits notes carry the chain-stratified ranges (C86, C88), the stored-order caveat on mixing (C24), the toolchain sentence (C21), the 6-of-14 resolution limit (C50) and the new not-yet-run list (C83). The old "400-block is a chain" wording is gone.
- No new visual, colour, type size or component: the row reuses the ruled-row pattern, so the system stays one.
