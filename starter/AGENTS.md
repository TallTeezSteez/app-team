# <App name>: rules for every agent

Read this before doing anything.

## The app
<One sentence: who it's for and the annoying thing it fixes.> What makes it special is in DESIGN.md.

## Where things live
- Next.js and TypeScript, Postgres, sign-in built in. The defaults are in `.team/stack.md`, the folders in `.team/repo.md`.
- The board says what's happening now (`.team/run.cmd board.py`). It's in this repo and can be public. The business page and server plan stay in the owner's own notes, never here.
- CHANGELOG.md says what changed for the people who use it.

## How to run it
<None yet: one line for development, one for tests, one for Docker. Make these one of the first jobs.>

## How work flows
1. Branch from `next`. Never commit to main.
2. Stay inside the job's folders.
3. Run `.team/run.cmd precheck.py --base origin/next`, push, merge into `next`, and give the owner the preview link (`.team/previews.md`). Database changes, deleting data, sign-in, payments and who can see what get their own branch and wait for his go.
4. A batch from `next` gets one pull request and the checks in `.team/lead.md`. The Lead writes the check line, runs `.team/run.cmd precheck.py --pr <number>`, and merges once the owner said go.

## Rules of this app
- It works at home in Docker and online, with the same features.
