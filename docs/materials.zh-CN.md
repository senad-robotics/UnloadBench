# 使用材质包渲染场景

[English](materials.md) · [项目说明](../README.zh-CN.md) · [场景几何数据](scenes.zh-CN.md)

可选材质包为测试场景添加纸箱印字、牛皮纸纤维、包裹面单、周转箱盖、涂漆钢板与磨损地板。作者使用 UnloadBench 1.7.0 的程序化外观模型烘焙了 206 张 PNG 贴图。包内的印字、面单和表面纹理均为合成图案。[下载 materials.zip](https://github.com/senad-robotics/UnloadBench/releases/download/v1.7.0/materials.zip) · [下载 scenes.json.gz](https://github.com/senad-robotics/UnloadBench/releases/download/v1.7.0/scenes.json.gz)

## 渲染一个场景

将两个下载文件保存在仓库根目录，使用 Python 3.10 或更高版本运行以下命令。

```sh
python -m pip install numpy Pillow
python -m zipfile -e materials.zip materials
python -m scene_tools --data scenes.json.gz render truck-0001 --materials materials --out renders/truck
python -m scene_tools --data scenes.json.gz export pallet-0001 --materials materials --out pallet.usda
```

ZIP 文件大小为 738,757,063 字节，SHA-256 为 `06a7862808705690053cb2f5934db002d74970eb0d82a3de74f532740e1d543f`。

打开 `renders/truck/rgb.png` 查看 CPU 预览。同一目录还包含以米为单位的深度数组 `depth.npy`、以毫米为单位的 16 位深度图 `depth.png`，以及相机参数 `camera.json`。使用支持纹理材质的 USD 查看器打开 `pallet.usda`。请将解压后的贴图保存在场景文件引用的路径上。

## 纹理和材质的对应关系

压缩包中的 `manifest.json` 列出每张 PNG 的路径、分辨率和 SHA-256。每种货物外观包含两张 3072 × 1024 贴图。横向三个方形区域从左到右分别对应局部 X 轴两面（前后）、Y 轴两面（左右）和 Z 轴两面（顶底）。颜色图按 sRGB 读取，切线空间法线图按线性数据读取。若单个面的纹理坐标落在 [0, 1] 内，则图集横坐标为 `u = (panel + u_face) / 3`，其中 panel 取 0、1 或 2。两张图共用相同的 UV 坐标。

| 材质 | 包内路径 | 参考渲染中的用途 |
| --- | --- | --- |
| 标准纸箱 | 从 `cargo/carton/00-albedo.png` 到编号 47 | 用于普通纸箱。纸筒使用第一张纸箱颜色图。 |
| 小型快递箱 | 从 `cargo/express/00-albedo.png` 到编号 31 | 宽度和高度均小于 0.30 米的纸箱。 |
| 塑料袋、周转箱 | `cargo/bag/`（12 对）、`cargo/tote/`（6 对） | 按记录中的货物类型或外观类别选择。周转箱顶部带有模制箱盖。 |
| 车厢壁 | `environment/wall-albedo.png`、同目录的 `wall-ribbing-normal.png` 和 `wall-corrugation-normal.png` | 涂漆钢板每 ⅓ 米平铺一次细肋纹理，也可选用粗波纹法线图。 |
| 地板、输送带 | `environment/floor-{albedo,normal}.png`、`equipment/belt-{u,v}-{albedo,normal}.png` | 参考地板每 3 米平铺一次。按输送带沿 UV 的运行方向选择对应的一对贴图。 |
| 警示标记 | `equipment/hazard-stripes-albedo.png` | 黄黑相间的斜条纹。 |

用货物的 `appearance.seed` 对该类外观数量取余，即得到从 0 开始的贴图编号。配对的法线图文件以 `-normal.png` 结尾。参考着色器的纸板粗糙度取 0.90，塑料袋和周转箱取 0.45，货物法线强度取 0.70。

## 参考光照和相机设置

场景的 `lighting` 字段在 Isaac Sim 参考渲染器中选择下表的相对光强。卡车场景在车门外放置与车门大小相当的面光源，沿车顶两侧布置可启用的灯带，并用穹顶光模拟柔和天光。机器人工作灯随底座移动。托盘场景使用中性白色顶灯。

| 光照配置 | 日光 | 穹顶光 | 车顶灯带 |
| --- | ---: | ---: | ---: |
| `dock_standard` | 1.00 | 1.00 | 0 |
| `interior_led` | 0.70 | 0.70 | 1.00 |
| `dim_interior` | 0.45 | 0.45 | 0.35 |
| `door_backlight` | 3.00 | 0.60 | 0 |
| `low_light` | 0.25 | 0.25 | 0 |

下表列出参考机器人相机的分辨率、水平视场和仿真的深度量程。M-710iD/70 顶部还配有激光雷达。各传感器的安装位姿和采集参数见对应的机型配置。[卸车机器人配置](../robots/profiles/ub_mobile_m710.json) · [拆垛工作站配置](../robots/profiles/ub_cell_r2000.json)

| 任务与相机 | 分辨率 | 水平视场 | 深度量程 |
| --- | ---: | ---: | ---: |
| 卸车，桅杆 | 1200 × 1000 | 53.1° | 1.2–3.5 米 |
| 卸车，腕部 | 1280 × 800 | 90° | 0.26–3.0 米 |
| 卸车，车体前方和前方两角 | 1280 × 800 | 90° | 0.25–6.0 米 |
| 拆垛，上方 | 1280 × 960 | 60° | 0.8–4.5 米 |

RTX 相机通过直方图控制自动曝光，再加入轻度光学模糊、渐晕和随增益变化的噪声。参考深度模型包括量程限制、遮挡及与材质有关的回波缺失。CPU 预览使用独立的 640 × 480 查看相机、简化光照和理想几何深度。项目网站的三张 Isaac Sim 参考图展示了完整渲染设置的效果。

## 制作环境、可选资源与条款

本次下载使用 UnloadBench 1.7.0 的生成器重新烘焙材质，随机种子为 7，每个货物面的分辨率为 1024 × 1024。烘焙环境为 Ubuntu 22.04、Python 3.10.12、NumPy 1.26.4、Pillow 9.0.1 和 DejaVu Sans 字体。周转箱的两张贴图均已烘入原参考渲染器绘制的模制箱盖。原参考环境使用 Isaac Sim 6.1.0。着色器、光照、相机位姿、后处理和渲染器版本都会影响最终图像。

如需在 Isaac Sim 中添加仓库背景，可从 NVIDIA 内容浏览器单独获取 Full Warehouse，路径为 `/Isaac/Environments/Simple_Warehouse/full_warehouse.usd`。作为视觉背景导入时，该资源适用其自身条款。材质包仅含程序生成的贴图。部分测试场景的纸箱布局来自 SCD 标注。[NVIDIA 环境资源](https://docs.isaacsim.omniverse.nvidia.com/latest/assets/usd_assets_environments.html) · [场景来源与条款](scenes.zh-CN.md)

版权所有，2026 The UnloadBench Authors。团队拥有的本次烘焙材质包仅供非商业研究。再分发材质包或其中的贴图（包括重新打包的副本），须事先取得权利人书面许可。此前已授予且有效的许可继续适用。包内的 `TERMS.txt` 包含完整的材质使用说明。
