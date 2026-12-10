"""Original shared training arena. Fixed-step, deterministic, no browser or assets."""
from dataclasses import dataclass
import random

GROUND = 140
FRAMES = 3
DT = FRAMES / 60
ACTIONS = ("correr", "saltar", "agacharse")

@dataclass
class Obstacle:
    x: float
    width: float
    height: float
    y: float
    kind: str

@dataclass
class Agent:
    gid: int
    y: float = 93
    vy: float = 0
    duck: bool = False
    alive: bool = True
    distance: float = 0
    cause: str = ""
    action: int = 0

    @property
    def height(self):
        return 21 if self.duck else 47

    @property
    def width(self):
        return 47 if self.duck else 33

    @property
    def top(self):
        return self.y + 47 - self.height

class Arena:
    def __init__(self, ids, seed):
        self.rng = random.Random(seed)
        self.agents = {gid: Agent(gid) for gid in ids}
        self.obstacles = []
        self.distance = 0.0
        self.speed = 6.0
        self.frames = 0
        self.next_x = 620.0
        self._fill()

    def _fill(self):
        while self.next_x < self.distance + 1100:
            # Geometry is independent of the Chromium game.
            if self.next_x > 2300 and self.rng.random() < .34:
                y = self.rng.choice((108, 79, 45))
                w, h, kind = self.rng.randint(32, 46), 24, "flyer"
            else:
                w, h = self.rng.randint(19, 55), self.rng.randint(28, 47)
                y, kind = GROUND - h, "rock"
            self.obstacles.append(Obstacle(self.next_x, w, h, y, kind))
            self.next_x += w + self.rng.randint(320, 530) + max(0, self.speed-6)*32

    def state(self, a):
        o = next((o for o in self.obstacles if o.x+o.width >= self.distance), None)
        return dict(speed=self.speed, distance=a.distance, score=a.distance*.025,
                    crashed=not a.alive, jumping=a.y < 93,
                    dino_y=a.y, vertical_speed=a.vy,
                    obstacle_distance=None if o is None else o.x-self.distance,
                    obstacle_width=0 if o is None else o.width,
                    obstacle_height=0 if o is None else o.height,
                    obstacle_y=0 if o is None else o.y,
                    obstacle_type=None if o is None else o.kind)

    def step(self, actions):
        for gid, a in self.agents.items():
            if not a.alive:
                continue
            a.action = actions[gid]
            a.duck = a.action == 2 and a.y >= 93
            if a.action == 1 and a.y >= 93:
                a.vy = -12.0
        for _ in range(FRAMES):
            self.distance += self.speed
            self.frames += 1
            self.speed = min(13, self.speed + .002)
            self._fill()
            self.obstacles = [o for o in self.obstacles if o.x+o.width >= self.distance-60]
            near = [o for o in self.obstacles if o.x-self.distance < 48 and o.x+o.width-self.distance > 0]
            for a in self.agents.values():
                if not a.alive:
                    continue
                if a.y < 93 or a.vy < 0:
                    a.y += a.vy
                    a.vy += .68
                    if a.y >= 93:
                        a.y, a.vy = 93, 0
                a.distance = self.distance
                for o in near:
                    x = o.x-self.distance
                    if x < a.width-4 and x+o.width > 4 and o.y < a.top+a.height-3 and o.y+o.height > a.top+3:
                        a.alive = False
                        a.cause = o.kind
                        break

    def alive(self):
        return sum(a.alive for a in self.agents.values())

    def snapshot(self):
        return dict(distance=self.distance, speed=self.speed, score=int(self.distance*.025),
                    alive=self.alive(), total=len(self.agents),
                    obstacles=[dict(x=o.x-self.distance, y=o.y, w=o.width, h=o.height, kind=o.kind)
                               for o in self.obstacles if o.x-self.distance < 1000],
                    agents=[dict(id=a.gid, y=a.top, h=a.height, w=a.width, alive=a.alive,
                                 action=a.action, score=int(a.distance*.025)) for a in self.agents.values()])
