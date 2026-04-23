"""Textual UI for ironfist-tui."""
from __future__ import annotations

from typing import ClassVar

import numpy as np
from rich.segment import Segment
from rich.style import Style
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.screen import ModalScreen
from textual.strip import Strip
from textual.widget import Widget
from textual.widgets import Static

from .engine import Engine, MacPose, Phase, Pose

# ASCII poses for each opponent pose (13 rows × 40 cols-ish)
OPP_POSES: dict[Pose, list[str]] = {
    Pose.IDLE: [
        "         .--'''''--.         ",
        "        /   O   O   \\        ",
        "        |    <|>    |        ",
        "        |    ---    |        ",
        "         \\_________/         ",
        "       __/         \\__       ",
        "      /   |       |   \\      ",
        "     |   [O]     [O]   |     ",
        "      \\__/         \\__/      ",
        "         |         |         ",
        "         |         |         ",
        "        /|         |\\        ",
        "       /_|_________|_\\       ",
    ],
    Pose.TELEGRAPH_LEFT: [
        "         .--'''''--.         ",
        "        /   o   O   \\        ",
        "        |    <|>    |        ",
        "        |   *---    |        ",
        "         \\_________/         ",
        "     __/           \\__       ",
        "    /  |           |   \\     ",
        "   [O] |           |  [O]    ",
        "    \\_/             \\__/     ",
        "         |         |         ",
        "         |         |         ",
        "        /|         |\\        ",
        "       /_|_________|_\\       ",
    ],
    Pose.TELEGRAPH_RIGHT: [
        "         .--'''''--.         ",
        "        /   O   o   \\        ",
        "        |    <|>    |        ",
        "        |    ---*   |        ",
        "         \\_________/         ",
        "       __/           \\__     ",
        "      /   |           |  \\   ",
        "     [O]  |           | [O]  ",
        "      \\__/             \\_/   ",
        "         |         |         ",
        "         |         |         ",
        "        /|         |\\        ",
        "       /_|_________|_\\       ",
    ],
    Pose.TELEGRAPH_UPPER: [
        "         .--'''''--.         ",
        "        /   *   *   \\        ",
        "        |    >|<    |        ",
        "        |    ===    |        ",
        "         \\_________/         ",
        "       __/         \\__       ",
        "      /   \\       /   \\      ",
        "     |  [O]\\     /[O]  |     ",
        "      \\___/ \\   / \\___/      ",
        "         | | | | |           ",
        "         |         |         ",
        "        /|         |\\        ",
        "       /_|_________|_\\       ",
    ],
    Pose.PUNCHING_LEFT: [
        "         .--'''''--.         ",
        "        /   X   O   \\        ",
        "        |    <|>    |        ",
        "        |    ---    |        ",
        "         \\_________/         ",
        "[O]==____/         \\__       ",
        "      /             |  \\     ",
        "     |              |  [O]   ",
        "      \\__           \\__/     ",
        "         |         |         ",
        "         |         |         ",
        "        /|         |\\        ",
        "       /_|_________|_\\       ",
    ],
    Pose.PUNCHING_RIGHT: [
        "         .--'''''--.         ",
        "        /   O   X   \\        ",
        "        |    <|>    |        ",
        "        |    ---    |        ",
        "         \\_________/         ",
        "       __/         \\____==[O]",
        "      /   |             \\    ",
        "     [O]  |              |   ",
        "      \\__/           __/     ",
        "         |         |         ",
        "         |         |         ",
        "        /|         |\\        ",
        "       /_|_________|_\\       ",
    ],
    Pose.PUNCHING_UPPER: [
        "              [O]            ",
        "              /|             ",
        "         .---/-\\---.         ",
        "        /   X   X   \\        ",
        "        |    ^|^    |        ",
        "         \\_________/         ",
        "       __/         \\__       ",
        "      /   |         |  \\     ",
        "     [O]  |         |        ",
        "      \\__/         \\__       ",
        "         |         |         ",
        "        /|         |\\        ",
        "       /_|_________|_\\       ",
    ],
    Pose.STUNNED: [
        "         .--'''''--.         ",
        "        /   @   @   \\        ",
        "        |    ~|~    |        ",
        "        |    ~~~    |        ",
        "         \\_________/         ",
        "       __/  * . *  \\__       ",
        "      /   |       |   \\      ",
        "     |   [o]     [o]   |     ",
        "      \\__/         \\__/      ",
        "         \\         /         ",
        "          |       |          ",
        "         /|       |\\         ",
        "        /_|_______|_\\        ",
    ],
    Pose.KO: [
        "                             ",
        "                             ",
        "                             ",
        "  ___    ___    ___          ",
        " /   \\__/   \\__/   \\         ",
        "|  X   OO    X     O |       ",
        " \\_________________/         ",
        "     _____________           ",
        "    / ~~~ K.O. ~~~ \\         ",
        "   |                 |       ",
        "    \\_______________/        ",
        "                             ",
        "                             ",
    ],
}

# Colors per pose (foreground)
POSE_COLOR: dict[Pose, str] = {
    Pose.IDLE: "white",
    Pose.TELEGRAPH_LEFT: "yellow",
    Pose.TELEGRAPH_RIGHT: "yellow",
    Pose.TELEGRAPH_UPPER: "bright_yellow",
    Pose.PUNCHING_LEFT: "bright_red",
    Pose.PUNCHING_RIGHT: "bright_red",
    Pose.PUNCHING_UPPER: "red",
    Pose.STUNNED: "bright_cyan",
    Pose.KO: "bright_magenta",
}

MAC_POSES: dict[MacPose, list[str]] = {
    MacPose.IDLE: [
        "              ___              ",
        "             (o o)             ",
        "           [==|_|==]           ",
    ],
    MacPose.DODGE_LEFT: [
        "         ___                   ",
        "        (o o)                  ",
        "      [==|_|==]                ",
    ],
    MacPose.DODGE_RIGHT: [
        "                   ___         ",
        "                  (o o)        ",
        "                [==|_|==]      ",
    ],
    MacPose.DUCK: [
        "                               ",
        "             (o o)_            ",
        "           [==|_|==]           ",
    ],
    MacPose.BLOCK: [
        "              ___              ",
        "             (- -)             ",
        "           [XX|_|XX]           ",
    ],
    MacPose.JAB_LEFT: [
        "              ___              ",
        "    <=====(o o)                ",
        "           [=|_|==]            ",
    ],
    MacPose.JAB_RIGHT: [
        "              ___              ",
        "             (o o)=====>       ",
        "            [==|_|=]           ",
    ],
    MacPose.UPPERCUT: [
        "              _*_              ",
        "             (^ ^)/            ",
        "           [==|_|==]           ",
    ],
    MacPose.HURT: [
        "              _X_              ",
        "             (x x)             ",
        "           [==|_|==]           ",
    ],
    MacPose.KO: [
        "                               ",
        "     _______                   ",
        "    (x x) Z z z .              ",
    ],
}


class OpponentView(Widget):
    """Renders the opponent ASCII pose."""

    DEFAULT_CSS = "OpponentView { height: 13; }"

    def __init__(self) -> None:
        super().__init__()
        self._engine: Engine | None = None
        # Pre-build style cache
        self._style_cache: dict[str, Style] = {
            c: Style.parse(c) for c in set(POSE_COLOR.values())
        }

    def set_engine(self, engine: Engine) -> None:
        self._engine = engine

    def render_line(self, y: int) -> Strip:
        if self._engine is None:
            return Strip([Segment("", Style.null())])
        o = self._engine.opponent
        pose = o.pose
        art = OPP_POSES.get(pose, OPP_POSES[Pose.IDLE])
        if y >= len(art):
            return Strip([Segment("", Style.null())])
        line = art[y]
        color = POSE_COLOR.get(pose, "white")
        style = self._style_cache.get(color, Style.null())
        return Strip([Segment(line, style)])


class MacView(Widget):
    """Renders Mac at bottom of screen (silhouette)."""

    DEFAULT_CSS = "MacView { height: 3; }"

    def __init__(self) -> None:
        super().__init__()
        self._engine: Engine | None = None
        self._style = Style.parse("bright_blue")
        self._hurt = Style.parse("bright_red")
        self._star = Style.parse("bright_yellow")

    def set_engine(self, engine: Engine) -> None:
        self._engine = engine

    def render_line(self, y: int) -> Strip:
        if self._engine is None:
            return Strip([Segment("", Style.null())])
        m = self._engine.mac
        art = MAC_POSES.get(m.pose, MAC_POSES[MacPose.IDLE])
        if y >= len(art):
            return Strip([Segment("", Style.null())])
        style = self._hurt if m.pose == MacPose.HURT else (
            self._star if m.pose == MacPose.UPPERCUT else self._style
        )
        return Strip([Segment(art[y], style)])


class HUD(Static):
    """Health bars, score, stars, round, clock."""

    DEFAULT_CSS = "HUD { height: 5; }"

    def __init__(self) -> None:
        super().__init__("", id="hud")
        self._engine: Engine | None = None

    def set_engine(self, engine: Engine) -> None:
        self._engine = engine

    def refresh_panel(self) -> None:
        if self._engine is None:
            return
        e = self._engine
        opp = e.opponent
        m = e.mac

        def bar(cur: int, mx: int, width: int = 24, ch: str = "█") -> str:
            pct = cur / mx if mx else 0
            filled = int(pct * width)
            return ch * filled + "·" * (width - filled)

        stars = "★" * m.stars + "☆" * (3 - m.stars)
        text = (
            f"Opp: {opp.name:<20} HP [{bar(opp.hp, opp.max_hp)}] {opp.hp}/{opp.max_hp}\n"
            f"Mac: {'':<20} HP [{bar(m.hp, m.max_hp)}] {m.hp}/{m.max_hp}\n"
            f"Stamina [{bar(m.stamina, 100, 16, '▓')}]   Stars {stars}   Score {m.score}\n"
            f"Round {e.round}/3   Clock {e.clock_seconds():02d}s   "
            f"{e.last_event}"
        )
        self.update(text)


class HelpScreen(ModalScreen[None]):
    BINDINGS: ClassVar = [Binding("escape,question_mark,h", "close", "close")]

    def compose(self) -> ComposeResult:
        yield Static(
            "ironfist-tui — controls\n\n"
            "  ← →   dodge\n"
            "  ↓     duck (dodge uppercut)\n"
            "  z     left jab\n"
            "  x     right jab\n"
            "  s     uppercut (spends a ★)\n"
            "  space block\n"
            "  p     pause\n"
            "  r     reset\n"
            "  q     quit\n\n"
            "Watch the opponent's tell — a yellow wind-up\n"
            "means an attack is coming. Dodge opposite to\n"
            "the punch arm, or duck for an uppercut.\n\n"
            "  press any key or ESC to close",
            id="help_body",
        )

    def on_key(self, event) -> None:  # type: ignore[no-untyped-def]
        event.stop()
        event.prevent_default()
        self.dismiss(None)

    def action_close(self) -> None:
        self.dismiss(None)


class PauseScreen(ModalScreen[None]):
    BINDINGS: ClassVar = [Binding("escape,p", "close", "close")]

    def compose(self) -> ComposeResult:
        yield Static("\n   === PAUSED ===\n\n   press P or ESC to resume\n", id="pause_body")

    def on_key(self, event) -> None:  # type: ignore[no-untyped-def]
        event.stop()
        event.prevent_default()
        self.dismiss(None)

    def action_close(self) -> None:
        self.dismiss(None)


class GameOverScreen(ModalScreen[str]):
    BINDINGS: ClassVar = [
        Binding("r", "choose('rematch')", "rematch"),
        Binding("q,escape", "choose('quit')", "quit"),
    ]

    def __init__(self, message: str) -> None:
        super().__init__()
        self.message = message

    def compose(self) -> ComposeResult:
        yield Static(
            f"\n  {self.message}\n\n  [R] rematch    [Q] quit\n",
            id="gameover_body",
        )

    def on_key(self, event) -> None:  # type: ignore[no-untyped-def]
        k = event.key
        if k in ("r", "q", "escape"):
            event.stop()
            event.prevent_default()
            self.dismiss("rematch" if k == "r" else "quit")

    def action_choose(self, choice: str) -> None:
        self.dismiss(choice)


class IronfistApp(App[None]):
    CSS = """
    Screen { background: black; }
    #title { height: 1; color: yellow; }
    HUD { color: white; background: rgb(20,20,30); }
    OpponentView { content-align: center middle; }
    MacView { content-align: center middle; }
    """

    BINDINGS: ClassVar = [
        Binding("left", "dodge_left", "dodge L", priority=True),
        Binding("right", "dodge_right", "dodge R", priority=True),
        Binding("down", "duck", "duck", priority=True),
        Binding("up", "duck", "duck", priority=True),
        Binding("z", "jab_left", "L jab", priority=True),
        Binding("x", "jab_right", "R jab", priority=True),
        Binding("s", "uppercut", "uppercut", priority=True),
        Binding("space", "block", "block", priority=True),
        Binding("p", "pause", "pause"),
        Binding("r", "reset", "reset"),
        Binding("question_mark", "help", "help"),
        Binding("h", "help", "help"),
        Binding("q", "quit", "quit"),
    ]

    def __init__(self, seed: int = 0, paused: bool = False) -> None:
        super().__init__()
        self.engine = Engine(seed=seed)
        self.opp_view = OpponentView()
        self.mac_view = MacView()
        self.hud = HUD()
        self._paused = paused
        self._game_over_shown = False

    def compose(self) -> ComposeResult:
        yield Static("  IRONFIST-TUI — press ? for help", id="title")
        yield self.opp_view
        yield self.hud
        yield self.mac_view

    def on_mount(self) -> None:
        self.opp_view.set_engine(self.engine)
        self.mac_view.set_engine(self.engine)
        self.hud.set_engine(self.engine)
        self.hud.refresh_panel()
        self.set_interval(1.0 / 20, self._frame)

    # ---- helpers ----
    def _modal_open(self) -> bool:
        return len(self.screen_stack) > 1

    def _frame(self) -> None:
        if self._paused or self._modal_open():
            return
        self.engine.tick()
        self.opp_view.refresh()
        self.mac_view.refresh()
        self.hud.refresh_panel()
        if self.engine.phase in (Phase.KO, Phase.MAC_KO, Phase.DECISION):
            self._handle_phase_change()

    def _handle_phase_change(self) -> None:
        if self._game_over_shown:
            return
        if self.engine.phase == Phase.KO:
            if self.engine.opp_idx + 1 < len(self.engine.opponents):
                # advance to next opponent automatically after brief delay
                self.engine.next_opponent()
                return
            msg = "KO! You are the Ironfist champion!"
        elif self.engine.phase == Phase.MAC_KO:
            msg = f"Mac was knocked out by {self.engine.opponent.name}."
        else:
            msg = "You lost the decision."
        self._game_over_shown = True
        self.push_screen(GameOverScreen(msg), self._on_game_over)

    def _on_game_over(self, choice: str | None) -> None:
        self._game_over_shown = False
        if choice == "rematch":
            self.reset_game()
        else:
            self.exit()

    # ---- actions (all guarded) ----
    def action_dodge_left(self) -> None:
        if self._modal_open() or self._paused:
            return
        self.engine.dodge_left()

    def action_dodge_right(self) -> None:
        if self._modal_open() or self._paused:
            return
        self.engine.dodge_right()

    def action_duck(self) -> None:
        if self._modal_open() or self._paused:
            return
        self.engine.duck()

    def action_jab_left(self) -> None:
        if self._modal_open() or self._paused:
            return
        self.engine.jab(left=True)

    def action_jab_right(self) -> None:
        if self._modal_open() or self._paused:
            return
        self.engine.jab(left=False)

    def action_uppercut(self) -> None:
        if self._modal_open() or self._paused:
            return
        self.engine.uppercut()

    def action_block(self) -> None:
        if self._modal_open() or self._paused:
            return
        self.engine.block()

    def action_pause(self) -> None:
        if self._modal_open():
            return
        self.push_screen(PauseScreen())

    def action_help(self) -> None:
        if self._modal_open():
            return
        self.push_screen(HelpScreen())

    def action_reset(self) -> None:
        if self._modal_open():
            return
        self.reset_game()

    # ---- RL hooks ----
    def game_state_vector(self) -> np.ndarray:
        e = self.engine
        return np.array(
            [
                e.mac.hp,
                e.opponent.hp,
                float(e.opp_idx),
                float(list(Pose).index(e.opponent.pose)),
                e.mac.stamina,
                e.mac.stars,
                e.round,
                e.clock_seconds(),
                float(e.mac.last_hit_frame),
            ],
            dtype=np.float32,
        )

    def game_reward(self) -> float:
        e = self.engine
        # Simple: current hp diff ratio + stars + phase bonus
        reward = (e.mac.hp / e.mac.max_hp) - (e.opponent.hp / e.opponent.max_hp)
        reward += 0.1 * e.mac.stars
        if e.phase == Phase.KO:
            reward += 10.0
        elif e.phase == Phase.MAC_KO:
            reward -= 10.0
        return float(reward)

    def is_terminal(self) -> bool:
        return self.engine.is_terminal()

    def reset_game(self) -> None:
        self.engine.reset()
        self._game_over_shown = False
        self._paused = False
        self.hud.refresh_panel()
        self.opp_view.refresh()
        self.mac_view.refresh()


def main() -> None:
    IronfistApp().run()


if __name__ == "__main__":
    main()
