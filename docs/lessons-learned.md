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

## 2026-12-10 — A run that says "ok" can still be broken

### Issue

The first live run reported `ok` and wrote a digest, but 7 of 10 sources (every Reddit feed) returned zero posts. The feed library treats an HTTP error as an empty feed, not an exception, so nothing failed loudly.

### Solution

Every feed that returns no posts is now logged with its HTTP status, and the run's status becomes `warn: no posts from ...` instead of `ok`.

### Application

- Treat "zero results from a source that is never quiet" as a failure.
- Check per-source counts after any change to sources, not just the final digest.
- Scheduled jobs need this most: nobody is watching at 06:00.

## 2026-12-10 — Swap sources that block automation; do not disguise the client

### Issue

Reddit answered automated RSS requests with HTTP 429 (too many requests) and 404 (not found), even with a descriptive User-Agent header. Pretending to be a web browser would be evasion and is not acceptable.

### Solution

Replaced the 7 Reddit feeds with the Stack Exchange API (Raspberry Pi, Electrical Engineering, Robotics). It permits 300 requests/day without a key; a run uses 3. The new fetcher skips a failing site with a warning instead of crashing the run.

### Application

- Before adding a source, make one request with the project's real User-Agent and confirm it returns data.
- Prefer sources whose terms welcome automated access.
- A source swap changes what the project watches; it is the user's decision.
- Open follow-ups: Hacker News fetching still crashes the whole run on an outage; `candidates[:30]` favors whichever source is fetched first.

## 2026-12-10 — Keep the real error message

### Issue

If `claude -p` failed, the code discarded its error text and reported "No model available", which hid the cause. The first run also took 2 minutes 7 seconds against a 120-second model timeout.

### Solution

Failures now include Claude Code's own error text; timeouts say "timed out after N seconds". The timeout is 300 seconds.

### Application

- Never replace a specific error with a generic one.
- Set timeouts from measured run times with headroom, and revisit them when batch size grows.

## 2026-12-10 — Same-day reruns overwrite the digest

### Issue

Digests are named `reports/YYYY-MM-DD.md` and are gitignored. A second manual run the same day found no new posts (all were already saved) and replaced the real digest with "No strong problems found today."

### Solution

Backed up the first digest before rerunning and restored it afterwards.

### Application

- Before any manual rerun on a day the researcher already ran, copy that day's digest aside.
- An empty rerun shortly after a real run is expected: deduplication is working.
- Timestamps are stored in local time with UTC offset, so run records match report dates.
