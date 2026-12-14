# HW1-机器人控制

在 MuJoCo 中模拟球头沿半径 90 mm 的圆运动，同时以 5 N 的目标法向力压住工作台。台面先升高再回落，比较固定竖直位置参考与力反馈调节两种策略。项目包含四项实验、三维回放、视频导出和结果校验。

直接运行 `export_video.py`。也可运行 `python run.py --video`。两个入口均自动计算四项实验、保存数据与图片、生成一个完整视频。无需先运行其他脚本。


### Windows 上直接点击运行

1. 完整解压。保留与 Python 文件同级的 `gantry.xml` 和 `fonts/`。将项目放在可写目录下。
2. 在 PyCharm 或 VS Code 打开项目，选择 Python 3.12 的虚拟环境。首次使用请按第 1.1 节安装 `requirements.txt` 中的依赖。
3. 打开 `export_video.py`。PyCharm 中右键选择“运行 export_video”，VS Code 中点击右上角“运行 Python 文件”。
4. 查看运行面板。先完成 14 种工况，再显示 `[Render 1/9]` 至 `[Render 9/9]` 和 `[Encode]`。等到 `Full video:` 后显示完整路径、1650 帧、66.00 秒和文件大小，再打开 MP4。
5. 运行 `check_results.py` 检查数据和已生成的视频。

## 1. 快速开始

### 1.1 环境与安装

Windows 11 x64、Python 3.12 64 位。数值计算使用 CPU，无需 CUDA、ROS 或额外的机器人模型。MuJoCo 版本固定为 3.3.7。三维窗口及视频渲染需要可用的 OpenGL 环境，数值计算及 PNG 绘图可以独立完成。

1. 将整个压缩包解压到可写目录，例如 `D:\HW1`。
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

若使用 PyCharm，打开同一目录，在设置中选用 Python 3.12 虚拟环境并安装依赖。直接运行 `run.py` 即可计算四项默认实验。要附加参数，在运行配置的“脚本参数”中只填 `--exp 1 --view` 等参数。

### 1.2 操作

当前目录含 `run.py`，并且 `python` 指向已安装依赖的解释器。也可以把每行开头的 `python` 替换为 `.\.venv\Scripts\python.exe`。

| 目的 | 运行命令 | 输出 |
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

### 1.3 检查运行是否成功

全部默认实验完成时会显示 `Completed 14 distinct simulations.` 及实际输出路径。随后运行 `python check_results.py`，应看到：

~~~text
01_strategy: 2 records OK
02_height: 6 records OK
03_gain: 5 records OK
04_friction: 8 records OK
PASS: 4 experiments, 14 distinct simulations, 5 plots.
~~~

如果选择了视频导出，等到终端打印 MP4 大小、程序正常退出后再校验。仅看到数值计算完成提示时，视频可能仍在写入。

校验脚本只读默认四个目录，检查文件数量、每份记录的采样时间、力和位置 RMSE、共享工况的一致性、分段占比、零力记录及五张 PNG。

## 2. 输出结果

所有输出均以 `run.py` 所在文件夹为基准。结果保存在项目的 `output/` 内。

| 项目相对路径 | 内容 | 查看 |
| --- | --- | --- |
| `output/01_strategy/` | 2 份原始记录、3 张指标表、2 张图，可选视频 | 两种控制策略的性能和误差来源 |
| `output/02_height/` | 6 份原始记录、1 张指标表、1 张图 | 不同台面高度的影响 |
| `output/03_gain/` | 5 份原始记录、2 张指标表、1 张图 | 增益、瞬态响应和接触连续性 |
| `output/04_friction/` | 8 份原始记录、1 张指标表、1 张图 | 含摩擦和仅法向接触的配对结果 |
| `output/video/` | 四项实验合成的 MP4 | 演示Demo |
| `output/custom/` | 按标签和参数组合隔离的自定义实验 | 调参、复查和保留不同版本 |

四个实验目录内采用相同的文件分类。

- `raw/` 存放每组工况的逐毫秒 CSV。文件名示例 `hybrid_h2_k0.006_friction.csv` 表示力反馈、台面升高 2 mm、增益 0.006、含摩擦。后缀 `normal` 表示仅法向接触。`k0.01` 和 0.010 表示相同增益。
- `metrics/summary.csv` 每个工况一行，末列 `raw_file` 给出相对该实验目录的原始记录路径。建议先看这张表，再打开具体时间序列。
- `figures/` 保存 PNG 图片。橙色表示固定参考，绿色表示力反馈。增益图使用五条不同颜色的曲线。
- `settings.json` 保存本次使用的 Python、MuJoCo、NumPy 版本，以及采样步长、半径、增益、轴顺序和全部工况参数。
- `output/video/` 存放完整视频。

**含有 21 份原始 CSV。** 每个实验都保留独立查看所需的全部记录。实验二的 6 组已包含实验一的 2 组。实验三的 5 组中有 1 组与实验一共用。实验四的 8 组中有 4 组来自实验二。一次运行全部默认实验只需要计算 6 + 4 + 4 = 14 个不同工况，随后将共享记录分发至相关目录。分别启动多次时会重新计算所选实验。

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

## 4. CSV 字段与计算方法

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

