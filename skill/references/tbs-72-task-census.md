# TBS 已 merge 任务蒸馏表（72 个，2026-08-23 从 main 分支拉取）

> 数据来源：harbor-framework/terminal-bench-science main 分支 git tree + 72 个 task.toml 元数据 + environment/tests 数据文件扩展名。

> 存储层全是 tabular（csv/json/npz baked into Docker），语义层才是数据类型。

> 数据生成方式三分法：真实观测+隐藏（外部效度型）／仿真+隐藏生成规则（反问题型）／真实+仿真混合。

## 全部任务

| 任务 | domain/field | 语义数据类型 | 任务性质 | 数据扩展名 |
|---|---|---|---|---|
| 3x2pt-inference | physical-sciences/astronomy | 天文学观测 | AI科学家(推断/发现/判断) | npz:14,json:1 |
| ambient-rna-correction | life-sciences/biology | 组学表格(RNA) | AI数据分析(处理/QC/管线) | gz:6,txt:2,npz:1 |
| amr-poisson-optimize | mathematical-sciences/applied-mathematics | 物理仿真/数值PDE/反问题+天文学观测+优化/运筹/算法 | 设计/控制/反问题(AI工程师) | - |
| animal-reid | life sciences/ecology | 成像(动物识别) | AI数据分析(图像识别) | txt:1,csv:1 |
| ankle-mri-findings | life-sciences/medicine | 成像(医学/显微/组织)+时序/信号 | AI科学家(推断/发现/判断) / AI数据分析(处理/QC/管线) | json:4,tsv:1 |
| baseline-free-localization | engineering-sciences/mechanical-engineering | 时序/信号 | 设计/控制/反问题(AI工程师) | npz:3,json:1 |
| betalactam-multimodal-transfer | life-sciences/biology | 组学表格(RNA/ChIP/ONT/基因组) | AI科学家(推断/发现/判断) | csv:8,txt:1,json:1 |
| cell-lineage-reconstruction | life sciences/biology | 组学表格(RNA/ChIP/ONT/基因组)+成像(医学/显微/组织)+时序/信号 | AI数据分析(处理/QC/管线) | gz:1,txt:1 |
| certified-sparse-regression | mathematical-sciences/operations-research | 优化/运筹/算法 | 设计/控制/反问题(AI工程师) | txt:2,json:1 |
| cilia-segmentation | life-sciences/biology | 成像(医学/显微/组织) | AI数据分析(处理/QC/管线) / 设计/控制/反问题(AI工程师) | tif:6,csv:3 |
| clinical-metadata-recovery | life-sciences/medicine | 组学表格(RNA/ChIP/ONT/基因组)+临床/知识恢复 | AI科学家(推断/发现/判断) / AI数据分析(处理/QC/管线) | tsv:6,gz:6,txt:2 |
| cmb-cross-inference | physical-sciences/astronomy | 时序/信号+天文学观测 | AI科学家(推断/发现/判断) | json:3,npz:2,txt:1 |
| dapi-he-alignment | life sciences/medicine | 组学表格(RNA/ChIP/ONT/基因组)+成像(医学/显微/组织) | AI数据分析(处理/QC/管线) | csv:15,tiff:6 |
| diag-chipseq | life sciences/biology | 组学表格(RNA/ChIP/ONT/基因组) | AI科学家(推断/发现/判断) / AI数据分析(处理/QC/管线) | tsv:9 |
| dna-storage-codec | mathematical-sciences/applied-mathematics | 时序/信号+优化/运筹/算法 | 设计/控制/反问题(AI工程师) | - |
| duan-thesis | earth sciences/geosciences | 地球/气候/环境观测 | 设计/控制/反问题(AI工程师) | - |
| eeg-erp-recovery | life-sciences/neuroscience | 时序/信号 | AI科学家(推断/发现/判断) | csv:15,tsv:2,npy:2,json:1 |
| energy-routing | mathematical-sciences/operations-research | 优化/运筹/算法 | 设计/控制/反问题(AI工程师) | csv:36 |
| finite-free-stam | / | 形式证明/定理 | 设计/控制/反问题(AI工程师) | json:2 |
| fly-body-tracking | life-sciences/neuroscience | 成像(医学/显微/组织)+时序/信号 | AI数据分析(处理/QC/管线) / 设计/控制/反问题(AI工程师) | mat:22,json:1 |
| foraging-cognitive-model | life-sciences/neuroscience | 时序/信号 | AI科学家(推断/发现/判断) | parquet:3,json:1 |
| frustrated-heisenberg-nqs | physical-sciences/physics | 物理仿真/数值PDE/反问题+优化/运筹/算法 | 设计/控制/反问题(AI工程师) | json:3 |
| gen-turan-paths | mathematical-sciences/formal-mathematics | 形式证明/定理 | 设计/控制/反问题(AI工程师) | json:2 |
| genomic-model-ranking | life-sciences/biology | 组学表格(RNA/ChIP/ONT/基因组)+时序/信号+统计/因果/ML方法论 | AI科学家(推断/发现/判断) / AI数据分析(处理/QC/管线) | csv:11,json:1 |
| geometric-pharmacophore-alignment | physical-sciences/chemistry | 分子/化学/材料结构 | 设计/控制/反问题(AI工程师) | json:3,pdb:1,sdf:1 |
| guided-wave-localization | engineering-sciences/mechanical-engineering | 时序/信号 | AI科学家(推断/发现/判断) / 设计/控制/反问题(AI工程师) | npz:4,json:3 |
| hbv-calibration-1 | earth sciences/geosciences | 时序/信号+地球/气候/环境观测+优化/运筹/算法 | AI科学家(推断/发现/判断) | csv:3 |
| highdim-mediation-debiasing | mathematical-sciences/statistics | 统计/因果/ML方法论 | AI科学家(推断/发现/判断) / AI数据分析(处理/QC/管线) | - |
| hysteretic-aquifer-control | earth-sciences/environmental-sciences | 时序/信号+物理仿真/数值PDE/反问题+统计/因果/ML方法论 | AI科学家(推断/发现/判断) | npz:5,csv:5,txt:2 |
| inelastic-constitutive-discovery | engineering sciences/mechanical engineering | 时序/信号+物理仿真/数值PDE/反问题 | AI科学家(推断/发现/判断) | csv:828,json:2 |
| inverse-lithography | physical-sciences/physics | 时序/信号+物理仿真/数值PDE/反问题+统计/因果/ML方法论 | AI数据分析(处理/QC/管线) / 设计/控制/反问题(AI工程师) | txt:2,npy:2,npz:1 |
| inverse-waveguide-shape | physical-sciences/physics | 物理仿真/数值PDE/反问题+优化/运筹/算法 | AI科学家(推断/发现/判断) / 设计/控制/反问题(AI工程师) | csv:39,json:14,txt:1 |
| koopman-mfg-id | mathematical-sciences/applied-mathematics | 物理仿真/数值PDE/反问题+优化/运筹/算法 | AI科学家(推断/发现/判断) | h5:3,json:1,npz:1 |
| leaky-bloch-meep | physical-sciences/physics | 物理仿真/数值PDE/反问题 | AI数据分析(处理/QC/管线) / 设计/控制/反问题(AI工程师) | txt:1 |
| linked-cell-suppression | mathematical-sciences/operations-research | 优化/运筹/算法 | 设计/控制/反问题(AI工程师) | csv:24,json:9 |
| localized-sspd-solver | mathematical-sciences/applied-mathematics | 优化/运筹/算法 | AI科学家(推断/发现/判断) / 设计/控制/反问题(AI工程师) | json:3 |
| longitudinal-clinical-agent | life-sciences/medicine | 临床/知识恢复 | AI数据分析(处理/QC/管线) | json:16 |
| masked-spherical-remap | earth-sciences/ocean-sciences | 时序/信号+地球/气候/环境观测 | AI数据分析(处理/QC/管线) | json:59,npz:49 |
| mendota-ice-phenology | earth-sciences/geosciences | 成像(医学/显微/组织)+地球/气候/环境观测 | AI数据分析(处理/QC/管线) | json:1 |
| microarch-modeling | engineering-sciences/electrical-engineering | 时序/信号 | AI科学家(推断/发现/判断) / 设计/控制/反问题(AI工程师) | json:4,csv:3 |
| mri-harmonization | life-sciences/neuroscience | 成像(医学/显微/组织)+时序/信号 | AI数据分析(处理/QC/管线) | csv:8,json:3,txt:1 |
| nanoindentation-property-extraction | physical-sciences/materials-science | 物理仿真/数值PDE/反问题 | AI科学家(推断/发现/判断) | json:1 |
| navigation-sensor-calibration | engineering-sciences/electrical-engineering | 时序/信号+优化/运筹/算法+统计/因果/ML方法论 | 设计/控制/反问题(AI工程师) | csv:38,json:10 |
| neo-orbit-determination | physical-sciences/astronomy | 物理仿真/数值PDE/反问题+天文学观测 | AI科学家(推断/发现/判断) / AI数据分析(处理/QC/管线) | txt:3,json:2 |
| noisy-blackbox-optimization | mathematical-sciences/operations-research | 优化/运筹/算法 | 设计/控制/反问题(AI工程师) | json:3,txt:3 |
| ode-law-discovery | mathematical-sciences/applied-mathematics | 时序/信号+物理仿真/数值PDE/反问题+统计/因果/ML方法论 | AI科学家(推断/发现/判断) | csv:6,json:3 |
| onsager-ising-lean | mathematical-sciences/formal-mathematics | 时序/信号+优化/运筹/算法+形式证明/定理 | AI科学家(推断/发现/判断) / 设计/控制/反问题(AI工程师) | json:2 |
| ont-tn-qc | life sciences/biology | 组学表格(RNA/ChIP/ONT/基因组)+临床/知识恢复 | AI数据分析(处理/QC/管线) | json:1 |
| partial-reflector | physical-sciences/physics | 物理仿真/数值PDE/反问题+优化/运筹/算法 | 设计/控制/反问题(AI工程师) | - |
| protein-active-learning | life-sciences/biology | 时序/信号+分子/化学/材料结构 | AI科学家(推断/发现/判断) / 设计/控制/反问题(AI工程师) | csv:7,json:2,fasta:1,pdb:1 |
| qsm-reconstruction | life sciences/neuroscience | 成像(医学/显微/组织) | AI数据分析(处理/QC/管线) | gz:3,txt:1 |
| rdkit-ic-constraints | physical-sciences/chemistry | 分子/化学/材料结构 | 设计/控制/反问题(AI工程师) | json:1 |
| reactor-safety-control | engineering-sciences/chemical-engineering | 物理仿真/数值PDE/反问题 | 设计/控制/反问题(AI工程师) | json:7,txt:1 |
| regularized-game-proof | mathematical-sciences/operations-research | 优化/运筹/算法+形式证明/定理 | 设计/控制/反问题(AI工程师) | json:2 |
| rolling-shutter-oma | engineering sciences/civil engineering | 时序/信号 | AI科学家(推断/发现/判断) | json:1,txt:1 |
| rv-astrometry-fitting | physical-sciences/astronomy | 天文学观测 | AI科学家(推断/发现/判断) | csv:8,txt:3 |
| si-fracture-fbc | physical-sciences/materials-science | 时序/信号+物理仿真/数值PDE/反问题+分子/化学/材料结构 | AI科学家(推断/发现/判断) / 设计/控制/反问题(AI工程师) | json:3,npz:2,txt:1 |
| small-area-equivalence | mathematical-sciences/statistics | 统计/因果/ML方法论+临床/知识恢复 | AI科学家(推断/发现/判断) / 设计/控制/反问题(AI工程师) | gz:12,csv:5,json:4,npz:1 |
| sparse-network-assimilation | earth-sciences/atmospheric-sciences | 时序/信号 | AI科学家(推断/发现/判断) | npz:2,json:2 |
| spatial-cell-annotation | life-sciences/medicine | 组学表格(RNA/ChIP/ONT/基因组)+成像(医学/显微/组织) | AI数据分析(处理/QC/管线) | csv:4,txt:1,npz:1 |
| spin-glass-groundstate | physical-sciences/physics | 物理仿真/数值PDE/反问题+形式证明/定理 | 设计/控制/反问题(AI工程师) | json:13 |
| stacking-disorder-diffraction | physical-sciences/materials-science | 时序/信号+物理仿真/数值PDE/反问题 | AI科学家(推断/发现/判断) / AI数据分析(处理/QC/管线) | json:2,npz:1 |
| stereo-dem-icesat2 | earth sciences/geosciences | 时序/信号+地球/气候/环境观测 | AI数据分析(处理/QC/管线) / 设计/控制/反问题(AI工程师) | txt:2,parquet:2 |
| supraglacial-lake-classification | earth-sciences/geosciences | 成像(医学/显微/组织)+地球/气候/环境观测 | AI数据分析(处理/QC/管线) | csv:1 |
| symbolic-regression | mathematical-sciences/statistics | 统计/因果/ML方法论 | AI科学家(推断/发现/判断) | npz:3 |
| tamp-skill-planning | engineering-sciences/mechanical-engineering | 优化/运筹/算法 | 设计/控制/反问题(AI工程师) | json:303,npz:200,gz:2 |
| tess-transit-vetting | physical-sciences/astronomy | 时序/信号+天文学观测 | AI科学家(推断/发现/判断) / 设计/控制/反问题(AI工程师) | csv:24,json:2 |
| traffic-flux-inversion | mathematical-sciences/applied-mathematics | 时序/信号+物理仿真/数值PDE/反问题 | AI科学家(推断/发现/判断) / 设计/控制/反问题(AI工程师) | npz:36,json:1 |
| tumor-immune-interface | life-sciences/medicine | 组学表格(RNA/ChIP/ONT/基因组)+成像(医学/显微/组织) | AI科学家(推断/发现/判断) / AI数据分析(处理/QC/管线) | csv:1,txt:1 |
| variable-star-vetting | physical-sciences/astronomy | 时序/信号+天文学观测 | AI科学家(推断/发现/判断) / AI数据分析(处理/QC/管线) | csv:101 |
| virtual-baseline-localization | engineering-sciences/mechanical-engineering | 时序/信号 | 实验设计/主动学习 | npz:5,json:1 |
| xrd-multiphase-qpa | physical-sciences/materials-science | 物理仿真/数值PDE/反问题 | AI科学家(推断/发现/判断) | cif:21,json:2 |

## 语义数据类型分布（一级）

- 时序/信号: 25
- 物理仿真/数值PDE/反问题: 11
- 组学表格(RNA/ChIP/ONT/基因组): 9
- 成像(医学/显微/组织): 7
- 优化/运筹/算法: 7
- 统计/因果/ML方法论: 3
- 天文学观测: 2
- 形式证明/定理: 2
- 分子/化学/材料结构: 2
- 组学表格(RNA): 1
- 成像(动物识别): 1
- 地球/气候/环境观测: 1
- 临床/知识恢复: 1

## 任务性质分布

- 设计/控制/反问题(AI工程师): 19
- AI科学家(推断/发现/判断): 16
- AI数据分析(处理/QC/管线): 11
- AI科学家(推断/发现/判断) / 设计/控制/反问题(AI工程师): 10
- AI科学家(推断/发现/判断) / AI数据分析(处理/QC/管线): 9
- AI数据分析(处理/QC/管线) / 设计/控制/反问题(AI工程师): 5
- AI数据分析(图像识别): 1
- 实验设计/主动学习: 1