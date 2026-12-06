"""Tests for the /tidy worker's guards. Run: python3 -I tests/test_tidy.py

No Terminal, no chats touched: screens are fake text, the plan reads fake chats.
"""
import importlib.util
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("tidy", os.path.join(HERE, "..", "worker", "tidy.py"))
tidy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tidy)

R = "─" * 60
FAILS = []


def check(name, got, want):
    if got != want:
        FAILS.append(f"{name}: got {got!r}, want {want!r}")


# The input box: empty, labelled with the chat's name, holding his text, a dialog, no box.
check("empty box", tidy.box_is_empty(f"answer\n{R}\n❯ \n{R}\n  ⏵⏵ bypass permissions on\n"), True)
check("empty box, nbsp", tidy.box_is_empty(f"answer\n{R}\n❯ \n{R}\n"), True)
check("empty box with name in border", tidy.box_is_empty(f"x\n{'─' * 40} billing ─\n❯ \n{R}\n"), True)
check("queued-message hint is empty", tidy.box_is_empty(f"x\n{R}\n❯ Press up to edit queued messages\n{R}\n"), True)
check("his text in box", tidy.box_is_empty(f"x\n{R}\n❯ can you also\n{R}\n"), False)
check("his text on a second line", tidy.box_is_empty(f"x\n{R}\n❯ \n  second line\n{R}\n"), False)
check("permission dialog", tidy.box_is_empty(
    f"x\n{R}\n Bash command\n   rm -rf build\n Do you want to proceed?\n ❯ 1. Yes\n   2. No\n"), False)
check("question dialog, no rule above ❯", tidy.box_is_empty(f"x\n Which one?\n❯ 1. A\n  2. B\n{R}\n"), False)
check("empty cursor line inside a dialog", tidy.box_is_empty(f"x\n Tell Claude what to do instead\n❯ \n{R}\n"), False)
check("old empty box above an open question", tidy.box_is_empty(
    f"x\n{R}\n❯ \n{R}\nlater\n Which one?\n❯ 1. Yes\n  2. No\n"), False)
check("old empty box above a free-text question", tidy.box_is_empty(
    f"x\n{R}\n❯ \n{R}\nlater\n Tell Claude why:\n❯ \n"), False)
check("old empty box above a shell prompt",
      tidy.box_is_empty(f"x\n{R}\n❯ \n{R}\n" + "\n".join(f"line {i}" for i in range(20)) + "\n% "), False)
check("box with agents footer", tidy.box_is_empty(
    f"x\n{R}\n❯ \n{R}\n  ⏵⏵ bypass permissions on · 3 shells\n\n  ⏺ main\n  ◯ general-purpose  waiting\n"), True)
check("no closing rule", tidy.box_is_empty(f"x\n{R}\n❯ \n"), False)
check("blank screen", tidy.box_is_empty(""), False)
check("old prompt in transcript, box holds text",
      tidy.box_is_empty(f"{R}\n❯ \n{R}\nlater output\n{R}\n❯ typing\n{R}\n"), False)

# Colours: the least used first, all eight before any repeat.
rng = random.Random(1)
eight = tidy.pick_colours([], 8, rng)
check("eight different colours", sorted(eight), sorted(tidy.COLOURS))
taken = ["red", "blue", "green", "yellow", "purple", "orange", "pink"]
check("the one free colour", tidy.pick_colours(taken, 1, rng), ["cyan"])
check("ninth repeats once", len(set(tidy.pick_colours(tidy.COLOURS, 1, rng)) & set(tidy.COLOURS)), 1)

# Names are safe to type.
check("no quotes or backslashes", tidy.clean_name('Sam\'s "notes" \\ x'), "Sam's notes  x")

# Unique names: Claude Code refuses a name another open chat has.
check("free name kept", tidy.unique_name("Refactor payment retry logic", ["billing"]), "Refactor payment")
check("taken name grows", tidy.unique_name("Refactor payment retry logic", ["refactor payment"]),
      "Refactor payment retry logic")
check("still taken gets a number", tidy.unique_name("Refactor payment", ["Refactor payment"]), "Refactor payment 2")
check("title of skipped words only", tidy.unique_name('"" and the', []), "")

# The plan: named chats keep names, coloured chats keep colours, no tab = left alone.
fake = {
    "s-named-coloured": ("/dev/ttys1", ("billing", "Billing page redesign", "orange")),
    "s-named": ("/dev/ttys2", ("notes", "Meeting notes summary", None)),
    "s-bare": ("/dev/ttys3", (None, "Refactor payment retry logic for checkout", None)),
    "s-untitled": ("/dev/ttys4", (None, None, None)),
    "s-no-tab": ("/dev/ttys9", (None, "Chat bot bridge", None)),
    "s-default": ("/dev/ttys5", ("kept", "Some title", "default")),
}
tidy.agents = lambda: {sid: {"pid": i, "name": sid} for i, sid in enumerate(fake)}
tidy.proc = lambda pid: (list(fake.values())[pid][0], True)
tidy.chat_state = lambda sid: fake[sid][1]
tidy.terminal_ttys = lambda: {"/dev/ttys1", "/dev/ttys2", "/dev/ttys3", "/dev/ttys4", "/dev/ttys5"}
actions, notes, total = tidy.make_plan(random.Random(2))
got = sorted((a["sid"], a["cmd"]) for a in actions)
check("plan", got, sorted([("s-named", "color"), ("s-bare", "rename"), ("s-bare", "color"),
                           ("s-untitled", "color")]))
check("plan name", [a["value"] for a in actions if a["cmd"] == "rename"], ["Refactor payment"])
check("plan avoids orange", any(a["value"] == "orange" for a in actions if a["cmd"] == "color"), False)
check("no tab noted", any("not in a Terminal tab" in n for n in notes), True)
check("untitled noted", any("no usable title" in n for n in notes), True)
check("total in tabs", total, 5)
check("/color default is his choice", any(a["sid"] == "s-default" for a in actions), False)

# One chat tidying itself after its replies: only what it lacks, never a name another chat has.
me = tidy.self_plan("s-bare", random.Random(3))
check("self: bare chat gets both", sorted(me), ["color", "rename"])
check("self: name from its title", me["rename"], "Refactor payment")
check("self: colour not one in use", me["color"] in ("orange",), False)
check("self: named and coloured gets nothing", tidy.self_plan("s-named-coloured"), {})
check("self: named chat only gets a colour", sorted(tidy.self_plan("s-named")), ["color"])
check("self: /color default kept", tidy.self_plan("s-default"), {})
check("self: unknown chat gets nothing", tidy.self_plan("s-gone"), {})
fake["s-twin"] = ("/dev/ttys6", ("Refactor payment", "Refactor payment retry logic for checkout", "red"))
check("self: unique against other chats", tidy.self_plan("s-bare", random.Random(3))["rename"], "Refactor payment retry logic")
del fake["s-twin"]

if FAILS:
    print("\n".join(FAILS))
    sys.exit(1)
print("all passed")
