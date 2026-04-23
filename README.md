# ironfist-tui

A clean-room terminal boxing game. First-person, telegraphed opponent
attacks, dodge/block/jab/uppercut, stars for well-timed counters.

Inspired by Mike Tyson's Punch-Out!! (1987, Nintendo). Trademarks belong
to their respective owners. Unaffiliated fan project.

## Install

```
pip install -e .
ironfist
```

## Controls

- left / right arrows — dodge left/right
- up / down arrows — lean up / duck
- z — left jab
- x — right jab
- s — uppercut (spends a star)
- space — block
- p — pause
- ? — help
- q — quit

## Opponents

- Clay Reynolds (glass jaw, slow)
- Doc Bricklayer (mid tier, body-blow heavy)
- Ironblade Kowalski (fast, relentless)

## Project layout

```
ironfist_tui/
  engine.py   pure-Python combat state
  app.py      Textual UI
tests/
  qa.py       pilot scenarios
  perf.py     benchmarks
```
