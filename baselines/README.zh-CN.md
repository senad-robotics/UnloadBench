[English](README.md) · 简体中文

# 基线方法

深度点云基线从一次传感器观测中选取吸取位置。ACT 适配器则使用已有的模型权重，根据图像和机器人状态预测一段动作。以下命令均在仓库根目录运行。[中文项目说明](../README.zh-CN.md) · [机器人配置](../robots/README.zh-CN.md)

## 从深度点云选取抓取位置

安装 NumPy 后即可在 CPU 上运行两个合成示例。

```sh
python -m pip install numpy
python -m baselines.depth_pick --task A --example
python -m baselines.depth_pick --task B --example
```

| 任务 | 如何选择 | 示例输出位置 `point_m` | 表面外法向 `normal` |
| --- | --- | --- | --- |
| A · 车辆及集装箱卸货 | 将点投影到横向与高度网格，每格保留最近的可见表面。在距最前表面 5 厘米以内的候选面中，选上沿最高者。 | `[1.4, -0.3, 0.64]` | `[-1, 0, 0]` |
| B · 托盘拆垛 | 将点投影到水平网格，每格保留最高的表面，再从候选面中选出最高者。 | `[0.72, 0.19, 0.65]` | `[0, 0, 1]` |

两种任务均从深度相近的相邻网格中提取连通块，用接近矩形的区域作为候选面。输出 JSON 的 `candidates` 表示候选面数量。如果没有合适的候选，输出为 `{"action": "no_target", "candidates": 0}`。将选中的位置和法向交给自己的控制器或仿真器，执行运动并核验货物交付。

使用实测点云时，先将所有观测转换到同一世界坐标系，再保存为无表头 CSV。每行依次为 `x,y,z`，单位为米。车辆中心线为 `y = 0`，`+x` 从车门指向车厢深处，`+z` 竖直向上。为任务 A 提供机器人底座的 x 坐标和车厢净宽、净高。为任务 B 指定托盘工作区的 x、y 范围。

```sh
python -m baselines.depth_pick --task A --points my_sensor_points.csv --base-x 0.0 --width 2.4 --height 2.4
python -m baselines.depth_pick --task B --points my_sensor_points.csv --x-range 0 1.5 --y-range -0.8 0.8
```

## 运行 ACT 检查点

在兼容 LeRobot 0.4.4 的独立环境中，准备本地 ACT（Action Chunking Transformer）检查点目录。其中应包含 `config.json`、模型权重和随训练保存的观测预处理器、动作后处理器。适配器读取一次观测，返回检查点动作空间中的连续多步预测。

```sh
python -m pip install "lerobot==0.4.4"
python -m baselines.lerobot_act --checkpoint /path/to/pretrained_model --observation observation.npz --device cpu
```

下面以一个状态向量和一张相机图像为例。将变量替换成自己的观测数组，并按该检查点的 `config.json` 调整特征名、数组形状、相机顺序和状态字段。图像数组需为未添加批维度的 `uint8`，按高、宽、通道排列。若训练时将深度编码为图像，推理时也应沿用该编码。

```python
import numpy as np

np.savez("observation.npz", **{
    "observation.state": measured_state,
    "observation.images.mast_rgbd": encoded_image,
})
```

输出 JSON 中，`actions` 的形状为 `[步数, 动作维数]`。检查点权重、输入观测和动作执行环境由使用者提供。[LeRobot 0.4.4 处理器文档（英文）](https://huggingface.co/docs/lerobot/v0.4.4/en/introduction_processors)

## 来源与许可

| 文件 | 实现来源 |
| --- | --- |
| [depth_pick.py](depth_pick.py) | 实现 UnloadBench v1.7.0 参考感知模块中 `wall_faces`、`top_faces` 的网格算法，以及 `front_top`、`topdown` 选取规则。通用投影、连通块处理、CSV 命令行接口和两个合成点云示例为本次发布编写。 |
| [lerobot_act.py](lerobot_act.py) | 检查点加载、观测张量转换、预处理、后处理及多步动作预测改编自 v1.7.0 的 LeRobot ACT 推理流程。NPZ 读取、输入检查和单次观测命令行接口为本次发布编写。 |
| [__init__.py](__init__.py) | 本次发布的 Python 包入口标记。 |

本次发布的项目自有基线代码采用 PolyForm Noncommercial 1.0.0，新编写的说明文档采用 CC BY-NC 4.0。此前已经按其他许可证分发的版本保留原有授权。Hugging Face LeRobot 由使用者另行安装，沿用其上游 Apache 2.0 许可。[软件包许可证](../LICENSE) · [署名与第三方声明](../NOTICE)
