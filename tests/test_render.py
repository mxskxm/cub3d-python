"""Тесты построения кадра без открытия окна (headless)."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from cub3d.app import Renderer  # noqa: E402
from cub3d.scene import Map, Player, Scene  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEXTURES_DIR = PROJECT_ROOT / "textures"


def _make_textures() -> dict[str, Path]:
    return {
        "NO": TEXTURES_DIR / "north.png",
        "SO": TEXTURES_DIR / "south.png",
        "WE": TEXTURES_DIR / "west.png",
        "EA": TEXTURES_DIR / "east.png",
    }


def test_headless_frame_ceiling_floor_and_wall_height() -> None:
    # Комната 5x6, игрок на (2.5, 3.0) смотрит на север -> стена в y=1.0, дистанция ровно 2.0
    grid = (
        "11111",
        "10001",
        "10001",
        "10001",
        "10001",
        "11111",
    )
    player = Player.from_spawn(2, 2, "N")
    player.y = 3.0  # Расстояние до северной стены (граница y=1.0) ровно 2.0 клетки
    ceiling = (10, 20, 30)
    floor = (40, 50, 60)
    scene = Scene(
        game_map=Map(grid=grid, width=5, height=6),
        player=player,
        textures=_make_textures(),
        floor_color=floor,
        ceiling_color=ceiling,
    )

    width, height = 320, 200
    renderer = Renderer(scene.textures, width=width, height=height)
    surface = renderer.render_to_surface(scene)

    cx = width // 2
    # На расстоянии 2.0 высота полосы = 200 / 2 = 100 -> y in [50, 150)
    assert tuple(surface.get_at((cx, 10))[:3]) == ceiling
    assert tuple(surface.get_at((cx, 49))[:3]) == ceiling
    assert tuple(surface.get_at((cx, 150))[:3]) == floor
    assert tuple(surface.get_at((cx, 190))[:3]) == floor

    # Внутри полосы стены цвет отличается от потолка и пола
    wall_top_px = tuple(surface.get_at((cx, 50))[:3])
    wall_mid_px = tuple(surface.get_at((cx, 100))[:3])
    wall_bot_px = tuple(surface.get_at((cx, 149))[:3])
    for px in (wall_top_px, wall_mid_px, wall_bot_px):
        assert px != ceiling
        assert px != floor


def test_headless_frame_very_close_wall() -> None:
    # Стена ближе 1 клетки (d = 0.25) -> полоса занимает весь экран без ошибок
    grid = (
        "111",
        "101",
        "111",
    )
    player = Player.from_spawn(1, 1, "N")
    player.y = 1.25
    ceiling = (1, 2, 3)
    floor = (4, 5, 6)
    scene = Scene(
        game_map=Map(grid=grid, width=3, height=3),
        player=player,
        textures=_make_textures(),
        floor_color=floor,
        ceiling_color=ceiling,
    )

    renderer = Renderer(scene.textures, width=160, height=120)
    surface = renderer.render_to_surface(scene)
    cx = 80
    assert tuple(surface.get_at((cx, 0))[:3]) != ceiling
    assert tuple(surface.get_at((cx, 119))[:3]) != floor
