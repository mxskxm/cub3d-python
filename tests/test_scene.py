"""Модульные тесты модели сцены, камеры, поворота и столкновений."""

from __future__ import annotations

import math

import pytest

from cub3d.scene import PLANE_LENGTH, Map, Player


def _make_room_map() -> Map:
    grid = (
        "11111",
        "10001",
        "10001",
        "10001",
        "11111",
    )
    return Map(grid=grid, width=5, height=5)


@pytest.mark.parametrize(
    ("facing", "expected_dir", "expected_plane"),
    [
        ("N", (0.0, -1.0), (PLANE_LENGTH, 0.0)),
        ("S", (0.0, 1.0), (-PLANE_LENGTH, 0.0)),
        ("E", (1.0, 0.0), (0.0, PLANE_LENGTH)),
        ("W", (-1.0, 0.0), (0.0, -PLANE_LENGTH)),
    ],
)
def test_player_spawn_vectors_and_perpendicularity(
    facing: str,
    expected_dir: tuple[float, float],
    expected_plane: tuple[float, float],
) -> None:
    player = Player.from_spawn(2, 2, facing)
    assert (player.x, player.y) == pytest.approx((2.5, 2.5))
    assert (player.dir_x, player.dir_y) == pytest.approx(expected_dir)
    assert (player.plane_x, player.plane_y) == pytest.approx(expected_plane)

    # |dir| == 1 и plane перпендикулярен dir
    assert math.hypot(player.dir_x, player.dir_y) == pytest.approx(1.0)
    assert math.hypot(player.plane_x, player.plane_y) == pytest.approx(PLANE_LENGTH)
    dot = player.dir_x * player.plane_x + player.dir_y * player.plane_y
    assert dot == pytest.approx(0.0, abs=1e-12)


def test_player_rotate_90_and_360() -> None:
    player = Player.from_spawn(2, 2, "N")
    player.rotate(math.pi / 2.0)  # +90° вправо: N -> E
    assert (player.dir_x, player.dir_y) == pytest.approx((1.0, 0.0), abs=1e-9)
    assert (player.plane_x, player.plane_y) == pytest.approx((0.0, PLANE_LENGTH), abs=1e-9)

    player.rotate(3.0 * math.pi / 2.0)  # Ещё 270°, итого 360° -> снова N
    assert (player.dir_x, player.dir_y) == pytest.approx((0.0, -1.0), abs=1e-9)
    assert (player.plane_x, player.plane_y) == pytest.approx((PLANE_LENGTH, 0.0), abs=1e-9)


def test_player_move_forward_and_strafe() -> None:
    room = _make_room_map()
    player = Player.from_spawn(2, 2, "N")

    player.move(room, forward=1.0, strafe=0.0, dt=0.1, speed=2.0)
    assert player.x == pytest.approx(2.5)
    assert player.y == pytest.approx(2.3)

    player.move(room, forward=0.0, strafe=1.0, dt=0.1, speed=2.0)
    assert player.x == pytest.approx(2.7)
    assert player.y == pytest.approx(2.3)


def test_player_wall_collision_and_sliding() -> None:
    room = _make_room_map()
    # Игрок стоит почти вплотную к северной стене (y = 1.0 + margin)
    player = Player.from_spawn(2, 1, "N")
    player.y = 1.25

    # Попытка идти прямо сквозь стену на север блокируется
    for _ in range(10):
        player.move(room, forward=1.0, strafe=0.0, dt=0.1, speed=3.0, margin=0.2)
    assert player.y >= 1.2 - 1e-9

    # Движение под углом в стену (вперёд + вправо): y заблокирован, но x скользит вправо
    start_x = player.x
    player.move(room, forward=1.0, strafe=1.0, dt=0.1, speed=3.0, margin=0.2)
    assert player.x > start_x
    assert player.y >= 1.2 - 1e-9
