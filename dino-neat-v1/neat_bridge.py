"""Adaptador del juego existente; no contiene el motor del juego."""
from playwright.sync_api import sync_playwright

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
    def __init__(self, url="http://localhost:1234", visible=False):
        self.url = url
        self.p = sync_playwright().start()
        try:
            self.browser = self.p.chromium.launch(headless=not visible)
            self.page = self.browser.new_page(viewport={"width": 1000, "height": 650})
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
        self.page.goto(self.url, wait_until="domcontentloaded", timeout=15000)
        self.page.wait_for_function(
            "() => window.__dinoRunner?.tRex && window.__dinoRunner?.horizon"
            " && window.__dinoRunner?.distanceMeter", timeout=15000
        )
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
        self.page.wait_for_timeout(50)
        return self.state()
