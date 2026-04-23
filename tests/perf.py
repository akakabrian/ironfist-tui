"""Perf benchmarks. Target: render_line <0.5 ms, full frame <5 ms."""
from __future__ import annotations

import asyncio
import time

from ironfist_tui.app import IronfistApp


async def _bench() -> None:
    app = IronfistApp(seed=0)
    async with app.run_test(size=(100, 40)) as pilot:
        await pilot.pause()

        # render_line bench
        iters = 5000
        t0 = time.perf_counter()
        for _ in range(iters):
            app.opp_view.render_line(5)
        dt = (time.perf_counter() - t0) / iters * 1000
        print(f"OpponentView.render_line: {dt:.4f} ms  (target <0.5 ms)")
        rl_ms = dt

        t0 = time.perf_counter()
        for _ in range(iters):
            app.mac_view.render_line(1)
        dt = (time.perf_counter() - t0) / iters * 1000
        print(f"MacView.render_line:      {dt:.4f} ms  (target <0.5 ms)")

        # full frame (tick + all refreshes + render all lines)
        frame_iters = 500
        t0 = time.perf_counter()
        for _ in range(frame_iters):
            app.engine.tick()
            for y in range(13):
                app.opp_view.render_line(y)
            for y in range(3):
                app.mac_view.render_line(y)
            app.hud.refresh_panel()
        dt = (time.perf_counter() - t0) / frame_iters * 1000
        print(f"Full-frame compose:       {dt:.4f} ms  (target <5 ms)")
        frame_ms = dt

        assert rl_ms < 0.5, f"render_line too slow: {rl_ms}"
        assert frame_ms < 5.0, f"frame too slow: {frame_ms}"
        print("PERF OK")


if __name__ == "__main__":
    asyncio.run(_bench())
