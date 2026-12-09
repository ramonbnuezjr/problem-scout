# Lessons Learned

## 2026-12-09 — Avoid response length-limit interruptions

### Issue

Large prompts that requested an entire project, implementation, validation, and commit in one turn could exceed the response length limit.

### Solution

Use a repeated, bounded workflow:

1. Implement one module or a small, named set of changes.
2. Validate only that module with focused tests or diagnostics.
3. Commit or checkpoint the successful result.
4. Continue with exactly one next module.

Pause after each checkpoint and wait for confirmation before starting the next module. Keep prompts specific and avoid restating prior context that is already represented in the workspace or repository.

### Application

- Use tool-created files and repository state as checkpoints.
- Track remaining modules explicitly.
- Mark only the active module as in progress.
- Mark it completed immediately after validation and commit/checkpoint.
- Consult this document before beginning future coding projects.
