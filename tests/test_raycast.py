"""Модульные тесты алгоритма DDA, перспективы и вычисления текстурных координат."""

from __future__ import annotations

import pytest

from cub3d.raycast import (
    camera_x,
    cast_ray,
    ray_direction,
    texture_column,
    wall_facing,
    wall_slice_bounds,
)
from cub3d.scene import Map, Player


def _make_square_room() -> Map:
    grid = (
        "11111",
        "10001",
        "10001",
        "10001",
        "11111",
    )
    return Map(grid=grid, width=5, height=5)


@pytest.mark.parametrize(
    ("ray_dir", "expected_dist", "expected_side", "expected_facing", "expected_wall_x"),
    [
        ((0.0, -1.0), 1.5, 1, "NO", 0.5),
        ((0.0, 1.0), 1.5, 1, "SO", 0.5),
        ((1.0, 0.0), 1.5, 0, "EA", 0.5),
        ((-1.0, 0.0), 1.5, 0, "WE", 0.5),
    ],
)
def test_cast_ray_four_cardinal_axes(
    ray_dir: tuple[float, float],
    expected_dist: float,
    expected_side: int,
    expected_facing: str,
    expected_wall_x: float,
) -> None:
    room = _make_square_room()
    hit = cast_ray(room, 2.5, 2.5, ray_dir[0], ray_dir[1])

    assert hit.distance == pytest.approx(expected_dist)
    assert hit.side == expected_side
    assert hit.facing == expected_facing
    assert hit.wall_x == pytest.approx(expected_wall_x)


def test_cast_ray_angled_matches_dda_example() -> None:
    # Пример с рисунка 4 методички: луч (1, -0.5) из точки (0.7, 2.6) к стене в (4, 0)
    grid = (
        "00001",
        "00001",
        "00001",
        "00001",
    )
    game_map = Map(grid=grid, width=5, height=4)
    hit = cast_ray(game_map, 0.7, 2.6, 1.0, -0.5)

    assert (hit.map_x, hit.map_y) == (4, 0)
    assert hit.side == 0
    assert hit.facing == "EA"
    assert hit.distance == pytest.approx(3.3)
    assert hit.wall_x == pytest.approx(0.95)


def test_no_fisheye_on_straight_wall() -> None:
    # Игрок смотрит строго на север: все лучи в северную стену дают одинаковое
    # перпендикулярное расстояние 1.5 (стена остаётся прямой)
    room = _make_square_room()
    player = Player.from_spawn(2, 2, "N")

    distances: list[float] = []
    for col in (200, 350, 480, 610, 760):
        cam = camera_x(col, 960)
        rx, ry = ray_direction(player, cam)
        hit = cast_ray(room, player.x, player.y, rx, ry)
        if hit.facing == "NO":
            distances.append(hit.distance)

    assert len(distances) >= 3
    for dist in distances:
        assert dist == pytest.approx(1.5, abs=1e-9)


def test_wall_slice_bounds() -> None:
    # На расстоянии 1 — весь экран, на расстоянии 2 — половина, на 0.5 — обрезается
    assert wall_slice_bounds(1.0, 600) == (600, 0, 600)
    assert wall_slice_bounds(2.0, 600) == (300, 150, 450)
    line_h, start, end = wall_slice_bounds(0.5, 600)
    assert line_h == 1200
    assert (start, end) == (0, 600)


@pytest.mark.parametrize(
    ("side", "ray_x", "ray_y", "wall_x", "expected_tex_x", "expected_face"),
    [
        (1, 0.0, -1.0, 0.25, 16, "NO"),  # Без отражения: int(0.25 * 64) = 16
        (1, 0.0, 1.0, 0.25, 47, "SO"),  # Отражение: 63 - 16 = 47
        (0, 1.0, 0.0, 0.25, 16, "EA"),  # Без отражения
        (0, -1.0, 0.0, 0.25, 47, "WE"),  # Отражение: 63 - 16 = 47
    ],
)
def test_texture_column_mirroring_and_wall_facing(
    side: int,
    ray_x: float,
    ray_y: float,
    wall_x: float,
    expected_tex_x: int,
    expected_face: str,
) -> None:
    assert wall_facing(side, ray_x, ray_y) == expected_face
    assert texture_column(wall_x, side, ray_x, ray_y, tex_size=64) == expected_tex_x
