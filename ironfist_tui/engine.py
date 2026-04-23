"""Pure-Python combat engine for ironfist-tui. No Textual imports."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Pose(Enum):
    IDLE = "idle"
    TELEGRAPH_LEFT = "telegraph_left"
    TELEGRAPH_RIGHT = "telegraph_right"
    TELEGRAPH_UPPER = "telegraph_upper"
    PUNCHING_LEFT = "punching_left"
    PUNCHING_RIGHT = "punching_right"
    PUNCHING_UPPER = "punching_upper"
    STUNNED = "stunned"
    KO = "ko"


class MacPose(Enum):
    IDLE = "idle"
    DODGE_LEFT = "dodge_left"
    DODGE_RIGHT = "dodge_right"
    DUCK = "duck"
    BLOCK = "block"
    JAB_LEFT = "jab_left"
    JAB_RIGHT = "jab_right"
    UPPERCUT = "uppercut"
    HURT = "hurt"
    KO = "ko"


class Phase(Enum):
    INTRO = "intro"
    FIGHTING = "fighting"
    ROUND_END = "round_end"
    KO = "ko"
    DECISION = "decision"
    MAC_KO = "mac_ko"


@dataclass(eq=False)
class Opponent:
    id: int
    name: str
    flavor: str
    max_hp: int
    telegraph_frames: int
    attack_cooldown: int
    attack_damage: int
    speed: float  # multiplier on cooldown (lower = faster)
    glass_jaw: float  # damage multiplier taken from player jabs
    hp: int = 0
    pose: Pose = Pose.IDLE
    pose_timer: int = 0
    cooldown: int = 60
    next_attack: Pose = Pose.TELEGRAPH_LEFT
    stagger: int = 0

    def __post_init__(self) -> None:
        if self.hp == 0:
            self.hp = self.max_hp


@dataclass(eq=False)
class Mac:
    max_hp: int = 100
    hp: int = 100
    stamina: int = 100
    stars: int = 0
    score: int = 0
    pose: MacPose = MacPose.IDLE
    pose_timer: int = 0
    last_hit_frame: int = -999


def roster() -> list[Opponent]:
    """Three opponents with distinct patterns, progressive difficulty."""
    return [
        Opponent(
            id=0,
            name="Clay Reynolds",
            flavor="Slow as molasses — glass jaw. Wait for the tell.",
            max_hp=60,
            telegraph_frames=30,
            attack_cooldown=90,
            attack_damage=6,
            speed=1.2,
            glass_jaw=1.5,
        ),
        Opponent(
            id=1,
            name="Doc Bricklayer",
            flavor="Trained in the bricklayer's yard. Watch the body blows.",
            max_hp=90,
            telegraph_frames=22,
            attack_cooldown=70,
            attack_damage=9,
            speed=1.0,
            glass_jaw=1.0,
        ),
        Opponent(
            id=2,
            name="Ironblade Kowalski",
            flavor="Relentless. Fast. Named for the fists he forged.",
            max_hp=140,
            telegraph_frames=14,
            attack_cooldown=48,
            attack_damage=12,
            speed=0.85,
            glass_jaw=0.8,
        ),
    ]


# Constants
FPS = 20
ROUND_SECONDS = 90
ROUND_FRAMES = FPS * ROUND_SECONDS
MAX_ROUNDS = 3

JAB_DAMAGE = 4
UPPERCUT_DAMAGE = 18
STAMINA_JAB_COST = 4
STAMINA_BLOCK_DRAIN = 1
BLOCK_DAMAGE_REDUCTION = 0.25
DODGE_FRAMES = 8
BLOCK_FRAMES = 10
JAB_FRAMES = 6
UPPERCUT_FRAMES = 12


class Engine:
    """Stateful combat engine; one instance per bout."""

    def __init__(self, seed: int = 0) -> None:
        self.rng = random.Random(seed)
        self.opponents = roster()
        self.opp_idx = 0
        self.mac = Mac()
        self.opponent: Opponent = self.opponents[0]
        self.round = 1
        self.round_frame = 0
        self.frame = 0
        self.phase = Phase.INTRO
        self.log: list[str] = []
        self.last_event: str = ""
        self._reset_opponent()

    # ---------- Lifecycle ----------
    def _reset_opponent(self) -> None:
        o = self.opponents[self.opp_idx]
        o.hp = o.max_hp
        o.pose = Pose.IDLE
        o.pose_timer = 0
        o.cooldown = int(o.attack_cooldown * o.speed)
        o.stagger = 0
        self.opponent = o
        self.mac.hp = self.mac.max_hp
        self.mac.stamina = 100
        self.mac.pose = MacPose.IDLE
        self.mac.pose_timer = 0
        self.round = 1
        self.round_frame = 0
        self.phase = Phase.FIGHTING

    def reset(self) -> None:
        self.mac = Mac()
        self.opp_idx = 0
        self.round = 1
        self.round_frame = 0
        self.frame = 0
        self.log.clear()
        self._reset_opponent()

    def next_opponent(self) -> bool:
        if self.opp_idx + 1 < len(self.opponents):
            self.opp_idx += 1
            self._reset_opponent()
            return True
        return False

    # ---------- Per-frame tick ----------
    def tick(self) -> None:
        if self.phase != Phase.FIGHTING:
            return
        self.frame += 1
        self.round_frame += 1

        # Mac pose timer
        if self.mac.pose_timer > 0:
            self.mac.pose_timer -= 1
            if self.mac.pose_timer == 0:
                self.mac.pose = MacPose.IDLE

        # Stamina regen
        if self.mac.pose == MacPose.IDLE and self.frame % 4 == 0:
            self.mac.stamina = min(100, self.mac.stamina + 1)

        # Opponent AI
        self._tick_opponent()

        # Round clock
        if self.round_frame >= ROUND_FRAMES:
            self._end_round()

    def _tick_opponent(self) -> None:
        o = self.opponent
        if o.stagger > 0:
            o.stagger -= 1
            o.pose = Pose.STUNNED
            return
        if o.pose_timer > 0:
            o.pose_timer -= 1
            return
        # Transition
        if o.pose in (Pose.IDLE, Pose.STUNNED):
            o.cooldown -= 1
            if o.cooldown <= 0:
                # choose telegraph
                choice = self.rng.choice(
                    [Pose.TELEGRAPH_LEFT, Pose.TELEGRAPH_RIGHT, Pose.TELEGRAPH_UPPER]
                )
                o.pose = choice
                o.pose_timer = o.telegraph_frames
                o.next_attack = choice
        elif o.pose in (Pose.TELEGRAPH_LEFT, Pose.TELEGRAPH_RIGHT, Pose.TELEGRAPH_UPPER):
            attack_pose = {
                Pose.TELEGRAPH_LEFT: Pose.PUNCHING_LEFT,
                Pose.TELEGRAPH_RIGHT: Pose.PUNCHING_RIGHT,
                Pose.TELEGRAPH_UPPER: Pose.PUNCHING_UPPER,
            }[o.pose]
            o.pose = attack_pose
            o.pose_timer = 4
            self._resolve_opponent_attack(attack_pose)
        elif o.pose in (Pose.PUNCHING_LEFT, Pose.PUNCHING_RIGHT, Pose.PUNCHING_UPPER):
            o.pose = Pose.IDLE
            o.cooldown = int(o.attack_cooldown * o.speed)

    def _resolve_opponent_attack(self, attack: Pose) -> None:
        mac = self.mac
        o = self.opponent
        # Determine hit or miss based on Mac's current defensive pose
        dodge_ok = False
        if attack == Pose.PUNCHING_LEFT and mac.pose == MacPose.DODGE_RIGHT:
            dodge_ok = True
        elif attack == Pose.PUNCHING_RIGHT and mac.pose == MacPose.DODGE_LEFT:
            dodge_ok = True
        elif attack == Pose.PUNCHING_UPPER and mac.pose == MacPose.DUCK:
            dodge_ok = True

        if dodge_ok:
            self.last_event = "Dodge!"
            mac.stars = min(3, mac.stars + 1)
            mac.score += 50
            return

        dmg = o.attack_damage
        if mac.pose == MacPose.BLOCK:
            dmg = max(1, int(dmg * BLOCK_DAMAGE_REDUCTION))
            mac.stamina = max(0, mac.stamina - STAMINA_BLOCK_DRAIN * 4)
            self.last_event = "Blocked."
        else:
            self.last_event = "Hit!"
            mac.pose = MacPose.HURT
            mac.pose_timer = 6

        mac.hp = max(0, mac.hp - dmg)
        mac.last_hit_frame = self.frame
        if mac.hp <= 0:
            self.phase = Phase.MAC_KO
            mac.pose = MacPose.KO

    # ---------- Player actions ----------
    def _can_act(self) -> bool:
        return (
            self.phase == Phase.FIGHTING
            and self.mac.pose
            not in (MacPose.JAB_LEFT, MacPose.JAB_RIGHT, MacPose.UPPERCUT, MacPose.HURT, MacPose.KO)
        )

    def dodge_left(self) -> None:
        if not self._can_act():
            return
        self.mac.pose = MacPose.DODGE_LEFT
        self.mac.pose_timer = DODGE_FRAMES

    def dodge_right(self) -> None:
        if not self._can_act():
            return
        self.mac.pose = MacPose.DODGE_RIGHT
        self.mac.pose_timer = DODGE_FRAMES

    def duck(self) -> None:
        if not self._can_act():
            return
        self.mac.pose = MacPose.DUCK
        self.mac.pose_timer = DODGE_FRAMES

    def block(self) -> None:
        if not self._can_act():
            return
        if self.mac.stamina < 2:
            return
        self.mac.pose = MacPose.BLOCK
        self.mac.pose_timer = BLOCK_FRAMES

    def jab(self, left: bool) -> None:
        if not self._can_act():
            return
        if self.mac.stamina < STAMINA_JAB_COST:
            self.last_event = "Too tired!"
            return
        self.mac.stamina -= STAMINA_JAB_COST
        self.mac.pose = MacPose.JAB_LEFT if left else MacPose.JAB_RIGHT
        self.mac.pose_timer = JAB_FRAMES
        self._resolve_player_jab(left)

    def uppercut(self) -> None:
        if not self._can_act():
            return
        if self.mac.stars < 1:
            self.last_event = "No stars!"
            return
        self.mac.stars -= 1
        self.mac.pose = MacPose.UPPERCUT
        self.mac.pose_timer = UPPERCUT_FRAMES
        self._resolve_player_uppercut()

    def _resolve_player_jab(self, left: bool) -> None:
        o = self.opponent
        # Counter bonus when jabbing during opponent telegraph
        counter = o.pose in (Pose.TELEGRAPH_LEFT, Pose.TELEGRAPH_RIGHT, Pose.TELEGRAPH_UPPER)
        dmg = int(JAB_DAMAGE * o.glass_jaw)
        if counter:
            dmg = int(dmg * 1.75)
            self.mac.stars = min(3, self.mac.stars + 1)
            self.mac.score += 100
            self.last_event = "Counter jab!"
        else:
            self.last_event = "Jab connects."
        o.hp = max(0, o.hp - dmg)
        self.mac.score += dmg * 5
        if o.pose in (Pose.TELEGRAPH_LEFT, Pose.TELEGRAPH_RIGHT, Pose.TELEGRAPH_UPPER):
            # cancel their attack
            o.pose = Pose.STUNNED
            o.stagger = 14
            o.cooldown = int(o.attack_cooldown * o.speed)
        if o.hp <= 0:
            self._handle_opponent_down()

    def _resolve_player_uppercut(self) -> None:
        o = self.opponent
        dmg = int(UPPERCUT_DAMAGE * o.glass_jaw)
        if o.pose in (Pose.TELEGRAPH_LEFT, Pose.TELEGRAPH_RIGHT, Pose.TELEGRAPH_UPPER):
            dmg = int(dmg * 1.5)
            self.last_event = "Uppercut COUNTER!"
        else:
            self.last_event = "Uppercut!"
        o.hp = max(0, o.hp - dmg)
        self.mac.score += dmg * 8
        o.pose = Pose.STUNNED
        o.stagger = 20
        o.cooldown = int(o.attack_cooldown * o.speed)
        if o.hp <= 0:
            self._handle_opponent_down()

    def _handle_opponent_down(self) -> None:
        self.opponent.pose = Pose.KO
        self.phase = Phase.KO
        self.mac.score += 500

    def _end_round(self) -> None:
        if self.round >= MAX_ROUNDS:
            # decision: whoever has higher hp %
            mac_pct = self.mac.hp / self.mac.max_hp
            opp_pct = self.opponent.hp / self.opponent.max_hp
            if mac_pct > opp_pct:
                self.phase = Phase.KO
                self.mac.score += 300
            else:
                self.phase = Phase.DECISION
        else:
            self.round += 1
            self.round_frame = 0
            # mid-round healing
            self.mac.hp = min(self.mac.max_hp, self.mac.hp + 15)
            self.opponent.hp = min(self.opponent.max_hp, self.opponent.hp + 10)
            self.mac.stamina = 100

    # ---------- Introspection ----------
    def clock_seconds(self) -> int:
        return max(0, ROUND_SECONDS - self.round_frame // FPS)

    def is_terminal(self) -> bool:
        return self.phase in (Phase.MAC_KO, Phase.DECISION) or (
            self.phase == Phase.KO and self.opp_idx == len(self.opponents) - 1
        )
