# Scoring episode records

[简体中文](scoring.zh-CN.md) · [Project overview](../README.md) · [Test scene guide](scenes.md)

From the repository root:

```sh
python -m pip install .
unloadbench score examples/episodes.json --manifest examples/manifest.json
```

The two synthetic example episodes yield **75.0 UBS** and **210.0 eCPH**. The truck episode delivers six of eight items with one damaged carton. Its UBS is 100 × (6 − 2) / 8 = 50. Its effective time is 74 seconds of robot time, 30 seconds of cleanup and 16 seconds of manual completion, giving 180 eCPH. The pallet episode scores 100 UBS and 240 eCPH. Each family contributes equally to the overall result.

## Use your own records

Pass one JSON object, a list of episodes, an object with an `episodes` list, or the original run directory containing `ep_*.json`. Supply one method and one run per scene. The optional manifest takes a list or a `scenes` array of objects with `scene`, `task`, `tier`, and `items`. Use the manifest for the task families your robot was evaluated on. A manifest can also derive the scene ID from task, tier and integer seed. Legacy IDs such as `A:0:101` match `A_0_101`.

| Episode field | Meaning |
| --- | --- |
| `scene`, `task`, `tier` | Scene ID, task family (A or B, or its full name), difficulty tier |
| `items`, `delivered`, `disturbed` | Initial item count, verified deliveries, unique disturbed items |
| `damaged` | Number of **unique** damaged items. The full evaluator counts cartons that collapsed, were crushed, or were pressed in beyond its audit threshold, once each |
| `collapsed`, `crushed` | Older records supply collapsed and optionally additional crushed-only items |
| `duration_s`, `decision_s` | Simulator seconds and optional agent decision seconds |
| `valid` | Boolean audit verdict. False, missing, or null gives zero scores |
| `horizon` | Optional workload cap, 40 by default. Pass `--horizon N` for a separately evaluated track |

When `damaged` is present, the scorer reads it directly. The categories can overlap, so adding the separate `pressed`, `crushed`, and `collapsed` counts can charge a carton more than once. Older records without a unified count use their historical convention, `collapsed + crushed`, with an omitted `crushed` treated as zero.

A manifest keeps missing and failed scenes in the denominator, as well as scenes recorded under the wrong workload or horizon. The JSON reports these under `coverage.failures`. Without a manifest, only supplied scenes enter the denominator. The local scorer consumes the supplied validity verdict. It does not run a simulator or certify entries for an official leaderboard.

## Metrics

Let W = min(items, horizon), with a minimum of 1, and D = min(delivered, W). For valid episodes, raw UBS is 100 × (D − 0.5 × disturbed − 2 × damaged) / W. UBS floors this at zero. Effective cases per hour divides 3600 × D by the sum of robot time, 30 seconds per damaged item and 8 seconds per undelivered workload item. The decision-time variant also includes the agent's decision seconds. Both rates are zero when the total time is zero.

The aggregate first averages scenes within each task and tier, then averages tiers within each task, then averages across tasks. Metrics are returned per episode, per tier, per task and overall. All example numbers are synthetic worked examples.
