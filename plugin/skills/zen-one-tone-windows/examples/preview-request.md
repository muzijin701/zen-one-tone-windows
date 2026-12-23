# Preview 示例

用户请求：

> 使用 `#008000` 将电脑主题统一为绿色，同时把界面无衬线字体设为 `Microsoft YaHei`、代码字体设为 `Cascadia Mono`、字号设为 `16`，先 Preview，暂时不要 Apply。

Skill 的预期行为：

1. 不额外缩小目标范围，使用全部 11 个已实现目标运行：
   ```powershell
   python .\scripts\run_one_tone.py preview --seed-color '#008000' --sans-font 'Microsoft YaHei' --mono-font 'Cascadia Mono' --ui-font-size 16 --code-font-size 16
   ```
2. 展示保存的 `Plan ID` 和每个目标的检测结果及限制（如 Antigravity 需显式 `--antigravity-font` 选择内置三档、Windows 仅管缩放不管系统字体族）。
3. 仅在用户明确确认后运行 `apply <plan_id> --confirm`；`verify` 严格只读，无需额外确认。
