// Loads public/data.json, which build/project_data.py writes from validated results only.
export interface Arm {
  q: number;
  outcome: "sound" | "unsound";
  log_ratio: number;
  table1_percent: number;
  draws: number;
  failure_multiple?: number;
}

// Soundness and slack from the second amendment: BayesWC at n = 1000, 95% interval over blocks of 50 draws.
export interface Slack {
  median_log_ratio_sound_diff: number;
  // null where it is not estimable (QuickSelect: 3 sound data-driven draws)
  median_log_ratio_sound_diff_interval95: [number, number] | null;
  sound_fraction_diff: number;
}

export interface Benchmark {
  name: string;
  data_driven: Arm;
  hybrid: Arm;
  log_ratio_diff: number;
  slack: Slack;
}

// One mode of one cell at n = 1000, the primary soundness definition (AMENDMENT-3 version n1000).
export interface BudgetMode {
  sound: number;
  within4: number;
  draws: number;
  F: [number, number, number, number];
}

export interface LeadMode {
  sound: number;
  within4: number;
  draws: number;
}

// AMENDMENT-5: R = log(s / m) of the held-out quantile rule for each mode, and the difference in |R| with its interval.
export interface CellRegret {
  hybrid: number;
  data_driven: number;
  hybrid_sound: boolean;
  data_driven_sound: boolean;
  diff: number;
  diff_interval95: [number, number];
}

export interface MarginMode {
  m: number;
  margin: number;
  safe: boolean;
}

export interface BudgetCell {
  benchmark: string;
  method: "bayeswc" | "bayespc";
  data_driven: BudgetMode;
  hybrid: BudgetMode;
  lead: { data_driven: LeadMode; hybrid: LeadMode };
  // BayesWC only: inference is claimed for BayesWC alone
  cstar?: number;
  cstar_interval95?: [number, number];
  cstar_lead?: number;
  cstar_lead_interval95?: [number, number];
  regret?: CellRegret;
  // AMENDMENT-6: the 7-benchmark contrast with this benchmark dropped (coverage at n = 1000, and leading-coefficient)
  drop?: { delta_Q: number; delta_Q_inner95: [number, number]; lead_delta_Q: number };
  // AMENDMENT-6 (C79): per mode, m (its own best sampled sound draw) and the signed margin log(s / T) of the report
  margin?: { hybrid: MarginMode; data_driven: MarginMode };
  // BayesPC only: effective sample size of log(bound / true cost), described only
  ess?: { data_driven: number; hybrid: number };
}

export interface Regret {
  point: number;
  interval95_full: [number, number];
  interval95_inner: [number, number];
  mean_abs_hybrid: number;
  mean_abs_data_driven: number;
  control: { point: number; interval95_full: [number, number] };
  lead: { point: number; interval95_full: [number, number] };
}

// One row of the AMENDMENT-6 delete-one-benchmark table (C78); dropped is null for the all-7 row.
export interface Fold {
  set: string;
  dropped: string | null;
  benchmarks: number;
  delta_Q: number;
  delta_Q_inner95: [number, number];
  delta_Q_full95_sensitivity: [number, number];
  delta_K: number;
  safe_of_n: Record<string, number>;
  mean_slack: Record<string, number>;
  lead_delta_Q: number;
}

export interface StudyData {
  schema: number;
  package_version: string;
  data_sha256: string;
  claims: { id: string; text: string; display_values: string[] }[];
  benchmarks: Benchmark[];
  primary: { mean_log_ratio_diff: number; ratio: number; pairs: number; interval95_full: [number, number]; interval95_inner: [number, number]; ratio_interval95_full: [number, number] };
  counts: Record<string, { sound: number; unsound: number; fallback: number }>;
  reproduction: { table1: string; table9: string };
  budget: { budgets: number[]; version: string; cells: BudgetCell[] };
  regret: Regret;
  both_sound: { benchmarks: string[]; mean_D: number; interval95_full: [number, number] };
  influence: Fold[];
}

export async function loadData(): Promise<StudyData> {
  const res = await fetch(new URL("data.json", document.baseURI), { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  let data: StudyData;
  try {
    data = (await res.json()) as StudyData;
  } catch {
    throw new Error("the file is not valid JSON");
  }
  if (data.schema !== 1 || !Array.isArray(data.claims) || !Array.isArray(data.benchmarks) || data.benchmarks.length !== 7 || data.benchmarks.some((b) => !b.slack) || !data.budget || !Array.isArray(data.budget.cells) || data.budget.cells.length !== 14 || !data.regret || !data.both_sound || !Array.isArray(data.influence) || data.influence.length !== 8) {
    throw new Error("the file has an unexpected shape");
  }
  return data;
}
