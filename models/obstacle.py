"""
models/obstacle.py — Obstacle / Target Entity
===============================================

Represents any object on the road that may (or may not) be a genuine
collision threat.  Each obstacle has a *physical type* that determines
whether the radar and LiDAR can detect it:

    Physical targets  → "vehicle", "pedestrian"   (radar + LiDAR respond)
    Non-physical      → "shadow", "road_paint",   (only camera is fooled)
                         "speed_breaker", "bridge"
"""


class Obstacle:
    """
    A target entity in the simulation world.

    Attributes
    ----------
    x, y          : position in world frame          [m]
    vx, vy        : velocity components              [m/s]
    obstacle_type : string label controlling sensor detectability
    """

    # Types that radar and LiDAR can physically reflect off
    PHYSICAL_TYPES = {"vehicle", "pedestrian"}

    def __init__(
        self,
        x: float = 100.0,
        y: float = 0.0,
        vx: float = 0.0,
        vy: float = 0.0,
        obstacle_type: str = "vehicle",
    ):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.obstacle_type = obstacle_type

    @property
    def is_physical(self) -> bool:
        """Can range-finding sensors (radar/LiDAR) detect this target?"""
        return self.obstacle_type in self.PHYSICAL_TYPES

    def update(self, dt: float):
        """Advance position by one time-step."""
        self.x += self.vx * dt
        self.y += self.vy * dt
