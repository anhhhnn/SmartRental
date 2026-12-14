"""Unified, leakage-audited benchmark for SmartRental recommenders.

The script compares popularity, content-based, implicit ALS, and rank-fusion
hybrid methods on the same users, candidate catalogue, and held-out items.
Configuration selection uses validation only; the outer test is evaluated once
after the selected models are refit on train + validation interactions.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import statistics
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Sequence

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity


PROJECT_ROOT = Path(__file__).resolve().parents[2]
AI_ROOT = PROJECT_ROOT / "AI"
sys.path.insert(0, str(AI_ROOT))

from recommendation.collaborative import CollaborativeRecommender  # noqa: E402
from recommendation.content_based import (  # noqa: E402
    BASELINE_CONFIG,
    ContentBasedRecommender,
    Interaction,
    RoomRecord,
    interaction_weight,
    load_config,
    load_interactions,
    load_rooms,
)
from evaluation.tune_content_based import (  # noqa: E402
    FEATURE_CONFIGS,
    INTERACTION_CONFIGS,
    make_config,
)


DEFAULT_SEED = 20261028
DEFAULT_OUTPUT = AI_ROOT / "evaluation" / "recommendation_upgrade_metrics.json"
DEFAULT_REPORT = AI_ROOT / "evaluation" / "recommendation_upgrade_benchmark.md"


@dataclass(frozen=True)
class DatasetSplit:
    train: list[Interaction]
    validation: dict[str, set[int]]
    test: dict[str, set[int]]
    audit: dict[str, object]


def stable_rng(user_id: str, seed: int, stage: str) -> random.Random:
    digest = hashlib.sha256(f"{seed}:{stage}:{user_id}".encode()).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


def split_train_validation_test(
    interactions: Sequence[Interaction],
    rooms: Sequence[RoomRecord],
    seed: int = DEFAULT_SEED,
    min_interactions: int = 5,
) -> DatasetSplit:
    """Create deterministic 60/20/20-ish per-user splits without pair leakage."""
    room_by_id = {room.room_id: room for room in rooms}
    grouped: dict[str, list[Interaction]] = defaultdict(list)
    for item in interactions:
        grouped[item.user_id].append(item)

    train: list[Interaction] = []
    validation: dict[str, set[int]] = {}
    test: dict[str, set[int]] = {}
    excluded = Counter()
    for user_id in sorted(grouped):
        items = sorted(grouped[user_id], key=lambda item: item.room_id)
        visible = [item for item in items if room_by_id[item.room_id].is_visible]
        if len(items) < min_interactions or len(visible) < 2:
            train.extend(items)
            excluded["below_minimum_or_visible_holdout"] += 1
            continue

        test_size = max(1, math.ceil(len(visible) * 0.20))
        test_size = min(test_size, len(items) - 2, len(visible) - 1)
        test_items = stable_rng(user_id, seed, "test").sample(visible, test_size)
        test_ids = {item.room_id for item in test_items}

        after_test = [item for item in items if item.room_id not in test_ids]
        visible_after_test = [item for item in after_test if room_by_id[item.room_id].is_visible]
        validation_size = max(1, math.ceil(len(visible_after_test) * 0.20))
        validation_size = min(validation_size, len(after_test) - 1, len(visible_after_test))
        if validation_size < 1:
            train.extend(items)
            excluded["cannot_create_validation"] += 1
            continue
        validation_items = stable_rng(user_id, seed, "validation").sample(
            visible_after_test, validation_size
        )
        validation_ids = {item.room_id for item in validation_items}
        user_train = [
            item for item in after_test if item.room_id not in validation_ids
        ]
        if not user_train:
            train.extend(items)
            excluded["empty_train_profile"] += 1
            continue
        train.extend(user_train)
        validation[user_id] = validation_ids
        test[user_id] = test_ids

    train_pairs = {(item.user_id, item.room_id) for item in train}
    validation_pairs = {
        (user_id, room_id)
        for user_id, room_ids in validation.items()
        for room_id in room_ids
    }
    test_pairs = {
        (user_id, room_id)
        for user_id, room_ids in test.items()
        for room_id in room_ids
    }
    audit = {
        "method": "deterministic per-user visible holdout; test first, then validation",
        "seed": seed,
        "min_interactions": min_interactions,
        "train_interactions": len(train),
        "validation_interactions": len(validation_pairs),
        "test_interactions": len(test_pairs),
        "evaluated_users": len(test),
        "excluded_users": sum(excluded.values()),
        "excluded_reasons": dict(excluded),
        "train_validation_leakage": len(train_pairs & validation_pairs),
        "train_test_leakage": len(train_pairs & test_pairs),
        "validation_test_leakage": len(validation_pairs & test_pairs),
        "timestamp_available": False,
    }
    if any(audit[key] for key in (
        "train_validation_leakage", "train_test_leakage", "validation_test_leakage"
    )):
        raise AssertionError(f"Split leakage detected: {audit}")
    return DatasetSplit(train, validation, test, audit)


def interactions_without_holdout(
    interactions: Sequence[Interaction], holdout: dict[str, set[int]]
) -> list[Interaction]:
    return [
        item for item in interactions
        if item.room_id not in holdout.get(item.user_id, set())
    ]


def ndcg_at_k(recommended: Sequence[int], relevant: set[int], k: int) -> float:
    dcg = sum(
        1.0 / math.log2(rank + 2)
        for rank, room_id in enumerate(recommended[:k])
        if room_id in relevant
    )
    ideal = sum(1.0 / math.log2(rank + 2) for rank in range(min(k, len(relevant))))
    return dcg / ideal if ideal else 0.0


def user_metric_row(recommended: Sequence[int], relevant: set[int]) -> dict[str, float]:
    row: dict[str, float] = {}
    for k in (5, 10):
        hits = len(set(recommended[:k]) & relevant)
        row[f"precision_at_{k}"] = hits / k
        row[f"recall_at_{k}"] = hits / len(relevant)
        row[f"hit_rate_at_{k}"] = float(hits > 0)
        row[f"ndcg_at_{k}"] = ndcg_at_k(recommended, relevant, k)
    return row


def evaluate_ranker(
    ranker: Callable[[str, int], list[int]],
    relevant_by_user: dict[str, set[int]],
    visible_room_count: int,
) -> tuple[dict[str, object], dict[str, dict[str, float]]]:
    per_user: dict[str, dict[str, float]] = {}
    latencies_ms: list[float] = []
    recommended_sets: list[set[int]] = []
    unique_rooms: set[int] = set()
    for user_id in sorted(relevant_by_user):
        started = time.perf_counter_ns()
        recommended = ranker(user_id, 10)
        latencies_ms.append((time.perf_counter_ns() - started) / 1_000_000)
        per_user[user_id] = user_metric_row(recommended, relevant_by_user[user_id])
        top = set(recommended[:10])
        recommended_sets.append(top)
        unique_rooms.update(top)

    keys = list(next(iter(per_user.values()))) if per_user else []
    metrics: dict[str, object] = {
        "eligible_users": len(per_user),
        **{
            key: statistics.fmean(row[key] for row in per_user.values())
            for key in keys
        },
        "average_latency_ms": statistics.fmean(latencies_ms) if latencies_ms else None,
        "p95_latency_ms": float(np.percentile(latencies_ms, 95)) if latencies_ms else None,
        "unique_recommended_rooms_at_10": len(unique_rooms),
        "catalog_coverage_at_10": len(unique_rooms) / visible_room_count,
    }
    overlaps = []
    for left in range(len(recommended_sets)):
        for right in range(left + 1, len(recommended_sets)):
            union = recommended_sets[left] | recommended_sets[right]
            overlaps.append(
                len(recommended_sets[left] & recommended_sets[right]) / len(union)
                if union else 0.0
            )
    metrics["average_top10_jaccard_overlap"] = (
        statistics.fmean(overlaps) if overlaps else None
    )
    return metrics, per_user


def popularity_ranker(
    train: Sequence[Interaction], rooms: Sequence[RoomRecord], config: dict[str, object]
) -> Callable[[str, int], list[int]]:
    scores: defaultdict[int, float] = defaultdict(float)
    seen: defaultdict[str, set[int]] = defaultdict(set)
    for item in train:
        scores[item.room_id] += max(0.0, interaction_weight(item, config))
        seen[item.user_id].add(item.room_id)
    visible = [room.room_id for room in rooms if room.is_visible]

    def rank(user_id: str, top_n: int) -> list[int]:
        return sorted(
            (room_id for room_id in visible if room_id not in seen[user_id]),
            key=lambda room_id: (-scores[room_id], room_id),
        )[:top_n]

    return rank


def content_ranker(model: ContentBasedRecommender) -> Callable[[str, int], list[int]]:
    def rank(user_id: str, top_n: int) -> list[int]:
        return [
            int(row["PhongtroId"])
            for row in model.recommend_for_user(user_id, top_n, exclude_seen=True)
        ]
    return rank


def collaborative_ranker(model: CollaborativeRecommender) -> Callable[[str, int], list[int]]:
    def rank(user_id: str, top_n: int) -> list[int]:
        result = model.recommend_for_user(user_id, top_n, exclude_seen=True)
        return [int(row["PhongtroId"]) for row in result["recommendations"]]
    return rank


def percentile_scores(ranked: Sequence[int]) -> dict[int, float]:
    denominator = max(1, len(ranked) - 1)
    return {room_id: 1.0 - rank / denominator for rank, room_id in enumerate(ranked)}


def hybrid_ranker(
    content: ContentBasedRecommender,
    collaborative: CollaborativeRecommender,
    popularity: Callable[[str, int], list[int]],
    weights: tuple[float, float, float],
    candidate_count: int,
) -> Callable[[str, int], list[int]]:
    content_rank = content_ranker(content)
    collaborative_rank = collaborative_ranker(collaborative)

    def rank(user_id: str, top_n: int) -> list[int]:
        lists = (
            content_rank(user_id, candidate_count),
            collaborative_rank(user_id, candidate_count),
            popularity(user_id, candidate_count),
        )
        components = [percentile_scores(values) for values in lists]
        candidates = set().union(*(component.keys() for component in components))
        scores = {
            room_id: sum(
                weight * component.get(room_id, 0.0)
                for weight, component in zip(weights, components)
            )
            for room_id in candidates
        }
        return sorted(candidates, key=lambda room_id: (-scores[room_id], room_id))[:top_n]

    return rank


def selection_key(metrics: dict[str, object]) -> tuple[float, ...]:
    return tuple(float(metrics[key]) for key in (
        "ndcg_at_10", "hit_rate_at_10", "recall_at_10", "precision_at_10",
        "catalog_coverage_at_10",
    ))


def bootstrap_delta_ci(
    winner: dict[str, dict[str, float]],
    baseline: dict[str, dict[str, float]],
    metric: str,
    seed: int,
    samples: int = 2000,
) -> dict[str, float]:
    users = sorted(set(winner) & set(baseline))
    deltas = [winner[user][metric] - baseline[user][metric] for user in users]
    rng = random.Random(seed)
    means = [
        statistics.fmean(rng.choice(deltas) for _ in deltas)
        for _ in range(samples)
    ]
    return {
        "mean_delta": statistics.fmean(deltas),
        "ci95_low": float(np.percentile(means, 2.5)),
        "ci95_high": float(np.percentile(means, 97.5)),
        "bootstrap_samples": samples,
    }


def data_audit(
    interactions: Sequence[Interaction], rooms: Sequence[RoomRecord]
) -> dict[str, object]:
    users = {item.user_id for item in interactions}
    room_ids = {room.room_id for room in rooms}
    pairs = [(item.user_id, item.room_id) for item in interactions]
    counts = Counter(item.user_id for item in interactions)
    top_area_by_user = Counter()
    room_by_id = {room.room_id: room for room in rooms}
    for user_id in users:
        area_counts = Counter(
            room_by_id[item.room_id].area
            for item in interactions if item.user_id == user_id
        )
        if area_counts:
            top_area_by_user[area_counts.most_common(1)[0][0]] += 1
    possible = len(users) * len(room_ids)
    return {
        "rooms": len(rooms),
        "visible_rooms": sum(room.is_visible for room in rooms),
        "hidden_rooms": sum(not room.is_visible for room in rooms),
        "users_with_interactions": len(users),
        "interactions": len(interactions),
        "duplicate_user_room_pairs": len(pairs) - len(set(pairs)),
        "orphan_interactions": sum(item.room_id not in room_ids for item in interactions),
        "views_rows": sum(item.views > 0 for item in interactions),
        "favorite_rows": sum(item.favorite for item in interactions),
        "booking_rows": sum(item.booking for item in interactions),
        "rating_rows": sum(item.rating > 0 for item in interactions),
        "total_views": sum(item.views for item in interactions),
        "density": len(interactions) / possible,
        "sparsity": 1.0 - len(interactions) / possible,
        "interactions_per_user": {
            "min": min(counts.values()),
            "median": statistics.median(counts.values()),
            "mean": statistics.fmean(counts.values()),
            "max": max(counts.values()),
        },
        "top_preferred_areas_by_user_count": dict(top_area_by_user.most_common(10)),
    }


def build_report(data: dict[str, object]) -> str:
    labels = (
        ("precision_at_5", "Precision@5"), ("precision_at_10", "Precision@10"),
        ("recall_at_5", "Recall@5"), ("recall_at_10", "Recall@10"),
        ("hit_rate_at_5", "HitRate@5"), ("hit_rate_at_10", "HitRate@10"),
        ("ndcg_at_5", "NDCG@5"), ("ndcg_at_10", "NDCG@10"),
        ("average_latency_ms", "Latency avg (ms)"), ("p95_latency_ms", "Latency P95 (ms)"),
        ("catalog_coverage_at_10", "Coverage@10"),
    )
    methods = data["test_metrics"]
    lines = [
        "# Unified Recommendation Benchmark", "",
        "Generated by `evaluate_recommendation_upgrade.py` from a fresh executable run.", "",
        "## Split audit", "", "```json",
        json.dumps(data["split"], ensure_ascii=False, indent=2), "```", "",
        "## Validation selection", "", "```json",
        json.dumps(data["selection"], ensure_ascii=False, indent=2), "```", "",
        "## Independent outer-test results", "",
        "| Metric | " + " | ".join(methods) + " |",
        "|---|" + "---:|" * len(methods),
    ]
    for key, label in labels:
        lines.append(
            f"| {label} | " + " | ".join(
                f"{float(methods[name][key]):.6f}" for name in methods
            ) + " |"
        )
    lines += ["", "## Statistical comparison", "", "```json",
              json.dumps(data["bootstrap_vs_content"], ensure_ascii=False, indent=2), "```", ""]
    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rooms", type=Path, default=AI_ROOT / "DATA" / "rooms_recommendation.csv")
    parser.add_argument("--interactions", type=Path, default=AI_ROOT / "DATA" / "interactions.csv")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rooms = load_rooms(args.rooms)
    interactions = load_interactions(args.interactions)
    split = split_train_validation_test(interactions, rooms, args.seed)
    visible_count = sum(room.is_visible for room in rooms)
    optimized = load_config()

    # Re-evaluate the complete pre-declared content grid on validation.  The
    # outer test remains untouched until one content configuration is locked.
    content_configs = [
        make_config(interaction, feature)
        for interaction in INTERACTION_CONFIGS
        for feature in FEATURE_CONFIGS
    ]
    collaborative_configs = [
        {"factors": 32, "regularization": 0.05, "iterations": 15, "alpha": 10, "seed": args.seed},
        {"factors": 32, "regularization": 0.10, "iterations": 15, "alpha": 20, "seed": args.seed},
        {"factors": 64, "regularization": 0.05, "iterations": 15, "alpha": 20, "seed": args.seed},
    ]

    validation_rows = []
    for config in content_configs:
        model = ContentBasedRecommender(rooms, split.train, config)
        metrics, _ = evaluate_ranker(content_ranker(model), split.validation, visible_count)
        validation_rows.append({"family": "content", "config": config, "metrics": metrics})
    best_content = max(
        (row for row in validation_rows if row["family"] == "content"),
        key=lambda row: selection_key(row["metrics"]),
    )

    collaborative_models = []
    for config in collaborative_configs:
        model = CollaborativeRecommender(**config).fit(split.train, rooms)
        collaborative_models.append((config, model))
        metrics, _ = evaluate_ranker(collaborative_ranker(model), split.validation, visible_count)
        validation_rows.append({"family": "collaborative", "config": config, "metrics": metrics})
    best_collaborative = max(
        (row for row in validation_rows if row["family"] == "collaborative"),
        key=lambda row: selection_key(row["metrics"]),
    )
    selected_cf_model = next(
        model for config, model in collaborative_models
        if config == best_collaborative["config"]
    )
    validation_content_model = ContentBasedRecommender(
        rooms, split.train, best_content["config"]
    )
    validation_popularity = popularity_ranker(split.train, rooms, optimized)
    hybrid_weights = (
        (0.75, 0.25, 0.0), (0.50, 0.50, 0.0), (0.25, 0.75, 0.0),
        (0.60, 0.25, 0.15), (0.40, 0.40, 0.20),
    )
    hybrid_rows = []
    for weights in hybrid_weights:
        ranker = hybrid_ranker(
            validation_content_model, selected_cf_model, validation_popularity,
            weights, visible_count,
        )
        metrics, _ = evaluate_ranker(ranker, split.validation, visible_count)
        row = {"family": "hybrid", "weights": weights, "metrics": metrics}
        hybrid_rows.append(row)
        validation_rows.append(row)
    best_hybrid = max(hybrid_rows, key=lambda row: selection_key(row["metrics"]))
    validation_popularity_metrics, _ = evaluate_ranker(
        validation_popularity, split.validation, visible_count
    )
    validation_popularity_row = {
        "family": "popularity", "config": {"signal": "weighted_interaction_strength"},
        "metrics": validation_popularity_metrics,
    }
    validation_rows.append(validation_popularity_row)
    selected_method = max(
        (validation_popularity_row, best_content, best_collaborative, best_hybrid),
        key=lambda row: selection_key(row["metrics"]),
    )["family"]

    train_plus_validation = interactions_without_holdout(interactions, split.test)
    test_content_model = ContentBasedRecommender(
        rooms, train_plus_validation, best_content["config"]
    )
    incumbent_content_model = ContentBasedRecommender(
        rooms, train_plus_validation, optimized
    )
    test_cf_model = CollaborativeRecommender(**best_collaborative["config"]).fit(
        train_plus_validation, rooms
    )
    test_popularity = popularity_ranker(train_plus_validation, rooms, optimized)
    test_rankers = {
        "popularity": test_popularity,
        "content": content_ranker(test_content_model),
        "content_incumbent": content_ranker(incumbent_content_model),
        "collaborative_als": collaborative_ranker(test_cf_model),
        "hybrid": hybrid_ranker(
            test_content_model, test_cf_model, test_popularity,
            tuple(best_hybrid["weights"]), visible_count,
        ),
    }
    test_metrics: dict[str, dict[str, object]] = {}
    test_per_user: dict[str, dict[str, dict[str, float]]] = {}
    for name, ranker in test_rankers.items():
        metrics, per_user = evaluate_ranker(ranker, split.test, visible_count)
        test_metrics[name] = metrics
        test_per_user[name] = per_user

    descriptive_test_winner = max(
        test_metrics, key=lambda name: selection_key(test_metrics[name])
    )
    data: dict[str, object] = {
        "generated_at_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "data": data_audit(interactions, rooms),
        "split": split.audit,
        "selection": {
            "policy": ["NDCG@10", "HitRate@10", "Recall@10", "Precision@10", "Coverage@10"],
            "best_content": best_content,
            "best_collaborative": best_collaborative,
            "best_hybrid": best_hybrid,
            "validation_candidates": validation_rows,
            "selected_method_for_deployment": selected_method,
            "test_winner_descriptive_only": descriptive_test_winner,
        },
        "test_metrics": test_metrics,
        "bootstrap_vs_content": {
            metric: bootstrap_delta_ci(
                test_per_user[descriptive_test_winner], test_per_user["content"], metric, args.seed
            )
            for metric in ("hit_rate_at_10", "ndcg_at_10")
        },
        "selected_content_vs_incumbent": {
            metric: bootstrap_delta_ci(
                test_per_user["content"], test_per_user["content_incumbent"], metric, args.seed
            )
            for metric in ("hit_rate_at_10", "ndcg_at_10")
        },
        "limitations": [
            "No interaction event timestamp is exported, so chronological splitting is impossible.",
            "Most interactions belong to seeded demo accounts; non-demo evidence is insufficient.",
            "The outer-test winner is descriptive and is not used to retune any configuration.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    args.report.write_text(build_report(data), encoding="utf-8", newline="\n")
    print(json.dumps({
        "output": str(args.output.resolve()),
        "report": str(args.report.resolve()),
        "split": split.audit,
        "test_metrics": test_metrics,
        "selected_method_from_validation": selected_method,
        "descriptive_test_winner": descriptive_test_winner,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
