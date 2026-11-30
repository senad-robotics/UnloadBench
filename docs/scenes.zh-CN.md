# 使用测试场景

[English](scenes.md)

测试集有 500 个卡车卸货场景和 500 个托盘拆垛场景。每项任务分四档难度，每档 125 个场景，合计 158,284 件货物。压缩 JSON 保存了固定的货物几何、位姿、质量、摩擦、外观、光照和杂物，可用同一份数据按需渲染彩色图和深度图。

[下载全部 1,000 个场景](https://github.com/senad-robotics/UnloadBench/releases/download/v1.7.0/scenes.json.gz) · [可选 RGB 材质](materials.zh-CN.md)

## 读取本地数据包

在仓库根目录运行下列命令，并将 `scenes.json.gz` 指向本地场景包。列出场景和生成评测清单需要 Python 3.10 或更高版本，渲染需要 NumPy 和 Pillow。

```sh
python -m pip install numpy Pillow
python -m scene_tools --data scenes.json.gz list --task truck --limit 3
python -m scene_tools --data scenes.json.gz render truck-0001 --out renders/truck
python -m scene_tools --data scenes.json.gz export pallet-0001 --out pallet.usda
python -m scene_tools --data scenes.json.gz manifest --out manifest.json
```

渲染器输出彩色图、以米为单位的深度数据和相机标定信息。USDA 场景采用米制、Z 轴向上。货物中心的高度以载具承载面为基准，质量单位为千克，姿态四元数按 w、x、y、z 排列。每个场景有固定编号，例如 `truck-0001` 和 `pallet-0001`。把编号写入回合记录的 `scene` 字段即可关联结果。

评测清单包含预期运行的场景及各场景初始货物数量。把清单和回合记录一起交给[离线评分器](scoring.zh-CN.md)。渲染和 USD 导出使用完整布局。CPU 开发工位可取出承载面上的一个或一组纸箱，在固定机械臂上试跑。工位试跑有独立编号和货物数量，算分时需使用对应的工位清单。

## 数据来源与许可

| 场景来源 | 数量 | 本次下载的许可 |
| --- | ---: | --- |
| UnloadBench 团队程序生成 | 817 | [仅限非商业研究，再分发须获书面许可](../LICENSES/Scene-Research-Terms.txt) |
| 依据 Stacked Carton Dataset（SCD）纸箱标注构建 | 183 | [CC BY-NC-SA 4.0，署名、非商业性使用、相同方式共享](https://creativecommons.org/licenses/by-nc-sa/4.0/) |

每条记录都有 `license` 和 `source.kind` 字段。程序生成的场景标为 `procedural`，依据标注构建的场景标为 `photo_layout`。后者通过 `source.sections` 保留来源图像索引。183 个场景使用了 366 张图像的标注。团队将标注中的纸箱表面校正、缩放并重建为三维货堆，加入货物后通过物理仿真使其落稳。包内不含 SCD 照片像素。

使用场景请注明 UnloadBench Authors。使用 SCD 衍生布局时，还需注明 Jinrong Yang 等人的 *SCD: A Stacked Carton Dataset for Detection and Segmentation* 并保留原数据署名。SCD 作者要求用于学术研究。本版使用按任务编排的编号，省略了内部构建信息。[SCD 项目与数据条款](https://github.com/yancie-yjr/scd.github.io#31-dataset-license)

团队自有场景在本次下载中采用上述研究许可。此前已有效授予的权利继续有效。SCD 衍生部分允许按 CC BY-NC-SA 条款再分发。
