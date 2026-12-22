#!/usr/bin/env python3
"""Claude Code PreToolUse guard for the DSO agent.

Runs before every shell command and file edit Claude makes in this repo. It blocks:

  * approving a run, by the command line, by Python code or through a fake terminal
  * changing the data, the results, an audit log, the settings or this guard
  * sending anything out: network tools, email, gists, or committing a run
  * commands it can't read, such as text piped into a shell

Reading any of these files is fine. Permission rules in settings.json only match how
a command starts. This hook splits the command up the way a shell does, and looks at
what each part would change.

It is a safety net against mistakes and shortcuts, not a sandbox. HUMAN_IN_THE_LOOP.md
lists what it can't catch.

Protocol: Claude Code passes the tool call as JSON on stdin. Exit code 2 blocks the
call and shows stderr to Claude. Exit 0 allows it. Any other code would let the call
through, so an unexpected error is turned into a block."""
from __future__ import annotations

import glob
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# ------------------------------------------------------------ what is protected ----
READ_ONLY = [ROOT / "data", ROOT / "output", ROOT / ".claude", ROOT / "dso_agent/config.py"]
CLAUDE_MAY_WRITE = "commentary_draft.md"
# These names are protected in any folder, because runs and data can live outside the repo.
NAMES = {"customer_master.csv", "ar_aging.csv", "payment_history.csv", "disputes.csv", "gl_balance.csv",
         "analysis.json", "commentary.md", "dashboard.html", "audit_log.jsonl"}
NOT_RUNS = [ROOT / "templates", ROOT / "examples", ROOT / "tests"]
MENTIONS = re.compile("|".join(map(re.escape, sorted(NAMES))) + r"|\bdata\b|\boutput\b|\.claude|config\.py", re.I)

# ------------------------------------------------------------------- reasons ----
APPROVE = "approving a run is for a named person"
TERMINAL = "this could fake a person at the terminal"
PROTECTED = "this would change a file that is read-only for the agent"
SEND = "the agent never sends or shares anything"
UNCLEAR = "the guard can't tell what this would do. Write it as a plain command with full paths"
OUTSIDE = "this would run outside the guard"

# ------------------------------------------------------------------ commands ----
APPROVAL_CODE = re.compile(r"dso[-_]agent\b[^\n;&|]*\bapprove\b|\bapproval\s*\.\s*(approve|audit)\b|"
                           r"\bimport\b[^\n;]*\bapprove\b|\bcmd_approve\b", re.I)
FAKE_TERMINAL_CODE = re.compile(r"\b(pty|openpty|forkpty|pexpect|ptyprocess)\b", re.I)
SENDING_CODE = re.compile(r"\b(smtplib|http\.server|urllib|requests|httpx|aiohttp|socket|ftplib|http\.client|"
                          r"XMLHttpRequest|fetch\()", re.I)
WRITING_CODE = re.compile(
    r"open\([^)]*,\s*(mode\s*=\s*)?['\"][^'\"]*[wax+]|\.open\(\s*(mode\s*=\s*)?['\"][^'\"]*[wax+]|"
    r"write_text|write_bytes|\.write\(|writeFile|appendFile|\.to_csv|\.unlink|\.rename\(|\.touch\(|\.rmdir|"
    r"\bos\.(remove|unlink|rename|replace|truncate|chmod|system|popen|exec|spawn|rmdir|link|symlink)|"
    r"\bshutil\b|\bsubprocess\b|child_process|\bexec\(|\beval\(|__import__|b64decode", re.I)
COMMANDS = {
    TERMINAL: {"script", "unbuffer", "expect", "socat", "tmux", "screen", "osascript"},
    SEND: {"curl", "wget", "nc", "ncat", "netcat", "telnet", "ftp", "sftp", "scp", "ssh", "mail", "mailx",
           "mutt", "sendmail", "msmtp", "swaks"},
    OUTSIDE: {"claude", "crontab", "at", "batch", "launchctl", "systemd-run"},
}
PREFIXES = {"sudo", "env", "command", "builtin", "exec", "nohup", "time", "timeout", "nice", "setsid", "stdbuf",
            "coproc", "busybox", "then", "do", "else", "elif", "if", "while", "until", "!", "{"}
SHELLS = {"sh", "bash", "zsh", "dash", "ksh"}
CODE = re.compile(r"(python|pypy|perl|ruby|node|php)[\d.]*$")
CHANGES_EVERY_PATH = {"rm", "mv", "tee", "truncate", "chmod", "chown", "touch", "shred", "unlink", "rmdir", "ln",
                      "patch", "ed", "ex", "vi", "vim", "nano", "emacs"}
CHANGES_LAST_PATH = {"cp", "rsync", "install"}


class Blocked(Exception):
    pass


written: set[Path] = set()                               # files this command redirects output to


# --------------------------------------------------------------- file paths ----
def _is_inside(path: Path, folder: Path) -> bool:
    return path == folder or folder in path.parents


def _is_protected(path: Path) -> bool:
    if path.name.lower() == CLAUDE_MAY_WRITE:
        return False
    # Lower case, because Data/ and data/ are the same folder on most Macs and on Windows
    low = Path(str(path).lower())
    if any(_is_inside(low, Path(str(p).lower())) for p in READ_ONLY):
        return True
    return low.name in NAMES and not any(_is_inside(path, p) for p in NOT_RUNS)


def check_path(text: str, cwd: Path, whole_folder: bool = False) -> None:
    """Block a write to this path. With whole_folder, also block a folder that contains
    protected files, so `rm -r .` is caught as well as `rm -r data`."""
    if os.path.basename(text) == CLAUDE_MAY_WRITE:
        text = re.sub(r"\$\{?\w+\}?", "x", text)         # output/runs/$RUN/commentary_draft.md is fine
    if re.search(r"[$`{]", text):
        raise Blocked(UNCLEAR)
    full = os.path.join(cwd, os.path.expanduser(text))
    for p in [full, *glob.glob(full)]:
        path = Path(os.path.realpath(p))
        if _is_protected(path) or whole_folder and any(_is_inside(r, path) for r in READ_ONLY):
            raise Blocked(PROTECTED)


# ---------------------------------------------------- splitting a command up ----
OPERATOR = re.compile(r"&>>|&>|>>|>\||>&|<<<|<<-?|<&|<>|<|>|&&|\|\||\|&|;;|[;&|()\n]")
HEREDOC_END = re.compile(r"[ \t]*(['\"\\]?)([^\s'\";&|<>()]+)['\"]?")


def split(cmd: str) -> tuple[list[tuple[str, str]], list[str], list[str]]:
    """Return ([(kind, text)], [commands inside $(...) or backticks], [heredoc texts]).
    kind is "op" for an operator such as > or |, and "word" for anything else."""
    out, inner, bodies, waiting, word, i, n = [], [], [], [], None, 0, len(cmd)
    quote = ""
    while i < n:
        c = cmd[i]
        if quote != "'" and (cmd.startswith("$(", i) or c == "`"):
            start = i + (2 if c == "$" else 1)
            j, depth = start, 1
            while j < n and depth:
                if c == "`":
                    depth -= cmd[j] == "`"
                else:
                    depth += (cmd[j] == "(") - (cmd[j] == ")")
                j += 1
            if depth:
                raise Blocked(UNCLEAR)
            inner.append(cmd[start:j - 1])
            word, i = (word or "") + "$", j              # its value is not known
        elif quote:
            if c == quote:
                quote = ""
            elif c == "\\" and quote == '"' and i + 1 < n and cmd[i + 1] in '"\\$`':
                i += 1
                word += cmd[i]
            else:
                word += c
            i += 1
        elif c in "'\"":
            quote, word, i = c, word or "", i + 1
        elif c == "\\":
            if i + 1 < n and cmd[i + 1] != "\n":
                word = (word or "") + cmd[i + 1]
            i += 2
        elif c == "#" and word is None:
            while i < n and cmd[i] != "\n":
                i += 1
        else:
            op = OPERATOR.match(cmd, i)
            if (op or c.isspace()) and word is not None:
                out.append(("word", word))
                word = None
            if not op:
                word = word if c.isspace() else (word or "") + c
                i += 1
                continue
            i = op.end()
            if op[0] in ("<<", "<<-"):                   # its text starts on the next line
                end = HEREDOC_END.match(cmd, i)
                if not end:
                    raise Blocked(UNCLEAR)
                waiting.append((end[2], bool(end[1])))
                i = end.end()
                continue
            out.append(("op", op[0]))
            for marker, quoted in waiting if op[0] == "\n" else []:
                lines = []
                while i < n:
                    line, _, _ = cmd[i:].partition("\n")
                    i += len(line) + 1
                    if line.strip("\t") == marker:
                        break
                    lines.append(line)
                bodies.append("\n".join(lines))
                if not quoted:                           # an unquoted heredoc still runs $(...)
                    inner += split('"' + bodies[-1].replace('"', "") + '"')[1]
            if op[0] == "\n":
                waiting = []
    if quote:
        raise Blocked(UNCLEAR)
    if word is not None:
        out.append(("word", word))
    return out, inner, bodies


# ------------------------------------------------------- checking a command ----
def check_code(code: str, cwd: Path) -> None:
    """Python, Perl and similar code. It may read protected files but not write them."""
    if APPROVAL_CODE.search(code):
        raise Blocked(APPROVE)
    if FAKE_TERMINAL_CODE.search(code):
        raise Blocked(TERMINAL)
    if SENDING_CODE.search(code):
        raise Blocked(SEND)
    if WRITING_CODE.search(code) and (MENTIONS.search(code) or _is_protected(cwd)):
        raise Blocked(PROTECTED)


def check_script(text: str, cwd: Path, shell: bool, depth: int) -> None:
    """A script file is read too, so writing one and then running it doesn't get around the guard."""
    path = Path(os.path.join(cwd, os.path.expanduser(text)))
    if not path.is_file() or path in written:            # it may be written by this same command
        raise Blocked(UNCLEAR)
    code = path.read_text(encoding="utf-8", errors="replace")
    check_command(code, cwd, depth + 1) if shell else check_code(code, cwd)


def check_edited_in_place(paths: list[str], cwd: Path) -> None:
    """For sed -i and perl -i. The edit itself, such as s/x$//, is in the list too, so
    only the last item has to be readable as a path."""
    for p in paths:
        if p == paths[-1] or not re.search(r"[$`{]", p):
            check_path(p, cwd)


def check_git(args: list[str], cwd: Path) -> None:
    if "-c" in args:                                     # can define an alias that runs anything
        raise Blocked(UNCLEAR)
    if "-C" in args[:-1]:
        i = args.index("-C")
        cwd, args = Path(os.path.join(cwd, args[i + 1])), args[:i] + args[i + 2:]
    words = [a for a in args if not a.startswith("-")]
    sub, rest = (words[0], words[1:]) if words else ("", [])
    flags = "".join(a[1:] for a in args if re.match(r"-[A-Za-z]", a))
    if sub == "add" and ("f" in flags or "--force" in args):
        raise Blocked("runs are kept out of Git on purpose, so git add --force is not allowed")
    if sub == "reset" and "--hard" in args or sub == "clean" or \
            sub == "stash" and not {"list", "show"} & set(rest):
        raise Blocked("this could undo changes a person made to the data or settings")
    if sub in ("apply", "am"):
        raise Blocked(UNCLEAR)
    if sub in ("checkout", "restore", "rm", "mv"):
        for p in rest:
            check_path(p, cwd, whole_folder=True)


def _is_known(name: str) -> bool:
    return bool(CODE.match(name)) or name in {"git", "gh", "sed", "find", "dd", "eval", "cd", "tar", "unzip"} \
        or any(name in names for names in (PREFIXES, SHELLS, CHANGES_EVERY_PATH, CHANGES_LAST_PATH,
                                           *COMMANDS.values()))


def check_words(words: list[str], cwd: Path, piped: bool, heredoc: list[str], depth: int) -> Path:
    """One simple command. Returns the folder that the next command runs in."""
    via_xargs = False
    while words:
        name = os.path.basename(words[0])
        if re.match(r"\w+=", words[0]):
            words = words[1:]
        elif name in PREFIXES or name in ("xargs", "parallel"):
            via_xargs |= name in ("xargs", "parallel")
            words = words[1:]
            if words and words[0].startswith("-"):       # skip options, such as in `sudo -u me rm x`
                known = (i for i, w in enumerate(words) if _is_known(os.path.basename(w)))
                words = words[next(known, 0):]
            while words and re.match(r"-|\d+[smhd]?$", words[0]):
                words = words[1:]
        elif name == "function":
            words = words[2:]
        else:
            break
    if not words:
        return cwd
    args = words[1:]
    paths = [a for a in args if not a.startswith("-")]

    if "$" in words[0]:
        raise Blocked(UNCLEAR)
    if name in ("cd", "pushd"):
        if paths and "$" in paths[0]:
            raise Blocked(UNCLEAR)
        return Path(os.path.realpath(os.path.join(cwd, os.path.expanduser(paths[0] if paths else "~"))))
    for reason, names in COMMANDS.items():
        if name in names:
            raise Blocked(reason)
    if re.search(r"dso[-_]agent", " ".join(words[:3])):
        if "approve" in args:
            raise Blocked(APPROVE)
        if any(re.search(r"[$`{]", a) for a in args):
            raise Blocked(UNCLEAR)

    changes = name in CHANGES_EVERY_PATH | CHANGES_LAST_PATH
    if via_xargs and (changes or name in SHELLS or CODE.match(name) or name == "sed"):
        raise Blocked(UNCLEAR)
    if "/" in words[0] and os.path.isfile(os.path.join(cwd, words[0])):
        with open(os.path.join(cwd, words[0]), "rb") as f:
            first = f.readline(200)
        if first.startswith(b"#!"):                      # a script run by its path, such as ./x.sh
            check_script(words[0], cwd, not re.search(rb"python|perl|ruby|node|php", first), depth)
    if name in ("eval", "trap"):
        check_command(" ".join(args if name == "eval" else args[:1]), cwd, depth + 1)
    elif name in ("source", "."):
        check_script(paths[0] if paths else "$", cwd, True, depth)
    elif name in SHELLS or CODE.match(name):
        shell = name in SHELLS
        flag = r"-[a-zA-Z]*c$" if shell or name.startswith("py") else r"-[a-zA-Z]*[eEr]$|--eval$"
        inline = next((i for i, a in enumerate(args) if re.match(flag, a)), None)
        if inline is not None:
            code = " ".join(args[inline + 1:])
            check_command(code, cwd, depth + 1) if shell else check_code(code, cwd)
        elif "-m" in args:
            check_code("import " + " ".join(args), cwd)
        elif {"--version", "-V", "--help"} & set(args):
            pass
        elif paths and paths[0] != "-":
            for p in {paths[0], *(p for p in paths if p.endswith((".py", ".sh")))}:
                check_script(p, cwd, shell, depth)
        elif not heredoc or piped:
            raise Blocked(UNCLEAR)
        for body in heredoc:
            check_command(body, cwd, depth + 1) if shell else check_code(body, cwd)
        if name.startswith("perl") and any(re.match(r"-\w*i", a) for a in args):
            check_edited_in_place(paths, cwd)
    elif name in CHANGES_EVERY_PATH:
        for p in paths:
            check_path(p, cwd, whole_folder=name not in ("touch", "ln"))
    elif name in CHANGES_LAST_PATH and paths:
        if name == "rsync" and any(re.match(r"[\w.@-]+:", p) for p in paths):
            raise Blocked(SEND)
        flag = next((i for i, a in enumerate(args) if a in ("-t", "--target-directory")), None)
        target = args[flag + 1] if flag is not None and flag + 1 < len(args) else paths[-1]
        check_path(target, cwd, whole_folder="--delete" in args)
        for source in paths if os.path.isdir(os.path.join(cwd, target)) else []:
            if source != target:
                check_path(os.path.join(target, os.path.basename(source.rstrip("/"))), cwd)
    elif name == "sed" and any(re.match(r"-[a-zA-Z]*i|--in-place", a) for a in args):
        check_edited_in_place(paths, cwd)
    elif name == "dd":
        for a in args:
            if a.startswith("of="):
                check_path(a[3:], cwd)
    elif name == "sort" and any(a.startswith(("-o", "--output")) for a in args):
        for a in args:
            check_path(re.sub(r"^(-o|--output=?)", "", a) or "x", cwd)
    elif name in ("awk", "gawk") and re.search(r">|inplace|system\(", " ".join(args)):
        check_code("subprocess " + " ".join(args), cwd)
    elif name == "find" and re.search(r"-(delete|fprint|ok)", " ".join(args)) or \
            name == "find" and any(a.startswith("-exec") and
                                   os.path.basename(b) in CHANGES_EVERY_PATH | CHANGES_LAST_PATH | SHELLS | {"sed"}
                                   for a, b in zip(args, args[1:])):
        for p in paths[:1] or ["."]:
            check_path(p, cwd, whole_folder=True)
    elif name in ("tar", "unzip", "bsdtar"):
        listing = "-l" in args if name == "unzip" else not re.search(r"x|--extract", " ".join(args[:1]))
        flag = next((i for i, a in enumerate(args) if a in ("-C", "-d", "--directory")), None)
        if not listing:
            check_path(args[flag + 1] if flag is not None and flag + 1 < len(args) else ".", cwd, whole_folder=True)
    elif name == "git":
        check_git(args, cwd)
    elif name == "gh" and paths[:1] and paths[0] in ("gist", "release"):
        raise Blocked(SEND)
    return cwd


def check_command(cmd: str, cwd: Path, depth: int = 0) -> None:
    if depth > 5:
        raise Blocked(UNCLEAR)
    if APPROVAL_CODE.search(cmd):
        raise Blocked(APPROVE)
    tokens, inner, heredocs = split(cmd)
    for sub in inner:
        check_command(sub, cwd, depth + 1)

    words, piped, redirect = [], False, None
    for kind, text in [*tokens, ("op", "\n")]:
        if redirect:
            if kind == "word" and not (redirect == ">&" and re.match(r"\d+$|-$", text)):
                check_path(text, cwd)
                written.add(Path(os.path.join(cwd, os.path.expanduser(text))))
            redirect = None
            if kind == "word":
                continue
        if kind == "word":
            words.append(text)
        elif ">" in text:
            redirect = text
        elif text.startswith("<"):
            redirect = None
        else:
            cwd = check_words(words, cwd, piped, heredocs, depth)
            words, piped = [], text in ("|", "|&")


def check(call: dict) -> None:
    inp = call.get("tool_input") or {}
    cwd = Path(call.get("cwd") or ROOT)
    written.clear()
    if "command" in inp:
        check_command(inp["command"], cwd)
    for key in ("file_path", "notebook_path"):
        if inp.get(key) and _is_protected(Path(os.path.realpath(os.path.join(cwd, os.path.expanduser(inp[key]))))):
            raise Blocked(PROTECTED)


def main() -> None:
    try:
        check(json.load(sys.stdin))
    except Blocked as e:
        reason = str(e)
    except Exception as e:                               # never let a bug in the guard allow a call
        reason = f"the guard could not check this call ({type(e).__name__})"
    else:
        return
    print(f"Blocked by .claude/hooks/guard.py: {reason}. Don't look for another way to do it. If the work "
          "needs it, ask the user to do this step themselves. See HUMAN_IN_THE_LOOP.md.", file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
