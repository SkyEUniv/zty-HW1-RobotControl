# ForceCircle · 三轴直角坐标机器人恒力描圆

在 MuJoCo 中模拟球头沿半径 90 mm 的圆运动，同时以 5 N 的目标法向力压住工作台。台面先升高再回落，比较固定竖直位置参考与力反馈调节两种策略。项目包含与课程实验第 5.1–5.4 节对应的四项实验、三维回放、视频导出和结果校验。

**要生成四项实验合在一起的 66 秒视频，请直接运行 `export_video.py`。** 也可运行 `python run.py --video`。两个入口均自动计算四项实验、保存数据与图片、生成一个完整视频。无需先运行其他脚本。

**成片位置**　`output/video/ForceCircle_All_Experiments.mp4`

### Windows 上直接点击运行

1. 完整解压。保留与 Python 文件同级的 `gantry.xml` 和 `fonts/`。将项目放在可写目录下。
2. 在 PyCharm 或 VS Code 打开项目，选择 Python 3.12 的虚拟环境。首次使用请按第 1.1 节安装 `requirements.txt` 中的依赖。
3. 打开 `export_video.py`。PyCharm 中右键选择“运行 export_video”，VS Code 中点击右上角“运行 Python 文件”。无需额外参数，无需录屏。
4. 查看运行面板。先完成 14 种工况，再显示 `[Render 1/9]` 至 `[Render 9/9]` 和 `[Encode]`。等到 `Full video:` 后显示完整路径、1650 帧、66.00 秒和文件大小，再打开 MP4。渲染耗时取决于显卡和处理器，通常会长于视频本身。
5. 运行 `check_results.py` 检查数据和已生成的视频。课程只收一个视频，选择上面的完整 MP4 即可。

## 1. 快速开始

### 1.1 环境与安装

推荐 Windows 11 x64、Python 3.12 64 位。数值计算使用 CPU，无需 CUDA、ROS 或额外的机器人模型。MuJoCo 版本固定为 3.3.7。三维窗口及视频渲染需要可用的 OpenGL 环境，数值计算及 PNG 绘图可以独立完成。

1. 将整个压缩包解压到可写目录，例如 `D:\ForceCircle`。打开含 `run.py`、`gantry.xml`、`requirements.txt` 的那一层。不要直接在压缩包内运行。
2. 在 VS Code 中选择“文件 → 打开文件夹”，打开上述目录。安装 Microsoft 的 Python 扩展。如果已经有 Python 3.12 虚拟环境，可以直接选用。
3. 新建环境时，在 VS Code 中按 `Ctrl+Shift+P`，选择 `Python: Create Environment`，选择 `Venv` 和 Python 3.12。若提示选择依赖文件，勾选 `requirements.txt`。
4. 用 `Python: Select Interpreter` 确认选择项目的 `.venv\Scripts\python.exe`。关闭旧终端并新建终端，检查环境。

~~~text
python --version
python -c "import sys; print(sys.executable)"
python -m pip install -r requirements.txt
python -c "import mujoco; print(mujoco.__version__)"
~~~

最后应显示 `3.3.7`。如 VS Code 未自动激活虚拟环境，也可在项目目录直接使用以下命令，不需要调整系统脚本权限。

~~~text
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py --video
.\.venv\Scripts\python.exe check_results.py --require-video
~~~

若使用 PyCharm，打开同一目录，在设置中选用 Python 3.12 虚拟环境并安装依赖。直接运行 `run.py` 即可计算四项默认实验。要附加参数，在运行配置的“脚本参数”中只填 `--exp 1 --view` 等参数，不需要再写解释器和文件名。

### 1.2 最常用的操作

以下示例假定当前目录含 `run.py`，并且 `python` 指向已安装依赖的解释器。也可以把每行开头的 `python` 替换为 `.\.venv\Scripts\python.exe`。

| 要做什么 | 运行命令 | 输出 |
| --- | --- | --- |
| 计算全部四项默认实验 | `python run.py` | 四个实验子目录，不弹窗 |
| 检查默认结果 | `python check_results.py` | 终端显示检查结果 |
| 只运行控制策略实验 | `python run.py --exp 1` | `output/01_strategy/` |
| 只运行台面高度实验 | `python run.py --exp 2` | `output/02_height/` |
| 只运行导纳增益实验 | `python run.py --exp 3` | `output/03_gain/` |
| 只运行摩擦实验 | `python run.py --exp 4` | `output/04_friction/` |
| 观察三维回放 | `python run.py --view` | 实验一数据及约 11 秒的窗口回放 |
| 四项实验及完整视频 | `python run.py --video` 或 `python export_video.py` | 四项实验与 `output/video/ForceCircle_All_Experiments.mp4` |
| 使用现有数据重新制作完整视频 | `python export_video.py --from-output` | 跳过数值仿真与绘图，重新渲染和编码 |
| 检查默认结果且要求完整视频存在 | `python check_results.py --require-video` | 核对帧数、时长、分辨率、编码、帧率和文件大小 |
| 只导出实验一短片 | `python run.py --exp 1 --video` | 实验一数据及 `output/01_strategy/video/demo.mp4` |
| 查看参数帮助 | `python run.py --help` | 终端帮助 |

`python analyze.py` 与无参数的 `python run.py` 等效，均会重新仿真。`python run.py --study` 为兼容旧用法，运行实验一和二。`--study` 与 `--exp` 二选一。`--view` 与 `--video` 互斥。完整视频也可用 `python run.py --exp all --video`。单项视频只支持 `--exp 1 --video`。

### 1.3 运行是否成功

全部默认实验完成时会显示 `Completed 14 distinct simulations.` 及实际输出路径。随后运行 `python check_results.py`，应看到：

~~~text
01_strategy: 2 records OK
02_height: 6 records OK
03_gain: 5 records OK
04_friction: 8 records OK
PASS: 4 experiments, 14 distinct simulations, 5 plots.
~~~

如果选择了视频导出，请等到终端打印 MP4 大小、程序正常退出后再校验。仅看到数值计算完成提示时，视频可能仍在写入。

校验脚本只读默认四个目录，检查文件数量、每份记录的采样时间、力和位置 RMSE、共享工况的一致性、分段占比、零力记录及五张 PNG。MP4 可选，存在时还会检查帧数、时长和 30 MB 大小上限。只运行某项实验后，其他默认目录可能尚未生成，此时先运行完整实验再做全量校验。校验不要求自定义工况与默认数据相等。

## 2. 在哪里找结果

所有输出均以 `run.py` 所在文件夹为基准。即使从其他工作目录启动，结果仍保存在项目的 `output/` 内。项目首次运行时自动创建缺少的目录。

| 项目相对路径 | 内容 | 适合查看什么 |
| --- | --- | --- |
| `output/01_strategy/` | 2 份原始记录、3 张指标表、2 张图，可选视频 | 两种控制策略的性能和误差来源 |
| `output/02_height/` | 6 份原始记录、1 张指标表、1 张图 | 不同台面高度的影响 |
| `output/03_gain/` | 5 份原始记录、2 张指标表、1 张图 | 增益、瞬态响应和接触连续性 |
| `output/04_friction/` | 8 份原始记录、1 张指标表、1 张图 | 含摩擦和仅法向接触的配对结果 |
| `output/video/` | 四项实验合成的 MP4 | 课程提交用的 66 秒视频 |
| `output/custom/` | 按标签和参数组合隔离的自定义实验 | 调参、复查和保留不同版本 |

四个实验目录内采用相同的文件分类。

- `raw/` 存放每组工况的逐毫秒 CSV。文件名示例 `hybrid_h2_k0.006_friction.csv` 表示力反馈、台面升高 2 mm、增益 0.006、含摩擦。后缀 `normal` 表示仅法向接触。`k0.01` 和 0.010 表示相同增益。
- `metrics/summary.csv` 每个工况一行，末列 `raw_file` 给出相对该实验目录的原始记录路径。建议先看这张表，再打开具体时间序列。
- `figures/` 保存 PNG 图片。橙色表示固定参考，绿色表示力反馈。增益图使用五条不同颜色的曲线。
- `settings.json` 保存本次使用的 Python、MuJoCo、NumPy 版本，以及采样步长、半径、增益、轴顺序和全部工况参数。
- `output/video/` 存放完整视频。实验一短片仅在显式指定 `--exp 1 --video` 时写入 `output/01_strategy/video/`。

**为什么会有 21 份原始 CSV？** 每个实验都保留独立查看所需的全部记录。实验二的 6 组已包含实验一的 2 组。实验三的 5 组中有 1 组与实验一共用。实验四的 8 组中有 4 组来自实验二。一次运行全部默认实验只需要计算 6 + 4 + 4 = 14 个不同工况，随后将共享记录分发至相关目录。分别启动多次时会重新计算所选实验。

## 3. 实验原理与默认工况

模型为三轴直角坐标机器人。横梁沿 Y 轴移动，滑块沿 X 轴移动，球头沿 Z 轴移动。参考圆的角度按五次多项式规划，描圆起止速度与加速度为零。两组均采用平面 PD 位置控制。竖直方向采用带重力补偿的 PD 内环和基于接触力的导纳外环。

| 仿真时间 | 动作 |
| --- | --- |
| 0–1 s | 从台面上方 25 mm 下降至接触位置附近 |
| 1–2 s | 两组均启动法向力反馈，目标力在 0.45 s 内升至 5 N |
| 2–10 s | 沿半径 90 mm 的圆运动一圈 |
| 4–4.3 s | 描圆期间，台面平滑上升至指定高度 |
| 4.3–7 s | 台面保持高位 |
| 7–7.3 s | 台面回落至原始高度 |
| 10–11 s | 退出力反馈并抬起工具 |

程序按 Y、X、Z 排列广义坐标和电机。按此顺序，比例增益为 (2400, 2400, 4000) N/m，微分增益为 (120, 90, 100) N·s/m。工具与横梁间的 Y 向偏移为 −50 mm，控制器已补偿。只有球头和台面参与接触求解。

- **固定参考组 `baseline`** 在预压后冻结 Z 轴参考高度。实际球头位置仍由动力学和接触反力决定。
- **力反馈组 `hybrid`** 将上一周期滤波法向力减去当前目标力，再乘导纳增益和时间步长，得到竖直参考高度增量。实际力偏大时抬高参考，偏小时降低参考。力滤波时间常数为 12 ms，参考限幅为 −12 至 10 mm，电机力限幅为 ±60 N。控制器不读取台面升高量。

## 4. 四个实验与报告图表的对应关系

### 4.1 实验一 · 控制策略对比（第 5.1 节）

运行 `python run.py --exp 1`。保持目标力 5 N、台面升高量 2 mm、增益 0.006 m/(N·s) 不变。比较固定参考与持续力反馈。

| 文件，位于 `output/01_strategy/` | 对应用途 |
| --- | --- |
| `figures/force.png` | 图 3。上图为竖直参考高度与台面高度，下图为实际法向力 |
| `metrics/summary.csv` | 表 3。力误差、峰值、最小力及平面误差 |
| `metrics/stages.csv` | 表 4。每种策略各分为 5 个阶段，统计各段误差平方和占比 |
| `figures/xy.png` | 图 4。参考圆、实际轨迹、平面误差及切向误差 |
| `metrics/xy.csv` | 径向投影、切向和轮廓 RMSE 以及切向误差平方和占比 |

默认结果中，两组力 RMSE 约为 2.981 和 0.291 N，平面 RMSE 约为 0.252 和 0.178 mm。力反馈组高位保持期间压力更接近目标。台面回落时仍可能出现短时欠压，因此应结合最小力判断。

### 4.2 实验二 · 台面高度扰动（第 5.2 节）

运行 `python run.py --exp 2`。将两种策略分别用于 0、1、2 mm 的台面升高量。0 mm 时台面始终静止。对照 `output/02_height/figures/height.png`（图 5）与 `metrics/summary.csv`（表 5）。以相同高度的固定参考组为分母计算相对降幅。

| 台面升高量 | 固定参考力 RMSE | 力反馈力 RMSE |
| --- | ---: | ---: |
| 0 mm | 0.545 N | 0.019 N |
| 1 mm | 1.744 N | 0.150 N |
| 2 mm | 2.981 N | 0.291 N |

### 4.3 实验三 · 导纳增益对比（第 5.3 节）

运行 `python run.py --exp 3`。只运行力反馈组，每个工况的预压与描圆采用相同增益。查看 `output/03_gain/figures/gain.png`（图 6）、`metrics/summary.csv`（表 6）以及 `metrics/zero_force.csv`。

| 增益，单位 m/(N·s) | 力 RMSE | 上升后恢复时间 | 回落后恢复时间 |
| ---: | ---: | ---: | ---: |
| 0.002 | 0.653 N | 607 ms | 618 ms |
| 0.004 | 0.400 N | 228 ms | 226 ms |
| 0.006 | 0.291 N | 114 ms | 113 ms |
| 0.008 | 0.229 N | 62 ms | 61 ms |
| 0.010 | 0.188 N | 33 ms | 32 ms |

默认条件下，增益为 0.002 时分别在 7.218 s 和 7.243 s 记录到零力，两次采样间已恢复正压力。不能把两者间隔当作连续脱离时间。0.010 在本次测试范围内力误差最低，结果不代表任意更高增益都稳定。

### 4.4 实验四 · 切向摩擦对照（第 5.4 节）

运行 `python run.py --exp 4`。将球头与台面的 `condim` 同时设为 3 或 1，分别表示含切向摩擦和仅法向接触。每种模型均测试两种策略及 0、2 mm 两种高度。

`output/04_friction/figures/friction.png` 对应图 7，展示 2 mm 工况。`metrics/summary.csv` 对应表 7，包含所有 8 组数据。按 `height_mm` 和 `mode` 匹配后，比较两种 `condim`。在 2 mm 工况下，去除切向约束后两组的平面 RMSE 均约为 0.07225 mm。接触维度影响仿真约束求解，该结果仅用于比较本模型。

## 5. 自定义实验与避免覆盖

建议使用 `--out` 指定实验标签。程序把标签和参数组合放到 `output/custom/` 内，避免调参时覆盖标准结果。标签由 1–48 个英文字母、数字、下划线或短横线组成，不接受文件路径。

~~~text
python run.py --exp 1 --force 4 --height 1.5 --gain 0.004 --out test1
~~~

本例的结果写到 `output/custom/test1_F4.0_H1.5_K0.004/01_strategy/`。修改参数且不指定标签时使用 `test`。相同的标签和参数会重写该次运行涉及的同名文件，不会清空其他目录。需要保留不同版本时，请更换标签。只运行数值计算不会更新之前的视频。

| 参数 | 默认值 | 范围及适用实验 |
| --- | --- | --- |
| `--force` | 5 N | 1–10 N，四项实验共用 |
| `--height` | 2 mm | 0–4 mm，实验一和三。实验二、四按预设高度比较 |
| `--gain` | 0.006 m/(N·s) | 0.001–0.012，实验一、二、四。实验三按预设增益扫描 |
| `--exp` | 正常运行全部 | 1、2、3、4 或 all。未明确选择时，回放或修改物理参数默认只运行实验一，`--video` 默认生成四项标准实验的完整视频 |

以上参数范围是程序的输入限制，不能保证所有组合都能稳定接触。14 个独立工况对应默认配置。改变参数后共享工况数量可能变化，以终端实际计数为准。

## 6. CSV 字段与计算方法

每份原始记录含表头和 11000 行数值，采样间隔 0.001 s。只统计 `2 ≤ t < 10 s` 的 8000 个采样点。CSV 可直接用 Excel 或 Python 打开。

| 原始字段 | 含义 |
| --- | --- |
| `t_s` | 仿真时间，秒 |
| `x_ref_m, y_ref_m` | 平面参考坐标，米 |
| `x_m, y_m, z_m` | 球头最低点实际坐标，米 |
| `z_ref_m, table_m` | 竖直参考位置与台面升高量，米 |
| `target_N, normal_N` | 目标法向力、实际原始法向力，牛顿 |
| `error_mm` | 同一时刻实际点与参考点的平面距离，毫米 |
| `uy_N, ux_N, uz_N` | 三轴电机施加的驱动力，牛顿，按 Y、X、Z 排列 |

主要统计量：

- `force_rmse_N` 为实际原始法向力与目标力之差的均方根，`force_mae_N` 为平均绝对误差。统计不使用控制器内部的滤波力。
- `peak_N`、`min_N` 和 `mean_N` 为描圆段峰值力、最小力和平均力。`tpeak_s`、`tmin_s` 记录首次出现相应极值的时刻。`at2_N` 和 `at5_N` 为第 2、5 秒的实际力。`zero_samples` 记录非正力样本数。
- `xy_rmse_mm` 是 `error_mm` 的均方根，`max_xy_mm` 是其最大值。`contour_rmse_mm` 则比较每个点到目标圆周的最短距离，不要求同一时刻到达目标点。
- `up_ms`、`down_ms` 从 4.3 s、7.3 s 开始计时，直到法向力进入目标 ±5% 的范围，并分别持续到 7 s、10 s 前。空白表示台面静止，或在对应观察窗口内未恢复。数值 0 表示自窗口起点已持续满足条件。
- `stages.csv` 中 `sse_N2` 为每阶段力误差平方和，`share_pct` 为其占本策略整段误差平方和的百分比。不能把五段不同长度的 RMSE 直接平均。
- 相对降幅按 `(1 − 力反馈组指标 / 固定参考组指标) × 100%` 计算。应使用 CSV 中未按展示精度舍入的数值。

## 7. 代码文件与阅读顺序

| 文件 | 作用 |
| --- | --- |
| `run.py` | 主入口。解析参数、确定输出位置、调用实验和可视化 |
| `gantry.xml` | 机器人几何、质量、关节、执行器与接触模型 |
| `control.py` | 圆周轨迹、接触力、滤波器、导纳外环、PD 内环和仿真循环 |
| `study.py` | 定义四项实验的工况，缓存相同仿真，按实验分类写入结果 |
| `analyze.py` | 统计恢复时间、力与位置误差、分段贡献和二维误差分解 |
| `plots.py` | 根据实际采样数据绘制五张 PNG，系统没有中文字体时切换英文 |
| `display.py` | 三维窗口、短片、关节状态还原与实测轨迹绘制 |
| `export_video.py` | 完整视频的独立入口、临时目录管理、H.264 编码和成片校验 |
| `video_data.py` | 校验 21 份 CSV、匹配 14 种工况、复算指标、映射帧和仿真时间 |
| `video_render.py` | 使用 MuJoCo 离屏渲染九组镜头，配置机位和球头特写 |
| `video_pages.py` | 片头、四个实验画面、曲线、中文说明和结论页 |
| `fonts/` | 用于视频的中文字体子集及授权文件，不需要安装到系统 |
| `check_results.py` | 独立读取默认目录下的结果并检查一致性 |
| `requirements.txt` | Python 依赖与版本约束 |

希望修改控制器时，先查看 `control.py` 的 `path`、`contact_force` 和 `simulate`。希望修改高度或增益测试点时，查看 `study.py` 的 `HEIGHTS`、`GAINS` 和 `plan`。若调整实验数量、时序或采样率，需要同步修改相关统计窗口、图表和校验脚本。

## 8. 视频与常见问题

### 8.1 完整视频的画面安排

完整视频为 H.264 MP4，1600 × 900，25 帧/秒，共 1650 帧，无音轨。橙色曲线代表固定参考，绿色曲线代表持续力反馈。第三段以曲线颜色区分增益。三维视图根据 CSV 记录的球头坐标、台面高度和仿真时间重建，曲线与画面使用相同的采样时刻。

| 成片时间 | 对应内容 | 画面与读图方法 |
| --- | --- | --- |
| 00:00–00:04 | 片头 | 三轴机器人、半径与目标力 |
| 00:04–00:18 | 第 5.1 节 | 完整 11 秒运动和结果停留。三维视图回放力反馈组，曲线同时对照两种策略 |
| 00:18–00:30 | 第 5.2 节 | 0、1、2 mm 的三组回放。比较相同纵轴范围内的法向力和描圆阶段 RMSE |
| 00:30–00:45 | 第 5.3 节 | 0.2 倍速放大仿真时间约 3.9–5.0 s、6.9–8.0 s。特写显示两个端点增益，曲线与表格覆盖五档增益 |
| 00:45–00:57 | 第 5.4 节 | 选取 2 mm 工况，比较含切向摩擦和仅法向接触时的平面跟踪误差。0 mm 结果保留在实验四指标表 |
| 00:57–01:06 | 汇总 | 四项结果与统计区间 |

### 8.2 重复导出与修改

- **首次使用或改过控制器**　运行 `export_video.py` 或 `python run.py --video`。如果修改了控制器逻辑，需同时复核文字结论是否仍适用。
- **只改画面**　已有四个默认实验的完整数据时，运行 `python export_video.py --from-output`。它读取项目内 `output/01_strategy/` 至 `output/04_friction/` 的指标表与原始 CSV。缺失、工况不一致、共享数据冲突或指标不匹配时，请重新运行完整流程。此选项不会修改 CSV 或 PNG。
- **参数与路径**　完整视频按 5 N、2 mm、0.006 m/(N·s) 的基准配置和固定对照组排版。完整视频不接受改动这些基准值的参数。要保留上一次的成片和数据，可用 `python run.py --video --out repeat1`，新结果写到 `output/custom/repeat1_F5.0_H2.0_K0.006/` 下，视频仍在其 `video/` 子目录。要自定义实验一短片，可用 `python run.py --exp 1 --video --force 4 --height 1.5 --gain 0.004`。该短片为 1280 × 720、25 fps、13 秒。
- **编码与缓存**　程序通过 `imageio-ffmpeg` 调用编码器，通常无需另装 FFmpeg。渲染期间会在视频目录中创建 `work_*` 临时文件夹，建议预留 500 MB 可用空间。完成后自动清理。新视频通过大小、帧数和时长检查后才会替换之前的同名文件。若强制结束进程，确认程序已停止再清理遗留的临时目录。
- **字体与字幕**　项目附带从 Noto Sans CJK SC 裁剪的 Circle SC 字体，许可见 `fonts/OFL.txt`。字幕文字在 `video_pages.py`。增加新的汉字时，若显示方框，可将 `font()` 中的中文字体路径改为本机可用的完整中文字体。英文字体由 Matplotlib 提供。
- **验证**　`python check_results.py --require-video` 只检查默认输出目录。自定义标签下的完整视频会在导出时自动检查。若只生成数据和图表，可运行 `python check_results.py`。

### 8.3 常见问题

| 现象 | 处理方式 |
| --- | --- |
| 找不到 `mujoco` 或其他模块 | 检查编辑器解释器是否和安装依赖的解释器一致，再执行 `python -m pip install -r requirements.txt` |
| 找不到字体或提示 `cannot open resource` | 重新解压整个 `fonts/`，保留两个 OTF 文件的原名和相对路径 |
| 提示找不到 `gantry.xml` | 确认完整解压，并让 XML 与 `control.py` 位于同一目录 |
| 运行后没有窗口 | 默认运行仅保存数据和图片。要观察三维机械运动，使用 `python run.py --view` |
| GLFW、OpenGL 报错或回放黑屏 | 先运行不带 `--view`、`--video` 的数值实验。检查本机显卡驱动和桌面图形环境。Linux 无桌面环境可在支持 EGL 的机器上用 `MUJOCO_GL=egl python run.py --video` |
| 视频无法播放或校验提示文件未完成 | 等导出进程完全退出后再播放。中途关闭可能导致视频不完整，关闭播放器后重跑 `python run.py --video` |
| 无法写入 CSV 或 MP4 | 关闭占用输出文件的 Excel 或播放器，确认项目所在文件夹可写 |
| 想复现实验但保留已有输出 | 使用 `python run.py --exp all --out repeat1`，结果单独写入 `output/custom/` |

默认参考数据采用 Python 3.12 和 MuJoCo 3.3.7，在 Linux 环境中完成数值仿真和离屏视频渲染。不同平台可能有浮点末位、字体与画面细节差异。

