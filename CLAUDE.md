# Sportsona — working notes for AI agents

F1-first, multi-sport companion app. Product thesis: an AI-native stats
product (natural language → Claude-written SQL → real rows, always with
provenance), plus daily stat, race recaps, and community threads. Owner is
building it both as a real product and as an interview portfolio piece.

## Run / test

```bash
docker compose up -d                      # db + backend (:8000) + nightly scheduler
cd web && yarn dev                        # frontend on :4000
cd web && yarn typecheck                  # svelte-check — must be 0 errors, 0 warnings
docker exec sportsona-backend sh -c "pip install -q pytest pytest-mock; python -m pytest tests/ -q"
docker exec sportsona-backend alembic upgrade head
docker exec sportsona-backend python -m scripts.sync_f1_data --year 2026 --results --qualifying --sprints --standings
docker exec -d sportsona-backend sh -c 'python -u -m scripts.backfill_history > /app/cache/backfill.log 2>&1'   # full history; paced + resumable
```

Backend hot-reloads (code is volume-mounted). Anthropic key lives in the
root `.env` (`ANTHROPIC_API_KEY`); `RESEND_API_KEY`/`ALERT_EMAIL` optional.
DB user is `sportsona_user` (`docker exec sportsona-db psql -U sportsona_user -d sportsona`).

## Architecture (domain-first)

Backend `backend/app/`:
- `core/` config + database · `common/` errors, `sql_safety.py`, `email.py`,
  `algorithms/` (pure, unit-tested data structures: trie, graph/BFS,
  disjoint_set, lru_cache, bloom_filter, streaks, intervals, prefix_sum,
  knapsack, binary_search, brackets, fenwick, topo_sort)
- `auth/`, `users/` — accounts, follows, dashboard
- `sports/f1/{models,schemas,routers,services}/` — THE sport template. A new
  sport = a sibling folder with the same shape + its models re-exported from
  `app/models/__init__.py` (the registry; definitions never live there).
- `features/{ask,recap,stat_of_day,comments,search,connections}/` — flat
  feature modules (router/schemas/service + helpers). Feature `__init__.py`
  files are import-free (avoids registry ↔ service circular imports).

Frontend `web/src/lib/api/`: `client.ts` (apiFetch, auto-refresh) + one file
per domain (`f1.ts`, `ask.ts`, …) + `index.ts` barrel. Routes stay URL-based.
Components in `lib/components/` (+ `ui/` primitives), stores in `lib/stores/`.

Layering is strict: routers = HTTP only → services = logic → models.
Dependency-inject external clients (LLM, email) behind ABCs so tests stub them.

## Conventions the owner cares about

- Big-company, boring, readable code. Explicit over clever. Docstrings say *why*.
  Handle IntegrityError/races explicitly, no bare excepts, map errors at the edge.
- Mirror existing structure when adding features; don't invent a parallel one.
- Every algorithm feature is also an interview talking point: name the
  structure, the brute-force → optimal step, and a LeetCode analog in the
  docstring.
- **Git:** author is `minhnguyen1406 <minhnguyen1406@users.noreply.github.com>`
  (set in repo config). Commit messages are ONE short human line, imperative,
  no body, **no Co-Authored-By / AI trailers ever**. Split unrelated changes
  into separate commits. Push after verified work.
- Verify before reporting: run tests + typecheck; screenshot UI changes with
  headless Chrome (`google-chrome --headless=new --screenshot=… http://localhost:4000/…`;
  note it can't hold an authed session).

## Brand (v3, "The Rise")

Figtree only, no gradients. Grape 900/800/700/600 = #150724/#1F0D35/#2A1247/#3A2159;
Rose 500/400/700 = #E8607F/#F0839B/#B0304F; Sand 100/50 = #F3EEE2/#FBF7EF;
Teal #16B8A3, Volt #C8E63C, Warning #E39A0B. Raw tokens are `--sp-*` in
`web/src/app.css`; rose text on light uses `text-rose-ink`; tabular numerals via
`.sp-stat`/`.sp-fig`. One rose accent per view. Brand source of truth is the
"Sportsona" design system in Claude (see `.design-sync/NOTES.md` for the link).

## Athlete and team art

Never a likeness. The picture is built from facts (name, the team's colour
that season, number, record), so it is right for any season and needs no
redrawing. Three pieces: `NameArt` (page header — letter weight and lift
follow results), `KitCard` (team = front of the kit, driver = back; record
woven in as bars) and `EntityTile` (code + colour bar, for tables). Scoring
lives in `web/src/lib/art/record.ts`, colour rules in `lib/art/color.ts`, data
in `sports/f1/services/identity.py`. Team colour = `driver_entries.team_color`
(FastF1 live timing, usually unreachable) falling back to
`sports/f1/team_colors.py`. Rules: `.design-sync/ds-bundle/guidelines/athlete-art.md`.
A new sport supplies a score function and one kit outline.

## Data facts

- Race + qualifying results 2010–2026, entry lists back to 1950, sprint
  results 2021+ (`f1.sprint_results`; `races.format` LIKE 'sprint%' marks
  sprint weekends). Sources: FastF1 (2018+) and Ergast (pre-2018), see
  `sports/f1/services/sync_service.py`. Ergast rate-limits — back off.
- Nightly sync at 04:00 UTC (`scripts/scheduled_sync.py`); on boot it
  self-heals missed race weekends and emails `ALERT_EMAIL` on failures.
  Between nightly runs it re-checks hourly (`STALE_RECHECK_MINUTES`) and syncs
  only rounds with no results, so a finished race appears within the hour.
- FastF1 self-limits to 500 calls/h. Result syncs must load classification
  only (`laps=False, telemetry=False, …`) — a bare `session.load()` burns the
  budget in a few rounds and later rounds silently return 0 rows.
- Circuit names for modern seasons come from FastF1 `Location`, never the
  sponsored `OfficialEventName`.
- `/ask` answers are cached 24h (in-process LRU + DB table, both TTL'd) and
  carry three-state provenance derived from the SQL.
- `Landing.svelte` shows the current year's standings, falling back to last
  season's until the new season has any.
- When its results API is down, FastF1 returns drivers with no position or
  status. The sync saves nothing for those, and "missing" checks look for rows
  with a position, not just rows.

## Status (as of 2026-09-18)

Phases 1–6 shipped (recaps, email, caching, upsert sync + scheduler, /ask
history + share + CI, domain-first restructure, brand v3 redesign, all
algorithm tiers, sprints, security + bug audits). **Not done: deployment** —
everything is localhost-only. Next after deploy: second sport, live race
threads.
