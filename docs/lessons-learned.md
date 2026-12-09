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

## 2026-12-09 — GitHub commits, authentication, and branch naming

### Issue

A local commit may appear to be on the wrong branch if the repository's branch name is confused with GitHub authentication or remote push behavior. GitHub credentials do not create or select a branch; they only authorize the push.

### Solution

Before pushing:

1. Check the local branch with `git status --short --branch`.
2. Check configured remotes with `git remote -v`.
3. Use `gh auth status` to verify GitHub authentication.
4. For this repository, push `main` explicitly with `git push -u origin main` only when the checkpoint is intended to enter the primary branch directly.
5. For future module work, create a feature branch, validate and commit there, push the branch, open a pull request, and merge it into `main`.

### GitHub authentication lesson

- Git operations do not accept normal GitHub passwords. Use GitHub CLI authentication or a personal access token.
- Install GitHub CLI with `brew install gh` on macOS.
- Run `gh auth login --hostname github.com --git-protocol https --web`.
- The terminal's short device code is entered on `https://github.com/login/device`; it is not a Google Authenticator code.
- `gh auth status` should show the account and HTTPS protocol before pushing.

### Application

- Keep `main` reserved for reviewed, validated checkpoints unless the project explicitly uses direct pushes.
- Use descriptive feature branches such as `feature/filter-module` or `feature/researcher-agent`.
- Record branch and checkpoint decisions in the project log or pull request summary.
