from __future__ import annotations
import csv, json, re
from pathlib import Path
from typing import Callable, Iterable

def _id(chunk: dict) -> tuple:
    return chunk.get("document_id"), chunk.get("chunk_index")

def precision_at_k(results: list[dict], relevant_ids: set[tuple], k: int = 5) -> float:
    if k < 1: raise ValueError("k must be >= 1")
    return sum(_id(x) in relevant_ids for x in results[:k]) / k

def recall_at_k(results: list[dict], relevant_ids: set[tuple], k: int = 5) -> float:
    if k < 1: raise ValueError("k must be >= 1")
    if not relevant_ids: return 0.0
    return len({_id(x) for x in results[:k]} & relevant_ids) / len(relevant_ids)

def reciprocal_rank(results: list[dict], relevant_ids: set[tuple]) -> float:
    for rank, item in enumerate(results, 1):
        if _id(item) in relevant_ids: return 1.0 / rank
    return 0.0

def ndcg_at_k(results: list[dict], relevant_ids: set[tuple], k: int = 5) -> float:
    import math
    if k < 1: raise ValueError("k must be >= 1")
    dcg = sum(1 / math.log2(rank + 1) for rank, x in enumerate(results[:k], 1) if _id(x) in relevant_ids)
    ideal = min(len(relevant_ids), k)
    idcg = sum(1 / math.log2(rank + 1) for rank in range(1, ideal + 1))
    return dcg / idcg if idcg else 0.0

def evaluate_retriever(cases: list[dict], retrieve: Callable[[str, int], list[dict]], *, name: str, k: int = 5) -> dict:
    rows = []
    for case in cases:
        gold = {(x["document_id"], x["chunk_index"]) for x in case.get("relevant_chunks", [])}
        results = retrieve(case["question"], k) or []
        unanswerable = bool(case.get("unanswerable", False))
        rows.append({
            "question_id": case["id"], "category": case.get("category", "unspecified"),
            "retriever": name, "retrieved_count": len(results),
            "precision_at_k": precision_at_k(results, gold, k),
            "recall_at_k": recall_at_k(results, gold, k),
            "mrr": reciprocal_rank(results[:k], gold),
            "ndcg_at_k": ndcg_at_k(results, gold, k),
            "unanswerable": unanswerable,
            "false_positive_on_unanswerable": unanswerable and bool(results),
        })
    metrics = ("precision_at_k", "recall_at_k", "mrr", "ndcg_at_k")
    summary = {m: sum(r[m] for r in rows) / len(rows) if rows else 0.0 for m in metrics}
    n_unanswerable = sum(r["unanswerable"] for r in rows)
    summary.update({
        "retriever": name, "questions_evaluated": len(rows),
        "unanswerable_false_positive_rate": (
            sum(r["false_positive_on_unanswerable"] for r in rows) / n_unanswerable
            if n_unanswerable else 0.0
        )
    })
    return {"summary": summary, "per_question": rows}

def evaluate_variants(cases: list[dict], retrievers: dict[str, Callable[[str, int], list[dict]]], *, k: int = 5, output_dir: str | Path | None = None) -> dict:
    variants, rows = {}, []
    for name, fn in retrievers.items():
        result = evaluate_retriever(cases, fn, name=name, k=k)
        variants[name] = result["summary"]
        rows.extend(result["per_question"])
    report = {"k": k, "variants": variants, "per_question": rows}
    if output_dir is not None:
        out = Path(output_dir); out.mkdir(parents=True, exist_ok=True)
        (out / "rag_evaluation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        if rows:
            with (out / "rag_evaluation.csv").open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]))
                writer.writeheader(); writer.writerows(rows)
    return report

def citation_metrics(answer: str, available_source_ids: Iterable[str]) -> dict:
    available = set(available_source_ids)
    cited = re.findall(r"\[(S\d+)\]", answer or "")
    invalid = [x for x in cited if x not in available]
    return {
        "citation_count": len(cited), "unique_citation_count": len(set(cited)),
        "invalid_citation_count": len(invalid),
        "citation_validity": (len(cited) - len(invalid)) / len(cited) if cited else None,
        "has_citation": bool(cited),
    }
