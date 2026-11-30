[English](README.md) · 简体中文

# 机器人配置

每份 JSON 配置都列出机器人承担的任务、机械臂 URDF 路径、基座与工具坐标系、底座类型、末端执行器、放置目标，以及传感器名称和安装位置。URDF 和配套网格提供机械臂的运动学、外观及碰撞几何，可以用支持 URDF 的工具查看。[中文项目说明](../README.zh-CN.md) · [基线方法](../baselines/README.zh-CN.md)

## 四种公开机型

| 配置 | FANUC 机械臂 | 任务与评测组别 |
| --- | --- | --- |
| [ub_mobile_m710](profiles/ub_mobile_m710.json) | M-710iD/70 | 任务 A 主评测机型，负责卡车与集装箱卸货 |
| [ub_cell_r2000](profiles/ub_cell_r2000.json) | R-2000iC/165F | 任务 B 主评测机型，负责托盘拆垛 |
| [ub_mobile_m20](profiles/ub_mobile_m20.json) | M-20iD/35 | 扩展机型，支持任务 A 和 B |
| [ub_mobile_crx30](profiles/ub_mobile_crx30.json) | CRX-30iA | 扩展机型，支持任务 A 和 B |

例如，M-710iD/70 安装在可升降的移动底座上，使用吸盘阵列并向车载输送机放置货物。R-2000iC/165F 安装在固定工作站，配置泡棉吸具及上方 RGB-D 相机。这里的配置描述安装与传感器接口。控制器参数和整机动力学由接入的仿真环境提供。

## 检查 URDF、坐标系和网格

在仓库根目录运行以下命令。第一条依次检查所有随附机型；第二条仅检查指定机型。

```sh
python -m robots.inspect_model
python -m robots.inspect_model ub_mobile_m710
```

检查工具读取配置和 URDF，验证基座与工具坐标系存在，并逐一确认 URDF 引用的网格文件可以找到。输出的每一行是一条 JSON 记录，含机型、任务、评测组别、坐标系、非固定关节名和网格文件数。M-710iD/70 的结果包含 6 个活动关节（`J1` 至 `J6`）和 14 个网格文件。

也可传入自有配置的 JSON 路径。程序从该配置文件所在目录解析 `arm_urdf`，再从 URDF 所在目录解析相对网格路径。Python 调用示例如下。

```python
from robots.inspect_model import load_profile

profile, urdf_path = load_profile("robots/profiles/ub_mobile_m710.json")
print(profile["tool_frame"], urdf_path)
```

## 来源与许可

| 文件 | 实现来源 |
| --- | --- |
| [profiles/](profiles/) | 四份配置选取 UnloadBench v1.7.0 机型中的公开机械臂和传感器标识，使用新的 JSON 格式与相对资源路径。 |
| [models/](models/) | 各机型目录包含展开后的 URDF、外观和碰撞网格、上游许可证，以及记录修改内容的 `NOTICE.md`。这些机械臂模型保留 FANUC 的 Apache 2.0 许可。 |
| [inspect_model.py](inspect_model.py)、[__init__.py](__init__.py) | 本次发布编写的配置加载、坐标系与网格检查、命令行接口和 Python 包标记。 |

本次发布的项目原创检查脚本采用 PolyForm Noncommercial 1.0.0。四份机型配置 JSON 与新编写的说明文档采用 CC BY-NC 4.0。此前已经授予的许可继续有效。模型的上游来源与修改说明可在各机型目录中查阅。[FANUC 上游描述](https://github.com/FANUC-CORPORATION/fanuc_description) · [软件包许可证](../LICENSE) · [署名与第三方声明](../NOTICE)

传感器配置保留原始安装位姿、型号，以及配置中给出的视场、量程、双目基线和采集时间。RGB-D 的 `px` 是宽和高，`fov_deg` 是水平与垂直视场角（度），`range` 和 `baseline` 单位为米，时间单位为秒。
