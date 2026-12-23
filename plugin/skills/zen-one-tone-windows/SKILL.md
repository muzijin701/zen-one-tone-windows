---
name: zen-one-tone-windows
description: >-
  统一 Windows 及常用应用的主题配色、字体字号与免管理员显示缩放，支持预览、验证和事务回滚。
disable-model-invocation: true
---

# 统一 Windows 外观（配色、字体与缩放）

默认覆盖 11 个受支持目标：`windows`、`terminal`、`vscode`、`trae`、`antigravity-ide`、`chatgpt-app`、`antigravity`、`matlab`、`chrome`、`github-copilot`、`deepseek-harness`。标准流程为 `Preview → Apply → Verify → Rollback`，配色与字体/字号/缩放彼此解耦，未指定的维度保持原样。

## 执行步骤

### 1. 澄清缺失决策（设计树分轮提问）

若用户已在一句话中给出所需维度和参数，**跳过提问，直接进入第 2 步**。

若参数不全，用通俗语言按**设计树分轮提问**——每轮只问前置条件已齐的问题，问题用 `Q1`、`Q2` 编号，选项一律使用英文字母序号（`A.`、`B.`、`C.`、`D.`，便于键盘直接回复，不使用带圈数字）并给出推荐默认值（用户答“yes / 同意”即采纳），**不强制依赖宿主弹窗**：

- **第 1 轮（确定改动维度）**：询问本次想做什么——`A.` 统一主题配色、`B.` 统一字体/字号/屏幕缩放、`C.` 配色 + 字体/缩放一起改、`D.` 回滚上一次修改。
- **第 2 轮（按所选维度收集参数）**：直接给出下方**常见示例与搭配**作为 `A.`、`B.`、`C.`、`D.` 选项（标出推荐默认项），也接受用户自由混搭或自定义值：
  - 选了配色：确认主色（Seed Color，如 `#008000`）。
  - 选了字体/字号/缩放：提问前可先用 `System.Drawing.Text.InstalledFontCollection` 只读检查本机已装字体并优先标注可用项；按需确认字体搭配（`--sans-font` / `--mono-font` / 可选 `--serif-font`）、正文与代码字号（`--ui-font-size` / `--code-font-size`）、Windows 文本/显示器缩放（`--windows-text-scale` / `--display-scale`），以及离散字体项（`--antigravity-font`：`system` / `inter` / `google-sans`）。
  - 范围：默认全部 11 个支持目标，或按用户指定的子集。

**完成条件**：已明确至少一项改动维度（或明确回滚）与目标范围，所有缺失决策均经用户确认。

#### 常见示例与搭配参考（供第 2 轮直接作为选项）

- **主色示例（`--seed-color`）**：
  - `A.` 标准绿 `#008000`（推荐默认，沉稳护眼）
  - `B.` 靛蓝 `#2563EB`（清爽现代）
  - `C.` 紫罗兰 `#7C3AED`（柔和醒目）
  - `D.` 石墨灰 `#52525B`（低干扰纯中性）
- **字体常见搭配（`--sans-font` 正文 + `--mono-font` 代码 + 可选 `--serif-font` 衬线）**：
  - 常用单槽速选：正文无衬线（原生中英双语）`Noto Sans SC`（Win11 自带思源黑体）/ `Microsoft YaHei`（系统自带）/ `HarmonyOS Sans SC`（鸿蒙黑体）/ `MiSans`（小米黑体）；代码等宽 `Maple Mono NF CN`（中英 2:1 等宽 + 图标）/ `Cascadia Mono`（Win11 自带）；衬线 `Noto Serif SC`（Win11 自带思源宋体）。
  - `A.` **Win11 原生免安装（推荐默认）**：`Noto Sans SC`（或 `Microsoft YaHei`）+ `Cascadia Mono` + `Noto Serif SC`——开箱即用，无需另装字体
  - `B.` **现代全中英双语（推荐进阶）**：`HarmonyOS Sans SC`（或 `MiSans` / `Noto Sans SC`）+ `Maple Mono NF CN` + `Noto Serif SC`——全槽原生中英双语、终端严格 2:1 对齐且自带图标
  - `C.` **经典正文 + 中英等宽**：`Microsoft YaHei` + `Maple Mono NF CN` + `Noto Serif SC`——系统正文稳妥，代码与终端中英对齐
  - `D.` **现代黑体 + 经典英文编程等宽**：`Noto Sans SC`（或 `HarmonyOS Sans SC` / `MiSans`）+ `JetBrains Mono`（或 `Cascadia Code` / `Fira Code`）+ `Noto Serif SC`——英文代码经典，中文由系统回退
  - 离散字体应用：`--antigravity-font` 仅接受 `system`（跟随系统，推荐）、`inter`、`google-sans`。
- **字号与缩放常见档位（统一输入 CSS `px`，Terminal / MATLAB 自动换算 `pt`）**：
  - `A.` **紧凑**：正文 `14` / 代码 `14`（Terminal `10.5pt`、MATLAB `10pt`）
  - `B.` **舒适均衡（推荐默认）**：正文 `16` / 代码 `16`（Terminal / MATLAB `12pt`）
  - `C.` **大字护眼**：正文 `18` / 代码 `16` 或 `18`（`18px` 对应 Terminal `13.5pt`、MATLAB `14pt`）
  - Windows 免管理员缩放：`--windows-text-scale` 常用 `100` / `110` / `125`；`--display-scale` 常用 `100` / `125` / `150` / `175`（须为显示器支持挡位）。

### 2. 运行命令

- 使用 Skill 目录内的启动器 `scripts/run_one_tone.py`（默认输出精简 JSON；传 `--verbose` 查看全量字段清单）：

```powershell
# 一站式同步（Preview → Apply → Verify）
python .\scripts\run_one_tone.py sync --seed-color '#008000'
python .\scripts\run_one_tone.py sync --sans-font 'Microsoft YaHei' --mono-font 'Cascadia Mono' --ui-font-size 16 --code-font-size 16
python .\scripts\run_one_tone.py sync --seed-color '#008000' --sans-font 'Noto Sans SC' --mono-font 'Cascadia Mono' --ui-font-size 16 --code-font-size 16 --windows-text-scale 100 --display-scale 125 --antigravity-font system

# 仅预览（不写入任何配置）
python .\scripts\run_one_tone.py preview --seed-color '#008000' --sans-font 'Microsoft YaHei'

# 确认后应用已有 Plan / 只读验证 / 回滚最新事务
python .\scripts\run_one_tone.py apply <plan_id> --confirm
python .\scripts\run_one_tone.py verify <plan_id>
python .\scripts\run_one_tone.py rollback --latest
```

- 用户仅要求预览时运行 `preview`，展示 `Plan ID` 与各目标状态，等待确认后再运行 `apply <plan_id> --confirm`。
- GitHub Copilot（`>= v1.8.0`）始终自动选用 59 套内置预设中最接近的一项并如实报告 `partial` 与偏差；`--ui-font-size` / `--code-font-size` 统一按 CSS `px` 输入，`terminal` 与 `matlab` 自动换算为 `pt`（`16px → 12pt`）。
- 需要缩小范围时传入 `--targets chrome,vscode,terminal`。

### 3. 汇报结果与安全边界

向用户简洁汇总每个目标的结果（`ok` / `partial` / `skipped` / `failed`）与必要提示：

- **写入前受管关闭**：`chrome`、`matlab`、`github-copilot`、`deepseek-harness` 在写入或回滚前会温和关闭（3 秒超时后强杀，不自动重开），提醒用户先保存工作并手动重开。
- **Chrome 云同步边界**：无论改配色还是改字体，均**绝不修改** Chrome 任何云端同步开关；若 `Verify` 报告 `account_values` 云端覆盖提示，如实告知用户。
- **Windows 免管理员边界**：不修改 `HKLM` 系统字体注册表，仅管理免管理员的辅助功能文本缩放（`TextScaleFactor`）与活动显示器实时 DPI 缩放。显示器重名时使用唯一 ID，所选屏幕变化后重新预览。
- **Harness 组件升级**：若 Preview 报告升级，说明将通过宿主插件管理器把校验通过的 `0.1.0` 组件升级至 `0.2.0`，保留旧归档供回滚。
- **配置验证 vs 视觉验收**：配置匹配（`verified`）不等于真实桌面渲染验收（`rendering_verification = untested`）。

## 按需查阅参考

- 检查各目标的精确字段映射、版本基线、部分支持限制、终端可读性诊断（`scripts/terminal_readability_sample.py`）与环境变量覆盖时，查阅 [目标矩阵与字段边界](references/targets.md)。
- 查看只预览不应用的交互范例时，查阅 [Preview 示例](examples/preview-request.md)。
