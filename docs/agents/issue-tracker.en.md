# GitHub Issues

[简体中文](issue-tracker.md)

Track tasks and requests in GitHub Issues for `muzijin701/zen-one-tone-windows`. Link the relevant [specifications](../specs/) when publishing an issue.

## Reading

1. From the repository root, run `gh issue list -R muzijin701/zen-one-tone-windows` with the appropriate state and label filters.
2. Use `gh issue view <number> -R muzijin701/zen-one-tone-windows --json number,title,body,labels,comments,state,url` to read the body, labels, and comments.

## Updating

- Use `gh issue create`, `gh issue edit`, `gh issue comment`, or `gh issue close` within the user's authorization. Always pass `-R muzijin701/zen-one-tone-windows`.
- Pass multiline bodies and comments through a UTF-8 file with `--body-file`. Follow the [label rules](triage-labels.en.md) for state changes.
- Use Issues to triage requests. Follow the review process when the user explicitly requests a PR review.
