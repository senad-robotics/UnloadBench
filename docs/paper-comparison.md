# Compare a policy with the UnloadBench paper

[简体中文](paper-comparison.zh-CN.md) · [Submit a policy](submissions.md) · [Project overview](../README.md)

Table 2 of *UnloadBench: A Closed-Loop, Ground-Truth-Free Benchmark for Robotic Truck Unloading and Depalletizing* reports the following results on the full test split. The 1,000 frozen scenes comprise 500 truck and container loads and 500 pallets. Within each task, the four difficulty tiers contain 125 scenes each.

## Task A · Truck and container unloading

Mobile FANUC M-710iD/70 with a suction pad, fork tines and an onboard conveyor. T0–T3 are mean UBS values for the four tiers. Valid is the percentage of episodes passing the physical audit.

| System | Input | T0 | T1 | T2 | T3 | UBS | eCPH | Valid |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Oracle † | GT | 95.5 | 75.2 | 54.3 | 48.5 | 68.4 | 83 | 100% |
| Oracle with perceived obstacles † | GT + depth | 90.2 | 56.3 | 38.2 | 33.9 | 54.7 | 73 | 100% |
| Reference stack | Depth | 12.7 | 0.5 | 0.1 | 0.3 | 3.4 | 20 | 100% |
| Dual world model | RGB-D | 96.0 | 33.1 | 15.4 | 10.6 | 38.8 | 53 | 97% |

## Task B · Pallet depalletizing

Fixed FANUC R-2000iC/165F cell with a foam suction gripper, overhead camera and conveyor.

| System | Input | T0 | T1 | T2 | T3 | UBS | eCPH | Valid |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Oracle † | GT | 98.8 | 99.6 | 81.8 | 75.7 | 89.0 | 199 | 100% |
| Oracle with perceived obstacles † | GT + depth | 85.5 | 95.9 | 88.8 | 82.3 | 88.1 | 156 | 100% |
| Reference stack | Depth | 75.4 | 58.6 | 36.0 | 28.4 | 49.6 | 105 | 100% |
| Dual world model | RGB-D | 87.9 | 91.0 | 61.7 | 56.4 | 74.3 | 140 | 100% |

† Both oracle rows use simulator ground truth (GT) and are unranked in the paper. The second oracle estimates obstacles from depth. The reference stack and dual world model use onboard sensing.

## Match the run to Table 2

Request the full 1,000-scene main track and specify whether your policy reads depth or registered RGB-D. The evaluator runs the policy in closed loop on the robot assigned to each task. Each scene with N items has a workload W = min(N, 40) and a budget of ⌈1.5W⌉ vacuum-on attempts. The 160-scene mini split has its own block in Table 2. The 80-scene full-job track scores every item and has a separate supplemental table. [Policy submission guide](submissions.md)

For each task, report the four tier means, their equally weighted mean, eCPH, physical validity and coverage out of 500. Missing or failed episodes contribute zero. A complete comparison identifies the policy image, simulator build, sensor mode, robot, workload cap and audit status. Runs via the container adapter carry `ranked=false`. Maintainers review requests and confirm worker availability before scheduling. [Request an evaluation](https://github.com/senad-robotics/UnloadBench/issues/new?template=evaluation-request.yml)

## Read the scores

For one episode, D is the number of verified deliveries capped at W. S counts undelivered items displaced by more than 5 cm. C counts unique damaged items, including collapse, crushing or pressing into a carton beyond the audit threshold. T is simulated robot time in seconds. A physically invalid episode scores zero.

| Metric | Formula for a physically valid episode |
| --- | --- |
| UBS · UnloadBench Score | 100 × max(0, (D − 0.5S − 2C) / W) |
| eCPH · effective cases per hour | 3600D / (T + 30C + 8(W − D)) |

The eCPH in Table 2 allows 30 seconds of cleanup per damaged item and 8 seconds of manual work per undelivered workload item. The separate `ecph_decision` metric also includes decision wall time. [Score definitions and record format](scoring.md)
