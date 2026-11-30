[English](README.md) | [简体中文](README.zh-CN.md)

# UnloadBench

**机器人能卸下多少件货物？每次抓取后，剩下的货垛又发生了什么？** UnloadBench 通过闭环仿真评测机器人卸车与托盘拆垛。机器人根据自身传感器的观测采取动作。评测器核实货物是否送达，记录货垛扰动与货损，并检查机器人运动是否符合物理约束。

[项目网站](https://senad-robotics.github.io/UnloadBench/?lang=zh-CN) · [测试场景指南](docs/scenes.zh-CN.md) · [评分指南](docs/scoring.zh-CN.md) · [基线方法](baselines/README.zh-CN.md) · [机器人配置](robots/README.zh-CN.md)

![Isaac Sim 仿真参考图：配备吸盘阵列的机器人在敞开的车门前面对整垛纸箱。](docs/assets/dock.webp)

*从装卸月台看任务 A，画面由 NVIDIA Isaac Sim 渲染。[桅杆相机视角](docs/assets/mast.webp)展示了机器人从车门前看到的同一批货物。*

## 可以运行哪些组件

| 组件 | 输入 | 输出 |
| --- | --- | --- |
| [正式评测策略接口](docs/submissions.zh-CN.md) | 容器化策略，接收评测器发送的观测 | 本地接口检查，以及申请在论文基准上进行审计评测的入口 |
| [场景工具](docs/scenes.zh-CN.md) | 本地测试场景几何归档 | 场景列表、指定场景的几何视图或 USDA 文件 |
| [CPU 开发仿真器](#运行开发仿真) | 随附的卡车或托盘示例，以及 Python 策略 | 物理仿真生成的回合记录、运动回放及本地评分 |
| [离线评测器](docs/scoring.zh-CN.md) | 自有仿真器或评测系统生成的回合记录，可附场景清单 | 各回合、难度等级、任务类别及总体的 UBS 分数和有效每小时处理件数 |
| [深度点云抓取基线](baselines/depth_pick.py) | 车辆或托盘场景中，以世界坐标表示的传感器点云 | 候选吸取位置和表面法向 |
| [LeRobot ACT 适配器](baselines/lerobot_act.py) | 本地 ACT 检查点及与之匹配的图像和状态观测 | 一段预测动作序列 |
| [四套机器人配置](robots/README.zh-CN.md) | 随附配置或自定义配置 JSON | 对应的 FANUC 机械臂 URDF、外观和碰撞网格及关节名称 |

## 与论文结果对比

先运行示例深度策略，再接入自己的模型，使用镜像摘要申请评测。项目方在主赛道的 M-710iD/70 卡车卸货机器人和 R-2000iC/165F 托盘工作站上运行策略，采用与论文相同的工作量和审计规则。端到端策略也可通过接口直接返回关节和夹具控制指令。[策略提交指南](docs/submissions.zh-CN.md) · [论文结果与对照条件](docs/paper-comparison.zh-CN.md)

## 查看 1,000 个测试场景

测试集包含 **500 个卡车与集装箱卸货场景**（任务 A）和 **500 个托盘拆垛场景**（任务 B）。每类任务分为四个难度等级，每个等级各有 125 个场景。全部布局中，817 个由程序生成，183 个根据 SCD 纸箱标注重建。几何归档仅覆盖原始数据的测试集。

在场景目录中可查看每个测试场景的俯视预览。将几何归档下载到仓库根目录，即可使用全部 1,000 个测试场景。可选材质包提供烘焙好的颜色图和法线图，可用于生成带纹理的视图。[浏览全部场景](https://senad-robotics.github.io/UnloadBench/catalog.html?lang=zh-CN) · [下载 scenes.json.gz](https://github.com/senad-robotics/UnloadBench/releases/download/v1.7.0/scenes.json.gz) · [下载 materials.zip](https://github.com/senad-robotics/UnloadBench/releases/download/v1.7.0/materials.zip) · [场景指南](docs/scenes.zh-CN.md) · [材质指南](docs/materials.zh-CN.md)

使用 Python 3.10 或更高版本运行以下命令。先安装渲染依赖，再列出前三个卡车场景、渲染一个卡车场景，并将一个托盘场景导出为 USD。

```sh
python -m pip install numpy Pillow
python -m scene_tools --data scenes.json.gz list --task truck --limit 3
python -m scene_tools --data scenes.json.gz render truck-0001 --out renders/truck
python -m scene_tools --data scenes.json.gz export pallet-0001 --out pallet.usda
```

正式 Isaac Sim 评测中，任务 A 使用配备 FANUC M-710iD/70 的移动卸货机器人，任务 B 使用配备 FANUC R-2000iC/165F 的拆垛工作站。扩展机型 M-20iD/35 和 CRX-30iA 均支持这两类任务。

## 运行开发仿真

CPU 开发仿真器使用 PyBullet、固定底座的 FANUC M-20iD/35 和俯视深度相机。仿真器逐步计算刚体运动，并根据货物实际落点核验交付。随附的两个小型场景可用于在本地比较策略。正式评测遵循 Isaac Sim 协议，对机器人和货物的运动进行审计。

### 1. 选择公开场景

在 Linux x86-64 的 Python 3.10 环境中，从仓库根目录安装开发依赖。场景文件给出取货区、纸箱及放置区的布局。可以查看或复制修改[卡车场景](examples/scenes/truck.json)或[托盘场景](examples/scenes/pallet.json)。

```sh
python -m pip install -r devsim/requirements.txt
```

### 2. 接入抓取策略

可以直接运行[随附策略](devsim/policies.py)。要测试自己的规则，将下面的代码保存为仓库根目录的 `my_policy.py`。这个例子调用随附策略选择抓取点；如果抓取点距取货区边缘不足 3 厘米，就提前结束作业。

```python
from devsim.policies import pick as reference_pick

def pick(observation):
    action = reference_pick(observation)
    if action["type"] == "pick":
        x, y = action["point"][:2]
        cx, cy = observation["source"]["center_xy"]
        width, depth = observation["source"]["size_xy"]
        if abs(x - cx) > width / 2 - 0.03 or abs(y - cy) > depth / 2 - 0.03:
            return {"type": "stop"}
    return action
```

运行器在每次尝试后再次调用策略，传入以米为单位的世界坐标观测点云、作业区边界、关节位置以及剩余尝试次数。策略返回抓取动作 `{"type": "pick", "point": [x, y, z]}` 或停止动作 `{"type": "stop"}`。把运行命令的策略参数换成 `--policy my_policy:pick` 即可使用上述自定义策略。

### 3. 仿真两类任务

先对两个场景运行随附策略。机械臂由关节控制器驱动，吸具接触货物后才能吸附。运行器检查货物是否实际进入放置区。比较不同策略时，可分别使用新的输出目录保存结果。

```sh
python -m devsim.run --scene examples/scenes/truck.json --policy devsim.policies:pick --out runs/ep_truck.json --replay runs/truck-replay.json
python -m devsim.run --scene examples/scenes/pallet.json --policy devsim.policies:pick --out runs/ep_pallet.json --replay runs/pallet-replay.json
```

### 4. 查看运动回放

用记录的轨迹生成独立 HTML，再用浏览器打开 `runs/truck.html`。要查看托盘回合，请改用 `pallet.json` 与 `pallet-replay.json`。

```sh
python -m devsim.replay --scene examples/scenes/truck.json --replay runs/truck-replay.json --out runs/truck.html
```

### 5. 给仿真回合评分

```sh
python -m unloadbench score runs --manifest examples/scenes/manifest.json
```

评分器读取运行生成的 `ep_*.json`，输出每个任务及总体的 UBS、eCPH。使用场景清单后，即使有回合缺失，两个预期场景仍会计入分母。[指标定义和记录格式](docs/scoring.zh-CN.md)

## 为两个示例回合评分

在本仓库根目录下，使用 Python 3.10 或更高版本运行以下命令。评测器只依赖 Python 标准库。

```sh
python -m unloadbench score examples/episodes.json --manifest examples/manifest.json
```

两条**合成示例记录**的总体成绩为 **75.0 UBS** 和 **210.0 eCPH**。车辆卸货示例中，应卸的 8 件货物有 6 件送达，另有 1 件受损，得到 50 UBS。托盘拆垛示例得到 100 UBS。两类任务等权平均。如果需要安装 `unloadbench` 命令，可运行 `python -m pip install .`。[输入格式与计算示例](docs/scoring.zh-CN.md)

评测自有系统时，UBS 对核实送达的货物计分，对扰动与货损扣分。eCPH 将机器人的仿真用时以及清理货损、人工补完作业的折算时间计入分母。使用者提供回合记录和物理有效性判定，评测脚本据此计算指标。正式排名需要另行完成经过审计的评测。

## 运行基线或检查机型

深度点云基线先分割可见表面，再选择抓取位置。车辆卸货优先选取最前一层中最高的箱面，托盘拆垛优先选取最高的朝上表面。以下示例使用合成点云，可在 CPU 上运行。

```sh
python -m pip install numpy
python -m baselines.depth_pick --task A --example
python -m baselines.depth_pick --task B --example
python -m robots.inspect_model ub_mobile_m710
```

任务 A 示例返回的位置为 `point_m = [1.4, -0.3, 0.64]`，表面外法向为 `[-1, 0, 0]`。将 `--example` 换成 `--points your_cloud.csv`，即可读取单位为米的实测点云。机型检查工具可核验 M-710iD/70 的 6 个活动关节和 14 个网格文件。

如需试用学习型策略，ACT 适配器可通过 LeRobot 0.4.4 加载自有检查点，依次执行观测预处理、策略推理和动作后处理。需要提供相匹配的权重，以及按检查点特征名组织的 NPZ 观测文件。[安装方法、运行命令与观测文件示例](baselines/README.zh-CN.md#运行-act-检查点)

## 发布范围与来源署名

本仓库提供测试场景几何工具、CPU 开发仿真器及其两个示例、轨迹回放工具、离线评分器、合成评分记录、基线推理代码和机械臂模型。项目单独维护正式 Isaac Sim 评测流程、官方运动规划器、训练数据和策略权重。三张参考图均由 Isaac Sim 渲染。

- **项目代码。** 本次发布的团队自有评测脚本、基线适配器和机型检查工具采用 PolyForm Noncommercial 1.0.0。商业使用本版本需要另行获得权利人许可。此前版本的已有授权继续适用。[软件包条款](LICENSE) · [署名与第三方声明](NOTICE) · [基线来源](baselines/README.zh-CN.md#来源与许可) · [机型配置来源](robots/README.zh-CN.md#来源与许可)
- **FANUC 机械臂描述与网格**保留 Apache License 2.0。各机型目录分别附有 FANUC 的许可证及 UnloadBench 所做修改的说明。[机型文件](robots/README.zh-CN.md)
- **本次编写的文档、合成示例记录和机型配置 JSON 文件**采用 CC BY-NC 4.0。参考渲染图由 UnloadBench 作者提供，保留 CC BY 4.0。网页字体 Barlow 另有许可。[示例署名](examples/NOTICE.md) · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) · [渲染图许可](https://creativecommons.org/licenses/by/4.0/) · [字体许可证](docs/assets/FONT-LICENSE.txt)
- **下载数据的条款。** 本次下载中的 817 个程序生成场景与新烘焙的材质包仅供非商业研究。再分发须事先取得权利人书面许可。183 个源自 SCD 的场景沿用 CC BY-NC-SA 4.0，可按该许可的条件再分发。此前已授予的有效许可继续适用。[场景条款与署名](docs/scenes.zh-CN.md) · [材质条款](docs/materials.zh-CN.md)
