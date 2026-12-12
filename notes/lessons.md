# Build lessons

- 2026-12-10: A feed that returns zero posts is a failure, not a quiet day — Reddit answered HTTP 429 to all 7 feeds and the run still said "ok"; now every run lists silent sources in its status.
- 2026-12-10: Prefer sources that welcome automated access (Stack Exchange API) over ones that block it (Reddit RSS); a polite User-Agent cannot change a site's policy.
- 2026-12-10: Check a score's real range before setting a threshold — raw BM25 points (38–95) against a 0–1 cutoff of 0.45 dropped every post; normalize against a self-match.
- 2026-12-10: Name the JSON shape in the prompt, reject any other shape in the parser, and keep the raw reply — a silent default turned a Claude reply into an empty digest that could not be diagnosed.
- 2026-12-11: Apply a cap after taking turns across sources, and make every fetcher fail alone — fetch order decided the whole digest, and an HN outage could have crashed the run.
- 2026-12-11: config/rubric.yaml was never read — the model saw only five score names; a test that loads the real config file proves it is wired in.
- 2026-12-11: Even a dislike is a data point — "none of these appeal" exposed an unread rubric, a missing Interest question, and help-desk-heavy sources; trace a reaction to its cause before changing the rubric.
- 2026-12-11: Check a source's pace before adding it — Quantum Computing, Ethereum and IoT Stack Exchange post every 2–11 days, so their first run brings a months-old backlog and later runs bring little.
- 2026-12-11: Score Kit against the real inventory with a $50 limit — the 5-item list made a $0 build look like it needed new hardware; keep the inventory local because the repo is public.
- 2026-12-11: Say whose hardware Kit counts — Claude priced an asker's GPS router as "$0, already owned"; and never guess pronouns from names.
- 2026-12-11: Added cybersecurity (including AI and agent security) to Interest — a new interest only pays off once a source brings that material in.
- 2026-12-11: Added Information Security Stack Exchange so the cybersecurity interest has material; picks should stay on the defending side (protect, detect, harden).
- 2026-12-11: A launchd job gets a bare PATH and does not read ~/.zshrc — test scheduled jobs in that environment; the plist also pointed at another machine's home folder.
