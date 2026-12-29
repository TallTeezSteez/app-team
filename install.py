#!/usr/bin/env python3
"""Put the app team into an app, or update it.

    python install.py <app folder>            install or update
    python install.py <app folder> --check    show what would change, change nothing
    python install.py <app folder> --new      also add the starter files and the family look a brand-new app needs

Needs Python 3.9 or newer and nothing else. It never overwrites a file it didn't make, or one of its own files that
was edited inside the app. It lists those instead. AGENTS.md and CLAUDE.md keep every word they have: it only adds or
refreshes one marked part, so Claude and Codex both get the app's rules. A project gets this team or the game team, never both.
"""
import argparse
import hashlib
import json
import re
import stat
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEAM = HERE / "team"
MANIFEST = ".team/manifest.json"
KEY = "app_files"  # not "files": the game team's installer reads that name, and would take these for its own and remove them
SEEDS = (".team/my-words.md", ".team/scoreboard.md", ".team/app.json", "t3.json")  # made once, then they're the app's
STARTER = HERE / "starter"
RENAME = {"gitignore.txt": ".gitignore", "gitattributes.txt": ".gitattributes", "env.txt": ".env.example",
          "github/workflows/checks.yml": ".github/workflows/checks.yml"}
OTHER = "<!-- game-team:begin -->"
BLOCKS = "marked_parts"  # what our part of AGENTS.md and CLAUDE.md looked like, so an edit in there is never lost
BEGIN = "<!-- app-team:begin -->"
END = "<!-- app-team:end -->"
FIRST = {"claude": "Claude", "codex": "Codex", "either": "either", "local": "local draft", "other": "the other side"}
CONFIG_NOTE = "Made by the app-team repo. Change it there, not here."


def read(path):
    return path.read_bytes().decode("utf-8").replace("\r\n", "\n")


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".cmd":
        text = text.replace("\n", "\r\n")
    path.write_bytes(text.encode("utf-8"))


def checked_path(app, rel):
    """Reject redirected paths, including Windows junctions on Python 3.9."""
    target = app
    for part in rel.split("/"):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", part) or part in (".", ".."):
            sys.exit(f"Invalid team path: {rel}")
        target = target / part
        try:
            info = target.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            sys.exit(f"Team path goes through a link: {rel}")
        if stat.S_ISREG(info.st_mode) and info.st_nlink > 1:
            sys.exit(f"Team file has multiple links: {rel}")
    if target.exists() and not target.is_file():
        sys.exit(f"Expected a file at {rel}")
    return target


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def claude_agent(role, level):
    lines = ["---", f"name: {role['name']}", f"description: {json.dumps(role['description'])}",
             f"model: {level['claude']['model']}"]
    if level["claude"]["effort"]:
        lines.append(f"effort: {level['claude']['effort']}")
    blocked = ["Agent"] if role["edits"] else ["Agent", "Write", "Edit", "NotebookEdit"]
    lines += [f"disallowedTools: {', '.join(blocked)}", "---", "", instructions(role), ""]
    return "\n".join(lines)


def codex_agent(role, level):
    return "\n".join([
        f"# {CONFIG_NOTE}",
        f"name = {json.dumps(role['name'].replace('-', '_'))}",
        f"description = {json.dumps(role['description'])}",
        f"model = {json.dumps(level['codex']['model'])}",
        f"model_reasoning_effort = {json.dumps(level['codex']['effort'])}",
        f"developer_instructions = {json.dumps(instructions(role))}",
        "",
    ])


def instructions(role):
    text = (f"First read `.team/roles/{role['name']}.md` and `.team/rules.md`, then follow them. "
            "The app's own AGENTS.md wins where they differ, except on the owner's firm rules, which it names. Report back to the Lead, not to the owner.")
    if not role["edits"]:
        text += " Read and look only: don't change any file."
    return text


def models_page(roster):
    def cell(side):
        return side["model"] + (f", {side['effort']} effort" if side["effort"] else "")

    out = ["# Which model does what", "", CONFIG_NOTE, "",
           "| Level | Use it for | Claude | Codex |", "|---|---|---|---|"]
    for name, level in roster["levels"].items():
        out.append(f"| {name} | {level['use_for']} | {cell(level['claude'])} | {cell(level['codex'])} |")
    out += ["| free | First drafts, lists, names, shortening logs | local model | local model |",
            "", "The Lead picks with the steps in `.team/lead.md`. This table is only the first guess, for when the",
            "scoreboard has no winner yet and both sides have usage.", "",
            "| Role | Level | First try | Why |", "|---|---|---|---|",
            "| lead | best | either | Whichever has usage; the repo holds the memory |"]
    out += [f"| {r['name']} | {r['level']} | {FIRST[r['first']]} | {r['why']} |" for r in roster["roles"]]
    out += ["",
            "- One failed try: same model with high effort. Still failing: one level up, or the other side. Say so.",
            "- The step-by-step part of a best-level job (placing, importing, renaming) drops to standard.",
            "- The local model never edits code, never checks work, and stays off while Unreal is open on that PC.",
            "- If a model name stops working, change it once in `team/roster.json` in the app-team repo.", ""]
    return "\n".join(out)


def build():
    """Every file the team puts in an app: {path: text}."""
    roster = json.loads(read(TEAM / "roster.json"))
    files = {}
    for path in sorted((TEAM / "shared").glob("*.md")):
        if path.name != "agents-block.md":
            files[f".team/{path.name}"] = read(path)
    files[".team/models.md"] = models_page(roster)
    for path in sorted(TEAM.glob("*.py")):
        files[f".team/{path.name}"] = read(path)
    files[".team/run.cmd"] = read(TEAM / "run.cmd")
    files[".team/app.json"] = read(TEAM / "app.json")
    files[".github/workflows/team-checks.yml"] = read(TEAM / "team-checks.yml")
    files["t3.json"] = read(TEAM / "t3.json")
    for role in roster["roles"]:
        level = roster["levels"][role["level"]]
        files[f".team/roles/{role['name']}.md"] = read(TEAM / "roles" / f"{role['name']}.md")
        files[f".claude/agents/{role['name']}.md"] = claude_agent(role, level)
        files[f".codex/agents/{role['name']}.toml"] = codex_agent(role, level)
    for path in sorted((TEAM / "skills").glob("*/SKILL.md")):
        for side in (".claude", ".agents"):
            files[f"{side}/skills/{path.parent.name}/SKILL.md"] = read(path)
    return files


def marked(current, name, inside):
    """This file with our marked part added or refreshed. The rest stays as it is."""
    block = f"{BEGIN}\n{inside.strip()}\n{END}"
    if current.count(BEGIN) != current.count(END) or current.count(BEGIN) > 1:
        sys.exit(f"{name} has a broken app-team section. Fix the begin/end markers first. Nothing was changed.")
    if BEGIN in current:
        start, end = current.index(BEGIN), current.index(END)
        if end < start:
            sys.exit(f"{name} has its app-team markers in the wrong order. Nothing was changed.")
        return current[:start] + block + current[end + len(END):]
    gap = "" if not current else "\n" if current.endswith("\n") else "\n\n"
    return current + gap + block + "\n"


def block_of(text):
    """What's between our markers now, or ''."""
    return text[text.index(BEGIN):text.index(END)] if BEGIN in text and END in text else ""


def agents_md(current):
    return marked(current, "AGENTS.md", read(TEAM / "shared" / "agents-block.md"))


def claude_md(current):
    """Claude reads CLAUDE.md and Codex reads AGENTS.md. This line gives Claude the second one as well."""
    if BEGIN not in current and END not in current and re.search(r"^\s*@(?:\./)?AGENTS\.md\s*$", current, re.M):
        return current
    return marked(current, "CLAUDE.md", "@AGENTS.md") if current.strip() else "@AGENTS.md\n"


def one_team(app):
    """Stop when the game team lives here. Both use the same .team folder."""
    agents, manifest = checked_path(app, "AGENTS.md"), checked_path(app, MANIFEST)
    if (agents.exists() and OTHER in read(agents)) or (manifest.exists() and KEY not in json.loads(read(manifest))):
        sys.exit("The game team is installed here. A project gets one team or the other, never both. Nothing was changed.")


def starter_files(app):
    added = {}
    for path in sorted(p for p in STARTER.rglob("*") if p.is_file()):
        rel = path.relative_to(STARTER).as_posix()
        rel = RENAME.get(rel, rel)
        if not checked_path(app, rel).exists():
            added[rel] = read(path)
    return added


def start(app, check=False):
    added = starter_files(app)
    if not check:
        for rel, text in added.items():
            write(app / rel, text)
    return list(added)


def install(app, check=False, fresh=False):
    """Returns {'added': [...], 'updated': [...], 'removed': [...], 'kept': [...]}."""
    result = {"added": [], "updated": [], "removed": [], "kept": []}
    one_team(app)
    manifest_path = checked_path(app, MANIFEST)
    known = json.loads(read(manifest_path)) if manifest_path.exists() else {}
    old, parts_then, parts_now = known.get(KEY, {}), known.get(BLOCKS, {}), {}
    files = build()
    pending = starter_files(app) if fresh else {}
    for name, change in (("AGENTS.md", agents_md), ("CLAUDE.md", claude_md)):
        target = checked_path(app, name)
        before = read(target) if target.exists() else pending.get(name, "")
        after = change(before)
        if block_of(before) not in ("", block_of(after)) and digest(block_of(before)) != parts_then.get(name):
            sys.exit(f"Someone changed the app team's part of {name}. Move those lines above {BEGIN}, so they stay, "
                     "then run this again. Nothing was changed.")
        if block_of(after):
            parts_now[name] = digest(block_of(after))
        if after != before:
            pending[name] = after
            if target.exists():
                result["updated"].append(name)
                if target.read_bytes().count(b"\r\n") > before.count("\n") / 2:  # keep the file's own line endings
                    pending[name] = after.replace("\n", "\r\n")
    result["added"].extend(rel for rel in pending if not (app / rel).exists())
    for rel in files:
        checked_path(app, rel)

    # A skill the app already has, on either side, stays the only one with that name.
    own_skills = set()
    for rel in files:
        parts = rel.split("/")
        if "/skills/" in rel and (app / rel).exists() and rel not in old:
            if read(app / rel) != files[rel]:
                own_skills.add(parts[2])
                result["kept"].append(rel)

    new = {}
    for rel, text in files.items():
        parts, target = rel.split("/"), app / rel
        if "/skills/" in rel and parts[2] in own_skills:
            continue
        if rel in SEEDS:
            if not target.exists():
                result["added"].append(rel)
                pending[rel] = text
            continue
        if not target.exists():
            result["added"].append(rel)
        else:
            current = read(target)
            if current == text:
                if rel in old:  # the app's own file stays the app's, even when it says the same
                    new[rel] = digest(text)
                continue
            if rel not in old or digest(current) != old[rel]:
                result["kept"].append(rel)
                if rel in old:
                    new[rel] = old[rel]
                continue
            result["updated"].append(rel)
        new[rel] = digest(text)
        pending[rel] = text

    # Files an older version made that the team no longer has.
    for rel, known in old.items():
        if rel in new or rel in result["kept"] or rel in files:
            continue
        if not re.fullmatch(r"(?:\.github/workflows/team-checks\.yml|"
                            r"\.team/(?:roles/)?[\w-]+\.(?:md|py|cmd)|\.claude/agents/[\w-]+\.md|"
                            r"\.codex/agents/[\w-]+\.toml|\.(?:claude|agents)/skills/[\w-]+/SKILL\.md)", rel):
            sys.exit(f"Unexpected file in team manifest: {rel}")
        target = checked_path(app, rel)
        if not target.is_file():
            continue
        if digest(read(target)) == known:
            result["removed"].append(rel)
        else:
            result["kept"].append(rel)

    record = json.dumps({"team": "app-team", "version": read(HERE / "VERSION").strip(), BLOCKS: parts_now,
                         KEY: dict(sorted(new.items()))}, indent=2) + "\n"
    changed = not manifest_path.exists() or read(manifest_path) != record
    if changed and not any(result[name] for name in ("added", "updated", "removed")):
        result["updated"].append(MANIFEST)
    if not check:
        for rel, text in pending.items():
            write(app / rel, text)
        for rel in result["removed"]:
            target = app / rel
            target.unlink()
            if not any(target.parent.iterdir()):
                target.parent.rmdir()
        if changed:
            write(manifest_path, record)
    return result


def main():
    parser = argparse.ArgumentParser(description="Put the app team into an app, or update it.")
    parser.add_argument("app", type=Path, help="the app's folder")
    parser.add_argument("--check", action="store_true", help="only show what would change")
    parser.add_argument("--new", action="store_true", help="also add the starter files for a brand-new app")
    args = parser.parse_args()
    app = args.app.resolve()
    if not app.is_dir():
        sys.exit(f"There is no folder at {app}")
    if app == HERE:
        sys.exit("That's the team's own folder. Point it at an app.")
    if not (app / ".git").exists():
        sys.exit("That folder isn't a Git project, so changes couldn't be undone. Point it at the app's main folder.")

    result = install(app, args.check, args.new)
    fresh_look = args.new and not (app / "theme").exists()
    if fresh_look and not args.check:
        sys.path.insert(0, str(TEAM))
        import look
        look.update(app, HERE / "theme")
    elif fresh_look:
        print("The family look would go in theme/.")
    print("Nothing was changed. This is what would happen:" if args.check else "Done.")
    labels = {"added": "New", "updated": "Updated", "removed": "Removed (no longer used)",
              "kept": "Left alone (the app has its own version)"}
    for key, label in labels.items():
        if result[key]:
            print(f"\n{label}: {len(result[key])}")
            for rel in sorted(set(result[key])):
                print(f"  {rel}")
    if not any(result.values()):
        print("Already up to date.")


if __name__ == "__main__":
    main()
