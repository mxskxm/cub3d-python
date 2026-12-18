"""Модульные тесты парсера .cub, разбора цветов и CLI-обработки ошибок."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from cub3d.errors import CubError, SceneFormatError
from cub3d.parser import parse_color, parse_scene

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MAPS_DIR = PROJECT_ROOT / "maps"
BAD_MAPS_DIR = MAPS_DIR / "bad"


def test_parse_simple_scene(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(PROJECT_ROOT)
    scene = parse_scene(MAPS_DIR / "simple.cub")

    assert scene.game_map.width == 10
    assert scene.game_map.height == 8
    assert scene.player.x == pytest.approx(4.5)
    assert scene.player.y == pytest.approx(3.5)
    assert (scene.player.dir_x, scene.player.dir_y) == pytest.approx((0.0, -1.0))
    assert scene.game_map.cell_at(4, 3) == "0"
    assert scene.floor_color == (60, 60, 70)
    assert scene.ceiling_color == (150, 190, 230)
    assert set(scene.textures.keys()) == {"NO", "SO", "WE", "EA"}
    for tex_path in scene.textures.values():
        assert tex_path.is_file()


def test_parse_irregular_and_maze_maps(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(PROJECT_ROOT)
    irregular = parse_scene(MAPS_DIR / "irregular.cub")
    assert irregular.game_map.width == 9
    assert irregular.game_map.height == 6
    assert irregular.game_map.cell_at(0, 4) == " "

    maze = parse_scene(MAPS_DIR / "maze.cub")
    assert maze.game_map.width == 21
    assert maze.game_map.height == 15


def test_parse_reordered_elements_and_blank_lines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(PROJECT_ROOT)
    cub = tmp_path / "reordered.cub"
    cub.write_text(
        "\n"
        "C   10, 20, 30\n\n"
        "EA textures/east.png\n"
        "F 0, 128, 255\n\n"
        "WE   textures/west.png\n"
        "NO textures/north.png\n"
        "SO textures/south.png\n\n\n"
        "11111\n"
        "10E01\n"
        "11111\n\n\n",
        encoding="utf-8",
    )
    scene = parse_scene(cub)
    assert scene.ceiling_color == (10, 20, 30)
    assert scene.floor_color == (0, 128, 255)
    assert (scene.player.dir_x, scene.player.dir_y) == pytest.approx((1.0, 0.0))


def test_missing_scene_file_raises_oserror() -> None:
    with pytest.raises(OSError):
        parse_scene(MAPS_DIR / "does_not_exist.cub")


@pytest.mark.parametrize(
    ("filename", "expected_substrings"),
    [
        ("open_edge.cub", ("не замкнута", "строке 9", "колонке 4")),
        ("open_space.cub", ("не замкнута", "строке 10", "колонке 4")),
        ("open_diag.cub", ("не замкнута", "строке 10", "колонке 4")),
        ("invalid_char.cub", ("строка 11", "колонка 3", "'2'")),
        ("door_without_do.cub", ("строка 10", "колонка 3", "'d'")),
        ("duplicate_element.cub", ("строка 2", "дублирующийся", "NO")),
        ("missing_element.cub", ("отсутствуют", "EA")),
        ("bad_color.cub", ("строка 6", "300")),
        ("missing_texture.cub", ("строка 1", "не найден")),
        ("no_player.cub", ("отсутствует стартовая позиция",)),
        ("two_players.cub", ("строка 10", "колонка 4", "повторная")),
        ("empty_line_in_map.cub", ("строка 11", "пустая строка")),
    ],
)
def test_bad_maps_raise_scene_format_error(
    filename: str,
    expected_substrings: tuple[str, ...],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(PROJECT_ROOT)
    with pytest.raises(SceneFormatError) as exc_info:
        parse_scene(BAD_MAPS_DIR / filename)

    assert isinstance(exc_info.value, CubError)
    msg = str(exc_info.value).lower()
    for token in expected_substrings:
        assert token.lower() in msg


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0,0,0", (0, 0, 0)),
        ("255, 255, 255", (255, 255, 255)),
        (" 60 ,  70 , 80 ", (60, 70, 80)),
    ],
)
def test_parse_color_valid(raw: str, expected: tuple[int, int, int]) -> None:
    assert parse_color(raw, line_no=5) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "60,60",
        "60,60,70,80",
        "60,60,256",
        "-1,0,0",
        "10,abc,20",
        "10 20 30",
        "10,,20",
    ],
)
def test_parse_color_invalid(raw: str) -> None:
    with pytest.raises(SceneFormatError):
        parse_color(raw, line_no=3)


def test_cli_wrong_arguments_returns_code_2() -> None:
    result = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "main.py")],
        capture_output=True,
        text=True,
        cwd=PROJECT_ROOT,
        check=False,
    )
    assert result.returncode == 2
    assert "usage" in result.stderr.lower()


def test_cli_bad_map_prints_error_and_returns_code_1() -> None:
    result = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "main.py"), "maps/bad/open_edge.cub"],
        capture_output=True,
        text=True,
        cwd=PROJECT_ROOT,
        check=False,
    )
    assert result.returncode == 1
    lines = result.stderr.strip().splitlines()
    assert lines[0] == "Error"
    assert len(lines) >= 2
