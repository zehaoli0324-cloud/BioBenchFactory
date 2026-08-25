candidate_id: ""

source:
  paper_title: ""
  paper_identifier: ""
  figure_or_section: ""
  dataset: ""
  supplementary_source: ""
  research_map_path: ""
  source_experiment_refs: []       # 引用的 Experiment Card id（如 EXP_03）
  provenance_notes: ""

scientific_replay:
  replay_after_steps: []           # 引用 research_map experimental_chain 的 step_id / EXP id
  replay_point_description: ""
  visible_evidence: []
  unresolved_question: ""
  scientific_decision: ""
  # 防泄漏纪律：held-out context 的 RAW data 必须完全隐藏（train contexts=visible raw,
  # held-out=completely absent）；禁止"所有 raw 可见、只藏作者分析"（会退化成 reproduction task）
  withheld_future_evidence: []
  validation_event_refs: []        # 引用验证实验 EXP id

scientific_decision:
  question: ""
  scientist_role: ""
  consequence_of_error: ""

scientific_operation:
  - ""

failure_modes:
  - id: "F#"
    rationale: ""

scientific_unit:
  proposed_unit: ""
  estimated_independent_units: 0   # 只数独立科学单位；LD 相关/同 locus 多 variant 不算独立

transformations:
  - type: "HIDE|SHIFT|CORRUPT|PERTURB|CONTRAST|ABSTAIN|CHOOSE|RECONSTRUCT|DIAGNOSE|JUDGE"
    target: ""
    parameters: {}

truth_source:
  type: "experimental|curated|reproduced|derived|simulated|consensus"
  description: ""
  independence: 0                  # 0-5：truth 是否独立于作者算法/输入（防"输入作者算法输入→复现作者算法输出→拿作者输出当 truth"循环）
  causal_discriminativeness: 0
  directness: 0
  # 三个新字段（P3 评审补强）：
  truth_independence: "high|medium|low|unresolved"      # low → 必须找独立 downstream validation（eQTL/MPRA/KO）否则 SALVAGE
  withheld_target_identifiability: "realization|distribution_only|unresolved"
    # realization=被隐藏结果本身可识别（可预测精确值）；distribution_only=只能预测分布/统计量
    # （P002 教训：染色质运动随机，"有 withheld future" ≠ "有可预测 truth"；distribution_only 应 salvage 成预测 MSD/diffusion 系数）
  data_availability_status: "A|B|C|unresolved"
    # A=原始数据可得（可造高质量题） B=仅 processed table C=数据不可得（降级/淘汰）

plausible_oracle:
  route: ""
  assumptions: []

likely_naives: []
confound_and_leakage_risks: []

hard_gates:
  scientific_reality:
    score: 0
    pass: false
  observability_prior:
    score: 0
    pass: false
  verifiability:
    score: 0
    pass: false
    status: "PASS|PROVISIONAL|FAIL"
    # PASS = raw/independent truth 位置已验证可访问
    # PROVISIONAL = 论文明确含可用 truth 源但数据可得性/重建未验证（availability_verified=false 时不得 PASS）
    # FAIL = 无非循环 truth 路径
  oracle_plausibility:
    score: 0
    pass: false

scores:
  scientific_importance: 0
  truth_quality: 0
  observability: 0
  frontier_gap_prior: 0
  naive_resistance: 0
  instance_scalability: 0
  external_validity_potential: 0
  leakage_confound_resistance: 0
  engineering_feasibility: 0
  total: 0

stage0_decision: "PRIME|STRONG|PROMISING|WEAK|REJECT|DIAGNOSTIC_ONLY|SALVAGE"
rejected:
  failed_gates: []
  reason: ""
  salvage:
    possible: false
    action: ""

stage1_validation_plan:
  observability_test: ""
  early_naive_probe: ""
  truth_validation: ""
  leakage_audit: ""

notes: ""
