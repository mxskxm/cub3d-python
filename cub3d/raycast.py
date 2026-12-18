"""Алгоритм рейкастинга (DDA) и вычисление параметров столбца стены."""

from __future__ import annotations

import math
from dataclasses import dataclass

from cub3d.scene import Map, Player

MIN_DISTANCE: float = 1e-6


@dataclass(frozen=True, slots=True)
class RayHit:
    """Результат пересечения луча с ближайшей стеной."""

    distance: float
    side: int
    facing: str
    wall_x: float
    map_x: int
    map_y: int
    ray_dir_x: float
    ray_dir_y: float


def camera_x(column: int, screen_width: int) -> float:
    """Переводит номер столбца экрана (0..W-1) в координату на плоскости камеры [-1, 1)."""
    return 2.0 * column / screen_width - 1.0


def ray_direction(player: Player, cam_x: float) -> tuple[float, float]:
    """Вычисляет вектор направления луча для заданной точки cam_x на плоскости камеры."""
    return (
        player.dir_x + player.plane_x * cam_x,
        player.dir_y + player.plane_y * cam_x,
    )


def wall_facing(side: int, ray_dir_x: float, ray_dir_y: float) -> str:
    """Определяет сторону текстуры стены (NO/SO/WE/EA) по стороне границы и направлению луча."""
    if side == 0:
        return "EA" if ray_dir_x > 0.0 else "WE"
    return "SO" if ray_dir_y > 0.0 else "NO"


def cast_ray(
    game_map: Map,
    pos_x: float,
    pos_y: float,
    ray_dir_x: float,
    ray_dir_y: float,
) -> RayHit:
    """Ищет ближайшую непроходимую клетку по алгоритму DDA и возвращает RayHit."""
    map_x = math.floor(pos_x)
    map_y = math.floor(pos_y)

    delta_x = math.inf if ray_dir_x == 0.0 else abs(1.0 / ray_dir_x)
    delta_y = math.inf if ray_dir_y == 0.0 else abs(1.0 / ray_dir_y)

    if ray_dir_x < 0.0:
        step_x = -1
        side_x = (pos_x - map_x) * delta_x
    else:
        step_x = 1
        side_x = (map_x + 1.0 - pos_x) * delta_x

    if ray_dir_y < 0.0:
        step_y = -1
        side_y = (pos_y - map_y) * delta_y
    else:
        step_y = 1
        side_y = (map_y + 1.0 - pos_y) * delta_y

    grid = game_map.grid
    width = game_map.width
    height = game_map.height
    max_steps = 2 * (width + height) + 2

    side = 0
    for _ in range(max_steps):
        if side_x < side_y:
            side_x += delta_x
            map_x += step_x
            side = 0
        else:
            side_y += delta_y
            map_y += step_y
            side = 1

        if map_x < 0 or map_x >= width or map_y < 0 or map_y >= height:
            break
        if grid[map_y][map_x] != "0":
            break
    else:
        raise RuntimeError("Превышено число шагов DDA: карта не замкнута")

    distance = (side_x - delta_x) if side == 0 else (side_y - delta_y)
    if distance < MIN_DISTANCE:
        distance = MIN_DISTANCE

    hit_coord = (pos_y + distance * ray_dir_y) if side == 0 else (pos_x + distance * ray_dir_x)
    wall_x = hit_coord - math.floor(hit_coord)
    facing = wall_facing(side, ray_dir_x, ray_dir_y)

    return RayHit(
        distance=distance,
        side=side,
        facing=facing,
        wall_x=wall_x,
        map_x=map_x,
        map_y=map_y,
        ray_dir_x=ray_dir_x,
        ray_dir_y=ray_dir_y,
    )


def wall_slice_bounds(distance: float, screen_height: int) -> tuple[int, int, int]:
    """Вычисляет полную высоту полосы стены и обрезанные границы [draw_start, draw_end)."""
    safe_dist = max(distance, MIN_DISTANCE)
    line_height = max(1, int(screen_height / safe_dist))
    raw_top = screen_height // 2 - line_height // 2
    draw_start = max(0, raw_top)
    draw_end = min(screen_height, raw_top + line_height)
    return line_height, draw_start, draw_end


def texture_column(
    wall_x: float,
    side: int,
    ray_dir_x: float,
    ray_dir_y: float,
    tex_size: int = 64,
) -> int:
    """Вычисляет индекс столбца текстуры с учётом отражения для западной и южной стен."""
    tex_x = int(wall_x * tex_size)
    if tex_x < 0:
        tex_x = 0
    elif tex_x >= tex_size:
        tex_x = tex_size - 1

    if (side == 0 and ray_dir_x < 0.0) or (side == 1 and ray_dir_y > 0.0):
        tex_x = tex_size - 1 - tex_x
    return tex_x
