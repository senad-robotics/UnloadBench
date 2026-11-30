"""Offline score protocol, adapted from UnloadBench 1.7.0 metrics/score.py.

Copyright 2026 The UnloadBench Authors.
SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
The public scorer accepts episode records directly, retaining all damage fields.
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from statistics import fmean

ITEM_CAP = 40
METRICS = ("ubs", "ubs_raw", "ecph", "ecph_decision")
TASKS = {"A": "A_container_unloading", "B": "B_pallet_depalletizing"}


def _integer(record, key, minimum=0):
    value = record[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value != int(value) or value < minimum:
        raise ValueError(f"{key} must be an integer >= {minimum}")
    return int(value)


def _seconds(record, key):
    value = record[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{key} must be a finite number >= 0")
    return float(value)


def episode_scores(episode: dict) -> dict:
    """Score one ledger summary. None or a missing validity verdict earns zero."""
    horizon = _integer(episode, "horizon", 1) if "horizon" in episode else ITEM_CAP
    workload = max(1, min(_integer(episode, "items"), horizon))
    delivered = min(_integer(episode, "delivered"), workload)
    disturbed = _integer(episode, "disturbed")
    if episode.get("damaged") is not None:
        damaged = _integer(episode, "damaged")
    else:
        crushed = _integer(episode, "crushed") if episode.get("crushed") is not None else 0
        damaged = _integer(episode, "collapsed") + crushed

    verdict = episode.get("valid")
    if verdict is not None and not isinstance(verdict, bool):
        raise ValueError("valid must be true, false or null")
    duration = _seconds(episode, "duration_s")
    decision = _seconds(episode, "decision_s") if episode.get("decision_s") is not None else 0.0
    raw = 100 * (delivered - 0.5 * disturbed - 2.0 * damaged) / workload if verdict else 0.0
    total = duration + 30 * damaged + 8 * (workload - delivered)

    def rate(seconds):
        return 3600 * delivered / seconds if verdict and seconds > 1e-9 else 0.0

    return dict(ubs=max(0.0, raw), ubs_raw=raw, ecph=rate(total),
                ecph_decision=rate(total + decision), valid=bool(verdict), n_eff=workload)


def _task(scene):
    task = scene["task"]
    if isinstance(task, str) and task in TASKS.values():
        return task
    if isinstance(task, str) and task in TASKS:
        return TASKS[task]
    raise ValueError("task must be A, B, A_container_unloading or B_pallet_depalletizing")


def _scene_id(record):
    label = record.get("scene")
    if label is None:
        label = f"{_task(record)[0]}_{_integer(record, 'tier')}_{_integer(record, 'seed')}"
    if not isinstance(label, str) or not label.strip():
        raise ValueError("scene must be a nonempty string")
    match = re.fullmatch(r"(A(?:_container_unloading)?|B(?:_pallet_depalletizing)?)[_:](\d+)[_:](\d+)", label)
    if match:
        return f"{match[1][0]}_{int(match[2])}_{int(match[3])}"
    return label


def _index(records, kind):
    result = {}
    for row in records:
        if not isinstance(row, dict):
            raise ValueError(f"{kind} records must be JSON objects")
        key = _scene_id(row)
        if key in result:
            raise ValueError(f"duplicate {kind} scene {key!r}; score one run per scene")
        result[key] = row
    return result


def _means(rows):
    return {key: fmean(row[key] for row in rows) for key in METRICS}


def score_run(episodes, manifest=None, horizon=ITEM_CAP):
    """Score one method over the specified evaluation scope and report coverage."""
    if not isinstance(horizon, int) or isinstance(horizon, bool) or horizon <= 0:
        raise ValueError("horizon must be a positive integer")
    observed = _index(episodes, "episode")
    expected = observed if manifest is None else _index(manifest, "manifest")
    if not expected:
        raise ValueError("no scenes to score")
    extra = observed.keys() - expected.keys()
    if extra:
        raise ValueError(f"episodes outside manifest: {', '.join(sorted(extra))}")

    rows = []
    failures = Counter()
    for name, scene in expected.items():
        task, tier = _task(scene), _integer(scene, "tier")
        record = observed.get(name)
        reason = None
        if record is None:
            reason = "absent"
        elif record.get("error"):
            reason = "error"
        elif record.get("items") is None:
            reason = "no ledger"
        elif record.get("horizon", ITEM_CAP) != horizon:
            reason = "horizon"
        elif manifest is not None and (record["items"] != _integer(scene, "items") or
                                       ("task" in record and _task(record) != task) or
                                       ("tier" in record and record["tier"] != tier)):
            reason = "scene metadata mismatch"
        if reason is None:
            try:
                scores = episode_scores(record)
            except (KeyError, ValueError) as exc:
                raise ValueError(f"scene {name}: {exc}") from exc
        else:
            failures[reason] += 1
            scores = dict.fromkeys(METRICS, 0.0)
            scores["valid"] = False
        rows.append(dict(scene=name, task=task, tier=tier, reason=reason, **scores))

    strata = defaultdict(list)
    for row in rows:
        strata[(row["task"], row["tier"])].append(row)
    tiers, families = {}, defaultdict(list)
    for (task, tier), group in sorted(strata.items()):
        scores = _means(group)
        tiers[f"{task}/{tier}"] = dict(n=len(group), **scores)
        families[task].append(scores)
    tasks = {task: _means(tier_rows) for task, tier_rows in families.items()}
    return dict(overall=_means(tasks.values()), tasks=tasks, tiers=tiers, episodes=rows,
                coverage=dict(expected=len(expected), scored=len(expected)-sum(failures.values()),
                              valid=sum(row["valid"] for row in rows), failures=dict(failures),
                              manifest_checked=manifest is not None))
