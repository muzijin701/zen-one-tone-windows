# 文档索引

[English](README.en.md)

仓库将面向读者的当前文档与历史记录分开管理：

~~~text
docs/
├─ agents/               # Agent 协作配置
├─ specs/                # 需求与验收规格
├─ adr/                  # 长期架构决策
├─ supported-apps.md     # 支持的应用与限制（英文版：supported-apps.en.md）
├─ architecture.md       # 架构与分发边界（英文版：architecture.en.md）
└─ testing.md            # 测试契约与桌面验收（英文版：testing.en.md）
~~~

领域术语统一维护在根目录[术语表](../GLOSSARY.md)，版本历史维护在[更新日志](../CHANGELOG.md)。历史设计和实施记录不作为当前结构入口；当前代码、分发边界、支持目标、工作站行为和测试契约以[支持应用](supported-apps.md)、[架构说明](architecture.md)、Skill 包、对应开发规格与[测试说明](testing.md)为准。

## 关键入口

- **支持范围与限制**：[支持的应用与限制](supported-apps.md)列出全部 11 个默认目标的配色、字体字号、免管理员缩放能力与写入前受管关闭行为；解耦排版与缩放规格见[字体与缩放规格](specs/2026-12-23-typography-and-display-scaling.md)及 [ADR 0028](adr/0028-decoupled-typography-and-non-admin-scaling.md)。
- **插件分发与架构**：安装包结构与运行时边界见[架构说明](architecture.md)，公共插件市场归属与迁移见 [ADR 0023](adr/0023-centralize-plugin-distribution.md)。
- **字段覆盖与终端可读性**：[字段证据](theme-field-coverage-evidence.md)记录受管目标的公开字段基线、自动验证与真实界面未验项；终端功能文字要求与实测见[终端规格](specs/2026-10-05-terminal-readability.md)、[测试说明](testing.md)和[终端证据记录](terminal-readability-evidence.md)。
- **桌面应用专题文档**：
  - MATLAB：见 [MATLAB 规格](specs/2026-11-22-matlab-desktop-theme-target.md)、[MATLAB 主题支持评估](matlab-theme-support-evidence.md)与 [ADR 0016](adr/0016-matlab-desktop-mlsettings-target.md)。
  - GitHub Copilot 桌面端：见 [GitHub Copilot 规格](specs/2026-11-29-github-copilot-desktop-theme-target.md)与 [ADR 0021](adr/0021-github-copilot-desktop-preset-matched-target.md)。
  - DeepSeek Harness：见 [DeepSeek Harness 规格](specs/2026-11-29-deepseek-harness-desktop-theme-target.md)与 [ADR 0022](adr/0022-deepseek-harness-theme-bundle.md)。

## 本地开发

从仓库根目录运行测试或查看 Skill CLI：

```powershell
uv run --locked --isolated pytest
uv run --project plugin/skills/zen-one-tone-windows one-tone --help
```

若要直接调试随包启动器，在 `plugin/skills/zen-one-tone-windows` 下运行：

~~~powershell
python .\scripts\run_one_tone.py preview --seed-color '#22C55E'
~~~

见[测试说明](testing.md)区分自动测试与真实桌面验收；运行真实 Apply 前先保存工作。
