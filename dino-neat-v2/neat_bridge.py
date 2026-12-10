"""Adaptador del juego existente; no contiene el motor del juego."""
from playwright.sync_api import Error, sync_playwright

STATE_JS = """() => {
    const g = window.__dinoRunner;
    const d = g.tRex;
    const o = g.horizon.obstacles.find(
        x => x.xPos + (x.width ?? x.typeConfig.width) >= d.xPos
    );
    return {
        speed: g.currentSpeed,
        distance: g.distanceRan,
        score: g.distanceMeter.getActualDistance(Math.ceil(g.distanceRan)),
        crashed: Boolean(g.crashed),
        jumping: Boolean(d.jumping),
        dino_y: d.yPos,
        vertical_speed: d.jumpVelocity ?? 0,
        obstacle_distance: o ? o.xPos - d.xPos : null,
        obstacle_width: o ? (o.width ?? o.typeConfig.width) : 0,
        obstacle_height: o ? o.typeConfig.height : 0,
        obstacle_y: o ? o.yPos : 0,
        obstacle_type: o ? o.typeConfig.type : null
    };
}"""

class DinoEnvironment:
    def __init__(self, url="http://localhost:1234", visible=False, fast=False):
        self.url = url
        self.fast = fast
        self._paused = False
        self.p = sync_playwright().start()
        try:
            self.browser = self.p.chromium.launch(headless=not visible)
            self.page = self.browser.new_page(viewport={"width": 1000, "height": 650})
            if fast:
                self.page.clock.install()
        except BaseException:
            self.p.stop()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *args):
        try:
            self.browser.close()
        finally:
            self.p.stop()

    def reset(self):
        if self._paused:
            self.page.clock.resume()
            self._paused = False
        self.page.goto(self.url, wait_until="domcontentloaded", timeout=15000)
        self.page.wait_for_function(
            "() => window.__dinoRunner?.tRex && window.__dinoRunner?.horizon"
            " && window.__dinoRunner?.distanceMeter", timeout=15000
        )
        if self.fast:
            # Pause before starting the run; keep the 50 ms decision interval.
            for margin in (2, 5, 10):
                target = self.page.evaluate("Date.now()") / 1000 + margin
                try:
                    self.page.clock.pause_at(target)
                    break
                except Error as exc:
                    if "Cannot fast-forward to the past" not in str(exc) or margin == 10:
                        raise
                    print("Reintentando pausa del reloj virtual...", flush=True)
            self._paused = True
            self.page.keyboard.press("Space")
            for _ in range(200):
                self.page.clock.run_for(50)
                state = self.state()
                if state["distance"] > 0 or state["crashed"]:
                    return state
            raise RuntimeError("El juego no arranca con reloj virtual; prueba sin --fast.")
        self.page.keyboard.press("Space")
        self.page.wait_for_function(
            "() => window.__dinoRunner.distanceRan > 0 || window.__dinoRunner.crashed",
            timeout=10000,
        )
        return self.state()

    def state(self):
        return self.page.evaluate(STATE_JS)

    def step(self, action):
        if action == 1:
            self.page.evaluate("""() => {
                const g = window.__dinoRunner;
                if (!g.crashed && !g.tRex.jumping && !g.tRex.ducking) {
                    g.tRex.startJump(g.currentSpeed);
                }
            }""")
        if self.fast:
            self.page.clock.run_for(50)
        else:
            self.page.wait_for_timeout(50)
        return self.state()
