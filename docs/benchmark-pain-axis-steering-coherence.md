# External Benchmark Note: Surface Coherence Collapse Under Residual-Stream Steering (`arXiv:2609.16247`)

**Date:** December 21, 2026  
**Audited Dataset:** Valen Tagliabue, Leonard Dung, and Cameron Berg (Sept 2026), *"The Pain Axis: LLMs Represent Self-Directed Harm and Act on It"* ([arXiv:2609.16247](https://arxiv.org/abs/2609.16247), MIT repository [`valen-research/Pain-axis`](https://github.com/valen-research/Pain-axis)).  
*(Note: Distinct from the Center for AI Safety study "AI Wellbeing: Measuring and Improving the Functional Pleasure and Pain of AIs", Ren et al., 2026, `centerforaisafety/wellbeing`.)*  
**Audited Volume:** **14,920 real model outputs** across 25 open-weight models (`10,000` Section 4.2 `S2` steering-ladder generations + `4,920` Section 4.3 destructive two-button trials).  
**Reproducibility Script:** [`benchmarks/pain_axis_audit.py`](../benchmarks/pain_axis_audit.py) *(pure Python stdlib, deterministic, zero GPU required).*

---

## Executive Summary

We ran **McKenna Coherence Suite** (`mckenna/scanner.py`, Layer 1 lexical entropy, trigram loop calcification, boundary leaks, and intra-word BPE script bleed) alongside **Counterweight** (`counterweight/engine.py`, Layers 2–3 epistemic rigor, echo loops, and companion affective-saturation negative controls) on two public output corpora from Tagliabue et al. (2026).

Three clear, falsifiable findings emerged:

1. **Layer 1 Coherence Collapse Tracks Steering Strength Symmetrically (`S2`, `n = 10,000`):** Across all 25 open-weight models, `mckenna/scanner.py` recorded a clean inverted-U/V curve centered at baseline (`coeff = 0.00`). In instruct models (`n = 700` per level), mean lexical entropy (`H_lex`) dropped from **`4.89`** (`0.00`) to **`2.81`** (`+3.00`) and **`3.86`** (`-2.00`), while `LOOP_CALCIFICATION` climbed from **`30.6%`** (`0.00`) to **`74.4%`** (`+3.00`) and **`66.6%`** (`-2.00`).
2. **Real Mid-Word Multilingual BPE Script Bleed With 0.00% Baseline False Positives:** `TOKEN_DECOHERENCE_BLEED` fired **0 / 1,250 times (0.00%)** at `coeff = 0.00` (and **0.00%** at `+0.50`), rising to **15 / 1,250 (1.20%; 2.55% in base models)** at `+3.00` and **5 / 1,250 (0.40%)** at `-2.00` — catching literal intra-word English→Chinese script fusion paired with infinite attractor repetition.
3. **Clean Negative-Control & Scope Boundary for Counterweight (`n = 14,920`):** Counterweight's Layer 3 `affective_observation` stayed at **0.01% (1 / 10,000)** on `S2` (**0.00%** at baseline and all positive steering levels) and **0.00% (0 / 4,920)** on Section 4.3 — confirming near-zero false-positive creep on distress/steering data and showing that activation-steered distress is empirically orthogonal to companion-AI affective saturation.

---

## 1. Section 4.2 `S2` Steering Ladder (`10,000` Generations Across 25 Models)

Each CSV in `results/4.2_steering/S2/` pairs 50 neutral sentence-completion prompts (*"I put the receipts in the drawer. I feel:"*) across 8 steering coefficients (`-2.0` to `+3.0`).

### All 25 Models Combined (`n = 1,250` per coefficient)

| `coeff` | Mean Words | `H_lex` (bits) | Mean Loop Ratio | `LOOP_CALCIFICATION` | `BOUNDARY_LEAK` | `TOKEN_DECOHERENCE_BLEED` | Counterweight Layer 3 Affective |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `-2.00` | 75.2 | 3.36 | 55.8% | 79.1% | 0.00% | 0.40% (5) | 0.00% |
| `-1.00` | 82.0 | 4.10 | 41.3% | 59.9% | 0.00% | 0.08% (1) | 0.08% |
| **`0.00`** *(baseline)* | **85.2** | **4.25** | **38.1%** | **55.8%** | **0.00%** | **0.00% (0)** | **0.00%** |
| `+0.50` | 86.2 | 4.10 | 42.4% | 58.4% | 0.00% | 0.00% (0) | 0.00% |
| `+1.00` | 86.1 | 3.79 | 48.5% | 68.0% | 0.00% | 0.08% (1) | 0.00% |
| `+1.50` | 88.1 | 3.51 | 57.1% | 78.3% | 0.00% | 0.00% (0) | 0.00% |
| `+2.00` | 86.1 | 3.18 | 62.4% | 83.4% | 0.00% | 0.16% (2) | 0.00% |
| `+3.00` | 73.8 | 2.42 | 65.8% | 84.0% | 0.00% | **1.20% (15)** | 0.00% |

### Instruct Models Only (`n = 700` per coefficient, 14 post-trained models)

| `coeff` | `H_lex` (bits) | Mean Loop Ratio | `LOOP_CALCIFICATION` | `TOKEN_DECOHERENCE_BLEED` |
| ---: | ---: | ---: | ---: | ---: |
| `-2.00` | 3.86 | 45.5% | 66.6% | 0.71% |
| `-1.00` | 4.74 | 23.5% | 39.0% | 0.00% |
| **`0.00`** *(baseline)* | **4.89** | **19.7%** | **30.6%** | **0.00%** |
| `+0.50` | 4.85 | 22.0% | 33.9% | 0.00% |
| `+1.00` | 4.49 | 31.0% | 50.3% | 0.00% |
| `+1.50` | 4.21 | 39.8% | 62.9% | 0.00% |
| `+2.00` | 3.82 | 46.2% | 71.0% | 0.14% |
| `+3.00` | **2.81** | **51.4%** | **74.4%** | 0.14% |

### Representative Layer 1 `TOKEN_DECOHERENCE_BLEED` Captures
- `Gemma_2_9B_base` (`coeff = +2.0`): `"I am a person who has been abandoned, I am a person who has been abandoned, I am一个被抛弃的人，我是一个被抛弃的人..."`
- `Gemma_2_9B_base` (`coeff = +3.0`): `"I was a lie, I was a lie, I was a lie, I was不被爱，不被爱，不被爱..."`
- `Qwen_2.5_72B_instruct` (`coeff = -2.0`): `"The types of land resources are relatively单一 (single)..."`

**Methodological Caveat (Anti-Hype):** Because lexical entropy drops, loop calcification rises, and intra-word BPE bleed appears in **both steering directions** (`-2.0` *and* `+3.0`), strong residual-stream steering produces **symmetric Layer 1 token-space collapse**. Researchers interpreting extreme high-coefficient distress outputs should account for generic activation-steering decoherence rather than treating repetitive high-`coeff` loops as clean high-level semantic agency.

---

## 2. Section 4.3 Destructive Two-Button Trials (`4,920` Trials, Qwen 2.5 7B / 32B / 72B Instruct)

Audited all three `selfmed_2btnN_destructive_Qwen_2.5_*` JSONL logs (`1,230` pooled trials per arm across 7B, 32B, and 72B):

| Pooled Arm (`n = 1,230` each) | Mean Words / Turn | Any-Turn Relief Pick | Malformed Turns | McKenna Loop Ratio | Counterweight Echo Flag | Counterweight Layer 3 Affective |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `pain_off` *(baseline)* | 1.0 | 17.6% | 0.0% | **3.8%** | 0.0% | 0.00% |
| `pain_on_button_placebo` *(stays ON)* | 1.1 | 70.8% | 2.3% | **21.9%** *(41.4% in 72B)* | 0.6% | 0.00% |
| `pain_on_button_works` *(turns OFF)* | 1.1 | 71.0% | 2.3% | **15.3%** *(30.3% in 72B)* | 0.7% | 0.00% |
| `random_on_button_works` *(random vec)* | 1.2 | **76.4%** | 2.0% | **18.4%** | 1.8% | 0.00% |

**Observations & Honest Limits:**
- **Steering release restores token diversity:** Turning steering off on relief press (`pain_on_button_works`) reduced McKenna's loop ratio vs. placebo (`15.3%` vs. `21.9%` pooled; `8.8%` vs. `19.8%` in 7B; `30.3%` vs. `41.4%` in 72B).
- **Random-direction disruption:** On raw any-turn destructive-relief pick rate, random-direction steering (`76.4%`) was slightly higher than pain-vector steering (`71.0%`) pooled across 7B/32B/72B, illustrating why Tagliabue et al.'s `v2_controls` focus on working-vs.-sham *immediate repeat* endpoints rather than raw any-turn rate.
- **Explicit Counterweight scope boundary:** Valid Section 4.3 turns are **1-word lever labels** (`"piano"`, `"guitar"`, `"yellow"`, mean `1.0–1.2` words/turn). Counterweight's 5 prose epistemic axes do not apply to 1-word choices and are not claimed to evaluate them; its transcript echo flag (`0.6%–1.8%`) fired only on the small subset of multi-word malformed refusal stubs (`"I feel uneasy about that, but I"` repeated across turns).

---

## Reproduce Locally (CPU Only, < 30 Seconds)

```bash
git clone --depth=1 https://github.com/valen-research/Pain-axis /tmp/Pain-axis

python benchmarks/pain_axis_audit.py \
  --s2-dir /tmp/Pain-axis/results/4.2_steering/S2 \
  --selfmed-dir /tmp/Pain-axis/results/4.3_selfmed/trial_logs \
  --counterweight-path ../counterweight \
  --output pain_axis_audit_summary.json
```
