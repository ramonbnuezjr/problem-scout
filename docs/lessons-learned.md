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

## 2026-12-10 — Check what a score means before picking a threshold

### Issue

After the Stack Exchange swap, a run found 56 new questions and scored none of them. The "same problem as before?" check compared raw BM25 search scores (unbounded points; real posts scored 38–95) against a 0.45 threshold written for a 0-to-1 similarity, so every post looked like a duplicate. The first run hid the bug because history was empty. The run still reported `ok`.

### Solution

`similarity_to_history` divides a post's best match against history by the score it earns against an exact copy of itself, giving 0.0–1.0. On real data, new questions scored 0.13–0.22 and a near-copy 0.99, so 0.45 now separates them cleanly. A run where fresh posts exist but all are dropped is marked `warn: all N fresh posts dropped as duplicates`. `search(corpus, query, k)` is unchanged, so Mars RAG can still replace it later.

### Application

- Before comparing a score to a threshold, confirm the score's range on real data.
- Test filters against realistic history, not an empty or one-item one. The first version of the new test used one short post and would have passed against the buggy code; verify a new test fails against the old code.
- Treat "inputs in, nothing out" at any stage as a warning, not `ok`.

## 2026-12-10 — The prompt and the parser are one contract

### Issue

A run sent 30 questions to Claude, got a reply, and wrote an empty digest. The prompt said "return a JSON object" without naming its fields; the parser looked only for `"entries"` and silently returned an empty list otherwise. The raw reply was not kept, so the cause cannot be confirmed — a differently named field and "nothing was strong" both remain possible. The run also marked all 56 candidates as seen, though only 30 were sent to Claude.

### Solution

The prompt now states the exact shape, `{"entries": [...]}`. The parser raises an error naming the fields it found when `"entries"` is missing. Each reply is saved to `data/last_model_output.txt` (gitignored) before parsing. Only posts actually sent to the model (`MAX_CANDIDATES = 30`) are marked seen. The 56 posts from the bad run were deleted from the database so they could be judged again.

### Application

- Write the output shape into the prompt and check that exact shape in the parser; never default to "nothing".
- Keep the last raw model reply so a surprising run can be diagnosed without paying for another call.
- Mark items "seen" only after they were actually judged.

## 2026-12-11 — A cap needs a fair order; one source's outage should cost one source

### Issue

The model sees at most 30 posts per run, taken in fetch order. On 2026-12-10 that meant 16 Raspberry Pi, 13 Electrical Engineering, and only 1 of 27 Robotics questions — every pick came from the first site fetched. Separately, the Hacker News fetcher raised on any network or HTTP error, so an HN outage would crash the whole 06:00 run.

### Solution

`take_turns` reorders candidates so each source contributes one post per round (A1, B1, C1, A2, ...) before the cap is applied; order within a source is kept. The HN fetcher now logs a warning and returns no posts on failure, matching the Stack Exchange fetcher; the run status lists HN as silent.

### Application

- When a limit cuts a list, decide who gets cut on purpose; "first come, first served" favors whatever happens to run first.
- Every source fetcher should fail on its own: log, return nothing, and let the run's status report it.
- Fair ordering only shares out what exists — on a day one source has a backlog, it will still dominate.

## 2026-12-11 — A config file nothing reads is not configuration

### Issue

`config/rubric.yaml` held five full scoring questions and the owned-hardware list, but no code read it. The prompt gave Claude only the names ("Real, Fit, Effort, Kit, and Story"), so Claude guessed what each meant and never saw the kit list. The report also hard-coded those five names. None of the 9 picks on 2026-12-10 appealed to the owner, and the rubric had no question about the owner's interests.

### Solution

The researcher now reads the rubric and appends every question to the prompt; the report shows whatever scores the rubric lists, in rubric order. Added an `Interest` question listing the owner's areas (AI agents and voice; displays, sensors, enclosures; home and family; robotics and drones; quantum computing; blockchain). It states that interest does not depend on owned hardware, so it does not double-count Kit. Troubleshooting and new-build problems are scored equally, by the owner's choice.

### Application

- For every config file, check that some code reads it — a test that loads the real file is cheap proof.
- Give the model the full question, not a label; a label invites guessing.
- "None of these appeal to me" is data: it points at missing rubric questions or sources, not at the model.
- Sources must cover the interests too: quantum computing and blockchain have no source yet beyond Hacker News.

## 2026-12-11 — Even a dislike is a data point

### Issue

The owner read the 2026-12-10 digest and found that none of the 9 picks appealed, "not even a little bit." It would have been easy to dismiss that as taste, or as a bad day for sources.

### Solution

The reaction was treated as data and traced. It exposed three separate causes: the rubric file was never read by the code; the rubric had no question about the owner's interests; and the sources (help-desk sites) lean toward troubleshooting. Each got its own fix or decision — only one of them was a rubric change.

### Application

- A reaction you don't like — "none of these appeal to me" — is as useful as one you do. Record it rather than shrugging it off.
- A dislike says something is off, not which part. Trace it before changing anything: is the rubric actually being used? Is a question missing? Are the sources bringing in the right material? Is the model misreading the question?
- One reaction is one sample. Change the rubric when a pattern repeats across digests, not after every single one; the v2 skeptic trigger (14 digests, more than half of top picks weak) works the same way.

## 2026-12-11 — Score cost against the real inventory, and show the reader the context

### Issue

The owner liked all four 2026-12-11 picks once given context, but three needed hardware costing $100–250. The Kit question listed 5 owned items; the owner's private lab inventory lists far more. Against the real inventory, the dog-bark alert needs nothing new, while the old list implied buying a doorbell. The digest also gave only a title and a one-line idea, so picks could not be judged without opening each link.

### Solution

The owned-hardware list moved to `config/kit.yaml`, kept local (gitignored, because the repository is public); `config/kit.example.yaml` is committed as a template. The kit list is sent to the model. Kit is now scored by extra spend against a $50 per-project limit (5 = nothing, 1 = over $50 or needs a tool or platform not owned). Each pick now includes "What they asked" (two or three sentences from the original post) and "Extra cost" with named parts.

### Application

- "How much would I spend?" can only be answered against an accurate inventory; keep it current when hardware is bought.
- List only confirmed absences as "not owned"; unknowns are not absences.
- Keep personal details out of a public repository; commit an example file instead.
- A reader can only react to what the report shows — give them the context needed to judge.

## 2026-12-11 — "Your hardware" must not mean "the asker's hardware"

### Issue

After Kit was tied to a $50 limit, the next digest scored an RV owner's Home Assistant problem as "$0 … on hardware you already run", although the hardware (a GPS router and the asker's Home Assistant setup) belongs to the asker, not the owner. All five picks scored Kit 5 and Interest 5, so neither question separated them, and the picks swung from hardware-heavy to pure software. The summaries also guessed "he" from posters' names.

### Solution

The Kit question now says to count only the kit list, not the asker's equipment, and to price any hardware the asker has that the owner lacks. The prompt now says to refer to people by name or as "they" rather than guessing pronouns from names.

### Application

- Fixing one scoring weakness exposes the next: a strict cost limit favors $0 software. Watch whether picks keep a mix before adding a rule for it.
- A rubric question every pick maxes out has stopped ranking; note it, and change it only if it persists.
- Write whose perspective a question takes ("you", not "the asker") into the question itself.

**Update 2026-12-11:** Cybersecurity, including AI and agent security, was added to the Interest areas at the owner's request. No current source covers it beyond Hacker News.

**Update 2026-12-11:** Information Security Stack Exchange was added as a source for the cybersecurity interest. Picks should stay on the defending side; if a digest suggests attacking systems the owner does not control, add that rule to the prompt explicitly.

## 2026-12-11 — A scheduled job does not run in your terminal's environment

### Issue

Before installing the 06:00 launchd schedule, a review found two bugs that would have made every scheduled run fail silently. The plist pointed at `/Users/nuezr/...`, a home folder that does not exist on this Mac, so launchd would find no script and the error log path would not exist either. And launchd starts jobs with a minimal PATH (`/usr/bin:/bin:/usr/sbin:/sbin`) without reading `~/.zshrc`, so `claude` in `~/.local/bin` would not be found and every run would end with "No model available". Every manual run had worked, because the terminal inherits the full PATH from `~/.zshrc`.

### Solution

The plist now uses this Mac's real paths, and `scripts/run_daily.sh` adds `~/.local/bin`, `/opt/homebrew/bin` and `/usr/local/bin` to PATH before starting the researcher. `tests/test_schedule.py` checks that the plist's paths point at this checkout, that it runs at 06:00, and that the run script sets PATH. A simulated bare launchd environment found `claude` only after the fix.

### Application

- Test a scheduled job in the environment it will actually run in, not just from the terminal. `env -i HOME="$HOME" PATH=/usr/bin:/bin:/usr/sbin:/sbin` reproduces launchd's bare environment.
- Never hard-code a home folder copied from another machine; check paths against the real one.
- Make sure the failure path works too: an error log in a missing folder hides the failure it should record.
- Review a schedule before installing it — once installed, failures happen when no one is watching.
