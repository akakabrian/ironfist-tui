# Decisions

- Clean-room reimplementation (path 4 in SKILL.md). No Nintendo assets.
- Trademark-safe name: `ironfist-tui`.
- Fighters as `@dataclass(eq=False)` per entity-identity gotcha.
- Engine is pure Python (`engine.py`). No Textual imports there.
- `OpponentView.render_line` (NOT `_render_*`) per Textual internals gotcha.
- Modal dismiss always calls `event.stop()` + `event.prevent_default()`.
- App-level priority bindings guarded by `_modal_open()`.
- `Style.null()` in any Segment construction (monochrome-filter gotcha).
- RL hooks (`game_state_vector`, `game_reward`, `is_terminal`, `reset_game`)
  exposed on the App so the tui-rl harness can drive it.

## Perf baseline

See `tests/perf.py`; target <0.5 ms/render_line, <5 ms/frame.
