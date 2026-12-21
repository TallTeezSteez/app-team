# Keys

A key is a password for a program. It lives in 1Password and in the hosting settings, never in files, cards, logs or chat.

- **The owner puts keys in himself.** Tell him the exact clicks: where to make it, what to allow, where to paste it. In T3 Code, `request_secret` opens a private box when a command really needs one.
- **Same kind of name for every key,** in the 1Password vault "Dev Keys": `App - Service - What it is`, like `Tagged - Google - Client Secret`. A key for all apps starts with `All apps`.
- **Smallest key that works:** one app, one job, test before real. Previews get their own.
- **Leaked, even for a minute?** Replace it first, clean up second.

## The list
One table of key **names** in `keys.md` in the plans repo. Never a key, or part of one. New key, new row, in the same turn.

| Key | Used by | Saved in | Runs out | How to replace it |
|---|---|---|---|---|
| `Sample - Google - Client Secret` | sample | 1Password, Vercel | 2027-06-30 | Google Cloud > Credentials > sample > Add secret |

"Runs out" is a date like `2027-06-30`, or `never`. The board warns two weeks before, and so does `.team/run.cmd keys.py`. Then tell the owner that day, with the steps. The old key goes only after the new one works.
