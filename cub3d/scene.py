"""Модель сцены: карта клеток, игрок, камера и движение со столкновениями."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

Color = tuple[int, int, int]

FOV_DEG: float = 66.0
PLANE_LENGTH: float = math.tan(math.radians(FOV_DEG / 2.0))
DEFAULT_MOVE_SPEED: float = 3.0
DEFAULT_ROT_SPEED: float = 2.2
COLLISION_MARGIN: float = 0.2

START_DIRECTIONS: dict[str, tuple[tuple[float, float], tuple[float, float]]] = {
    "N": ((0.0, -1.0), (PLANE_LENGTH, 0.0)),
    "S": ((0.0, 1.0), (-PLANE_LENGTH, 0.0)),
    "E": ((1.0, 0.0), (0.0, PLANE_LENGTH)),
    "W": ((-1.0, 0.0), (0.0, -PLANE_LENGTH)),
}


@dataclass(frozen=True, slots=True)
class Map:
    """Прямоугольная сетка клеток карты (дополненная пробелами справа)."""

    grid: tuple[str, ...]
    width: int
    height: int

    def in_bounds(self, x: int, y: int) -> bool:
        """Проверяет, попадают ли целочисленные координаты в пределы карты."""
        return 0 <= x < self.width and 0 <= y < self.height

    def cell_at(self, x: int, y: int) -> str:
        """Возвращает символ клетки (x, y) или пробел, если координаты вне карты."""
        if not self.in_bounds(x, y):
            return " "
        return self.grid[y][x]

    def is_walkable(self, x: int, y: int) -> bool:
        """Возвращает True, если по клетке (x, y) может перемещаться игрок."""
        return self.cell_at(x, y) == "0"

    def is_blocking(self, x: int, y: int) -> bool:
        """Возвращает True, если клетка (x, y) непроходима для луча (стена или пустота)."""
        return self.cell_at(x, y) != "0"


@dataclass(slots=True)
class Player:
    """Состояние игрока: позиция, единичный вектор взгляда и плоскость камеры."""

    x: float
    y: float
    dir_x: float
    dir_y: float
    plane_x: float
    plane_y: float

    @classmethod
    def from_spawn(cls, col: int, row: int, facing: str) -> Player:
        """Создаёт игрока в центре клетки (col, row) с заданным направлением (N/S/E/W)."""
        if facing not in START_DIRECTIONS:
            raise ValueError(f"Неизвестное направление игрока: {facing!r}")
        (dx, dy), (px, py) = START_DIRECTIONS[facing]
        return cls(
            x=col + 0.5,
            y=row + 0.5,
            dir_x=dx,
            dir_y=dy,
            plane_x=px,
            plane_y=py,
        )

    def rotate(self, angle: float) -> None:
        """Поворачивает вектор взгляда и плоскость камеры на угол angle (рад, > 0 — вправо)."""
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)

        old_dir_x = self.dir_x
        self.dir_x = old_dir_x * cos_a - self.dir_y * sin_a
        self.dir_y = old_dir_x * sin_a + self.dir_y * cos_a

        old_plane_x = self.plane_x
        self.plane_x = old_plane_x * cos_a - self.plane_y * sin_a
        self.plane_y = old_plane_x * sin_a + self.plane_y * cos_a

    def move(
        self,
        game_map: Map,
        forward: float,
        strafe: float,
        dt: float,
        speed: float = DEFAULT_MOVE_SPEED,
        margin: float = COLLISION_MARGIN,
    ) -> None:
        """Сдвигает игрока с проверкой столкновений раздельно по осям X и Y."""
        if dt <= 0.0 or (forward == 0.0 and strafe == 0.0):
            return

        right_x = -self.dir_y
        right_y = self.dir_x

        vx = self.dir_x * forward + right_x * strafe
        vy = self.dir_y * forward + right_y * strafe
        length = math.hypot(vx, vy)
        if length > 1.0:
            vx /= length
            vy /= length

        dx = vx * speed * dt
        dy = vy * speed * dt

        # Разбиваем слишком крупный шаг, чтобы при лаге нельзя было перескочить стену
        max_step = max(margin, 0.05)
        steps = max(1, int(math.ceil(max(abs(dx), abs(dy)) / max_step)))
        step_x = dx / steps
        step_y = dy / steps

        for _ in range(steps):
            new_x = self.x + step_x
            if _can_stand(game_map, new_x, self.y, margin):
                self.x = new_x

            new_y = self.y + step_y
            if _can_stand(game_map, self.x, new_y, margin):
                self.y = new_y


def _can_stand(game_map: Map, x: float, y: float, margin: float) -> bool:
    """Проверяет, что квадрат игрока с полушириной margin целиком в проходимых клетках."""
    return (
        game_map.is_walkable(math.floor(x - margin), math.floor(y - margin))
        and game_map.is_walkable(math.floor(x + margin), math.floor(y - margin))
        and game_map.is_walkable(math.floor(x - margin), math.floor(y + margin))
        and game_map.is_walkable(math.floor(x + margin), math.floor(y + margin))
    )


@dataclass(slots=True)
class Scene:
    """Полное описание загруженной сцены cub3D."""

    game_map: Map
    player: Player
    textures: dict[str, Path]
    floor_color: Color
    ceiling_color: Color
