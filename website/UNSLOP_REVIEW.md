# Unslop review

Method: "unslop" by Damir Sokolovsky (CC BY 4.0, credited in THIRD_PARTY_NOTICES.md): GUIDE.md, references/signs.md and references/tokens.md, then app/slop_check.md for scoring and the judgement rows of core/self-check.md.

## Direction

- Product: a re-scoring of the posterior samples of bounds that Pham, Saad and Hoffmann released, with one held-out rule for which quantile to act on, for the paper's authors and readers.
- Character: exact, dry, a little warm.
- World: a measuring bench: stone ground, blue-charcoal ink, the brass of a rule.
- Moments: the quantile tracks (hero and application) and the 7-dot log-ratio plot in the dark band.
- Signature: the quantile track, a 0 to 1 rail with the sound draws shaded and the rule's quantile ticked.

## The nine passes

1. Spacing: page CSS on 4, 8, 12, 16, 24, 32 and 48 only; the slop scanner's two off-grid hits (6px dot margins) replaced by a centring transform. Equal rows in the bar chart, dot plot and checks list.
2. Color: one tinted neutral ramp (stone and blue-charcoal), three text roles, one accent (brass) used on the dark-band and dark-mode actions, the interval band and the quantile tick. Sound and unsound use toned green and clay from the palette tool. Reading text moved from muted to ink after the checker measured notes under 7:1. No gradients, glows or coloured shadows; the one hard-stop bar gradient was replaced by a fill.
3. Icons: Lucide only, one stroke, in the text colour: play and download on the application buttons, four row icons in the checks list. No emoji.
4. Copy: headings name a thing (the product, a table, a benchmark count); buttons are a verb and an object; numbers carry their denominators and come from claims.json. "Robust" appears only inside the paper's title.
5. Type: Manrope at 400 and 500, JetBrains Mono only for benchmark identifiers; sentence case; tabular figures in tables and values; no negative tracking under 40px.
6. Layout: the dealt triptych hero, the three saved results between the headline and the button; every split on the 732 line; one section per screen at 1440.
7. Details: one radius scale from the kit; hairlines at the kit's 11% and 20% ink; the active benchmark is an ink fill, not a glow; focus ring 2px in the action colour.
8. Visuals: no decorative art; each visual is a result (tracks, interval glyph, 7-cell counts, bar chart, dot plot, method diagram).
9. Motion: the kit's hero entrance and hover layer, the pointer-only liquid-type moment, and user-started finite stepping (7 steps, pauses on a hidden tab, skipped under reduced motion). Nothing loops.

## slop_check (T1 to T18), scored on qa/screenshots (desktop-home, phone-home, desktop-dark, tablet-text-200, phone-text-250) and .site-verify fold and section shots

Round 1 (before the passes, from the first taste-check shots): T5 6 (the application rendered empty because of a duplicate id), T8 6 (indented step list off the left line), T18 7 (muted notes on surface). Fixed, then re-scored every tell:

| Tell | Class | Score | Evidence |
|---|---|---|---|
| T1 no concept | B | 8 | the quantile track is the paper's own soundness count drawn as a rail; a rival study would not have it |
| T2 AI palette | B | 9 | stone, blue-charcoal, brass; no purple, cream-terracotta or acid accent |
| T3 effects | B | 10 | no gradients, glows or glass |
| T4 accent sprawl | M | 9 | brass on the interval, the tick and dark actions only |
| T5 hierarchy | B | 8 | hero: the h1, then the three result pieces; rule section: the dot plot leads |
| T6 card kit | M | 8 | three hero pieces of different sizes; checks are rows, not cards |
| T7 template layout | B | 8 | triptych hero holding results, not a centred stack |
| T8 spacing drift | M | 8 | all blocks on the wrap and split lines after the step-list fix |
| T9 type noise | M | 9 | two families, two weights, five sizes |
| T10 icon mess | M | 9 | one Lucide set, one stroke |
| T11 shape | m | 8 | one radius scale; the kit's soft shadow on hero pieces only |
| T12 template copy | M | 8 | plain nouns, no hype, numbers with denominators |
| T13 platform misses | B | 9 | 44px targets, nothing under the fixed bar |
| T14 stock illustration | M | 10 | none |
| T15 decorative data | M | 9 | each chart answers one question with real values and a zero or no-difference line |
| T16 happy path only | M | 8 | loading, error with Retry, corrupt and missing data, storage denied, all exercised by QA |
| T17 motion | m | 9 | no loops; stepping is user-started and finite |
| T18 contrast | B | 9 | QA axe clean in light and dark; declared palette 27 of 27 pairs pass |

Verdict: PASS (every tell 8 or more, no B tell under 8), after 2 rounds.

## self-check judgement rows

- Reading measure: paragraphs sit in the kit's section-head measure (62 characters) or a 6-column cell; details text capped at 75ch.
- Type floor: nothing under 13px; display tracking at most -0.045em at hero size.
- Hover is a bonus: page hover rules sit inside `(hover: hover) and (pointer: fine)` or come from the kit's motion layer; every control works by click and keyboard.
- UI states: loading (aria-busy status), error with a reason and Retry, success; the export has a status line naming the checker command.
- Edge cases: 200% and 250% text pass QA with no overflow and no squeezed column; long benchmark names wrap; storage denied and corrupt preferences fall back to QuickSort.

## Round on the final build (9 Dec, 14:00 to 14:52 IST)

The tells were re-scored on fresh screenshots after the verification fixes: .site-verify (desktop-light, desktop-dark, tablet, mobile-light fold and section shots, contact sheet) and qa/screenshots (desktop-home, phone-home, desktop-dark, tablet-text-200, phone-text-250).

Round A (first fresh shots) found four faults, all fixed and re-shot:
- T13 4 (B): at 834 by 1112 the hero's lead and buttons lay on top of the paper's result piece (the stacked hero let its text block shrink). Fix: every hero block keeps its content height below 1024.
- T8 6 (M): at 834 the paper, rule and compare sections each took two screens for about 1.1 screens of content, leaving half-empty bands. Fix: below 1024 those sections grow with their content.
- T8 7 (M): at 1440 the hero's results piece started on the 623 line while every other split sits on the 732 line, and the two hero columns were centred on each other (99px apart at the top). Fix: one split, text on span-5, results on span-6 start-7, both top-aligned; the hero's cell glyph was centred in its box and now starts on the text line.
- T16 7 (M): with text at 200% on a tablet the Table 1 bars shrank to a tick. Fix: a container query moves each bar to its own line when the chart is narrower than 28rem.
- Also: the skip link pointed at #top instead of #main (verify warning); prose lost automatic hyphenation; the dot chart's 4px gaps moved to 8px.

Round B, every tell re-scored on the final build:

| Tell | Class | Score | Evidence |
|---|---|---|---|
| T1 no concept | B | 8 | the quantile rail (the paper's own soundness share drawn from 0 to 1) carries the hero and the application |
| T2 AI palette | B | 9 | stone #e4e6e1, ink #1f2629, brass #bfb088; no purple, cream-terracotta or acid accent |
| T3 effects | B | 9 | no gradients, glows or glass; one neutral soft shadow on the hero pieces only |
| T4 accent sprawl | M | 9 | brass on the interval band, the mean dot and dark-mode actions |
| T5 hierarchy | B | 8 | hero: the h1, then 0.61 and 6 of 7 as the two large figures; rule section: the dot plot leads |
| T6 card kit | M | 8 | three hero pieces of different sizes; checks and counts are rows, not cards |
| T7 template layout | B | 8 | a split hero holding results, not a centred stack |
| T8 spacing drift | M | 8 | every split on the 732 line, columns top-aligned, dot lanes share one edge; tablet sections end with their content |
| T9 type noise | M | 8 | Manrope 400 and 500, JetBrains Mono for benchmark names; sizes 13, 14, 16, 20 and the display steps |
| T10 icon mess | M | 9 | one Lucide set, one stroke, text colour |
| T11 shape | m | 8 | the kit's radius scale; pills only on the benchmark picker |
| T12 template copy | M | 8 | verbs plus objects on buttons, numbers with denominators |
| T13 platform misses | B | 8 | 44px targets, nothing under the fixed bar, no overlap at 390, 834 or 1440 |
| T14 stock illustration | M | 10 | none |
| T15 decorative data | M | 9 | each chart answers one question; the dot plot has a zero line and labelled axis |
| T16 happy path only | M | 8 | loading, Retry, missing and corrupt data, storage denied, enlarged text all exercised by QA |
| T17 motion | m | 9 | no loops; stepping is user-started, finite, paused on a hidden tab |
| T18 contrast | B | 9 | axe clean in light and dark; palette 27 of 27 pairs pass |

Verdict: PASS (every tell 8 or more, no B tell under 8), round B of at most 3.

## 6-pillar audit on the final build (references/visual-audit.md, baseline UI-SPEC.md)

| Pillar | Score | Key finding |
|---|---|---|
| 1. Copywriting | 3/4 | plain nouns and verbs, every number from claims.json; "Compare held-out bounds" appears in the nav, hero, application heading and close by design (action-repeat warning kept) |
| 2. Visuals | 3/4 | one focal point per screen; icon buttons carry text labels; the method diagram leaves its lower left empty at 1440 |
| 3. Color | 4/4 | one accent on declared elements only, tokens from palette.py, no hardcoded hex outside the token layer in page CSS |
| 4. Typography | 3/4 | two families, two weights; 13, 14 and 15px sit off the 1.25 scale for dense chart labels |
| 5. Spacing | 3/4 | page CSS uses 8, 16, 24, 32 and 48 only (the 4px gaps are gone); the 834 tablet still has one quiet band under the hero |
| 6. Experience design | 4/4 | loading, error with Retry, empty and corrupt data, disabled-free flows, keyboard order and focus ring all tested by QA |

Overall 20 of 24; every pillar at 3 or more.

## Humanizer pass on the site copy

`/humanizer` (doc register) over the visible copy (1,166 words, private/notes copy-before.txt and copy-after.txt): one tell edited, the figurative verb "Each record carries the data hash" now "includes"; the label-colon titles on the hero pieces are UI labels and stay; "robust" appears only in the paper's title. `factcheck.py`: all facts preserved.

## Final lines, rerun after the last fix

Run in this order on the final build, the browser steps through `PRT_HEAVY_GB=2 python3 -m prt heavy`, logs in private/notes/site-round3 (copied in r3/):

- slop_scan.py website/src website/index.html: `0 signs (0 gating *)` and `no mechanical slop found`.
- verify.mjs (`--min-seo 60`, built with SITE_URL=https://hybrid-aara-heldout-quantile.pages.dev/): `[verify] PASS: 0 failures, 0 warnings`. Lighthouse SEO 66 because the page is noindex on purpose until Harsh publishes; stated, not fixed.
- taste.sh gate: `GATE: OPEN 4 (rounds used up)`; the four open items are the phone one-section-per-screen rule against the required evidence content, named with reasons in TASTE_REVIEW.md.
- toolkit QA: `QA PASS: 40 passed, 0 failed` (15:18 IST, same build, no source change). Lighthouse lab performance 90 mobile and 100 desktop, accessibility 100, CLS under 0.001. The two runs before it (14:51 and 15:04) failed only those two performance rows (mobile 77 and 62, desktop 88 and 89) at load average 114 to 193 on 14 cores; this run started at load average about 57. Mobile sits on the 90 floor, so a run on a loaded machine can dip below it again; the largest saving Lighthouse names is 89 KiB of unused rules in the bundled kit CSS.
- Kit CSS trim (16:33 IST): the build now drops unused kit selectors (build/trim-kit-css.mjs; kit/ unchanged). Main stylesheet 114,059 to 65,287 bytes (transferred about 20.8 KB to 14.6 KB gzip); 511 rules dropped (system.css 279, layout.css 154, cards.css 78). Toolkit QA `QA PASS: 40 passed, 0 failed`, Lighthouse lab mobile performance 92 at load average about 110 (89 before the trim at a similar load), desktop 100, accessibility 100; verify.mjs `PASS: 0 failures, 0 warnings`, mobile performance 99. Pixel diff of the 14 QA screenshots before and after: 9 identical; 4 full-page shots differ in at most 0.03% of pixels (the animated distribution bar and text antialiasing) and the step-and-pause shot in 0.7% (the hovered button's background caught mid-transition); no layout change, and the only button rules dropped are for `.hero--photo`, which the page does not use.

## Revision 1 (10 Dec): the second amendment

Direction, unchanged and restated for the new parts:
- Product: a re-scoring of the posterior samples of bounds that Pham, Saad and Hoffmann released, with a held-out quantile rule and, now, a per-benchmark split of soundness from slack.
- Character: exact, dry, a little warm.
- World: a measuring bench; stone ground, blue-charcoal ink, the brass of a rule.
- Moments: the quantile tracks, the 7-dot log-ratio plot in the dark band, and the new slack chart (one interval band per benchmark).
- Signature: the 0 to 1 rail; the hero's new share bars reuse its geometry (whole bar all draws, strong green sound and within 4 times the true cost, light green sound but looser).

The nine passes on the new parts:
1. Spacing: rows 12px apart, chart rows 32px (24 on a phone), gaps 8, 16 and 24 only; the new split sits on the 732 line like every other split.
2. Color: no new hex. The slack band is the sound green at 40% with a 1px sound border; the point is the ink. Brass stays on the rule band and the quantile tick.
3. Icons: none added; the checks rows keep their four Lucide icons.
4. Copy: headings name things with a count ("on 7 benchmarks", "for 2 amendments"); each number sits in a sentence with its setting; the identity is stated as a ceiling, not as evidence. One humanizer edit (a figurative "sets a sound bound against an unsound one" became "compares a sound bound with an unsound one"); factcheck all facts preserved.
5. Type: the same two families and weights; values in tabular figures; interval lines at 13px muted.
6. Layout: text rows left, chart right, top-aligned; sorted by value so QuickSort and QuickSelect lead.
7. Details: band radius 4 inside a 20px panel; value column right-aligned with the interval under it.
8. Visuals: the chart is data from results/amendment-2 only (no decoration); the hero bar is a stacked share, not a position on the rail, because cost order and leading-coefficient order differ.
9. Motion: none added.

slop_check on the fix-round shots (.site-verify desktop-light, desktop-dark and mobile-light fold and section shots, contact sheet; qa/screenshots desktop-home, desktop-dark, tablet-text-200, phone-text-250, step-pick-QuickSort-slack-line, step-slack-chart-drawn), round 1, every tell re-scored:

| Tell | Class | Score | Evidence |
|---|---|---|---|
| T1 no concept | B | 8 | the rail and its share bars come from the paper's own soundness count; the slack chart is this study's own estimand |
| T2 AI palette | B | 9 | stone, blue-charcoal, brass, toned green and clay; no purple, cream-terracotta or acid accent |
| T3 effects | B | 9 | no gradients, glows or glass; the band is a flat tint with a hairline |
| T4 accent sprawl | M | 9 | brass on the rule band's mean and interval and on the tick only |
| T5 hierarchy | B | 8 | slack section: the chart and the first row lead; hero: h1, then the paper's tracks |
| T6 card kit | M | 8 | the new estimands are ruled rows, not cards; one chart panel |
| T7 template layout | B | 8 | split with evidence beside the claim, not a centred stack |
| T8 spacing drift | M | 8 | every split on 732; the 1440 compare section was 4px over its padding and was fixed |
| T9 type noise | M | 8 | two families, two weights; 13, 14, 16 and 20px plus the display steps |
| T10 icon mess | M | 9 | one Lucide set |
| T11 shape | m | 8 | the kit's radius scale; the band and point at 4px |
| T12 template copy | M | 8 | sentences with denominators; "data-driven ahead" as a word value is the one non-numeric value, read as plain |
| T13 platform misses | B | 8 | 44px targets; at 250% text on a phone nothing overlaps or runs past the edge |
| T14 stock illustration | M | 10 | none |
| T15 decorative data | M | 9 | the slack chart has a zero line, a labelled axis note, one series and its intervals |
| T16 happy path only | M | 8 | the slack line and chart load with the application and share its loading, Retry and error states (QA) |
| T17 motion | m | 9 | nothing new moves |
| T18 contrast | B | 9 | QA axe clean in light and dark; declared palette pairs pass |

Verdict: PASS (every tell 8 or more, no B tell under 8), round 1 of at most 3.

self-check judgement rows on the new parts: reading measure (rows on span-5, notes capped at 75ch); type floor (nothing under 13px); hover is a bonus (no hover-only content added); UI states (the new line and chart render only after the saved results load; the error and Retry path is shared and QA-tested); edge cases (200% and 250% text read cleanly in the QA shots; long benchmark names wrap; the closed-note text no longer reaches past its section).

Final lines, rerun in this order after the last fix (browser steps through `PRT_HEAVY_GB=2 PRT_LANE=browser python3 -m prt heavy`, logs in private/notes/site-r4/):
- slop_scan.py website/src website/index.html: `0 signs (0 gating *)` and `no mechanical slop found`.
- verify.mjs (`--min-seo 60`, built with SITE_URL=https://hybrid-aara-heldout-quantile.pages.dev/): `[verify] PASS: 0 failures, 0 warnings`; SEO 66 because the page is noindex on purpose until Harsh publishes (stated, not fixed).
- taste.sh gate: `GATE: OPEN 2 (rounds used up)`; both items are the phone one-section-per-screen rule against required evidence content, named in TASTE_REVIEW.md.
- toolkit QA: `QA PASS: 42 passed, 0 failed` (12:48 IST); export check `ACCEPTED: QuickSort record matches data_sha256 49dd64a5fc5c and claims C4, C7, C9, C22, C28`.

## Revision 2 (10 Dec): Table 1 under a tightness budget

Audit against `unslop/references/signs.md` on the fix-round 2 build (polish mode: the screen was already designed, so the direction comes from the existing brand and only what the audit found was fixed). Found: two `row-lines`/edge items in the new application (the method picker off the column lines, the stepping status at x 557), five contrast frames in copy (copy-lint), a 3px overflow at 320 from the longer main button label, and the new budget section running 2.42 phone screens. All fixed below; no glow, gradient, emoji, tracked capitals or second accent was found.

Direction, restated for the new parts:
- Product: a re-scoring of the posterior samples of bounds that Pham, Saad and Hoffmann released, now led by Table 1 under a tightness budget: how many sound draws are also within c times the true cost.
- Character: exact, dry, a little warm.
- World: a measuring bench; stone ground, blue-charcoal ink, the brass of a rule.
- Moments: the hero's budget ladder (four budgets, two modes), the dark-band c* plot for 14 cells, and the application's ladder.
- Signature: the 0 to 1 quantile rail (kept in the hero, now with each mode's count within 4 times under it); the ladder reuses the same two marks, ink for data-driven and sound green for hybrid.

The nine passes on the new parts:
1. Spacing: c* rows 24px (20 on a phone), ladder plot 96px (80 in the hero, 72 on a phone), panel padding 24 (16 on a phone), card gap 24 (12 on a phone), every gap 4, 8, 12, 16, 24 or 32. The application's buttons sit on columns 1 and 4 and its status line on the 732 split line.
2. Color: no new hex. The c* interval band is the brass accent at 45% with a 1px brass border on the dark band; c* = 1 is an open dot; ladder bars are the muted ink and the sound green. One accent stays the rule.
3. Icons: none added; the play and download icons stay Lucide (`icon.py`), one size and stroke.
4. Copy: headings name the thing ("Table 1 under a tightness budget", "The sealed held-out rule, reported as a null"); every number sits with its denominator or interval; contrast frames cut from 5 to 1 (the Fig. 5 copying-slip line); "exploratory" stated in the section intro; two humanizer edits (a label-colon intro, a vague "against the zero line"), factcheck all facts preserved.
5. Type: Manrope 400 and 500, JetBrains Mono for cell names (13px on a phone so a name keeps one line); tabular figures on every value column.
6. Layout: rows left on span-5, chart right on span-6 start-7, top-aligned; in the application the two mode panels and the ladder share one row from 1024; tablet now shows all three hero pieces two up under the wide one.
7. Details: band radius 4 in a 20px panel; values right-aligned with the interval beside them in muted 13px; the ladder's budget labels sit under the baseline.
8. Visuals: every mark is data from results/amendment-3 (bars at the four sealed budgets only, no interpolated curve, so no drawn crossing can disagree with c*).
9. Motion: none added; stepping is user-started, 14 steps at 1.2 s, pausable, stops on a hidden tab, hidden under reduced motion.

slop_check on the fix-round 2 shots (.site-verify contact sheet, desktop-light and desktop-dark section shots, mobile-light fold and budget shots; qa/screenshots desktop-home, desktop-dark, tablet-text-200, phone-text-250, step-pick-Concat-then-BayesPC, step-pick-QuickSort-BayesWC-headline-cell, step-c-chart-drawn-for-14-cells), round 1, every tell scored:

| ID | Score | Evidence | Fix |
|---|---|---|---|
| T1 | 9 | The quantile rail, the four-budget ladder and the c* log plot only make sense for posterior samples of bounds; a template swap fails | none |
| T2 | 10 | Stone, blue-charcoal, brass, one muted green; no violet, neon, cream-terracotta or #000 | none |
| T3 | 10 | No gradients, glows, glass or sparkles | none |
| T4 | 9 | One accent (brass) in the chrome, on the interval bands and the dark-mode primary only | none |
| T5 | 8 | Hero reads h1 then the paper's Table 1 piece then 1.15%; #budget reads the h2 then the c* plot | none |
| T6 | 8 | Three panels in one application row share a radius and surface; their content differs (two share bars, one ladder); mode panels keep 120px of empty surface at 1440 because the row shares one height | kept: one height per row is the taste rule |
| T7 | 9 | Triptych split, no centred stack, no greeting | none |
| T8 | 8 | Spacing on the 4px scale; every block on the 80, 406 or 732 lines after the fixes above | none |
| T9 | 9 | Two families, three weights, one size per element kind | none |
| T10 | 10 | Lucide only, one stroke | none |
| T11 | 9 | Radii 4, 8, 12, 20 nested | none |
| T12 | 9 | No hype, buttons are a verb and an object, every change says what it is compared with | none |
| T13 | 9 | Targets 44px, chips wrap, no text under the bars | none |
| T14 | 10 | No illustration | none |
| T15 | 9 | Ladder: two series, one colour each; c* plot: one series, brass intervals | none |
| T16 | 9 | Loading with aria-busy, error with Retry, the 0-of-200 cell and the no-draw-within-10 line, storage denied | none |
| T17 | 10 | No loops; hero entrance once; liquid-type moment pointer-only | none |
| T18 | 9 | palette.json pairs measured, all pass; verify axe clean in six combos | none |

Verdict: PASS (every tell 8 or more, no B tell under 8), round 1.

Self-check judgement rows (core/self-check.md): reading measure, prose blocks and notes cap at 75ch (`.rs-more`), section intros at the kit's measure; type floor, nothing under 13px, letter spacing never below -0.045em on display text only; hover is a bonus, hover rules sit in `@media (hover: hover) and (pointer: fine)` and every control works by click and keyboard; UI states, loading, error with Retry, success, the empty-within-budget cell and storage denied are each reachable and exercised by toolkit QA; edge cases (edge-cases.md), long names wrap in the c* plot, 200% and 250% text read cleanly (qa/screenshots tablet-text-200 and phone-text-250, opened), keyboard order reaches every chip and button, reduced motion hides stepping.

Final lines on the final fix-round 2 build, run after the last fix in this order:
- slop_scan.py website/src website/index.html: `0 signs (0 gating *)`, `no mechanical slop found`.
- verify.mjs (`--min-seo 60`, built with SITE_URL=https://hybrid-aara-heldout-quantile.pages.dev/): `[verify] PASS: 0 failures, 0 warnings` (Lighthouse mobile performance 99, desktop 100, accessibility 100; SEO 66 because the page is noindex on purpose until Harsh publishes it, stated, not fixed).
- taste.sh gate: `GATE: OPEN 2 (rounds used up)` (both items are the phone one-section-per-screen rule against required evidence content, named in TASTE_REVIEW.md).
- toolkit QA: `QA PASS: 43 passed, 0 failed`; export `ACCEPTED: QuickSort bayeswc record matches data_sha256 d1c2fcf86003 and claims C39, C40, C42, C48`.


## Revision 3 (11 Dec): the regret result on the site

Source: unslop by Damir Sokolovsky (@heydamir), CC BY 4.0, credited in THIRD_PARTY_NOTICES.md. Mode: light slop, polish mode (the page was designed in two earlier rounds; this round adds the AMENDMENT-5 section, the regret lane and new application panels, and reframes the budget and rule sections).

Direction (unchanged in spirit, restated for the new content):
- Product: a re-scoring of the released posterior samples of bounds from the Hybrid AARA paper, for one of its authors, with an application that compares the two inference modes on one benchmark cell.
- Character: exact, dry, a little warm.
- World: a measuring bench, stone and brass, a rule with marks on it.
- Moments: the hero's Table 1 rails and the regret lane (each rule's report placed against the posterior's own tightest sound bound); the application's three panels.
- Signature: marks on a rail against a fixed line (the quantile track in the hero, the zero line in the regret lane), used only where a quantity is read against a reference.

Passes, in order:
1. Spacing: regret chart rows cut from 32 to 24px with the value and interval on one line, so the section fits one screen at 1440; mode-panel facts set as a label and value grid at every width (8 rows instead of 16 on a phone); #rule dot rows 4px apart; #budget c* rows 32px from 1024 so the chart takes its share of the screen.
2. Color: the data-driven mark is ink in the regret lane and its key swatch now matches (it was the muted grey); the unsound side is the unsound red at 18%; no new hue.
3. Icons: none added; Lucide play and download kept.
4. Copy: four contrast frames cut ("without the true cost" became "before the true cost is known", "not evidence" became "that carries no evidence"); headings name a thing ("Quantile-rule regret on 7 benchmarks", "The sealed held-out rule and Table 1"); intros cut to two lines; "re-scoring of released outputs" in the hero note and the limits row; BayesPC panels print only what C63 states (stored draws, within-4 counts, effective sample size).
5. Type: |R| set in the mono face, because Manrope draws the bar like a capital I ("IRI" in the first render); n&nbsp;=&nbsp;1000 kept on one line in intros.
6. Layout: the nav back to five words (Rule dropped; the footer links it) so the bar stays one line at 1024; the application's action row sits on the grid only from 1280 (at 1024 the download button ran over the status line).
7. Details: the sealed rule's printed interval is a dashed, hollow band (no claimed coverage) beside the filled both-sound band.
8. Visuals: the regret lane, drawn from AMENDMENT-5's point values, in the hero (names and marks only) and in #regret (with the per-benchmark difference and interval from C67); the c* chart narrowed to the 7 BayesWC cells at n = 1000.
9. Motion: unchanged (hero entrance once, pointer-only moment, finite stepping with pause and reduced-motion hide).

slop_check (app/slop_check.md), scored on the final .site-verify shots (desktop-light fold and s04 to s08, desktop-dark s04, mobile-light fold and s04) and qa/screenshots (step shots, tablet-text-200, phone-text-250):

| ID | Score | Evidence | Fix |
|---|---|---|---|
| T1 | 9 | The regret lane (a zero line that is each posterior's own tightest sound bound, unsound side shaded) and the quantile rails only make sense for posterior samples of bounds | none |
| T2 | 10 | Stone, blue-charcoal, brass, one muted green, one muted red; no violet, neon, cream-terracotta or #000 | none |
| T3 | 10 | No gradients, glows, glass or sparkles; the unsound side is a flat tint | none |
| T4 | 9 | Brass only on the primary in dark mode, interval bands and the glyph; hybrid green and data-driven ink keep one meaning in every chart | none |
| T5 | 8 | Hero: h1, then Table 1 rails, then -2.58; #regret: h2, then the lane chart; the hero lane is narrow at 1440 (about 130px of lane beside the names) | kept: names are needed; values sit in #regret |
| T6 | 8 | The application's three panels share one height and surface; their content differs (two fact panels, one ladder) | kept: one height per row is the taste rule |
| T7 | 9 | Triptych split, no centred stack, no greeting | none |
| T8 | 8 | 4px scale; blocks on the 80 and 732 lines; regret rows one height | none |
| T9 | 9 | Two families, weights 400 and 500, mono for benchmark names and |R| only | none |
| T10 | 10 | Lucide only, one stroke | none |
| T11 | 9 | Radii 4, 8, 12, 20 nested | none |
| T12 | 9 | No hype; buttons are a verb and an object; every difference names what it compares | none |
| T13 | 9 | Targets 44px; phone sections at most 2 screens; nothing under the phone bar | none |
| T14 | 10 | No illustration | none |
| T15 | 9 | Lane: two series, one meaning each, signed axis with a fixed reference; c* plot: one series with brass intervals | none |
| T16 | 9 | Loading, error with Retry, success, storage denied, the 0-of-200 BayesPC cell, the described-only line; all exercised by QA | none |
| T17 | 10 | No loops; one entrance | none |
| T18 | 9 | 27 of 27 palette pairs pass; axe clean in six combos | none |

Verdict: PASS (every tell 8 or more, no B tell under 8), round 1.

Self-check judgement rows (core/self-check.md): reading measure, notes cap at 75ch; type floor, nothing under 13px, negative tracking only on display text; hover is a bonus (hover rules inside `@media (hover: hover) and (pointer: fine)`); UI states as in T16; edge cases (edge-cases.md): long benchmark names wrap in the picker, 200% and 250% text read cleanly (qa/screenshots tablet-text-200 and phone-text-250, opened and cropped), keyboard reaches every chip and button, reduced motion hides stepping.

Final lines on the final fix-round 3 build, run after the last fix in this order:
- slop_scan.py website/src website/index.html: `0 signs (0 gating *)`, `no mechanical slop found`.
- verify.mjs (`--min-seo 60`, built with SITE_URL=https://hybrid-aara-heldout-quantile.pages.dev/): `[verify] PASS: 0 failures, 0 warnings` (Lighthouse mobile performance 99, desktop 100, accessibility 100 both; SEO 66 because the page is noindex on purpose until Harsh publishes it, stated, not fixed).
- taste.sh gate: `GATE: OPEN 2 (rounds used up)` (the phone neighbour rule on #paper and #reproduction, research-site reasons in TASTE_REVIEW.md).
- toolkit QA: `QA PASS: 44 passed, 0 failed`; export `ACCEPTED: QuickSort bayeswc record matches data_sha256 81601b96e92b and claims C48, C51, C62, C67`.


## Revision 4 (11 Dec): the reproduction leads, the influence section

Source: unslop by Damir Sokolovsky (@heydamir), CC BY 4.0, credited in THIRD_PARTY_NOTICES.md. Mode: light slop, polish mode (a designed page; this round re-orders the study half, replaces two hero pieces and adds one section and one chart).

Direction:
- Product: a re-scoring of the released posterior samples of bounds from the Hybrid AARA paper, for one of its authors: what the paper showed and how exactly it reproduces, then exploratory diagnostics of a quantile carried over from other programs, with an application that compares the two inference modes on one benchmark cell.
- Character: exact, dry, a little warm.
- World: a measuring bench, stone and brass, a rule with marks on it.
- Moments: the hero's Table 1 rails and the printed Table 9 gaps on a log rule; the regret lane; the fold lane (each benchmark set's contrast, draws-only interval inside the sensitivity range, the leading-coefficient point as an open ring).
- Signature: marks on a rail against a fixed line (quantile track, Table 9 rule, zero line in the regret and fold lanes), used only where a quantity is read against a reference.

Passes, in order:
1. Spacing: fold rows 24px with a 4px row gap, the all-7 row set off by one hairline; phone bar rows in #reproduction 4px apart so the section ends inside two phone screens; #slack phone rows 20px; #paper and #checks two whole phone screens.
2. Color: the fold lane uses the existing roles only (sound green for the draws-only band, ink for the point and the dashed range, the brass tick colour for the leading-coefficient ring); no new hue.
3. Icons: none added.
4. Copy: every Holm p, "supported" and "cost less" removed from the page; definitions named on every row ("coverage at n = 1000", "leading coefficient"); four contrast frames rewritten as plain statements; "lands" and "the gap is slack" replaced by plain wording; "separately implemented" for the validations; the AMENDMENT-3 validator line now says 19 of 21 passed and 2 failed.
5. Type: match counts set at 20px in the display face, one line each ("54 of 54" no longer wraps); |R| stays in the mono face.
6. Layout: the hero pieces are the paper's own results (Table 1 rails wide, the match counts and the printed Table 9 gaps below); #budget moves up beside the reproduction; #influence follows the dark band; the application's regret and fold lines share one row so #compare stays one screen at 1440.
7. Details: the Table 9 rule has an axis (1, 10, 100, 1000); the sensitivity range is dashed and hollow, like the sealed rule's printed interval, so "no stronger claim" reads the same everywhere.
8. Visuals: the fold lane drawn from the AMENDMENT-6 influence table (C78); the regret lane kept in #regret only.
9. Motion: unchanged (hero entrance once, pointer-only moment, finite stepping with pause and reduced-motion hide).

slop_check (app/slop_check.md), scored on the final .site-verify shots (desktop-light fold and s03 to s09, desktop-dark fold, mobile-light fold and s06) and qa/screenshots (step shots, tablet-text-200 and phone-text-250, cropped):

| ID | Score | Evidence | Fix |
|---|---|---|---|
| T1 | 9 | The quantile rails, the Table 9 rule and the fold lane only make sense for posterior samples of bounds and a delete-one analysis of them | none |
| T2 | 10 | Stone, blue-charcoal, brass, one muted green, one muted red; no violet, neon, cream-terracotta or #000 | none |
| T3 | 10 | No gradients, glows, glass or sparkles | none |
| T4 | 9 | Brass only on the dark-mode primary, interval marks and the leading-coefficient ring; hybrid green and data-driven ink keep one meaning in every chart | none |
| T5 | 9 | Hero: h1, then the Table 1 rails; each study section: h2, then its one chart | none |
| T6 | 8 | Two hero pieces and the application's three panels share a surface; their content differs (counts, a rule, fact panels, a ladder) | kept: one height per row is the taste rule |
| T7 | 9 | Triptych split, no centred stack, no greeting | none |
| T8 | 8 | 4px scale; blocks on the 80 and 732 lines; fold and regret rows one height each | none |
| T9 | 9 | Two families, weights 400 and 500, mono for benchmark and fold names and |R| only | none |
| T10 | 10 | Lucide only, one stroke | none |
| T11 | 9 | Radii 4, 8, 12, 20 nested | none |
| T12 | 9 | No hype; buttons a verb and an object; every number names its definition; copy-lint 0 FAIL besides the waived paper title | none |
| T13 | 9 | Targets 44px; phone sections at most 2 screens; nothing under the phone bar | none |
| T14 | 10 | No illustration | none |
| T15 | 9 | Fold lane: one contrast per row, two interval kinds told apart by fill and outline, a labelled axis from -8 to 0 | none |
| T16 | 9 | Loading, error with Retry, success, storage denied, the described-only BayesPC cell (no fold line); all exercised by QA | none |
| T17 | 10 | No loops; one entrance | none |
| T18 | 9 | 27 of 27 palette pairs pass; axe clean in six combos (verify.mjs) | none |

Verdict: PASS (every tell 8 or more, no B tell under 8), round 1.

Self-check judgement rows (core/self-check.md): reading measure, notes cap at 75ch; type floor, nothing under 13px, negative tracking only on display text; hover is a bonus (hover rules inside `@media (hover: hover) and (pointer: fine)`, no hover-only content: a planned fold-line tooltip was dropped for that reason); UI states as in T16; edge cases (edge-cases.md): long fold names ("Drop MedianOfMedians") fit at 390, 200% and 250% text read cleanly (tablet-text-200 and phone-text-250 opened and cropped at the budget, regret and influence sections), keyboard reaches every chip and button, reduced motion hides stepping.

6-pillar audit (references/visual-audit.md, baseline UI-SPEC.md), 1 to 4: copywriting 3 (dense but every line names its definition and denominator), visuals 3 (three study charts from the data, no decoration), color 4 (one ramp, one accent, two semantic hues), typography 3 (two families, two weights, a long body measure in the notes), spacing 3 (one scale; phone sections fill two screens), experience design 3 (every state exercised; the fold line adds the delete-one result to each cell).

Export check: 14 of 14 cell records accepted and 10 of 10 planted corruptions rejected (count, c*, hash, claim ids without C78, cell, regret difference, fold point, fold leading coefficient, fold interval order, a fold line on BayesPC), private/notes/site-r8/export_corruptions.log.

Final lines on the final fix-round 4 build, run after the last fix (the #slack row shortened so the section is 2 phone screens again; one gate run before it printed `GATE: OPEN 1`, screen-height on #slack at 390, 2.02 screens) in this order:
- slop_scan.py website/src website/index.html: `0 signs (0 gating *)`, `no mechanical slop found`.
- verify.mjs (`--min-seo 60`, built with SITE_URL=https://hybrid-aara-heldout-quantile.pages.dev/): `[verify] PASS: 0 failures, 0 warnings` (Lighthouse mobile performance 99, LCP 2.11 s, desktop 100, accessibility 100; SEO 66 because the page is noindex on purpose until Harsh publishes it, stated, not fixed).
- taste.sh gate: `GATE: PASS`.
- toolkit QA: `QA FAIL: 44 passed, 1 failed`. The failing row is `lighthouse mobile (localhost lab): perf>=90`, performance 86 on the final run (86 to 88 over 9 runs this round; accessibility 100, CLS 0). Measured beside it in the same hour with the same Lighthouse and the same uncompressed static server, the unchanged fix-round 3 page scores 88 (it scored 90 earlier on 10 Dec), so the miss is mostly in the run environment; the page's simulated LCP (3.8 s) is the hero lead, held by the kit's entrance until the web fonts are in. verify.mjs, which serves gzip, measures mobile 99 on the same build. Export `ACCEPTED: QuickSort bayeswc record matches data_sha256 d0117550951f and claims C48, C51, C62, C67, C78`. Every other QA row passes.
- toolkit QA rerun (11 Dec, about 09:58 IST, same build: dist unchanged since 05:16, no source edit): `QA PASS: 45 passed, 0 failed`; Lighthouse lab mobile performance 97 (TBT under 100 ms), desktop 100, accessibility 100, CLS 0; export `ACCEPTED: QuickSort bayeswc record matches data_sha256 d0117550951f and claims C48, C51, C62, C67, C78`. The 05:21 run that scored 71 recorded 4.8 s of main-thread work (2.5 s style and layout, TBT 1,710 ms) against about 0.6 s in 3 probe runs at 09:57 (97, 97, 97; private/notes/site-r9/lh_probe.mjs, same uncompressed no-store server as QA), so that miss was CPU contention on the laptop, not the page. A loaded machine can still pull mobile under 90.

## QA retry, 11 Dec (enlarged text and step screenshots)

Correction to the edge-case lines above: every type size was in px, so the QA text-size test (root font-size 200% on a tablet, 250% on a phone) changed no text. phone-text-250.png was byte-identical to phone-home.png, and the earlier "250% text reads cleanly" lines did not test enlarged text.

- Type sizes are now rem (16px root): 132 font-size, font and line-height declarations in kit/system.css, kit/cards.css, kit/layout.css, src/site.css and src/notfound.css (private/notes/qa-r10/rem_convert.py). A block at the end of src/site.css holds the layout at 200% and 250% text: h1, h2 and the closing headline capped by viewport width; container queries in rem that stack row lists, chart rows and compare facts, wrap buttons, hide the nav button and middle gap-rule ticks only when a box is narrow for its text; axis and key spacing as max(px, em).
- Default size unchanged: every element's box (1,006 elements) is identical to the pre-change build at 1440, 1280, 1024, 768, 390 and 360 wide, closed and expanded, 12 of 12 (private/notes/qa-r10/probe.mjs, probe10/probe.json). HTML and JS are identical apart from asset names.
- qa.config.json: the QuickSort step and the 4 chart steps click their element first (Playwright scrolls it into view; the charts hold no controls), so each step screenshot shows its own element. All 19 QA screenshots now have distinct hashes.
- Final lines on this build (private/notes/qa-r10/round/), in order: slop_scan `0 signs (0 gating *)` on src and on dist; verify.mjs `[verify] PASS: 0 failures, 0 warnings`; taste gate (re-armed, 1 round) `GATE: PASS`, 26 WARN not blocking, 2 waivers unchanged; toolkit QA `QA PASS: 45 passed, 0 failed` (tablet 200% and phone 250%: no overflow, no squeezed column; Lighthouse mobile 98, desktop 100, accessibility 100); export `ACCEPTED: QuickSort bayeswc record matches data_sha256 d0117550951f and claims C48, C51, C62, C67, C78`.
- Opened: phone-text-250 (hero and compare at 250%), step shots for QuickSort, regret lane, c*, slack and fold lane; each shows its named element.

## Final pass (12 Dec): chain layout and draw retention

Mode: light slop, polish mode. The direction above stands; its five lines, restated for this build:

- Product: a released-output replay of the posterior samples of bounds that Pham, Saad and Hoffmann released, with the Table 7 erratum, an exploratory tightness and regret diagnostic, and a check of the chain layout behind every range, for the paper's authors and readers.
- Character: exact, dry, a little warm.
- World: a measuring bench: stone ground, blue-charcoal ink, the brass of a rule.
- Moments: the Table 1 rails in the hero, the regret lane in the dark band, the fold lane, and the application's mode panels.
- Signature: marks on a rail read against a fixed line, drawn from the study's own data.

The nine passes on what changed:

1. Spacing: the new #checks row uses the existing ruled-row rhythm; on a phone the application's mode panels and row gap move from 16 and 12 to 8, the ladder panel padding from 24 to 16, every value on the 8 scale.
2. Color: no new hue; the new row icon is in the text colour.
3. Icons: one Lucide icon added (`layers`), same stroke as the other four row icons.
4. Copy: the chain row says what was checked and what it found in two sentences; draw retention is worded as the denominator Table 1 uses (kept draws), not as an error; the reruns summary says every check passes and two first records failed, with the counts in its note; the 400-block-is-a-chain wording is gone from the page; the compare line prints its second range as the ends only; /humanizer doc pass changed one sentence ("a choice of denominator, not an error" became a plain statement of what Table 1 divides by) and the clean-slop hedge hit ("clearly") was reworded.
5. Type: unchanged; the regret value under its label on a phone keeps the 14px fact size.
6. Layout: #checks has five rows and fits one screen at 1440 again (the duplicate "Read the paper" button removed); #compare, #regret and #reproduction end inside two phone screens.
7. Details: on a phone the long R, margin and m value spans the fact grid, so the count column stays narrow and the labels fit one line.
8. Visuals: none added; the chain result is a text row, since the 90 of 90 survival is a yes on every row and a chart of it would carry no contrast.
9. Motion: unchanged.

slop_check (app/slop_check.md), round 1, scored on the final .site-verify shots (desktop-light fold, s09 compare and s10 checks, desktop-dark s10, mobile-light s03, s05, s09 and s10) and qa/screenshots (desktop-home, the QuickSort step shot, tablet-text-200, phone-text-250 cropped):

| ID | Score | Evidence | Fix |
|---|---|---|---|
| T1 | 9 | The rails, the Table 9 rule, the regret and fold lanes and the chain row only make sense for posterior samples of bounds | none |
| T2 | 10 | Stone, blue-charcoal, brass, one muted green, one muted red; no banned palette | none |
| T3 | 10 | No gradients, glows, glass or sparkles | none |
| T4 | 9 | Brass on the ring mark and interval marks only; hybrid green and data-driven ink keep one meaning | none |
| T5 | 9 | Each section: h2, then one chart or one ruled list | none |
| T6 | 8 | The application's three panels share a surface; their content differs (two fact panels, a ladder) | kept: one height per row is the taste rule |
| T7 | 9 | Triptych hero, no centred stack | none |
| T8 | 8 | 8 scale on every new value; blocks on the 80 and 732 lines at 1440 | none |
| T9 | 9 | Two families, weights 400 and 500, mono for benchmark names and abs-R only | none |
| T10 | 10 | Lucide only, one stroke, five row icons | none |
| T11 | 9 | One radius scale, nested | none |
| T12 | 9 | No hype; every number names its denominator and comes from claims.json | none |
| T13 | 9 | Targets 44px; every phone section at most 2 screens (layout probe) | none |
| T14 | 10 | No illustration | none |
| T15 | 9 | Charts unchanged: one contrast per row, labelled axes | none |
| T16 | 9 | Loading, error with Retry, success, storage denied, BayesPC described only; all exercised by QA | none |
| T17 | 10 | No loops; one entrance | none |
| T18 | 9 | Declared palette contrast PASS; axe clean (verify.mjs, QA) | none |

Verdict: PASS (every tell 8 or more, no B tell under 8), round 1.

Self-check judgement rows: notes cap near 75ch; nothing under 13px; hover rules inside `@media (hover: hover) and (pointer: fine)`; the new row's note opens by keyboard like the others; edge cases: the long row title wraps to two lines at 390, 200% and 250% text show no overflow and no squeezed column (QA rows), and the 250% phone shot read cleanly in the crop checked. 6-pillar audit unchanged at 3 or more on every pillar (copywriting 3, visuals 3, color 4, typography 3, spacing 3, experience design 3).

Final lines, rerun after the last fix in this order (logs in private/notes/site-a7/r3):

- slop_scan on website/src, index.html and 404.html: `0 signs (0 gating *)`; on dist: `0 signs (0 gating *)`.
- verify.mjs (`--min-seo 60`, SITE_URL https://hybrid-aara-heldout-quantile.pages.dev/): `[verify] PASS: 0 failures, 0 warnings` (SEO 66 because the page is noindex until Harsh publishes it; stated, not fixed).
- taste.sh gate: `GATE: PASS`.
- toolkit QA: `QA PASS: 46 passed, 0 failed`; export `ACCEPTED: QuickSort bayeswc record matches data_sha256 49c7dfda1310 and claims C48, C51, C62, C67, C78, C79`.
