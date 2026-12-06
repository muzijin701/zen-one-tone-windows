# 字段映射、编辑器实例与证据报告 Seam 开发说明

[English](2026-08-11-field-mapping-and-editor-instance-seams.en.md)

状态：ready-for-agent

## 问题陈述

One-Tone 可以生成 Target 产物，同时另行输出一份根据字段名推断 Visual role 的 Field Evidence Matrix。这把同一个字段的语义拆散到了生成输出、清单启发式规则与测试之中。Terminal 的行内预测映射就是这种漂移的例证：产物使用的是 `prediction_foreground`，但清单报告的却是 `muted_foreground`。

VS Code 与 TRAE 还将 Active Target instance 的解析分散在命令编排、Plan 序列化与校验以及编辑器 Adapter 多处。Preview、Apply、Verify 与 Rollback 必须使用同一个已解析实例，但其转换规则并未收敛到单一 Seam。

最后，Apply 与 Verify 并未一致地返回完整的 Field Evidence Matrix。部分 Adapter 直接拼装报告，而 Verify 则防御性地补全缺失数据。用户与调用方在了解变更或校验结果时，应当收到相同的证据契约。

## 解决方案

在第一批实现切片中，将显式的 Target 本地字段映射设为 VS Code/TRAE 与 Terminal 公开 Color field 的单一事实来源。每条映射记录公开字段、Visual role、视觉区域及证据元数据，并同时派生 Target 生成输出与 Field Evidence Matrix。这取代了这些 Target 的字段名角色猜测，同时不强迫其他无关 Target 过早进入统一抽象 schema。

将 VS Code/TRAE 的 Active Target instance 发现、Plan 转换、校验与还原收敛到专注的 EditorSpec 模块之后。Preview 保存已解析的编辑器实例；Apply 与 Verify 仅重放该实例。持久化路径缺失或不完整时安全跳过，不再重新发现。

在事务 Seam 补齐 Apply 与 Verify 的 AdapterResult 元数据。Adapter 仅提供实际的字段能力状态与生成值；现有的清单报告模块补充公共的 Field Evidence Matrix 与分组报告。Plan 格式与 Plan Hash 保持不变。

## 用户故事

1. 作为 One-Tone 用户，我希望每个报告为受支持的 Terminal 预测字段都标出实际写入的 Visual role，使 Preview 与 Verify 能准确解释已应用的主题。
2. 作为 VS Code 用户，我希望公开编辑器颜色字段及其 Visual role 来自同一来源，防止生成主题与 Field Evidence Matrix 发生漂移。
3. 作为 TRAE 用户，我希望共享 VS Code 家族 Target 使用相同的字段覆盖规则，使受支持的公开字段行为一致且不猜测 TRAE 私有字段。
4. 作为用户，我希望 Preview 将编辑器 Target 绑定到它实际找到的精确 Active Target instance，避免后续 Apply 修改其他安装或配置目录。
5. 作为用户，我希望当保存的编辑器实例不可用时 Apply 安全跳过，而不是静默改选新路径。
6. 作为用户，我希望 Verify 用 Field Evidence Matrix 解释每个 Target，便于区分 `supported`、`applied`、`verified` 与 `unsupported` 能力状态。
7. 作为用户，我希望 Apply 与 Verify 返回相同的证据结构，避免自动化调用方编写按命令区分的解析逻辑。
8. 作为用户，我希望 Target 专属生成值保持归属于产出它的 Target，避免证据声称写入了从未生成的色值。
9. 作为用户，我希望已保存的 Plan 及其 Hash 在本次重构中保持有效，避免仅为内部重构而重新生成已批准的 Preview。
10. 作为维护者，我希望有显式的公开字段到 Visual role 映射，使新增或修正字段时产物生成与证据只需改一处。
11. 作为维护者，我希望编辑器实例发现优先级通过单一接口测试，避免环境变量覆盖、启动器、便携版、标准版与歧义规则在不同工作流阶段分叉。
12. 作为维护者，我希望已保存的编辑器实例还原时不查询新的环境变量，用直接回归检查守护 Active Target instance 安全。
13. 作为维护者，我希望事务输出统一补全一次 Apply 与 Verify 结果，避免各 Adapter 重复拼装报告与分组。
14. 作为维护者，我希望结构不同的 Terminal 与 VS Code 家族映射保持各自本地化，不让过度泛化的抽象掩盖 schema 差异。
15. 作为维护者，我希望公开字段变更同时验收 Target 生成产物与对应报告，使不一致在无真实桌面的情况下即可确定性失败。
16. 作为维护者，我希望既有 Snapshot、Apply、Verify 与 Rollback 安全行为得以保留，确保架构整理不削弱回滚保障。
17. 作为用户，我希望未文档化的 TRAE 专属界面继续保持 `unsupported`，避免 One-Tone 根据相似编辑器 Target 臆测兼容性。
18. 作为用户，我希望 Apply 与 Verify 期间没有后台进程或重新发现，使 Plan 始终是对已批准操作的确定性描述。

## 实现决策

- 第一切片仅覆盖 VS Code/TRAE 与 Terminal 这两个近期改动热点及已确认存在字段角色漂移的 Target；Windows、Chrome 与 ChatGPT App 保持现有实现。
- 每个纳入范围的 Target 拥有一份显式的公开 Color field 映射。映射条目记录字段名、Visual role、视觉区域、适用时的文本分类、配对背景角色、不透明度策略及 Field Evidence Matrix 所需的证据元数据。
- VS Code/TRAE 生成颜色与 Terminal Scheme/Profile 颜色均由各自 Target 本地字段映射派生；Target 专属计算留在 Target 实现内部。
- 纳入范围的 Target 清单条目由显式映射派生。移除这些 Target 的字段名角色猜测；对已由映射覆盖的字段不得保留猜测回退。
- 不引入通用的跨 Target 映射基类、协议或解析器；除非直接抽取证明极小共享数据结构自然成立，否则保留两份 Target 本地实现。
- 在 VS Code 家族 Adapter 旁新增专注的 EditorSpec 模块，负责编辑器发现优先级、歧义报告、Plan 序列化表示、持久化实例校验与还原。
- 保持 Plan 的异构 `target_instances` 存储格式与 Hash 输入不变。EditorSpec 仅负责其自身那部分格式，不构建全仓 Target 实例类型体系。
- Preview 仅持久化其解析出的编辑器实例。Apply 与 Verify 重放该已保存实例，在其缺失、损坏或不可用时跳过，不查询新的环境变量覆盖，也不猜测替代实例。
- Terminal 的 PSReadLine 发现与持久化保留在 Terminal Adapter 内；ADR-0009 明确将其视为 Terminal 子能力，而非编辑器实例或新的顶层 Target。
- 在事务 Seam 通过现有清单报告模块补全 Apply 与 Verify 的 AdapterResult 元数据。Adapter 只返回字段能力状态与真实生成值，公共报告补充 Field Evidence Matrix 与视觉区域分组。
- Detect、Snapshot 与 Rollback 保留各自操作专属元数据，不伪造生成值或完整的 Apply/Verify 证据报告。
- 保留全部既有 Target、Palette、Plan、Snapshot、事务、部分结果与回滚语义。这是一次局部收敛重构并顺带修复一处已确认漂移，不改变用户可见工作流阶段。
- 既有 ADR-0001、ADR-0003 与 ADR-0009 继续有效；本工作仅收敛既有实现规则而未改变难以逆转的产品决策，无需新增 ADR。

## 测试决策

- 在最高可用 Seam 测试：VS Code/TRAE 与 Terminal 生成输出、已保存 Plan 重放，以及事务可见的 Apply/Verify 结果；不测试私有映射遍历或内部辅助函数细节。
- 为第一切片的每一个公开字段添加输出与证据一致性回归，证明输出色值使用映射的 Visual role，且 Field Evidence Matrix 报告相同的角色与证据。
- 显式包含 Terminal 行内预测回归：生成的 Profile 输出与报告都必须使用 `prediction_foreground`。
- 添加 VS Code 家族产物回归，证明 VS Code 与 TRAE 的生成颜色和报告的 Field Evidence Matrix 来自同一份映射。
- 添加 EditorSpec 行为回归，覆盖环境变量覆盖、启动器参数、便携布局、标准布局、歧义实例与安全跳过，复用现有 CLI/编辑器实例测试模式。
- 添加 Plan 重放回归：在 Preview 后修改环境输入，验证 Apply/Verify 仅使用已保存的编辑器实例；已保存实例缺失或不完整时跳过而非重新发现。
- 添加事务契约回归：断言在等价字段能力下 Apply 与 Verify 提供相同的 Field Evidence Matrix 与分组，而 Detect/Snapshot/Rollback 保持各自操作专属报告。
- 保留既有 Plan 完整性、Palette、Adapter 生命周期、事务补偿与回滚测试，不得削弱 Hash 校验、写前 Snapshot、逐 Target 补偿或状态聚合。
- 交付前运行仓库标准测试套件、Skill CLI help 检查与 `git diff --check`。本次重构不强制真机桌面验收，如有可用的 Terminal/VS Code/TRAE 检查可作为补充证据。

## 范围之外

- 将 Windows、Chrome 或 ChatGPT App 的字段生成或清单迁移到新的映射方式。
- 更改 Plan schema、Plan Hash 输入、Palette 角色、Mode coherence、字段能力语义或事务存储格式。
- 在 Apply、Verify 或 Rollback 期间重新发现编辑器路径。
- 全仓 Target 解析器、跨 Target 映射框架、新后台进程、数据库或新依赖。
- 将 Cursor 或未文档化的 TRAE 专属界面字段视为受支持。
- 更改 Windows 系统模式、AutoColorization、Chrome 激活行为、PSReadLine 键绑定或 Terminal 的顶层 Target 模型。
- 为本次纯实现收敛新建 ADR 或修改领域术语表。

## 补充说明

- 字段映射模块追求“深模块”设计：调用方通过精简接口获取生成输出或证据，而 Target schema 细节封装在本地。
- EditorSpec Seam 真实存在，因为 VS Code 与 TRAE 共享同一套 Active Target instance 规则；Terminal 有意保持分离，因为其持久化的 Shell 能力形态不同。
- Apply 与 Verify 是承载证据的操作；保持 Detect、Snapshot 与 Rollback 更窄的接口，可避免把对它们无意义的字段扩进契约。
