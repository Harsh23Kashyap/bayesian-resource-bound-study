import "@fontsource-variable/manrope";
import "@fontsource-variable/jetbrains-mono";
import "../kit/system.css";
import "../kit/cards.css";
import "../kit/layout.css";
import "./base.css";
import "./site.css";
import { loadData, type StudyData, type BudgetCell, type BudgetMode, type Fold } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";

const PREFS_KEY = "hybrid-aara-cell-prefs";
// inference is claimed for BayesWC only (C65), so a BayesPC record names the descriptive claims
const EXPORT_CLAIMS: Record<BudgetCell["method"], string[]> = { bayeswc: ["C48", "C51", "C62", "C67", "C78", "C79"], bayespc: ["C63", "C65"] };
const METHODS: Record<BudgetCell["method"], string> = { bayeswc: "BayesWC", bayespc: "BayesPC" };

const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const errorText = document.querySelector<HTMLElement>("#error-text")!;
const retry = document.querySelector<HTMLButtonElement>("#retry")!;
const app = document.querySelector<HTMLElement>("#app")!;

const count = (n: number): string => n.toLocaleString("en-US");
// c* as the claims print it: 1 exactly, two decimals (three when two would read 1.00), whole numbers from 100
const cfmt = (x: number): string => {
  if (x === 1) return "1";
  if (x >= 100) return x.toFixed(0);
  const t = x.toFixed(2);
  return t === "1.00" ? x.toFixed(3) : t;
};
const l2 = (x: number): string => x.toFixed(2);
const pct = (x: number): string => {
  const s = x.toFixed(1);
  return s.endsWith(".0") && x >= 99.95 ? "100" : s;
};
const minus = (s: string): string => s.replace(/^-/, "\u2212");
const signed = (x: number): string => (x < 0 ? minus(l2(x)) : `+${l2(x)}`);
const range = (r: [number, number]): string => `${minus(l2(r[0]))} to ${minus(l2(r[1]))}`;
// two decimals, three where two would hide a value under 0.1 (the both-sound upper end, 0.045)
const l23 = (x: number): string => (Math.abs(x) < 0.1 && x !== 0 ? x.toFixed(3) : x.toFixed(2));
const l1 = (x: number): string => x.toFixed(1);

// |R| in the mono face: Manrope draws the bar like a capital I
const absR = (): HTMLElement => el("span", "rs-abs", "|R|");

function el<K extends keyof HTMLElementTagNameMap>(tag: K, cls?: string, text?: string): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

function renderBars(data: StudyData): void {
  const host = document.querySelector<HTMLElement>('[data-chart="bars"]')!;
  const list = el("ul", "rs-bars");
  for (const b of data.benchmarks) {
    const li = el("li");
    li.append(el("span", "rs-bars__name rs-mono", b.name));
    for (const [mode, arm] of [["Data-driven", b.data_driven], ["Hybrid", b.hybrid]] as const) {
      const r = el("div", `rs-bars__row rs-bars__row--${mode === "Hybrid" ? "hy" : "dd"}`);
      const bar = el("span", "rs-bars__bar");
      bar.setAttribute("aria-hidden", "true");
      bar.style.setProperty("--v", String(arm.table1_percent / 100));
      r.append(el("span", "rs-bars__mode", mode), bar, el("span", "rs-bars__val", `${pct(arm.table1_percent)}%`));
      li.append(r);
    }
    list.append(li);
  }
  host.replaceChildren(list);
}

const LO = -4;
const HI = 5;
const pos = (x: number): string => `${(((x - LO) / (HI - LO)) * 100).toFixed(2)}%`;

function renderDots(data: StudyData): void {
  const host = document.querySelector<HTMLElement>('[data-chart="dots"]')!;
  const list = el("ul", "rs-dots");
  const zero = pos(0);
  for (const b of data.benchmarks) {
    const li = el("li");
    const lane = el("span", "rs-dots__lane");
    lane.setAttribute("aria-hidden", "true");
    lane.style.setProperty("--zero", zero);
    const dot = el("span", "rs-dots__dot");
    dot.style.left = pos(b.log_ratio_diff);
    lane.append(dot);
    li.append(el("span", "rs-dots__name rs-mono", b.name), lane, el("span", "rs-dots__val", minus(l2(b.log_ratio_diff))));
    list.append(li);
  }
  // the sealed rule's printed interval is a disclosed failed output (no claimed coverage): a hollow band; the
  // fixed-denominator interval over the 5 benchmarks where both bounds are sound (C30) is the filled one beside it
  const p = data.primary;
  const bs = data.both_sound;
  const rows: [string, number, [number, number], string, string][] = [
    ["Mean, printed interval", p.mean_log_ratio_diff, p.interval95_full, "rs-dots__band rs-dots__band--printed", "rs-dots__mean"],
    [`Both sound, ${bs.benchmarks.length} benchmarks`, bs.mean_D, bs.interval95_full, "rs-dots__band", "rs-dots__both"],
  ];
  for (const [label, mean, ci, bandCls, liCls] of rows) {
    const li = el("li", liCls);
    const lane = el("span", "rs-dots__lane");
    lane.setAttribute("aria-hidden", "true");
    lane.style.setProperty("--zero", zero);
    const band = el("span", bandCls);
    band.style.left = pos(ci[0]);
    band.style.width = `calc(${pos(ci[1])} - ${pos(ci[0])})`;
    const dot = el("span", "rs-dots__dot rs-dots__dot--mean");
    dot.style.left = pos(mean);
    lane.append(band, dot);
    const val = el("span", "rs-dots__val rs-dots__val--mean");
    val.append(el("span", "", minus(mean.toFixed(Math.abs(mean) < 1 ? 3 : 2))), el("span", "rs-dots__ci", `${minus(l2(ci[0]))} to ${minus(l23(ci[1]))}`));
    li.append(el("span", "rs-dots__name", label), lane, val);
    list.append(li);
  }
  const axis = el("p", "rs-dots__axis", "Left of zero hybrid is tighter; the dashed band has no claimed coverage.");
  host.replaceChildren(list, axis);
}

// The second amendment's per-benchmark slack: each row is one benchmark's median log(bound / true cost) among
// sound draws, hybrid minus data-driven, with its 95% interval as a band; sorted from loosest hybrid to tightest.
const SLO = -1.5;
const SHI = 4;
const spos = (x: number): string => `${(((x - SLO) / (SHI - SLO)) * 100).toFixed(2)}%`;

function renderSlack(data: StudyData): void {
  const host = document.querySelector<HTMLElement>('[data-chart="slack"]');
  if (!host) return;
  const list = el("ul", "rs-slack");
  const rows = [...data.benchmarks].sort((a, b) => b.slack.median_log_ratio_sound_diff - a.slack.median_log_ratio_sound_diff);
  // QuickSelect's point rests on 3 sound data-driven draws: an open mark with no band (claim C28)
  for (const b of rows) {
    const s = b.slack;
    const ci = s.median_log_ratio_sound_diff_interval95;
    const li = el("li");
    const lane = el("span", "rs-slack__lane");
    lane.setAttribute("aria-hidden", "true");
    lane.style.setProperty("--zero", spos(0));
    if (ci) {
      const band = el("span", "rs-slack__band");
      band.style.left = spos(ci[0]);
      band.style.width = `calc(${spos(ci[1])} - ${spos(ci[0])})`;
      lane.append(band);
    }
    const dot = el("span", ci ? "rs-slack__dot" : "rs-slack__dot rs-slack__dot--open");
    dot.style.left = spos(s.median_log_ratio_sound_diff);
    lane.append(dot);
    const val = el("span", "rs-slack__val");
    val.append(el("span", "", signed(s.median_log_ratio_sound_diff)),
      el("span", "rs-slack__ci", ci ? range(ci) : "3 sound draws, no interval"));
    li.append(el("span", "rs-slack__name rs-mono", b.name), lane, val);
    list.append(li);
  }
  const axis = el("p", "rs-slack__axis", "Right of zero: among sound draws the hybrid bound is looser.");
  host.replaceChildren(list, axis);
}

function renderCounts(data: StudyData): void {
  const body = document.querySelector<HTMLElement>('[data-table="counts"]')!;
  const names: Record<string, string> = {
    "data_driven/bayeswc": "Data-driven BayesWC", "hybrid/bayeswc": "Hybrid BayesWC",
    "data_driven/bayespc": "Data-driven BayesPC", "hybrid/bayespc": "Hybrid BayesPC",
  };
  body.replaceChildren();
  for (const [key, c] of Object.entries(data.counts)) {
    const tr = el("tr");
    const th = el("th", "", names[key] ?? key);
    th.scope = "row";
    tr.append(th, el("td", "", String(c.sound)), el("td", "", String(c.unsound)), el("td", "", String(c.fallback)));
    body.append(tr);
  }
}

// Regret lane (AMENDMENT-5): R = log(s / m) per rule, 0 = tightest sound bound; values past 6 sit at the end, open.
const RLO = -3;
const RHI = 6;
const rpos = (x: number): string => `${(((Math.min(RHI, Math.max(RLO, x)) - RLO) / (RHI - RLO)) * 100).toFixed(2)}%`;

function regretRow(name: string, hy: number, dd: number, diff: number, ci: [number, number]): HTMLLIElement {
  const li = el("li");
  const lane = el("span", "rs-regret__lane");
  lane.setAttribute("aria-hidden", "true");
  lane.style.setProperty("--zero", rpos(0));
  for (const [cls, x] of [["dd", dd], ["hy", hy]] as const) {
    const mark = el("span", `rs-regret__mark rs-regret__mark--${cls}${x > RHI ? " rs-regret__mark--off" : ""}`);
    mark.style.left = rpos(x);
    lane.append(mark);
  }
  const val = el("span", "rs-regret__val");
  val.setAttribute("role", "group");
  val.append(el("span", "", signed(diff)), el("span", "rs-regret__ci", range(ci)));
  val.setAttribute("aria-label", `${name}: difference in absolute regret ${signed(diff)}, draws-only 95% range ${range(ci)}`);
  li.append(el("span", "rs-regret__name rs-mono", name), lane, val);
  return li;
}

function renderRegret(data: StudyData): void {
  const host = document.querySelector<HTMLElement>('[data-chart="regret"]');
  if (!host) return;
  const list = el("ul", "rs-regret");
  const cells = data.budget.cells.filter((c) => c.method === "bayeswc" && c.regret);
  for (const c of cells) {
    const r = c.regret!;
    list.append(regretRow(c.benchmark, r.hybrid, r.data_driven, r.diff, r.diff_interval95));
  }
  const key = el("p", "rs-ladder__key rs-regret__key");
  key.append(el("span", "rs-key rs-key--hy", "Hybrid rule"), el("span", "rs-key rs-key--dd", "Data-driven rule"),
    el("span", "rs-key rs-key--unsound", "Unsound side"));
  const concat = cells.find((c) => c.benchmark === "Concat")?.regret;
  const off = concat && concat.data_driven > RHI ? ` Concat's data-driven R, ${l2(concat.data_driven)}, sits at the right end.` : "";
  const note = el("p", "rs-regret__note");
  note.append(`R in log units, 0 each mode's own best sampled sound draw; right: hybrid minus data-driven `, absR(), ` with its draws-only 95% range.${off}`);
  host.replaceChildren(list, key, note);
}

// m and the signed margin per benchmark (AMENDMENT-6, C79): the two modes are scored against different targets m
function renderMargins(data: StudyData): void {
  const body = document.querySelector<HTMLElement>('[data-table="margins"]');
  if (!body) return;
  body.replaceChildren();
  for (const c of data.budget.cells.filter((x) => x.method === "bayeswc" && x.margin)) {
    const tr = el("tr");
    const th = el("th", "rs-mono", c.benchmark);
    th.scope = "row";
    tr.append(th);
    for (const mode of ["hybrid", "data_driven"] as const) tr.append(el("td", "", l2(c.margin![mode].m)));
    for (const mode of ["hybrid", "data_driven"] as const) {
      const g = c.margin![mode];
      tr.append(el("td", "", `${signed(g.margin)}${g.safe ? "" : " (unsafe)"}`));
    }
    body.append(tr);
  }
}

// The fold lane (AMENDMENT-6, C78): per benchmark set, the draws-only interval inside the sensitivity range, the
// coverage point and the leading-coefficient ring; three decimals only where two would print a nonzero end as 0.00.
const FLO = -8;
const FHI = 1;
const fpos = (x: number): string => `${(((Math.min(FHI, Math.max(FLO, x)) - FLO) / (FHI - FLO)) * 100).toFixed(2)}%`;
const f2 = (x: number): string => (Math.abs(x) < 0.01 ? x.toFixed(3) : x.toFixed(2));
const fsigned = (x: number): string => (x > 0 ? `+${f2(x)}` : minus(f2(x)));
const frange = (r: [number, number]): string => `${minus(f2(r[0]))} to ${minus(f2(r[1]))}`;
const foldName = (f: Fold): string => (f.dropped ? `Drop ${f.dropped}` : `All ${f.benchmarks}`);

function renderFolds(data: StudyData): void {
  const host = document.querySelector<HTMLElement>('[data-chart="folds"]');
  if (!host) return;
  const list = el("ul", "rs-fold");
  for (const f of data.influence) {
    const li = el("li", f.dropped ? "" : "rs-fold__all");
    const lane = el("span", "rs-fold__lane");
    lane.setAttribute("aria-hidden", "true");
    lane.style.setProperty("--zero", fpos(0));
    const [slo, shi] = f.delta_Q_full95_sensitivity;
    const [lo, hi] = f.delta_Q_inner95;
    const range = el("span", "rs-fold__range");
    range.style.left = fpos(slo);
    range.style.width = `calc(${fpos(shi)} - ${fpos(slo)})`;
    const band = el("span", "rs-fold__band");
    band.style.left = fpos(lo);
    band.style.width = `calc(${fpos(hi)} - ${fpos(lo)})`;
    const dot = el("span", "rs-fold__dot");
    dot.style.left = fpos(f.delta_Q);
    const lead = el("span", "rs-fold__lead");
    lead.style.left = fpos(f.lead_delta_Q);
    lane.append(range, band, dot, lead);
    const val = el("span", "rs-fold__val");
    val.setAttribute("role", "group");
    val.append(el("span", "", fsigned(f.delta_Q)), el("span", "rs-fold__ci", `lead ${fsigned(f.lead_delta_Q)}`));
    val.setAttribute("aria-label", `${foldName(f)}: ${fsigned(f.delta_Q)}, conditional draws-only 95% range ${frange(f.delta_Q_inner95)}, sensitivity range ${frange(f.delta_Q_full95_sensitivity)}; leading coefficient ${fsigned(f.lead_delta_Q)}`);
    li.append(el("span", "rs-fold__name rs-mono", foldName(f)), lane, val);
    list.append(li);
  }
  const axisRow = el("li", "rs-fold__axisrow");
  axisRow.setAttribute("aria-hidden", "true");
  const axis = el("span", "rs-fold__axis");
  for (const v of [-8, -6, -4, -2, 0]) {
    const tick = el("span", "", minus(String(v)));
    tick.style.left = fpos(v);
    axis.append(tick);
  }
  axisRow.append(el("span"), axis, el("span"));
  list.append(axisRow);
  const key = el("p", "rs-fold__key");
  key.append(el("span", "rs-key rs-key--band", "Draws-only 95%, conditional"), el("span", "rs-key rs-key--range", "Sensitivity range"),
    el("span", "rs-key rs-key--point", "Point"), el("span", "rs-key rs-key--lead", "Leading coefficient"));
  const note = el("p", "rs-fold__note", "Hybrid minus data-driven, in log units; left of 0 the hybrid report is closer to its own best sampled sound draw.");
  host.replaceChildren(list, key, note);
}

// c* per BayesWC cell at n = 1000 on a log axis from 1 to 100: where the hybrid share of draws sound and within c
// times the true cost catches up with the data-driven share (AMENDMENT-3), its 95% interval as a band
const cpos = (x: number): string => `${((Math.log10(Math.max(1, x)) / 2) * 100).toFixed(2)}%`;
const cellName = (c: BudgetCell): string => `${c.benchmark} ${METHODS[c.method]}`;

function renderCstar(data: StudyData): void {
  const host = document.querySelector<HTMLElement>('[data-chart="cstar"]');
  if (!host) return;
  const list = el("ul", "rs-cstar");
  const rows = data.budget.cells.filter((c) => c.method === "bayeswc")
    .sort((a, b) => b.cstar! - a.cstar! || a.benchmark.localeCompare(b.benchmark));
  for (const c of rows) {
    const [lo, hi] = c.cstar_interval95!;
    const li = el("li");
    if (c.cstar === 1) li.className = "rs-cstar__never";
    const lane = el("span", "rs-cstar__lane");
    lane.setAttribute("aria-hidden", "true");
    lane.style.setProperty("--four", cpos(4));
    if (hi > lo) {
      const band = el("span", "rs-cstar__band");
      band.style.left = cpos(lo);
      band.style.width = `calc(${cpos(hi)} - ${cpos(lo)})`;
      lane.append(band);
    }
    const dot = el("span", "rs-cstar__dot");
    dot.style.left = cpos(c.cstar!);
    lane.append(dot);
    const val = el("span", "rs-cstar__val");
    val.append(el("span", "", cfmt(c.cstar!)));
    if (hi > lo) val.append(el("span", "rs-cstar__ci", `(${cfmt(lo)} to ${cfmt(hi)})`));
    li.append(el("span", "rs-cstar__name rs-mono", c.benchmark), lane, val);
    list.append(li);
  }
  // the axis is the list's last row, so its ticks share the lanes' left edge and width
  const axisRow = el("li", "rs-cstar__axisrow");
  axisRow.setAttribute("aria-hidden", "true");
  const axis = el("span", "rs-cstar__axis");
  for (const [v, t] of [[1, "1"], [10, "10"], [100, "100"]] as const) {
    const tick = el("span", "", t);
    tick.style.left = cpos(v);
    axis.append(tick);
  }
  axisRow.append(el("span"), axis, el("span"));
  list.append(axisRow);
  const note = el("p", "rs-cstar__note", "c* in times the true cost, log scale; the dashed line is 4 times, and an open dot (c* = 1) means hybrid is never behind.");
  host.replaceChildren(list, note);
}

function shareBar(m: BudgetMode): HTMLElement {
  const bar = el("div", "rs-share__bar");
  bar.setAttribute("aria-hidden", "true");
  const sound = el("span", "rs-share__sound");
  sound.style.setProperty("--s", String(m.sound / m.draws));
  const tight = el("span", "rs-share__tight");
  tight.style.setProperty("--t", String(m.F[2]));
  bar.append(sound, tight);
  return bar;
}

function facts(rows: [string, string][]): HTMLElement {
  const dl = el("dl", "pair-list rs-facts");
  for (const [k, v] of rows) {
    const div = el("div");
    div.append(el("dt", "", k), el("dd", "", v));
    dl.append(div);
  }
  return dl;
}

function modePanel(c: BudgetCell, mode: "data_driven" | "hybrid"): HTMLElement {
  const m = c[mode];
  const label = `${mode === "hybrid" ? "Hybrid" : "Data-driven"} ${METHODS[c.method]}`;
  const panel = el("div", "rs-arm ui ui-study");
  panel.append(el("h3", "rs-arm__title", label), shareBar(m));
  const lead = c.lead[mode];
  // BayesPC claims (C63) hold the stored draws and the within-4 counts, not the sound counts, so those panels show only what C63 states
  const rows: [string, string][] = c.method === "bayeswc"
    ? [["Covering at n = 1000", `${count(m.sound)} of ${count(m.draws)}`], ["Within 4 times, n = 1000", `${count(m.within4)} of ${count(m.draws)}`]]
    : [["Stored draws", count(m.draws)], ["Within 4 times, n = 1000", `${count(m.within4)} of ${count(m.draws)}`]];
  if (c.method === "bayeswc") {
    rows.push(["Within 4 times, leading coefficient", `${count(lead.within4)} of ${count(lead.draws)}`]);
    const r = c.regret!;
    const R = mode === "hybrid" ? r.hybrid : r.data_driven;
    const sound = mode === "hybrid" ? r.hybrid_sound : r.data_driven_sound;
    // C79: m differs by mode, so the signed margin log(s / T) and m sit beside R
    const g = c.margin![mode];
    rows.push(["Regret R, margin, m", `${minus(l2(R))}${sound ? "" : ", unsound"}; margin ${signed(g.margin)}; m ${l2(g.m)}`]);
  } else {
    rows.push(["Effective sample size", l1(c.ess![mode])]);
  }
  panel.append(facts(rows));
  return panel;
}

// The budget ladder: at c = 1.25, 2, 4 and 10 times the true cost, the share of draws that are sound and within c
// at n = 1000, data-driven beside hybrid; bars are scaled to the tallest bar of this cell (heights only).
function ladder(data: StudyData, c: BudgetCell): HTMLElement {
  const fig = el("figure", "rs-ladder ui ui-study");
  const top = Math.max(...c.data_driven.F, ...c.hybrid.F);
  fig.setAttribute("role", "img");
  fig.setAttribute("aria-label", `${cellName(c)}: share of draws sound and within 1.25, 2, 4 and 10 times the true cost at n = 1000, data-driven beside hybrid, scaled to the tallest bar of this cell.`);
  const plot = el("div", "rs-ladder__plot");
  plot.setAttribute("aria-hidden", "true");
  data.budget.budgets.forEach((b, i) => {
    const group = el("div", "rs-ladder__group");
    const bars = el("div", "rs-ladder__bars");
    for (const [mode, m] of [["dd", c.data_driven], ["hy", c.hybrid]] as const) {
      const bar = el("span", `rs-ladder__bar rs-ladder__bar--${mode}`);
      bar.style.setProperty("--v", String(top > 0 ? m.F[i] / top : 0));
      bars.append(bar);
    }
    group.append(bars, el("span", "rs-ladder__x", `${b}`));
    plot.append(group);
  });
  const key = el("p", "rs-ladder__key");
  key.append(el("span", "rs-key rs-key--dd", "Data-driven"), el("span", "rs-key rs-key--hy", "Hybrid"));
  fig.append(el("p", "rs-arm__title", "Sound and within c times the true cost, n = 1000"), plot, key);
  if (top === 0) fig.append(el("p", "rs-small", "No draw in either mode is sound and within 10 times the true cost."));
  return fig;
}

function crossover(c: BudgetCell): string {
  if (c.method === "bayespc") {
    return `Described only: effective sample sizes ${l1(c.ess!.hybrid)} (hybrid) and ${l1(c.ess!.data_driven)} (data-driven), so no interval, test or c* is given.`;
  }
  const ci = (r: [number, number]): string => (r[1] > r[0] ? ` (nominal 95% range ${cfmt(r[0])} to ${cfmt(r[1])})` : "");
  const first = c.cstar === 1
    ? `At n = 1000 hybrid is never behind at any budget: c* = 1${ci(c.cstar_interval95!)}`
    : `At n = 1000 hybrid catches up from c = ${cfmt(c.cstar!)}${ci(c.cstar_interval95!)}`;
  // the second range repeats the first one's label, so it prints the ends only and the line stays short
  const ends = (r: [number, number]): string => (r[1] > r[0] ? ` (${cfmt(r[0])} to ${cfmt(r[1])})` : "");
  const second = c.cstar_lead === 1
    ? "; under the leading coefficient it is never behind either."
    : `; under the leading coefficient from ${cfmt(c.cstar_lead!)}${ends(c.cstar_lead_interval95!)}.`;
  return first + second;
}

function renderCompare(data: StudyData, c: BudgetCell): void {
  const box = document.querySelector<HTMLElement>("[data-compare]")!;
  box.setAttribute("role", "group");
  box.replaceChildren();
  const head = el("div", "rs-compare__head");
  const line = el("p", "rs-diff rs-cross");
  const name = el("span", "rs-mono rs-compare__name", cellName(c));
  name.id = "compare-name";
  line.append(name, el("span", "", ` ${crossover(c)}`));
  head.append(line);
  if (c.regret) {
    const r = c.regret;
    const line2 = el("p", "rs-small");
    line2.append("Hybrid minus data-driven ", absR(), `: ${signed(r.diff)} (draws-only ${range(r.diff_interval95)})`);
    // the delete-one fold for this benchmark (AMENDMENT-6, C78), on the same line so the section keeps one screen
    if (c.drop) {
      const d = c.drop;
      line2.append(`; with ${c.benchmark} dropped, the rest give ${fsigned(d.delta_Q)} (leading coefficient ${fsigned(d.lead_delta_Q)})`);
    }
    line2.append(".");
    head.append(line2);
  }
  const arms = el("div", "rs-compare__arms");
  arms.append(modePanel(c, "data_driven"), modePanel(c, "hybrid"), ladder(data, c));
  box.append(head, arms);
  box.setAttribute("aria-labelledby", "compare-name");
}

function radios(host: HTMLElement, name: string, items: [string, string][], selected: string, onPick: (v: string) => void): void {
  host.replaceChildren();
  for (const [value, text] of items) {
    const id = `pick-${value}`;
    const label = el("label", "rs-pick");
    label.htmlFor = id;
    const input = el("input");
    input.type = "radio";
    input.name = name;
    input.id = id;
    input.value = value;
    input.checked = value === selected;
    input.addEventListener("change", () => { if (input.checked) onPick(value); });
    label.append(input, el("span", name === "benchmark" ? "rs-mono" : "", text));
    host.append(label);
  }
}

let playback: Playback | null = null;

function mountApp(data: StudyData): void {
  const cells = data.budget.cells;
  const names = [...new Set(cells.map((c) => c.benchmark))];
  const prefs = readPrefs(PREFS_KEY, { benchmark: "QuickSort", method: "bayeswc" });
  let bench = names.includes(prefs.benchmark) ? prefs.benchmark : "QuickSort";
  let method: BudgetCell["method"] = prefs.method === "bayespc" ? "bayespc" : "bayeswc";
  const find = (b: string, m: string): BudgetCell => cells.find((c) => c.benchmark === b && c.method === m)!;
  const playBtn = document.querySelector<HTMLButtonElement>("#play")!;
  const playLabel = playBtn.querySelector("span")!;
  const playState = document.querySelector<HTMLElement>("#playstate")!;
  const exportStatus = document.querySelector<HTMLElement>("#export-status")!;

  const show = (save = true): void => {
    renderCompare(data, find(bench, method));
    for (const v of [bench, method]) {
      const input = document.querySelector<HTMLInputElement>(`#pick-${v}`);
      if (input) input.checked = true;
    }
    if (save) writePrefs(PREFS_KEY, { benchmark: bench, method });
  };
  radios(document.querySelector<HTMLElement>("[data-picker]")!, "benchmark", names.map((n) => [n, n]), bench,
    (v) => { playback?.pause(); bench = v; show(); });
  radios(document.querySelector<HTMLElement>("[data-method]")!, "method", [["bayeswc", "BayesWC"], ["bayespc", "BayesPC"]], method,
    (v) => { playback?.pause(); method = v === "bayespc" ? "bayespc" : "bayeswc"; show(); });
  show(false);

  playback = new Playback(cells.length, 1200, (i) => {
    bench = cells[i].benchmark;
    method = cells[i].method;
    show();
    playState.textContent = `Showing ${i + 1} of ${cells.length}: ${cellName(cells[i])}.`;
  }, (st) => {
    playBtn.setAttribute("aria-pressed", st === "playing" ? "true" : "false");
    playLabel.textContent = st === "playing" ? "Pause stepping" : "Step through all 14";
    if (st === "paused") playState.textContent = "Stepping is paused.";
    if (st === "done") playState.textContent = "Stepped through all 14 cells.";
  });
  playBtn.hidden = reducedMotion.matches;
  reducedMotion.addEventListener("change", () => {
    if (reducedMotion.matches) playback?.pause();
    playBtn.hidden = reducedMotion.matches;
  });
  playBtn.onclick = () => {
    if (playBtn.getAttribute("aria-pressed") === "true") playback!.pause();
    else {
      const last = cells[cells.length - 1];
      if (bench === last.benchmark && method === last.method) playback!.jump(0);
      playback!.play();
    }
  };

  document.querySelector<HTMLButtonElement>("#export")!.onclick = () => {
    const c = find(bench, method);
    const { benchmark: _b, method: _m, ...values } = c;
    downloadJson(`hybrid-aara-cell-${c.benchmark}-${c.method}.json`, {
      record: "One benchmark cell, coverage at n = 1000 (AMENDMENT-3 budget; AMENDMENT-5 regret, AMENDMENT-6 fold, m and signed margin for BayesWC)",
      benchmark: c.benchmark,
      method: c.method,
      budgets: data.budget.budgets,
      ...values,
    }, data, EXPORT_CLAIMS[c.method]);
    exportStatus.textContent = `Downloaded the ${cellName(c)} record. Check it with: python3 tools/check_export.py <file>`;
  };
}

function render(data: StudyData): void {
  renderBars(data);
  renderDots(data);
  renderSlack(data);
  renderCstar(data);
  renderRegret(data);
  renderMargins(data);
  renderFolds(data);
  renderCounts(data);
  mountApp(data);
}

async function start(): Promise<void> {
  status.hidden = false;
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  retry.disabled = true;
  try {
    const data = await loadData();
    render(data);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "Saved results loaded";
    status.hidden = true;
  } catch (err) {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    const why = err instanceof Error ? err.message : "unknown error";
    errorText.textContent = `The saved results could not be loaded (${why}). Check your connection and try again.`;
    errorBox.hidden = false;
  } finally {
    retry.disabled = false;
  }
}

retry.addEventListener("click", () => void start());
void start();
