"""Pilot scenarios for ironfist-tui. Run with: pytest tests/qa.py -x"""
from __future__ import annotations

import asyncio
import dataclasses
from pathlib import Path

import pytest

from ironfist_tui.app import GameOverScreen, HelpScreen, IronfistApp, PauseScreen
from ironfist_tui.engine import Engine, MacPose, Phase, Pose

OUT = Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)


# ======= Pure-engine scenarios (fast, no pilot) =======

def test_dataclass_eq_false() -> None:
    from ironfist_tui.engine import Mac, Opponent

    for cls in (Mac, Opponent):
        params = getattr(cls, "__dataclass_params__", None)
        assert params is not None, f"{cls} not a dataclass"
        assert params.eq is False, f"{cls} must use @dataclass(eq=False)"


def test_engine_boots() -> None:
    e = Engine(seed=0)
    assert e.phase == Phase.FIGHTING
    assert e.mac.hp == 100
    assert e.opponent.hp == e.opponent.max_hp


def test_engine_roster_has_three_plus() -> None:
    e = Engine(seed=0)
    assert len(e.opponents) >= 3


def test_dodge_left_sets_pose() -> None:
    e = Engine(seed=0)
    e.dodge_left()
    assert e.mac.pose == MacPose.DODGE_LEFT


def test_dodge_right_sets_pose() -> None:
    e = Engine(seed=0)
    e.dodge_right()
    assert e.mac.pose == MacPose.DODGE_RIGHT


def test_duck_sets_pose() -> None:
    e = Engine(seed=0)
    e.duck()
    assert e.mac.pose == MacPose.DUCK


def test_block_sets_pose() -> None:
    e = Engine(seed=0)
    e.block()
    assert e.mac.pose == MacPose.BLOCK


def test_jab_damages_opponent() -> None:
    e = Engine(seed=0)
    hp0 = e.opponent.hp
    e.jab(left=True)
    assert e.opponent.hp < hp0


def test_jab_costs_stamina() -> None:
    e = Engine(seed=0)
    s0 = e.mac.stamina
    e.jab(left=True)
    assert e.mac.stamina < s0


def test_stamina_depletes_with_jabs() -> None:
    e = Engine(seed=0)
    for _ in range(30):
        e.jab(left=True)
        # reset pose to allow another
        e.mac.pose = MacPose.IDLE
        e.mac.pose_timer = 0
    assert e.mac.stamina >= 0


def test_stamina_regens_when_idle() -> None:
    e = Engine(seed=0)
    e.mac.stamina = 50
    for _ in range(40):
        e.tick()
    assert e.mac.stamina > 50


def test_uppercut_needs_star() -> None:
    e = Engine(seed=0)
    e.mac.stars = 0
    hp0 = e.opponent.hp
    e.uppercut()
    assert e.opponent.hp == hp0
    assert "star" in e.last_event.lower()


def test_uppercut_spends_star_and_hits() -> None:
    e = Engine(seed=0)
    e.mac.stars = 2
    hp0 = e.opponent.hp
    e.uppercut()
    assert e.mac.stars == 1
    assert e.opponent.hp < hp0


def test_counter_jab_gains_star() -> None:
    e = Engine(seed=0)
    e.opponent.pose = Pose.TELEGRAPH_LEFT
    e.opponent.pose_timer = 10
    s0 = e.mac.stars
    e.jab(left=True)
    assert e.mac.stars >= s0 + 1


def test_dodge_opposite_avoids_hit() -> None:
    e = Engine(seed=0)
    e.mac.pose = MacPose.DODGE_RIGHT  # dodge opponent's left punch
    e.mac.pose_timer = 10
    hp0 = e.mac.hp
    e._resolve_opponent_attack(Pose.PUNCHING_LEFT)
    assert e.mac.hp == hp0
    assert e.last_event == "Dodge!"


def test_block_reduces_damage() -> None:
    e = Engine(seed=0)
    e.mac.pose = MacPose.BLOCK
    e.mac.pose_timer = 10
    hp0 = e.mac.hp
    e._resolve_opponent_attack(Pose.PUNCHING_LEFT)
    loss_blocked = hp0 - e.mac.hp
    # Now no block
    e2 = Engine(seed=0)
    e2.mac.pose = MacPose.IDLE
    hp0b = e2.mac.hp
    e2._resolve_opponent_attack(Pose.PUNCHING_LEFT)
    loss_unblocked = hp0b - e2.mac.hp
    assert loss_blocked < loss_unblocked


def test_opponent_ko_advances_phase() -> None:
    e = Engine(seed=0)
    e.opponent.hp = 1
    e.mac.stars = 3
    e.uppercut()
    assert e.phase == Phase.KO
    assert e.opponent.pose == Pose.KO


def test_mac_ko_sets_phase() -> None:
    e = Engine(seed=0)
    e.mac.hp = 1
    e._resolve_opponent_attack(Pose.PUNCHING_UPPER)
    assert e.phase == Phase.MAC_KO


def test_round_timer_advances_round() -> None:
    from ironfist_tui.engine import ROUND_FRAMES
    e = Engine(seed=0)
    e.round_frame = ROUND_FRAMES
    e._end_round()
    assert e.round == 2


def test_decision_after_three_rounds() -> None:
    e = Engine(seed=0)
    e.round = 3
    e.mac.hp = 5
    e.opponent.hp = 100
    e._end_round()
    assert e.phase == Phase.DECISION


def test_next_opponent_works() -> None:
    e = Engine(seed=0)
    assert e.opp_idx == 0
    ok = e.next_opponent()
    assert ok
    assert e.opp_idx == 1
    assert e.opponent.hp == e.opponent.max_hp


def test_reset_game_from_engine() -> None:
    e = Engine(seed=0)
    e.mac.hp = 5
    e.opp_idx = 2
    e.reset()
    assert e.opp_idx == 0
    assert e.mac.hp == 100


def test_is_terminal_false_fighting() -> None:
    e = Engine(seed=0)
    assert not e.is_terminal()


def test_is_terminal_true_on_mac_ko() -> None:
    e = Engine(seed=0)
    e.phase = Phase.MAC_KO
    assert e.is_terminal()


# ======= Pilot scenarios =======

@pytest.mark.asyncio
async def test_pilot_mount() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        assert app.engine is not None
        assert app.hud is not None


@pytest.mark.asyncio
async def test_pilot_dodge_keys() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        await pilot.press("left")
        assert app.engine.mac.pose == MacPose.DODGE_LEFT


@pytest.mark.asyncio
async def test_pilot_jab_key() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        hp0 = app.engine.opponent.hp
        await pilot.press("z")
        assert app.engine.opponent.hp < hp0


@pytest.mark.asyncio
async def test_pilot_block_key() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        await pilot.press("space")
        assert app.engine.mac.pose == MacPose.BLOCK


@pytest.mark.asyncio
async def test_pilot_pause_modal() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        await pilot.press("p")
        await pilot.pause()
        assert any(isinstance(s, PauseScreen) for s in app.screen_stack)
        await pilot.press("escape")
        await pilot.pause()
        assert not any(isinstance(s, PauseScreen) for s in app.screen_stack)


@pytest.mark.asyncio
async def test_pilot_help_modal() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        await pilot.press("h")
        await pilot.pause()
        assert any(isinstance(s, HelpScreen) for s in app.screen_stack)
        await pilot.press("escape")
        await pilot.pause()


@pytest.mark.asyncio
async def test_pilot_reset_key() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        app.engine.mac.hp = 10
        await pilot.press("r")
        await pilot.pause()
        assert app.engine.mac.hp == 100


@pytest.mark.asyncio
async def test_pilot_state_vector() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        v = app.game_state_vector()
        assert v.shape == (9,)


@pytest.mark.asyncio
async def test_pilot_reward_and_terminal() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        assert isinstance(app.game_reward(), float)
        assert app.is_terminal() is False


@pytest.mark.asyncio
async def test_pilot_all_opponents_reachable() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        for i in range(len(app.engine.opponents)):
            app.engine.opp_idx = i
            app.engine._reset_opponent()
            assert app.engine.opponent is app.engine.opponents[i]


@pytest.mark.asyncio
async def test_pilot_uppercut_with_star() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        app.engine.mac.stars = 2
        hp0 = app.engine.opponent.hp
        await pilot.press("s")
        assert app.engine.opponent.hp < hp0
        assert app.engine.mac.stars == 1


@pytest.mark.asyncio
async def test_pilot_render_line_no_crash() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        for y in range(13):
            strip = app.opp_view.render_line(y)
            assert strip is not None


@pytest.mark.asyncio
async def test_pilot_mac_render_line_no_crash() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        for y in range(3):
            strip = app.mac_view.render_line(y)
            assert strip is not None


@pytest.mark.asyncio
async def test_pilot_hud_refresh() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()
        app.hud.refresh_panel()  # no crash


if __name__ == "__main__":
    import sys
    sys.exit(pytest.main([__file__, "-x", "-v"]))
