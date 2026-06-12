#!/usr/bin/env python3
"""
Run quality eval suites (tasks 12.1–12.4).

Requires:
  - .env with SILICONFLOW_API_KEY (retrieval / rerank)
  - For --suite llm-comparison: DEEPSEEK_API_KEY and/or DASHSCOPE_API_KEY
  - Indexed papers: upload benchmark PDFs and fill docs/eval/paper_map.json

Usage:
  py -3.14 scripts/run_eval.py --suite retrieval
  py -3.14 scripts/run_eval.py --suite table-qa
  py -3.14 scripts/run_eval.py --suite figure-linkage
  py -3.14 scripts/run_eval.py --suite llm-comparison
  py -3.14 scripts/run_eval.py --suite ragas
  py -3.14 scripts/run_eval.py --suite retrieval-ablation
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "docs" / "eval"
BACKEND = ROOT / "backend"
PAPER_MAP = EVAL / "paper_map.json"
RESULTS = EVAL / "results.json"

sys.path.insert(0, str(BACKEND))


def _load_jsonl(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def _load_paper_map() -> dict[str, str]:
    if PAPER_MAP.exists():
        return json.loads(PAPER_MAP.read_text(encoding="utf-8"))
    return {}


def _keyword_hit(chunks: list[dict], keywords: list[str]) -> bool:
    text = " ".join(c.get("text", "") or "" for c in chunks).lower()
    return any(kw.lower() in text for kw in keywords)


def _append_results(suite: str, payload: dict) -> None:
    existing: dict = {"runs": []}
    if RESULTS.exists():
        existing = json.loads(RESULTS.read_text(encoding="utf-8"))
    existing["runs"].append(
        {
            "suite": suite,
            "at": datetime.now(timezone.utc).isoformat(),
            **payload,
        }
    )
    RESULTS.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {RESULTS}")


async def _retrieval_suite() -> dict:
    from app.services.rag.retriever import retrieve_chunks

    cases = _load_jsonl(EVAL / "cross_lingual_retrieval.jsonl")
    paper_map = _load_paper_map()
    hits = 0
    details = []

    for case in cases:
        paper_id = paper_map.get(case["arxiv_id"])
        if not paper_id:
            details.append({**case, "status": "skip_no_paper_id"})
            continue
        chunks = await retrieve_chunks(case["query_zh"], paper_id=paper_id)
        ok = _keyword_hit(chunks[:25], case["expected_keywords_en"])
        if ok:
            hits += 1
        details.append(
            {
                "id": case["id"],
                "arxiv_id": case["arxiv_id"],
                "hit": ok,
                "top_chunk_preview": (chunks[0].get("text", "")[:120] if chunks else ""),
            }
        )

    scored = [d for d in details if d.get("hit") is not None or "hit" in d]
    total = len([d for d in details if d.get("status") != "skip_no_paper_id"])
    recall = hits / total if total else 0.0
    return {"recall_at_25": recall, "hits": hits, "total": total, "details": details}


async def _table_qa_suite() -> dict:
    from app.services.rag.pipeline import run_rag

    cases = _load_jsonl(EVAL / "table_numeric_qa.jsonl")
    paper_map = _load_paper_map()
    hits = 0
    details = []

    for case in cases:
        paper_id = paper_map.get(case["arxiv_id"])
        if not paper_id:
            details.append({**case, "status": "skip_no_paper_id"})
            continue
        result = await run_rag(case["query_zh"], paper_id=paper_id)
        answer = (result.get("answer") or "").lower()
        ok = all(s.lower() in answer for s in case["expected_contains"])
        if ok:
            hits += 1
        details.append({"id": case["id"], "hit": ok, "answer_preview": answer[:200]})

    total = len([d for d in details if "hit" in d])
    acc = hits / total if total else 0.0
    return {"numeric_contains_accuracy": acc, "hits": hits, "total": total, "details": details}


async def _figure_linkage_suite() -> dict:
    from app.db.models import Figure
    from app.db.session import SessionLocal
    from app.services.rag.figure_linker import link_figures
    from app.services.rag.pipeline import _prepare_rag_retrieval

    cases = _load_jsonl(EVAL / "figure_linkage_spotcheck.jsonl")
    paper_map = _load_paper_map()
    hits = 0
    details = []

    for case in cases:
        paper_id = paper_map.get(case["arxiv_id"])
        if not paper_id:
            details.append({**case, "status": "skip_no_paper_id"})
            continue
        ctx = await _prepare_rag_retrieval(
            case["query_zh"], paper_id=paper_id, library_mode=False
        )
        chunks = ctx["ranked"]
        db = SessionLocal()
        try:
            figures = db.query(Figure).filter(Figure.paper_id == paper_id).all()
        finally:
            db.close()
        linked = link_figures(chunks[:5], figures, case["query_zh"])
        labels = {f.label for f in linked}
        expected = set(case["expected_figure_labels"])
        ok = bool(labels & expected)
        if ok:
            hits += 1
        details.append(
            {
                "id": case["id"],
                "hit": ok,
                "linked_labels": sorted(labels),
                "expected": sorted(expected),
            }
        )

    total = len([d for d in details if "hit" in d])
    acc = hits / total if total else 0.0
    return {"figure_linkage_accuracy": acc, "hits": hits, "total": total, "details": details}


async def _llm_comparison_suite() -> dict:
    """Run cross_lingual subset with DeepSeek and Qwen-Max; compare citation rate."""
    from app.services.rag.pipeline import run_rag
    from app.services.settings.store import get_llm_provider, set_llm_provider

    cases = _load_jsonl(EVAL / "cross_lingual_retrieval.jsonl")[:10]
    paper_map = _load_paper_map()
    providers = [
        ("deepseek", "DeepSeek-V3"),
        ("dashscope", "Qwen-Max"),
    ]
    report: dict[str, list] = {p[0]: [] for p in providers}
    original = get_llm_provider()

    retrieval_payload = await _retrieval_suite()

    for provider, label in providers:
        set_llm_provider(provider)

        for case in cases:
            paper_id = paper_map.get(case["arxiv_id"])
            if not paper_id:
                continue
            try:
                result = await run_rag(case["query_zh"], paper_id=paper_id)
                report[provider].append(
                    {
                        "id": case["id"],
                        "query": case["query_zh"],
                        "answer_preview": (result.get("answer") or "")[:200],
                        "citations": len(result.get("citations", [])),
                        "figures": len(result.get("figure_ids", [])),
                        "has_answer": bool(result.get("answer")),
                    }
                )
            except Exception as exc:
                report[provider].append({"id": case["id"], "error": str(exc)})

    set_llm_provider(original)

    md_path = EVAL / "llm-comparison.md"
    lines = [
        "# LLM Comparison (DeepSeek vs Qwen-Max)",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Retrieval baseline (provider-agnostic)",
        f"- Cross-lingual recall@25: **{retrieval_payload.get('recall_at_25', 0):.1%}** "
        f"({retrieval_payload.get('hits', 0)}/{retrieval_payload.get('total', 0)})",
        "",
        "## Provider metrics",
        "",
        "| Provider | Cases | Answered | Avg citations | Avg figures |",
        "|----------|-------|----------|---------------|-------------|",
    ]
    for provider, label in providers:
        rows = report[provider]
        ok = [r for r in rows if r.get("has_answer")]
        avg_cit = sum(r.get("citations", 0) for r in ok) / len(ok) if ok else 0
        avg_fig = sum(r.get("figures", 0) for r in ok) / len(ok) if ok else 0
        lines.append(
            f"| {label} | {len(rows)} | {len(ok)} | {avg_cit:.1f} | {avg_fig:.1f} |"
        )
    lines.extend(["", "## Sample answers", ""])
    for provider, label in providers:
        lines.append(f"### {label}")
        for row in report[provider][:3]:
            if row.get("has_answer"):
                lines.append(f"- **{row['id']}**: {row.get('answer_preview', '')}…")
            elif row.get("error"):
                lines.append(f"- **{row['id']}**: ERROR {row['error']}")
        lines.append("")
    lines.append("## Qualitative notes (fill manually)")
    lines.append("- Grounding quality: …")
    lines.append("- Citation accuracy: …")
    lines.append("- **Recommendation**: …")
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md_path}")

    return {
        "retrieval_recall_at_25": retrieval_payload.get("recall_at_25"),
        "providers": report,
    }


async def _ragas_suite(limit: int = 0) -> dict:
    from app.services.eval.ragas_runner import evaluate_cases
    from app.services.rag.pipeline import run_rag
    from app.services.rag.retriever import retrieve_chunks

    cases = _load_jsonl(EVAL / "ragas_qa.jsonl")
    if limit > 0:
        cases = cases[:limit]
    paper_map = _load_paper_map()
    prepared = []

    for case in cases:
        paper_id = paper_map.get(case["arxiv_id"])
        if not paper_id:
            prepared.append({**case, "status": "skip_no_paper_id"})
            continue
        try:
            result = await run_rag(case["query_zh"], paper_id=paper_id)
            chunks = await retrieve_chunks(case["query_zh"], paper_id=paper_id)
            contexts = [(c.get("text") or "")[:800] for c in chunks[:5]]
            prepared.append(
                {
                    **case,
                    "answer": result.get("answer") or "",
                    "contexts": contexts,
                }
            )
        except Exception as exc:
            prepared.append({**case, "status": "error", "error": str(exc)})

    eval_rows = [c for c in prepared if c.get("answer")]
    payload = await evaluate_cases(eval_rows)
    payload["skipped"] = len(prepared) - len(eval_rows)
    payload["case_ids"] = [c.get("id") for c in eval_rows]
    return payload


async def _retrieval_ablation_suite(limit: int = 0) -> dict:
    from app.services.eval.retrieval_ablation import run_retrieval_ablation

    cross_cases = _load_jsonl(EVAL / "cross_lingual_retrieval.jsonl")
    figure_cases = _load_jsonl(EVAL / "figure_linkage_spotcheck.jsonl")
    if limit > 0:
        cross_cases = cross_cases[:limit]
        figure_cases = figure_cases[: max(1, limit // 2)]

    paper_map = _load_paper_map()
    payload = await run_retrieval_ablation(cross_cases, figure_cases, paper_map)

    md_path = EVAL / "retrieval-ablation.md"
    cl = payload["cross_lingual"]
    fl = payload["figure_linkage"]
    lines = [
        "# Retrieval Ablation: Parse vs CLIP Visual",
        "",
        f"Generated: {datetime.now(timezone.utc).isoformat()}",
        "",
        "## Cross-lingual keyword recall",
        "",
        "| Route | Recall@5 | Recall@25 |",
        "|-------|----------|-----------|",
        f"| Parse (bge-m3 chunk) | {cl['parse_recall_at_5']:.1%} | {cl['parse_recall_at_25']:.1%} |",
        f"| Visual (CLIP page → chunk) | {cl['visual_recall_at_5']:.1%} | {cl['visual_recall_at_25']:.1%} |",
        "",
        "## Figure linkage Hit@5",
        "",
        "| Route | Hit@5 |",
        "|-------|-------|",
        f"| Parse (chunk + linker) | {fl['parse_hit_at_5']:.1%} |",
        f"| Visual (CLIP page → figures) | {fl['visual_hit_at_5']:.1%} |",
        "",
        "## Notes",
        "- Visual route requires `scripts/index_clip_pages.py` (CPU CLIP index).",
        "- Fair comparison: same papers, same queries; visual uses page-level retrieval then page chunks/figures.",
    ]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {md_path}")
    return payload


async def main_async(suite: str, limit: int = 0) -> int:
    suites = (
        [
            "retrieval",
            "table-qa",
            "figure-linkage",
            "llm-comparison",
            "ragas",
            "retrieval-ablation",
        ]
        if suite == "all"
        else [suite]
    )
    exit_code = 0

    for name in suites:
        if name == "retrieval":
            payload = await _retrieval_suite()
        elif name == "table-qa":
            payload = await _table_qa_suite()
        elif name == "figure-linkage":
            payload = await _figure_linkage_suite()
        elif name == "llm-comparison":
            payload = await _llm_comparison_suite()
        elif name == "ragas":
            payload = await _ragas_suite(limit=limit)
        elif name == "retrieval-ablation":
            payload = await _retrieval_ablation_suite(limit=limit)
        else:
            print(f"Unknown suite: {name}", file=sys.stderr)
            return 1

        _append_results(name, payload)
        print(json.dumps({k: v for k, v in payload.items() if k not in ("details", "providers")}, indent=2))
        if payload.get("total") == 0 and name not in (
            "llm-comparison",
            "ragas",
            "retrieval-ablation",
        ):
            print(
                "\nNo papers mapped. Run: C:\\Python314\\python.exe scripts/prepare_eval.py",
                file=sys.stderr,
            )
            exit_code = 2

    return exit_code


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--suite",
        required=True,
        choices=[
            "retrieval",
            "table-qa",
            "figure-linkage",
            "llm-comparison",
            "ragas",
            "retrieval-ablation",
            "all",
        ],
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="Max cases for ragas / retrieval-ablation (0=all)",
    )
    args = parser.parse_args()
    return asyncio.run(main_async(args.suite, limit=args.limit))


if __name__ == "__main__":
    raise SystemExit(main())
