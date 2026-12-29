# Working on the app team itself

This repo holds the team, not an app. `install.py` copies the team into each app. Its sister is the game team; the helpers are shared on purpose, so a fix in one often belongs in the other.

- This repo is public. Write "the owner", never a name, also in pull requests and commit messages. Nothing private goes in: no app plans, no server names, no names of private things. `team/privacy.py --all` checks it.
- The owner isn't a developer. Plain words. He doesn't use GitHub himself: branch, open the pull request, run the tests, and merge once he says go.
- `theme/` is the one home of the family look. Change it here, never in an app: bump its version, add a line to Changes in `theme/README.md`, run `node theme/check.mjs`, then copy it into the apps with `look.py --update`.
- `team/shared/`, `team/roles/`, `team/skills/` are the source. `team/roster.json` sets each role's model level and the model names. Everything in an app is built from these.
- Keep it general. Facts about one app belong in that app's AGENTS.md or on its board.
- No favourites between Claude and Codex. A change to a role's `first` in the roster needs a reason in `why`.
- `rules.md` is read by every helper on every job. Lead-only things go in `lead.md`, `handoff.md` or `pipelines.md`.
- Keep it short. Role descriptions load into every thread of every app; role files load each time that role runs. Cut a line before adding one.
- Add a role only when a job keeps coming up that no role covers.
- Prices, plans and licences get a link and a date.
- Before merging: `python -m unittest discover tests` passes, and `python install.py <an app> --check` lists only what you meant to change.
- A change over about 100 lines gets a review from the other side before merging: Codex reviews what Claude built, Claude what Codex built. Fix what it finds, then merge once the owner says go.
- Raise `VERSION` with each change that apps should pick up.
- `brief` and the words "the owner" and "Lead" are used across files. `board.py` and `directions.py` look for "the owner" in page headings. Search before renaming anything.
- The manifest in an app calls its list `app_files`, not `files`, so the game team's installer stops instead of taking over.
