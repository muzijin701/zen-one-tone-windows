# GitHub Issues

[English](issue-tracker.en.md)

任务与需求统一记录在 `muzijin701/zen-one-tone-windows` 的 GitHub Issues。发布 Issue 时链接相关[开发规格](../specs/)。

## 读取

1. 在仓库根目录运行 `gh issue list -R muzijin701/zen-one-tone-windows`，按状态和标签筛选。
2. 用 `gh issue view <number> -R muzijin701/zen-one-tone-windows --json number,title,body,labels,comments,state,url` 查看正文、标签和评论。

## 更新

- 在用户授权范围内使用 `gh issue create`、`gh issue edit`、`gh issue comment` 或 `gh issue close`，始终指定 `-R muzijin701/zen-one-tone-windows`。
- 多行正文或评论用 UTF-8 文件和 `--body-file`。状态变更遵循[标签规则](triage-labels.md)。
- Issue 是需求分流入口。用户明确要求的 PR 审查走审查流程。
