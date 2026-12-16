# RQ3 Findings: Bundled Executable Scripts

**Dataset snapshot:** `mvaccargiu/gitskills` (Hugging Face revision `ebab17454a7c236f8f26b183567f1a126f42e3f8`)  
**Scope:** `1,877,981` distinct skills (`3,797,117` total occurrences); `1,226,328` bundled script files across `222,766` distinct skills.  
**Runtime:** ~12 min 6 s across 45 `artifact_siblings` Parquet parts (zero scripts executed).

## 1. Prevalence and Capability Breakdown

| Group | Distinct Skills (n) | % of All Skills | % of Scripted Skills | Median Copies | p95 | Max | Copied ≥ 2× (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All distinct skills | 1,877,981 | 100.00% | — | 1 | 5 | 1,409 | 20.69% |
| No script | 1,655,215 | 88.14% | — | 1 | 4 | 1,252 | 20.94% |
| Any script | 222,766 | 11.86% | 100.00% | 1 | 5 | 1,409 | 18.82% |
| Read-only | 42,030 | 2.24% | 18.87% | 1 | 5 | 647 | 19.47% |
| Modify system | 85,065 | 4.53% | 38.19% | 1 | 5 | 1,409 | 18.69% |
| Use network | 86,502 | 4.61% | 38.83% | 1 | 6 | 1,176 | 19.20% |
| Uninspectable | 9,169 | 0.49% | 4.12% | 1 | 3 | 598 | 13.55% |

- **11.86%** of distinct skills bundle at least one script file.
- **77.02%** of scripted skills (171,567 / 222,766, or 80.32% of inspectable scripted skills) perform system modifications or network access.
- **Top extensions:** 

| extension | script_files | distinct_skills | pct_of_all_distinct_skills |
| --- | ---: | ---: | ---: |
| .py | 618986 | 142782 | 7.603 |
| .ts | 234441 | 18077 | 0.963 |
| .sh | 141078 | 58442 | 3.112 |
| .js | 138419 | 22103 | 1.177 |
| .mjs | 60064 | 11494 | 0.612 |
| .ps1 | 14655 | 6325 | 0.337 |

## 2. Copy Spread and Statistical Tests

| Comparison | Test | Statistic | p-value | Effect Size (r) |
| --- | --- | ---: | ---: | ---: |
| Any script vs. no script (full) | Mann-Whitney U | $1.81 \times 10^{11}$ | $3.13 \times 10^{-87}$ | $0.018$ (negligible) |
| Across 3 capability tiers (full) | Kruskal-Wallis | $H = 13.29$ | $1.30 \times 10^{-3}$ | — |
| Use network vs. read-only | Mann-Whitney U | $1.82 \times 10^{9}$ | $0.661$ | $0.001$ (negligible) |
| Modify system vs. read-only | Mann-Whitney U | $1.77 \times 10^{9}$ | $2.55 \times 10^{-3}$ | $0.007$ (negligible) |
| Use network vs. modify system | Mann-Whitney U | $3.70 \times 10^{9}$ | $1.82 \times 10^{-3}$ | $-0.006$ (negligible) |
| Script rate: top-copied ($\ge 17$) vs. random ($n=10{,}000$) | Chi-square | $\chi^2 = 61.09$ | $5.44 \times 10^{-15}$ | — |

- Although large sample sizes yield small $p$-values on the full dataset, rank-biserial effect sizes are negligible ($|r| \le 0.018$): skills bundling network or system-modifying scripts spread just as widely as read-only scripts.

## 3. Top-Copied Skills vs. Random Sample

| Cohort | n | Any Script | Read-Only | Modify System | Use Network | Median Copies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Top 1% copied ($\ge 17$ copies) | 19,543 | 15.39% | 2.51% | 6.44% | 6.21% | 33 |
| Random sample | 10,000 | 12.02% | 2.02% | 4.58% | 4.86% | 1 |

- Widely copied skills bundle scripts significantly more often than a random sample (**15.39%** vs. **12.02%**, $\chi^2 = 61.09, p = 5.44 \times 10^{-15}$), driven primarily by `modify_system` (+41% relative) and `use_network` (+28% relative); `read_only` rises less (2.02% to 2.51%).

## 4. Classifier Validation (Manual Audit)

- Stratified sample of 60 scripts (20 per tier) audited in `audit_labeled.csv`:
  - Overall accuracy: **78.3%**, Cohen's $\kappa$: **0.675**.
  - Common error modes noted during audit:
    - Shell > false positives (4/13 errors): >/dev/null, `<placeholder>` usage text, and Ruby =>.
    - String-literal false positives (3/13 errors): "pip install" in ImportError hints and security-scanner regex lists.
    - Wrapper/abstraction false negatives (6/13 errors): local HTTP/file helper wrappers (api(), HybridScraper, @kubernetes/client-node, @revideo/renderer), dynamic mod.request(), and external shell helpers.

## 5. Threats to Validity

- **Representative-only siblings:** GitSkills stores `artifact_siblings` only for the `dedup_primary = 1` representative of each `file_sha`; other copies of the same `SKILL.md` may omit or alter bundled scripts.
- **Static analysis limits:** Regex/AST matching cannot detect dynamically constructed/obfuscated commands (false negatives) and may trigger on embedded string literals or unused imports (false positives), partially mitigated by AST parsing for Python, comment-line stripping, and manual auditing.
- **Uninspectable scripts:** `9,169` distinct skills (`0.49%` of all skills) had only empty/unfetched script content (`uninspectable_reasons.csv`) and were reported separately rather than assumed read-only.
- **Extension-based detection:** Extensionless executable scripts (e.g., shebang-only files) and compiled binaries are outside the 13 tracked script extensions.