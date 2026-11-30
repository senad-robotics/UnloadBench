[English](README.md) | [简体中文](README.zh-CN.md)

# UnloadBench

**机器人能卸下多少件货物？每次抓取后，剩下的货垛又发生了什么？** UnloadBench 通过闭环仿真评测机器人卸车与托盘拆垛。机器人根据自身传感器的观测采取动作。评测器核实货物是否送达，记录货垛扰动与货损，并检查机器人运动是否符合物理约束。

[项目网站](https://senad-robotics.github.io/UnloadBench/?lang=zh-CN) · [评分指南](docs/scoring.zh-CN.md) · [基线方法](baselines/README.zh-CN.md) · [机器人配置](robots/README.zh-CN.md)

![Isaac Sim 仿真参考图：配备吸盘阵列的机器人在敞开的车门前面对整垛纸箱。](docs/assets/dock.webp)

*从装卸月台看任务 A，画面由 NVIDIA Isaac Sim 渲染。[桅杆相机视角](docs/assets/mast.webp)展示了机器人从车门前看到的同一批货物。*

## 可以运行哪些组件

| 组件 | 输入 | 输出 |
| --- | --- | --- |
| [离线评测器](docs/scoring.zh-CN.md) | 自有仿真器或评测系统生成的回合记录，可附场景清单 | 各回合、难度等级、任务类别及总体的 UBS 分数和有效每小时处理件数 |
| [深度点云抓取基线](baselines/depth_pick.py) | 车辆或托盘场景中，以世界坐标表示的传感器点云 | 候选吸取位置和表面法向 |
| [LeRobot ACT 适配器](baselines/lerobot_act.py) | 本地 ACT 检查点及与之匹配的图像和状态观测 | 一段预测动作序列 |
| [四套机器人配置](robots/README.zh-CN.md) | 随附配置或自定义配置 JSON | 对应的 FANUC 机械臂 URDF、外观和碰撞网格及关节名称 |

完整基准包含 **1,000 个冻结仿真测试场景**，覆盖两类任务和四个难度等级。任务 A 使用配备 FANUC M-710iD/70 的移动机器人卸载货车与集装箱。任务 B 使用配备 FANUC R-2000iC/165F 的工作站拆垛。扩展机型 M-20iD/35 和 CRX-30iA 均支持这两类任务。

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

本版本提供离线评分器、合成示例、基线推理代码和公开机械臂模型。完整仿真器、官方运动规划器、保留测试场景、训练数据和策略权重均未随包发布。页面上的参考图来自仿真渲染。示例分数用于说明计算方法，不代表机器人的实测成绩。

- **项目代码。** 本次发布的团队自有评测脚本、基线适配器和机型检查工具采用 PolyForm Noncommercial 1.0.0。商业使用本版本需要另行获得权利人许可。此前版本的已有授权继续适用。[软件包条款](LICENSE) · [署名与第三方声明](NOTICE) · [基线来源](baselines/README.zh-CN.md#来源与许可) · [机型配置来源](robots/README.zh-CN.md#来源与许可)
- **FANUC 机械臂描述与网格**保留 Apache License 2.0。各机型目录分别附有 FANUC 的许可证及 UnloadBench 所做修改的说明。[机型文件](robots/README.zh-CN.md)
- **本次编写的文档、合成示例记录和机型配置 JSON 文件**采用 CC BY-NC 4.0。参考渲染图由 UnloadBench 作者提供，保留 CC BY 4.0。网页字体 Barlow 另有许可。[示例署名](examples/NOTICE.md) · [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/) · [渲染图许可](https://creativecommons.org/licenses/by/4.0/) · [字体许可证](docs/assets/FONT-LICENSE.txt)
- 完整基准的部分场景使用 SCD 纸箱标注重建布局。本次未分发来源照片和派生布局。
