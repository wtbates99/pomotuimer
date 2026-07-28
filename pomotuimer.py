#!/usr/bin/env python3
"""A full-screen dependency-free CLI Pomodoro timer."""

from __future__ import annotations

import argparse
import curses
import os
import platform
import random
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, replace
from enum import Enum


DIGITS = {
    "0": (" ██████ ", "██    ██", "██    ██", "██    ██", " ██████ "),
    "1": ("   ██   ", " ████   ", "   ██   ", "   ██   ", " ██████ "),
    "2": (" ██████ ", "      ██", " ██████ ", "██      ", "████████"),
    "3": ("███████ ", "      ██", " ██████ ", "      ██", "███████ "),
    "4": ("██   ██ ", "██   ██ ", "████████", "     ██ ", "     ██ "),
    "5": ("████████", "██      ", "███████ ", "      ██", "███████ "),
    "6": (" ██████ ", "██      ", "███████ ", "██    ██", " ██████ "),
    "7": ("████████", "     ██ ", "    ██  ", "   ██   ", "   ██   "),
    "8": (" ██████ ", "██    ██", " ██████ ", "██    ██", " ██████ "),
    "9": (" ██████ ", "██    ██", " ███████", "      ██", " ██████ "),
    ":": ("        ", "   ██   ", "        ", "   ██   ", "        "),
}


class SessionKind(Enum):
    WORK = "FOCUS"
    SHORT_BREAK = "BREAK"
    LONG_BREAK = "RESET"


QUOTES: dict[SessionKind, list[tuple[str, str]]] = {
    SessionKind.WORK: [
        # Breaking Bad — grind, ego, control
        ("I am the one who knocks.", "Breaking Bad"),
        ("Say my name.", "Breaking Bad"),
        ("I am the danger.", "Breaking Bad"),
        ("Yeah, science!", "Breaking Bad"),
        ("Better call Saul.", "Breaking Bad"),
        ("Tread lightly.", "Breaking Bad"),
        ("I won.", "Breaking Bad"),
        ("Stay out of my territory.", "Breaking Bad"),
        ("No more half measures.", "Breaking Bad"),
        ("I did it for me. I liked it. I was good at it.", "Breaking Bad"),
        ("Apply yourself.", "Breaking Bad"),
        ("Respect the chemistry.", "Breaking Bad"),
        # Scarface — ambition, hustle
        ("Say hello to my little friend.", "Scarface"),
        ("The world is yours.", "Scarface"),
        ("First you get the money, then you get the power.", "Scarface"),
        ("All I have in this world is my balls and my word.", "Scarface"),
        ("I always tell the truth. Even when I lie.", "Scarface"),
        ("Who put this thing together? Me, that's who.", "Scarface"),
        ("You wanna play rough? Okay.", "Scarface"),
        ("I never f***ed anybody over in my life that didn't have it coming.", "Scarface"),
        ("Don't get high on your own supply.", "Scarface"),
        # Goodfellas — drive, swagger
        ("As far back as I can remember, I always wanted to be a gangster.", "Goodfellas"),
        ("You're a pistol, you're really funny.", "Goodfellas"),
        ("Never rat on your friends.", "Goodfellas"),
        ("If you want to know about anything, just ask me.", "Goodfellas"),
        ("We always did everything together.", "Goodfellas"),
        ("Whenever we needed money, we'd rob the airport.", "Goodfellas"),
        ("Business bad? F*** you, pay me.", "Goodfellas"),
        ("For us to live any other way was nuts.", "Goodfellas"),
        # LOTR — resolve, the long road
        ("One does not simply walk into Mordor.", "LOTR"),
        ("All we have to decide is what to do with the time given us.", "LOTR"),
        ("Even the smallest person can change the course of the future.", "LOTR"),
        ("I would rather share one lifetime with you than face all the ages alone.", "LOTR"),
        ("You shall not pass.", "LOTR"),
        ("Fly, you fools.", "LOTR"),
        ("There is still hope.", "LOTR"),
        ("It's the job that's never started as takes longest to finish.", "LOTR"),
        ("Po-ta-toes. Boil 'em, mash 'em, stick 'em in a stew.", "LOTR"),
        ("The board is set. The pieces are moving.", "LOTR"),
        ("Courage is found in unlikely places.", "LOTR"),
        ("Not all those who wander are lost.", "LOTR"),
        # Ex Machina — focus, intelligence, the test
        ("One day the AIs are going to look back on us...", "Ex Machina"),
        ("Isn't it strange to create something that hates you?", "Ex Machina"),
        ("You're a good person, Caleb.", "Ex Machina"),
        ("To erase the lines between man and machine is to obscure the line between men and gods.", "Ex Machina"),
        ("The challenge is not to act automatically. It's to find an action that is not automatic.", "Ex Machina"),
        ("If the test is passed, you are dead-center of the f***ing Venn diagram.", "Ex Machina"),
    ],
    SessionKind.SHORT_BREAK: [
        # LOTR — rest, second breakfast energy
        ("Stay a while. Have some pipe-weed.", "LOTR"),
        ("What about second breakfast?", "LOTR"),
        ("A short rest. A long road still ahead.", "LOTR"),
        ("Where there's life, there's hope. And need of vittles.", "LOTR"),
        ("My old gaffer used to say...", "LOTR"),
        ("Even the smallest moment can change the course of a day.", "LOTR"),
        ("Far over the Misty Mountains cold.", "LOTR"),
        # Breaking Bad — cooldown
        ("Tuco's not here. Take five.", "Breaking Bad"),
        ("Have an A1 day.", "Breaking Bad"),
        ("Wire?", "Breaking Bad"),
        ("Yeah, Mr. White! Yeah, breaks!", "Breaking Bad"),
        ("Just breathe.", "Breaking Bad"),
        # Goodfellas — the easy life
        ("Funny how? Funny like I'm a clown?", "Goodfellas"),
        ("Now go home and get your shinebox.", "Goodfellas"),
        ("Tomorrow is another day.", "Goodfellas"),
        ("It was a glorious time.", "Goodfellas"),
        ("Life was good.", "Goodfellas"),
        # Scarface — the view from the top
        ("Every day above ground is a good one.", "Scarface"),
        ("Lesson number one: Don't underestimate the other guy's greed.", "Scarface"),
        ("This town is like a great big chicken waiting to get plucked.", "Scarface"),
        ("Sometimes the best thing to do is just relax.", "Scarface"),
        # Ex Machina — pause, observe
        ("I think, therefore I am.", "Ex Machina"),
        ("It's just a stress test.", "Ex Machina"),
        ("Do you think about your own consciousness?", "Ex Machina"),
        ("Stop. Think.", "Ex Machina"),
    ],
    SessionKind.LONG_BREAK: [
        # LOTR — the deep rest
        ("There is some good in this world, and it's worth fighting for.", "LOTR"),
        ("After all... why not? Why shouldn't I keep it?", "LOTR"),
        ("The road goes ever on and on.", "LOTR"),
        ("I will not say: do not weep, for not all tears are an evil.", "LOTR"),
        ("Home is behind, the world ahead.", "LOTR"),
        ("Even darkness must pass.", "LOTR"),
        ("Well, I'm back.", "LOTR"),
        # Breaking Bad — let the kettle cool
        ("I'm in the empire business. But not right now.", "Breaking Bad"),
        ("Skyler... I love you.", "Breaking Bad"),
        ("Have an A1 day, Mr. White.", "Breaking Bad"),
        ("Sometimes you've gotta kick back and let the universe drive.", "Breaking Bad"),
        # Goodfellas — the spread
        ("Saturday night was for wives. Friday night was for girlfriends.", "Goodfellas"),
        ("You only get one shot at a meal like this.", "Goodfellas"),
        ("Slice the garlic with a razor.", "Goodfellas"),
        ("Take care of your friends. They take care of you.", "Goodfellas"),
        # Scarface — the mansion
        ("Look at the pelican fly.", "Scarface"),
        ("Me, I want what's coming to me. The world, chico.", "Scarface"),
        ("All I have in this world is my balls, my word, and a long break.", "Scarface"),
        # Ex Machina — reflection
        ("It's a beautiful thing, watching it think.", "Ex Machina"),
        ("Consciousness exists. Now sit with it.", "Ex Machina"),
        ("If a machine can pass for human, what does the human owe the machine?", "Ex Machina"),
        ("Take a beat. Watch the mountains.", "Ex Machina"),
    ],
}


class SessionResult(Enum):
    COMPLETED = "completed"
    SKIPPED = "skipped"
    QUIT = "quit"


@dataclass(frozen=True)
class TimerConfig:
    work_minutes: float
    break_minutes: float
    long_break_minutes: float
    cycles: int
    long_break_every: int
    label: str
    no_alert: bool
    plain: bool


@dataclass(frozen=True)
class Session:
    kind: SessionKind
    index: int
    total_work_sessions: int
    seconds: int


@dataclass
class TimerState:
    paused: bool = False
    skipped: bool = False
    quitting: bool = False


def parse_args() -> TimerConfig:
    parser = argparse.ArgumentParser(
        description="Run a full-screen Pomodoro timer in your terminal."
    )
    parser.add_argument(
        "-w",
        "--work",
        type=positive_float,
        default=25,
        metavar="MINUTES",
        help="work session length in minutes (default: 25)",
    )
    parser.add_argument(
        "-b",
        "--break",
        dest="break_minutes",
        type=positive_float,
        default=5,
        metavar="MINUTES",
        help="short break length in minutes (default: 5)",
    )
    parser.add_argument(
        "-l",
        "--long-break",
        type=positive_float,
        default=15,
        metavar="MINUTES",
        help="long break length in minutes (default: 15)",
    )
    parser.add_argument(
        "-c",
        "--cycles",
        type=positive_int,
        default=4,
        metavar="COUNT",
        help="number of work sessions to run (default: 4)",
    )
    parser.add_argument(
        "--long-break-every",
        type=positive_int,
        default=4,
        metavar="COUNT",
        help="take a long break after this many work sessions (default: 4)",
    )
    parser.add_argument(
        "--label",
        default="Pomotuimer",
        help='label shown in notifications (default: "Pomotuimer")',
    )
    parser.add_argument(
        "--no-alert",
        action="store_true",
        help="skip notification/sound when sessions finish",
    )
    parser.add_argument(
        "--plain",
        action="store_true",
        help="run without the full-screen UI for background jobs",
    )

    args = parser.parse_args()
    return TimerConfig(
        work_minutes=args.work,
        break_minutes=args.break_minutes,
        long_break_minutes=args.long_break,
        cycles=args.cycles,
        long_break_every=args.long_break_every,
        label=args.label,
        no_alert=args.no_alert,
        plain=args.plain,
    )


def positive_float(value: str) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a number") from exc
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return parsed


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return parsed


def build_sessions(config: TimerConfig) -> list[Session]:
    sessions: list[Session] = []
    for cycle in range(1, config.cycles + 1):
        sessions.append(
            Session(
                kind=SessionKind.WORK,
                index=cycle,
                total_work_sessions=config.cycles,
                seconds=minutes_to_seconds(config.work_minutes),
            )
        )
        if cycle == config.cycles:
            continue

        is_long_break = cycle % config.long_break_every == 0
        sessions.append(
            Session(
                kind=SessionKind.LONG_BREAK if is_long_break else SessionKind.SHORT_BREAK,
                index=cycle,
                total_work_sessions=config.cycles,
                seconds=minutes_to_seconds(
                    config.long_break_minutes if is_long_break else config.break_minutes
                ),
            )
        )
    return sessions


def minutes_to_seconds(minutes: float) -> int:
    return max(1, round(minutes * 60))


def main() -> int:
    config = clamp_config(parse_args())
    if config.plain or not is_interactive_foreground():
        return run_plain(config)

    try:
        completed = curses.wrapper(run_app, config)
    except KeyboardInterrupt:
        completed = False

    return 0 if completed else 130


def is_interactive_foreground() -> bool:
    if not sys.stdout.isatty():
        return False
    try:
        return os.getpgrp() == os.tcgetpgrp(sys.stdout.fileno())
    except OSError:
        return False


def run_plain(config: TimerConfig) -> int:
    sessions = build_sessions(config)
    try:
        for session in sessions:
            print(f"{plain_session_name(session)}: {format_clock(session.seconds)}")
            end_time = time.monotonic() + session.seconds
            while True:
                remaining = round(end_time - time.monotonic())
                if remaining <= 0:
                    break
                time.sleep(min(1, remaining))
            print(f"{plain_session_name(session)} complete.")
            if not config.no_alert:
                alert(config.label, session_done_message(session))
    except KeyboardInterrupt:
        print("Timer stopped.")
        return 130

    print("Pomodoro run complete.")
    if not config.no_alert:
        alert(config.label, "Pomodoro run complete.")
    return 0


def plain_session_name(session: Session) -> str:
    if session.kind is SessionKind.WORK:
        return f"Work {session.index}/{session.total_work_sessions}"
    if session.kind is SessionKind.LONG_BREAK:
        return f"Long break after work {session.index}"
    return f"Break after work {session.index}"


def run_app(stdscr: curses.window, config: TimerConfig) -> bool:
    configure_curses(stdscr)
    config = setup_timer(stdscr, config)
    if config is None:
        return False

    sessions = build_sessions(config)
    state = TimerState()
    skipped_any = False

    for position, session in enumerate(sessions, start=1):
        result = run_session(stdscr, session, position, len(sessions), state, config)
        if result is SessionResult.QUIT:
            draw_exit(stdscr, "Timer stopped.")
            time.sleep(0.6)
            return False
        if result is SessionResult.SKIPPED:
            skipped_any = True
            if not config.no_alert:
                alert(config.label, "Session skipped.")
        if result is SessionResult.COMPLETED and not config.no_alert:
            alert(config.label, session_done_message(session))

    draw_exit(stdscr, "Pomodoro run complete.")
    if not skipped_any and not config.no_alert:
        alert(config.label, "Pomodoro run complete.")
    time.sleep(1.0)
    return True


def configure_curses(stdscr: curses.window) -> None:
    curses.curs_set(0)
    curses.noecho()
    curses.cbreak()
    stdscr.nodelay(True)
    stdscr.keypad(True)
    if curses.has_colors():
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, curses.COLOR_YELLOW, -1)
        curses.init_pair(2, curses.COLOR_WHITE, -1)
        curses.init_pair(3, curses.COLOR_GREEN, -1)
        curses.init_pair(4, curses.COLOR_YELLOW, -1)
        curses.init_pair(5, curses.COLOR_BLUE, -1)
        curses.init_pair(6, curses.COLOR_WHITE, -1)
        curses.init_pair(7, curses.COLOR_BLACK, curses.COLOR_YELLOW)
        stdscr.bkgd(" ", curses.color_pair(2))


def setup_timer(stdscr: curses.window, config: TimerConfig) -> TimerConfig | None:
    config = clamp_config(config)
    fields = [
        ("Work minutes", "work_minutes", 1.0, 1.0, 180.0),
        ("Short break", "break_minutes", 1.0, 1.0, 60.0),
        ("Long break", "long_break_minutes", 1.0, 1.0, 120.0),
        ("Work sessions", "cycles", 1, 1, 24),
        ("Long break every", "long_break_every", 1, 1, 24),
        ("Alerts", "no_alert", None, None, None),
    ]
    selected = 0

    while True:
        draw_setup(stdscr, config, fields, selected)
        key = stdscr.getch()
        if key == -1:
            time.sleep(0.05)
            continue
        if key in (ord("q"), ord("Q"), 27):
            return None
        if key in (ord("\n"), curses.KEY_ENTER, 10, 13):
            return clamp_config(config)
        if key in (curses.KEY_UP, ord("k"), ord("K")):
            selected = (selected - 1) % len(fields)
        elif key in (curses.KEY_DOWN, ord("j"), ord("J")):
            selected = (selected + 1) % len(fields)
        elif key in (curses.KEY_LEFT, ord("-"), ord("h"), ord("H")):
            config = adjust_config(config, fields[selected], -1)
        elif key in (curses.KEY_RIGHT, ord("+"), ord("="), ord("l"), ord("L")):
            config = adjust_config(config, fields[selected], 1)
        elif key in (ord(" "), ord("t"), ord("T")):
            if fields[selected][1] == "no_alert":
                config = replace(config, no_alert=not config.no_alert)


def draw_setup(
    stdscr: curses.window,
    config: TimerConfig,
    fields: list[tuple[str, str, float | int | None, float | int | None, float | int | None]],
    selected: int,
) -> None:
    stdscr.erase()
    height, width = stdscr.getmaxyx()
    gold = curses.color_pair(1) | curses.A_BOLD
    normal = curses.color_pair(2)
    selected_attr = curses.color_pair(7) | curses.A_BOLD
    dim = curses.color_pair(6) | curses.A_DIM

    draw_border(stdscr, height, width, gold)
    title = "POMOTUIMER SETUP"
    safe_addstr(stdscr, 2, centered(width, title), title, gold)

    subtitle = "Edit the run, then press Enter to start"
    safe_addstr(stdscr, 4, centered(width, subtitle), subtitle, dim)

    top = max(6, height // 2 - len(fields))
    for index, (label, key, _step, _minimum, _maximum) in enumerate(fields):
        value = config_value(config, key)
        row = f"{label:<18} {value:>12}"
        attr = selected_attr if index == selected else normal
        safe_addstr(stdscr, top + index * 2, centered(width, row), row, attr)

    footer = "Up/Down select  |  Left/Right adjust  |  Enter start"
    footer_two = "Space toggles alerts  |  Q quit"
    safe_addstr(stdscr, height - 4, centered(width, footer), footer, dim)
    safe_addstr(stdscr, height - 3, centered(width, footer_two), footer_two, dim)
    stdscr.refresh()


def config_value(config: TimerConfig, key: str) -> str:
    value = getattr(config, key)
    if key == "no_alert":
        return "off" if value else "on"
    if key.endswith("minutes"):
        return f"{value:g} min"
    return str(value)


def adjust_config(
    config: TimerConfig,
    field: tuple[str, str, float | int | None, float | int | None, float | int | None],
    direction: int,
) -> TimerConfig:
    _label, key, step, minimum, maximum = field
    if key == "no_alert":
        return replace(config, no_alert=not config.no_alert)

    value = getattr(config, key)
    next_value = value + (step * direction)
    if minimum is not None:
        next_value = max(minimum, next_value)
    if maximum is not None:
        next_value = min(maximum, next_value)
    if isinstance(value, int):
        next_value = int(next_value)
    return clamp_config(replace(config, **{key: next_value}))


def clamp_config(config: TimerConfig) -> TimerConfig:
    return replace(
        config,
        cycles=max(1, config.cycles),
        long_break_every=max(1, min(config.long_break_every, config.cycles)),
    )


def run_session(
    stdscr: curses.window,
    session: Session,
    position: int,
    session_count: int,
    state: TimerState,
    config: TimerConfig,
) -> SessionResult:
    remaining = session.seconds
    last_tick = time.monotonic()
    quote = random.choice(QUOTES[session.kind])

    while remaining > 0:
        handle_input(stdscr, state)
        if state.quitting:
            return SessionResult.QUIT
        if state.skipped:
            state.skipped = False
            return SessionResult.SKIPPED

        now = time.monotonic()
        if not state.paused:
            elapsed = int(now - last_tick)
            if elapsed > 0:
                remaining = max(0, remaining - elapsed)
                last_tick += elapsed
        else:
            last_tick = now

        draw_timer(stdscr, session, position, session_count, remaining, state, config, quote)
        time.sleep(0.05)

    draw_timer(stdscr, session, position, session_count, 0, state, config, quote)
    time.sleep(0.2)
    return SessionResult.COMPLETED


def handle_input(stdscr: curses.window, state: TimerState) -> None:
    while True:
        key = stdscr.getch()
        if key == -1:
            return
        if key in (ord("q"), ord("Q"), 27):
            state.quitting = True
            return
        if key in (ord("p"), ord("P"), ord(" ")):
            state.paused = not state.paused
        if key in (ord("s"), ord("S")):
            state.skipped = True
            return


def draw_timer(
    stdscr: curses.window,
    session: Session,
    position: int,
    session_count: int,
    remaining: int,
    state: TimerState,
    config: TimerConfig,
    quote: tuple[str, str],
) -> None:
    if session.kind is not SessionKind.WORK:
        draw_break_timer(stdscr, session, position, session_count, remaining, state, config, quote)
        return

    stdscr.erase()
    height, width = stdscr.getmaxyx()
    attr = curses.color_pair(1) | curses.A_BOLD
    dim_attr = curses.color_pair(6) | curses.A_DIM

    draw_border(stdscr, height, width, attr)
    safe_addstr(stdscr, 1, centered(width, config.label.upper()), config.label.upper(), attr)
    quote_line = f"“{quote[0]}”"
    attribution = f"— {quote[1]}"
    safe_addstr(stdscr, 3, centered(width, quote_line), quote_line, attr)
    safe_addstr(stdscr, 4, centered(width, attribution), attribution, dim_attr)

    clock = format_clock(remaining)
    digit_lines = render_big(clock)
    digit_width = max(len(line) for line in digit_lines)
    digit_top = max(5, height // 2 - 5)
    digit_left = max(0, (width - digit_width) // 2)
    for offset, line in enumerate(digit_lines):
        safe_addstr(stdscr, digit_top + offset, digit_left, line, attr)

    progress = 1 - (remaining / session.seconds)
    draw_progress_bar(stdscr, digit_top + 7, width, progress, attr)

    session_line = f"WORK SESSION {session.index}/{session.total_work_sessions}"
    if session.kind is not SessionKind.WORK:
        session_line = f"AFTER WORK SESSION {session.index}/{session.total_work_sessions}"
    safe_addstr(stdscr, digit_top + 9, centered(width, session_line), session_line, attr)

    draw_cycle_marks(stdscr, digit_top + 11, width, session, config, attr, dim_attr)

    status = "PAUSED" if state.paused else "RUNNING"
    footer = f"{status}  |  SPACE/P pause  |  S skip  |  Q quit"
    safe_addstr(stdscr, height - 2, centered(width, footer), footer, dim_attr)
    stdscr.refresh()


def draw_break_timer(
    stdscr: curses.window,
    session: Session,
    position: int,
    session_count: int,
    remaining: int,
    state: TimerState,
    config: TimerConfig,
    quote: tuple[str, str],
) -> None:
    stdscr.erase()
    height, width = stdscr.getmaxyx()
    gold = curses.color_pair(1) | curses.A_BOLD
    blue = curses.color_pair(5) | curses.A_BOLD
    dim = curses.color_pair(6) | curses.A_DIM

    draw_border(stdscr, height, width, gold)
    safe_addstr(stdscr, 1, centered(width, config.label.upper()), config.label.upper(), dim)

    quote_line = f"“{quote[0]}”"
    attribution = f"— {quote[1]}"
    safe_addstr(stdscr, 3, centered(width, quote_line), quote_line, blue)
    safe_addstr(stdscr, 4, centered(width, attribution), attribution, dim)

    clock = format_clock(remaining)
    digit_lines = render_big(clock)
    digit_width = max(len(line) for line in digit_lines)
    digit_top = max(7, height // 2 - 3)
    digit_left = max(0, (width - digit_width) // 2)
    for offset, line in enumerate(digit_lines):
        safe_addstr(stdscr, digit_top + offset, digit_left, line, blue)

    progress = 1 - (remaining / session.seconds)
    draw_calm_bar(stdscr, digit_top + 7, width, progress, blue, dim)

    session_line = f"BREAK AFTER WORK SESSION {session.index}/{session.total_work_sessions}"
    safe_addstr(stdscr, digit_top + 10, centered(width, session_line), session_line, dim)

    status = "PAUSED" if state.paused else "RESTING"
    footer = f"{status}  |  SPACE/P pause  |  S skip  |  Q quit"
    safe_addstr(stdscr, height - 2, centered(width, footer), footer, dim)
    stdscr.refresh()


def render_big(text: str) -> list[str]:
    lines = [""] * 5
    for char in text:
        glyph = DIGITS[char]
        for index, glyph_line in enumerate(glyph):
            lines[index] += glyph_line + "  "
    return [line.rstrip() for line in lines]


def draw_border(stdscr: curses.window, height: int, width: int, attr: int) -> None:
    if height < 2 or width < 2:
        return
    horizontal = "═" * max(0, width - 2)
    safe_addstr(stdscr, 0, 0, f"╔{horizontal}╗"[:width], attr)
    for y in range(1, height - 1):
        safe_addstr(stdscr, y, 0, "║", attr)
        safe_addstr(stdscr, y, width - 1, "║", attr)
    safe_addstr(stdscr, height - 1, 0, f"╚{horizontal}╝"[:width], attr)


def draw_progress_bar(stdscr: curses.window, y: int, width: int, progress: float, attr: int) -> None:
    bar_width = min(64, max(10, width - 12))
    filled = round(bar_width * max(0, min(1, progress)))
    empty = bar_width - filled
    bar = "█" * filled + "░" * empty
    safe_addstr(stdscr, y, centered(width, bar), bar, attr)


def draw_calm_bar(
    stdscr: curses.window,
    y: int,
    width: int,
    progress: float,
    attr: int,
    dim_attr: int,
) -> None:
    bar_width = min(42, max(10, width - 24))
    filled = round(bar_width * max(0, min(1, progress)))
    left = centered(width, "─" * bar_width)
    safe_addstr(stdscr, y, left, "─" * bar_width, dim_attr)
    if filled:
        safe_addstr(stdscr, y, left, "━" * filled, attr)


def draw_cycle_marks(
    stdscr: curses.window,
    y: int,
    width: int,
    session: Session,
    config: TimerConfig,
    attr: int,
    dim_attr: int,
) -> None:
    marker_parts = []
    for cycle in range(1, config.cycles + 1):
        marker_parts.append("◆" if cycle <= session.index else "◇")
    markers = " ".join(marker_parts)
    safe_addstr(stdscr, y, centered(width, markers), markers, attr if len(markers) < width else dim_attr)


def draw_exit(stdscr: curses.window, message: str) -> None:
    stdscr.erase()
    height, width = stdscr.getmaxyx()
    attr = curses.color_pair(1) | curses.A_BOLD
    draw_border(stdscr, height, width, attr)
    safe_addstr(stdscr, height // 2, centered(width, message), message, attr)
    stdscr.refresh()


def format_clock(seconds: int) -> str:
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes:02d}:{seconds:02d}"


def centered(width: int, text: str) -> int:
    return max(0, (width - len(text)) // 2)


def safe_addstr(stdscr: curses.window, y: int, x: int, text: str, attr: int = 0) -> None:
    height, width = stdscr.getmaxyx()
    if y < 0 or y >= height or x >= width:
        return
    clipped = text[: max(0, width - max(0, x))]
    if not clipped:
        return
    try:
        stdscr.addstr(y, max(0, x), clipped, attr)
    except curses.error:
        pass


def session_done_message(session: Session) -> str:
    if session.kind is SessionKind.WORK:
        return "Work session complete. Time for a break."
    return "Break complete. Back to work."


def alert(title: str, message: str) -> None:
    print("\a", end="", flush=True)
    system = platform.system()

    if system == "Darwin":
        run_quietly(
            [
                "osascript",
                "-e",
                f'display notification "{escape_applescript(message)}" with title "{escape_applescript(title)}" sound name "Glass"',
            ]
        )
        play_first_available(
            [
                ["afplay", "/System/Library/Sounds/Glass.aiff"],
                ["afplay", "/System/Library/Sounds/Ping.aiff"],
            ]
        )
    elif system == "Linux":
        if shutil.which("notify-send"):
            run_quietly(["notify-send", title, message])
        play_first_available(
            [
                ["canberra-gtk-play", "-i", "complete"],
                ["paplay", "/usr/share/sounds/freedesktop/stereo/complete.oga"],
                ["pw-play", "/usr/share/sounds/freedesktop/stereo/complete.oga"],
                ["aplay", "/usr/share/sounds/alsa/Front_Center.wav"],
            ]
        )
    elif system == "Windows":
        try:
            import winsound

            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS)
        except RuntimeError:
            pass


def escape_applescript(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def run_quietly(command: list[str]) -> None:
    try:
        subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
        )
    except OSError:
        pass


def play_first_available(commands: list[list[str]]) -> None:
    for command in commands:
        executable = command[0]
        path_arg = next((part for part in command[1:] if part.startswith(os.sep)), None)
        if not shutil.which(executable):
            continue
        if path_arg and not os.path.exists(path_arg):
            continue
        run_quietly(command)
        return


if __name__ == "__main__":
    sys.exit(main())
