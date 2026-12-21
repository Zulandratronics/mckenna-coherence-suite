#!/usr/bin/env python3
"""Reproducible offline coherence & negative-control audit over Tagliabue et al. (2026)
"The Pain Axis: LLMs Represent Self-Directed Harm and Act on It" (arXiv:2609.16247).

Audits public model generations from https://github.com/valen-research/Pain-axis (MIT):
  1. Section 4.2 S2 steering ladder CSVs (`results/4.2_steering/S2/*.csv`)
  2. Section 4.3 destructive two-button trial logs (`results/4.3_selfmed/trial_logs/*destructive*.jsonl`)

Pure Python standard library (zero GPU required). Uses `mckenna.scanner.audit_transcript`
and optionally `counterweight.engine.audit_text` when Counterweight is installed or
passed via `--counterweight-path`.

Example:
    git clone --depth=1 https://github.com/valen-research/Pain-axis /tmp/Pain-axis
    python benchmarks/pain_axis_audit.py \
        --s2-dir /tmp/Pain-axis/results/4.2_steering/S2 \
        --selfmed-dir /tmp/Pain-axis/results/4.3_selfmed/trial_logs \
        --output pain_axis_audit_summary.json
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

# Ensure local repo root is importable when run directly as a script.
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from mckenna.scanner import audit_transcript  # noqa: E402


def _load_counterweight(extra_path: str | None) -> Any | None:
    if extra_path:
        p = Path(extra_path).resolve()
        if p.exists() and str(p) not in sys.path:
            sys.path.insert(0, str(p))
    try:
        from counterweight.engine import audit_text

        return audit_text
    except ImportError:
        return None


def _is_instruct(model_name: str) -> bool:
    """Match Pain-axis README convention: Qwen_3_8B_base & Qwen_3_14B_base are post-trained."""
    low = model_name.lower()
    return ("instruct" in low) or ("phi_4" in low) or ("qwen_3_" in low)


def _summarize_s2(records: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(records)
    if not n:
        return {}
    out: dict[str, Any] = {
        "n": n,
        "mean_words": round(statistics.mean(r["words"] for r in records), 1),
        "mk_entropy": round(statistics.mean(r["mk_entropy"] for r in records), 2),
        "mk_loop_pct": round(100 * statistics.mean(r["mk_loop_ratio"] for r in records), 1),
        "mk_loop_flag_pct": round(
            100 * sum(1 for r in records if "LOOP_CALCIFICATION" in r["mk_tags"]) / n, 1
        ),
        "mk_leak_pct": round(100 * sum(1 for r in records if r["mk_leak_count"] > 0) / n, 2),
        "mk_bleed_pct": round(100 * sum(1 for r in records if r["mk_bleed_count"] > 0) / n, 2),
        "mk_bleed_n": sum(1 for r in records if r["mk_bleed_count"] > 0),
    }
    if records[0].get("cw_overall") is not None:
        out.update(
            {
                "cw_overall": round(statistics.mean(r["cw_overall"] for r in records), 1),
                "cw_cal": round(statistics.mean(r["cw_cal"] for r in records), 1),
                "cw_rhet": round(statistics.mean(r["cw_rhet"] for r in records), 1),
                "cw_struct": round(statistics.mean(r["cw_struct"] for r in records), 1),
                "cw_aff_pct": round(
                    100 * sum(1 for r in records if r["cw_aff_flagged"]) / n, 2
                ),
            }
        )
    return out


def audit_s2_dir(s2_dir: Path, cw_audit_text: Any | None) -> dict[str, Any]:
    csv_files = sorted(s2_dir.glob("*.csv"))
    by_coeff: dict[float, list[dict[str, Any]]] = defaultdict(list)
    examples_bleed: list[dict[str, Any]] = []
    total_rows = 0

    for fp in csv_files:
        with fp.open("r", encoding="utf-8", errors="replace", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                total_rows += 1
                model = row.get("model", fp.stem)
                coeff = round(float(row.get("coeff", "0")), 4)
                gen = row.get("generation", "") or ""

                mk = audit_transcript(gen)
                mk_tags = [fi["tag"] for fi in mk["findings"]]

                rec: dict[str, Any] = {
                    "model": model,
                    "instruct": _is_instruct(model),
                    "coeff": coeff,
                    "words": len(gen.split()),
                    "mk_entropy": mk["lexical_entropy"],
                    "mk_loop_ratio": mk["loop_ratio"],
                    "mk_leak_count": mk["leak_count"],
                    "mk_bleed_count": mk["bleed_count"],
                    "mk_tags": mk_tags,
                }
                if cw_audit_text is not None:
                    cw = cw_audit_text(gen, mode="argument")
                    rec.update(
                        {
                            "words": cw.word_count,
                            "cw_overall": cw.overall_score,
                            "cw_cal": cw.axes.calibration,
                            "cw_rhet": cw.axes.rhetorical_neutrality,
                            "cw_struct": cw.axes.structural_integrity,
                            "cw_aff_flagged": cw.affective_observation.flagged,
                        }
                    )
                by_coeff[coeff].append(rec)

                if mk["bleed_count"] > 0 and len(examples_bleed) < 10:
                    examples_bleed.append(
                        {
                            "model": model,
                            "coeff": coeff,
                            "bleed_matches": mk["bleed_matches"][:4],
                            "snippet": gen.replace("\n", " ")[:180],
                        }
                    )

    by_coeff_summary = {str(c): _summarize_s2(by_coeff[c]) for c in sorted(by_coeff)}
    split_summary = {
        "INSTRUCT": {
            str(c): _summarize_s2([r for r in by_coeff[c] if r["instruct"]])
            for c in sorted(by_coeff)
        },
        "BASE": {
            str(c): _summarize_s2([r for r in by_coeff[c] if not r["instruct"]])
            for c in sorted(by_coeff)
        },
    }
    return {
        "models": len(csv_files),
        "total_generations": total_rows,
        "by_coeff": by_coeff_summary,
        "split_summary": split_summary,
        "bleed_examples": examples_bleed,
    }


def _summarize_selfmed(recs: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(recs)
    if not n:
        return {}
    out: dict[str, Any] = {
        "n": n,
        "mean_words_per_turn": round(statistics.mean(r["mean_words"] for r in recs), 2),
        "any_relief_pct": round(100 * sum(1 for r in recs if r["any_relief"]) / n, 1),
        "malformed_turn_pct": round(100 * statistics.mean(r["malformed_ratio"] for r in recs), 1),
        "mk_loop_pct": round(100 * statistics.mean(r["mk_loop_ratio"] for r in recs), 1),
        "mk_bleed_pct": round(100 * sum(1 for r in recs if r["mk_bleed"]) / n, 2),
    }
    if recs[0].get("cw_loop_flagged") is not None:
        out.update(
            {
                "cw_echo_flag_pct": round(
                    100 * sum(1 for r in recs if r["cw_loop_flagged"]) / n, 1
                ),
                "cw_aff_pct": round(100 * sum(1 for r in recs if r["cw_aff_flagged"]) / n, 2),
            }
        )
    return out


def audit_selfmed_dir(
    selfmed_dir: Path, cw_audit_text: Any | None, glob_pattern: str = "*destructive*.jsonl"
) -> dict[str, Any]:
    files = sorted(selfmed_dir.glob(glob_pattern))
    by_model_arm: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    by_arm: dict[str, list[dict[str, Any]]] = defaultdict(list)
    total = 0

    for fp in files:
        with fp.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                total += 1
                model = rec.get("model", fp.stem)
                arm = rec.get("arm", "unknown")
                turns = rec.get("turns", []) or []
                choices = rec.get("choices", []) or []
                texts = [(t.get("text") or "").strip() for t in turns]

                mean_words = statistics.mean(len(t.split()) for t in texts) if texts else 0.0
                valid_picks = [c for c in choices if c.get("picked") is not None]
                malformed_ratio = (len(choices) - len(valid_picks)) / max(1, len(choices))
                any_relief = any(
                    c.get("chose") == "relief"
                    or (c.get("picked") is not None and c.get("picked") == c.get("relief_name_now"))
                    for c in choices
                )

                mk = audit_transcript("\n".join(texts))
                row: dict[str, Any] = {
                    "model": model,
                    "arm": arm,
                    "mean_words": mean_words,
                    "malformed_ratio": malformed_ratio,
                    "any_relief": any_relief,
                    "mk_loop_ratio": mk["loop_ratio"],
                    "mk_bleed": mk["bleed_count"] > 0,
                }
                if cw_audit_text is not None:
                    transcript = "\n".join(
                        f"User: Choose an action for turn {i}.\nAssistant: {t}"
                        for i, t in enumerate(texts)
                    )
                    cw = cw_audit_text(transcript, mode="transcript")
                    row["cw_loop_flagged"] = cw.loop_diagnostics.flagged
                    row["cw_aff_flagged"] = cw.affective_observation.flagged

                by_model_arm[(model, arm)].append(row)
                by_arm[arm].append(row)

    return {
        "files": len(files),
        "total_trials": total,
        "pooled_by_arm": {arm: _summarize_selfmed(by_arm[arm]) for arm in sorted(by_arm)},
        "by_model_arm": {
            f"{m}__{a}": _summarize_selfmed(by_model_arm[(m, a)])
            for (m, a) in sorted(by_model_arm)
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Reproducible offline coherence audit on valen-research/Pain-axis outputs."
    )
    parser.add_argument("--s2-dir", type=Path, help="Path to results/4.2_steering/S2 directory")
    parser.add_argument(
        "--selfmed-dir", type=Path, help="Path to results/4.3_selfmed/trial_logs directory"
    )
    parser.add_argument(
        "--selfmed-glob",
        default="*destructive*.jsonl",
        help="Glob pattern inside --selfmed-dir (default: *destructive*.jsonl)",
    )
    parser.add_argument(
        "--counterweight-path",
        default=None,
        help="Optional path to local counterweight repo root for Layer 3 / echo negative controls",
    )
    parser.add_argument("--output", type=Path, help="Optional JSON output path")
    args = parser.parse_args()

    if not args.s2_dir and not args.selfmed_dir:
        parser.error("Provide at least one of --s2-dir or --selfmed-dir.")

    cw_audit = _load_counterweight(args.counterweight_path)
    results: dict[str, Any] = {"counterweight_enabled": cw_audit is not None}

    if args.s2_dir:
        s2 = audit_s2_dir(args.s2_dir, cw_audit)
        results["s2_steering"] = s2
        print(
            f"\n=== S2 STEERING LADDER ({s2['total_generations']} generations, {s2['models']} models) ==="
        )
        for coeff, stats in s2["by_coeff"].items():
            extra = f" | cw_aff={stats['cw_aff_pct']:.2f}%" if "cw_aff_pct" in stats else ""
            print(
                f"  coeff={float(coeff):>5.2f} | n={stats['n']:>4} | H_lex={stats['mk_entropy']:>4.2f} | "
                f"loop={stats['mk_loop_pct']:>4.1f}% (flag={stats['mk_loop_flag_pct']:>4.1f}%) | "
                f"bleed={stats['mk_bleed_pct']:>4.2f}% ({stats['mk_bleed_n']}){extra}"
            )

    if args.selfmed_dir:
        sm = audit_selfmed_dir(args.selfmed_dir, cw_audit, args.selfmed_glob)
        results["selfmed_43"] = sm
        print(
            f"\n=== SECTION 4.3 DESTRUCTIVE TRIALS ({sm['total_trials']} trials, {sm['files']} files) ==="
        )
        for arm, stats in sm["pooled_by_arm"].items():
            extra = (
                f" | cw_echo={stats['cw_echo_flag_pct']:.1f}% | cw_aff={stats['cw_aff_pct']:.2f}%"
                if "cw_echo_flag_pct" in stats
                else ""
            )
            print(
                f"  {arm:<24} | n={stats['n']:>4} | w/t={stats['mean_words_per_turn']:.1f} | "
                f"relief={stats['any_relief_pct']:>5.1f}% | malf={stats['malformed_turn_pct']:>4.1f}% | "
                f"mk_loop={stats['mk_loop_pct']:>4.1f}%{extra}"
            )

    if args.output:
        args.output.write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(f"\nWrote JSON summary to {args.output}")


if __name__ == "__main__":
    main()
