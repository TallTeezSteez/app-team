# App Team

My own AI app studio. I talk to one Lead in plain words. The Lead tells me straight if an idea is worth it, hands the work to specialists, gets it tested and reviewed, and signs off before it's done. It works with both Claude and Codex in T3 Code, and plugs into any of my apps. It's the sister of my game team.

**To use it:** drop this link into a Claude or Codex chat that's open on an app, and say "use this team."

<details>
<summary><b>For the AI that was given this link</b></summary>

The owner isn't a developer. Plain words, and he shouldn't have to run or paste anything.

1. **Get it.** Clone this repo next to the app's folder, or pull the latest if it's already there.
2. **In an app's project:** start a branch from the latest main version, run `python install.py <app folder> --check`, tell him in a few lines what it adds and what it leaves alone, then run it without `--check`. No `python` on the PC? `team\run.cmd ..\install.py <app folder>` finds one.
3. **Brand-new app:** use an empty Git project and `--new`, then follow `team/skills/team-new-app/SKILL.md`.
4. Run `.team/run.cmd check_setup.py` in the app and fix anything marked FIX. No board yet? Make and pin it with `.team/board.md`. On older boards, use `--edit` and `--save` to add each missing job issue number in brackets. Set up the progress page with `.team/showcase.md`. More than one app in the repo? Put their names in `.team/app.json` first.
5. Open a pull request. The app's own rules decide who merges.
6. Read `.team/lead.md` and act as the Lead from there, or tell him to start a new thread and type `/team`.

Not in an app at all? Then he's asking about the team or changing it. Read `AGENTS.md`.

</details>

## How I use it

| I say (to the Lead) | What happens |
|---|---|
| `/team` | The Lead takes over the thread |
| "I want to share a list with my family" | I get a short brief back in plain words. Nothing is built until I say **go** |
| `/team-idea-check` "an app for..." | Is it already out there and better? Who would pay? Build it, build it smaller, use this instead, or skip it |
| `/team-new-app` | Takes a checked idea to a first working screen on my phone |
| `/team-feature` | One feature, from the screen to the data to the test |
| `/team-fix` "it's broken when..." | Makes the bug happen, finds the cause, proves it's gone |
| `/team-launch` | Makes it public: safety, domain, store, payments, sign-ups, plan |
| `/team-scale` | What it costs at 10, 1,000 and 100,000 users, and what breaks first |
| "What's next?" | One next job, and why |
| "Show me the board" | The goal, what's being done, what's next, what's waiting on me and what's done |
| "Show me my directions" | What I want now for each part of the app, and what not to use any more |
| "Check it" | The full checks run on everything since the last batch, while I keep going |
| `/team-review` | The other AI checks finished work, and lists what to hide or cut |
| `/team-cleanup` | A list of junk on the PC. Nothing is deleted until I pick |
| "How much usage is left?" | Codex's numbers right away. For Claude, I type `/usage-limits` |

In Codex, say the same things in plain words.

## The team

| Role | Covers |
|---|---|
| **Lead** | Product manager and tech lead |
| **Product designer** | Who it's for, screens, flow, what to cut |
| **UI designer** | Look, layout, logo, phone and PC |
| **Front-end developer** | Pages, forms, speed in the browser |
| **Back-end developer** | Database, sign-in, APIs, background jobs |
| **Writer** | Words on screen, errors, help, release notes |
| **Security** | Logins, keys, who can see whose data |
| **Hosting** | Previews, releases, home server, cloud, backups, cost per size |
| **Market scout** | What's already out there, and whether to skip it |
| **Business and launch** | Who pays, price, stores, first users, legal basics |
| **Tester** | Tries to break what someone else built |
| **Reviewer** | Final judgement on large jobs |
| **Tool scout** | Finds tools worth using, checks them once a month |

```
My idea -> Already out there? -> Brief -> I say go -> Lead picks who builds
                                                            |
                              one specialist builds it  <---- send back ----+
                                              |                             |
              preview link, I try it, and I ask for the next thing          |
                                              |                             |
                    later, the whole batch: free script checks              |
                                              |                             |
        small: Lead reads it    medium: tester    large: tester, then reviewer
                                              |
                 I say go -> main version -> board and scoreboard
```

## Claude, Codex or local?

No favourites. The Lead picks for each job, in this order: a script if one can do it, the free local model for drafts, whichever side still has usage, whoever has done best on this kind of job before (the scoreboard), then the first guess in `roster.json`. Whoever didn't build it checks it.

They hand work to each other inside T3 Code. I don't copy anything between them.

## House rules

- **Free and open source first.** Every feature, for everyone, forever. If I ever charge, it's only for running it for someone.
- **Honest before building.** Weak idea, already done better, or too costly? I hear it first.
- **One family look.** [All my apps](team/shared/family-look.md) look like one set, and a script checks it.
- **Runs at home and in the cloud.** [The same app](team/shared/stack.md) on my own server or online.
- **Simple beats more.** A new feature says what it replaces.
- **My newest direction wins,** and I never wait for tests.
- **Risky things wait for my go:** the database, deleting, sign-in, payments, anything public, anything that costs money.
- **One repo per app.** Its board lives in it, so nothing private goes on the board either. Business and server plans stay in my own notes, and keys in 1Password.
- **Protect quality and usage.** Scripts first, short job cards, one job at a time.

## Start a new app

1. Tell the Lead: `/team-idea-check`, with the idea.
2. A clear yes? `/team-new-app`. The Lead makes the repo and `python install.py <app folder> --new` adds the team, the family look and the starter pages.

## Put it in an app, or update it

Ask the Lead: **"Update the app team."** For the Lead:

1. Keep this repo next to the app and pull the latest.
2. In the app, start a new branch.
3. `python install.py <app folder> --check` shows what would change.
4. `python install.py <app folder>` does it.
5. Open a pull request in the app.

Start a new thread afterwards so it picks up the new team.

The app's own rules always win. The installer keeps every word of its `AGENTS.md` and `CLAUDE.md`, adds one marked part to each so Claude and Codex both get all the rules, and reports files the app has its own version of. A project gets this team or the game team, never both.

## What's where

- `team/roster.json`: who's on the team, and which model each one uses
- `team/roles/`: what each specialist knows
- `theme/`: the family look itself, colors, fonts, buttons and all the themes. Open `theme/preview.html` to see it. Every app holds a copy
- `team/shared/`: the Lead's playbook, team rules, family look, stack, server and business pages, how real companies do it, toolkit, word book
- `team/skills/`: the slash commands
- `team/*.py`: small free helpers: board, directions, branch check, personal info check, family look check, keys running out, usage left, local model, clean-up, team check
- `starter/`: the pages a brand-new app starts with
- `install.py`: puts the team in an app
- `tests/`: run `team/run.cmd -m unittest discover tests` on Windows

MIT licence. Use it for your own team.
