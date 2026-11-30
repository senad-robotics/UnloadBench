# 在 UnloadBench 上评测自己的策略

[English](submissions.md) · [论文结果对照](paper-comparison.zh-CN.md) · [项目概览](../README.zh-CN.md)

将策略打包为 Linux x86-64 容器。评测排期后，项目方会为每个回合启动一个新容器。策略接收相机、激光雷达和机器人本体测量值，返回下一步动作。项目方的 Isaac Sim 评测器执行动作，核验货物送达和货损，审计运动轨迹。要与论文主表比较，请在申请中选择相同的任务类别、主赛道机型和每场景最多 40 件的工作量，覆盖 1,000 个测试场景。[论文对照条件与指标](paper-comparison.zh-CN.md)

## 1. 在本地运行策略

在源码仓库根目录，使用 Python 3.10 或更高版本安装策略接口，运行随附的深度策略。该策略从观测点云分割纸箱表面、选取吸附点，并在抓取失败后调整选择。检查程序为卡车和托盘各启动一个独立进程，依次验证初始化、动作、反馈和退出。

```sh
python -m pip install ".[policy]"
python -m unloadbench_policy check -- python -m examples.policy.agent
python -m unloadbench_policy check --rgb -- python -m examples.policy.agent
```

示例会返回 `"check": "passed"`，两个任务的动作均为 `pick`。每组测试输入只含一帧 18 × 24 像素的合成图像、简化机型信息和模拟执行反馈，用于检查接口。实际相机布局、动作耗时和分数来自正式运行。若策略只支持一种任务，在 `--` 之前加入 `--task A` 或 `--task B`。[示例策略](../examples/policy/agent.py) · [公开机型及传感器配置](../robots/README.zh-CN.md)

## 2. 接入自己的方法

在 Python 对象中实现 `reset(meta)` 和 `act(observation)`，按需实现 `on_result(info)`，入口程序调用 `unloadbench_policy.server.serve(your_policy)`。每个进程加载一次权重，初始化时重置循环网络等有记忆的状态。日志写入 stderr，stdout 专用于协议回复。从导入模块到启动模型均遵循这一约定。

| 接口 | 输入或返回值 |
| --- | --- |
| `reset(meta)` | 任务名、以米为单位的货厢或托盘尺寸、字典形式的机器人配置、尝试次数上限 `horizon`、工作量、策略随机种子，以及按货物类型列出的尺寸与数量。机型配置包含关节和底座配置、吸盘分区及传感器。 |
| `act(observation)` | 输入含 `sensors[name]` 和 `proprio`。相机数据包含 float32 深度（H × W，沿光轴，以米为单位，缺失为 NaN）、世界坐标点（H × W × 3）、相机位姿、旋转矩阵 `R`、视场角（度）、采集时间 `t`、新帧标志 `fresh` 和机器人自身像素掩码 `own`。启用彩色渲染后还包含与深度对齐的 uint8 RGB 图（H × W × 3）。激光雷达返回世界坐标点（N × 3）、位姿和时间。请求改变视角后，观测中可能增加腕部相机。 |
| `observation["proprio"]` | 六个实测关节角 `q`（弧度）、底座 `[x,y,lift]`（米）、世界坐标下的末端工具位姿 `[x,y,z,qw,qx,qy,qz]`、各分区真空度（kPa）和密封吸盘数量、工具坐标系下的六轴力与力矩（N、N·m），以及仿真时间（秒）。 |
| `on_result(info)` | 抓取反馈可包含状态、阶段、密封吸盘数量和尝试次数。低层动作可返回接触、保护停机或逆运动学失败等信息。策略判断送达时返回 `true`，其余情况返回 `false` 或 `null`。评测器独立核验送达。 |

`act` 返回下列 JSON 对象之一。动作中的向量以数值列表表示。[公开协议模块](../unloadbench_policy/protocol.py)列出了全部字段和校验规则。

| 类型 | 示例和用途 |
| --- | --- |
| `pick` | `{"type":"pick","face_point":[1.2,0.1,0.7],"face_normal":[-1,0,0]}`。提供以米为单位的世界坐标接触点和朝外的单位法向，由正式执行器规划抓取。可补充目标表面尺寸、真空分区、吸盘姿态及是否使用货叉。 |
| `look` | `{"type":"look","target":[0.6,0.1,0.5],"height":0.8}` 请求新的观察视角。 |
| `low_level` | `{"type":"low_level","ee_target":[1.2,0.1,0.7,1,0,0,0],"vacuum":{"z0":true},"dt":0.1}`。可发送世界坐标下的工具位姿，也可用 `q_target` 指定六个绝对关节角。可选的 `base_target` 含三个底座坐标。真空分区名取自本回合的机器人配置。 |
| `chunk` | `{"type":"chunk","actions":[{"type":"low_level","q_target":[0,0,0,0,0,0],"dt":0.1}]}`。一次可返回 1–256 个低层动作。发生保护停机等情况时序列会提前结束，`ran` 给出实际执行步数。 |
| `done` | `{"type":"done","reason":"no_pickable"}` 结束回合。 |

学习型控制器应按检查点保存的特征名和预处理规则读取图像与本体状态，再将输出转换回实际物理单位。按当前机型核对关节顺序和真空分区。例如，若模型以 10 Hz 预测六个绝对关节角（弧度）和夹具指令，可把每步预测映射为一个 `low_level` 动作，再组装成 `chunk`。使用彩色图像时，请在申请中明确要求 RGB 渲染。ACT 示例展示了如何应用检查点的预处理和后处理。[LeRobot 适配器](../baselines/README.zh-CN.md)

## 3. 构建并检查容器

示例 Dockerfile 使用仓库根目录作为构建上下文。用自己的程序替换示例策略，将推理环境及获准使用的权重一并打包。检查容器在普通用户、离线和根文件系统只读的条件下能否运行。以下 Podman 命令用于 Linux x86-64。

```sh
podman build --platform linux/amd64 -f examples/policy/Dockerfile -t localhost/unloadbench-policy:check .
python -m unloadbench_policy check --rgb -- podman run --rm -i --pull=never --network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges --user 65534:65534 --tmpfs /tmp localhost/unloadbench-policy:check
```

默认评测节点使用 CPU 进行策略推理。评测器可在 RTX GPU 上渲染 RGB，同时让策略使用 CPU。模型若必须使用 GPU 推理，请在联系排期时说明显存与运行环境需求。执行策略的容器不接收凭据和宿主机目录，运行时关闭网络。[示例 Dockerfile](../examples/policy/Dockerfile)

## 4. 申请正式评测

在 GitHub 评测申请中填写方法名称与版本、用镜像仓库摘要锁定的容器引用（`registry/owner/policy@sha256:…`）、任务范围、控制层级、相机和硬件需求。镜像推送到仓库后即可取得摘要。专有模型可通过表单预约私下交付，权重、令牌及仓库凭据请勿贴到公开工单。维护者确认访问方式、算力与评测范围后安排运行。[填写评测申请](https://github.com/senad-robotics/UnloadBench/issues/new?template=evaluation-request.yml)

与论文对比时，请先核对报告中的镜像摘要、机型、任务、工作量、审计状态和场景覆盖率，再在相同条件下比较各任务的 UBS 和 eCPH。本地接口检查、PyBullet 开发回合和基于自报记录的离线评分均可用于开发调试。[论文结果对照](paper-comparison.zh-CN.md) · [指标定义](scoring.zh-CN.md)

## 其他编程语言的通信格式

评测器向 stdin 写入 UTF-8 编码的 JSON Lines。每个请求对应一行以换行符结尾的 stdout 回复，写完立即刷新。每个进程的请求编号从 1 开始。回合先调用 `reset`，再交替调用 `act` 和 `on_result`，最后调用 `close`。下面两行分别是退出请求和策略回复。

```json
{"id":8,"op":"close","data":null}
{"id":8,"result":null}
```

请求含 `id`、`op` 和 `data`。四种操作的 `data` 分别为任务信息、观测、执行反馈及 null。回复含相同整数编号和 `result`。初始化和退出的结果为 null。策略可通过 `{"id":2,"error":"missing camera"}` 报告运行失败。

数组输入编码为 `{"dtype":"<f4","shape":[18,24],"data":"…"}`。将小端序、C 顺序排列的原始字节转为 base64。深度和点云常用 `<f4`，RGB 用 `|u1`，掩码用 `|b1`。这种编码保留传感器的 NaN 缺失值。动作数值必须为有限的 JSON 数字。校验器要求坐标和关节目标的绝对值不超过 1,000，物体尺寸等长度不超过 20 米，法向、方向轴和四元数的范数与 1 的差不超过 0.01，低层动作持续时间在 (0, 1] 秒内。省略可选字段即可采用仿真器默认值。请求上限为 256 MiB，回复上限为 256 KiB，均计入结尾换行符。
