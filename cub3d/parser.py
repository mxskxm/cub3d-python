"""Парсер и валидатор файла сцены формата .cub."""

from __future__ import annotations

from pathlib import Path

from cub3d.errors import CubError, SceneFormatError
from cub3d.scene import Color, Map, Player, Scene

TEXTURE_KEYS: tuple[str, ...] = ("NO", "SO", "WE", "EA")
COLOR_KEYS: tuple[str, ...] = ("F", "C")
ALL_ELEMENT_KEYS: frozenset[str] = frozenset((*TEXTURE_KEYS, *COLOR_KEYS))
MAP_CHARS: frozenset[str] = frozenset("01NSEW ")
PLAYER_CHARS: frozenset[str] = frozenset("NSEW")
NEIGHBOR_OFFSETS: tuple[tuple[int, int], ...] = (
    (-1, -1),
    (0, -1),
    (1, -1),
    (-1, 0),
    (1, 0),
    (-1, 1),
    (0, 1),
    (1, 1),
)

__all__ = ["CubError", "SceneFormatError", "parse_color", "parse_scene"]


def parse_color(raw: str, line_no: int = 1) -> Color:
    """Разбирает строку вида 'R, G, B' в кортеж из трёх чисел 0..255."""
    parts = raw.split(",")
    if len(parts) != 3:
        raise SceneFormatError(
            f"строка {line_no}: ожидалось три компонента цвета через запятую, получено: {raw!r}"
        )

    channels: list[int] = []
    for part in parts:
        token = part.strip()
        if not token or not (token.isascii() and token.isdigit()):
            raise SceneFormatError(
                f"строка {line_no}: некорректное значение компонента цвета {token!r}"
            )
        value = int(token)
        if not 0 <= value <= 255:
            raise SceneFormatError(
                f"строка {line_no}: компонент цвета {value} вне диапазона 0..255"
            )
        channels.append(value)

    return (channels[0], channels[1], channels[2])


def _resolve_texture_path(raw_path: str, scene_dir: Path, line_no: int, key: str) -> Path:
    """Находит файл текстуры сначала от текущего каталога, затем от каталога файла сцены."""
    cleaned = raw_path.strip()
    if not cleaned:
        raise SceneFormatError(f"строка {line_no}: пустой путь к текстуре для элемента {key}")

    candidate = Path(cleaned)
    if candidate.is_file():
        resolved = candidate
    elif not candidate.is_absolute() and (scene_dir / candidate).is_file():
        resolved = scene_dir / candidate
    else:
        raise SceneFormatError(f"строка {line_no}: файл текстуры для {key} не найден: {cleaned!r}")

    if resolved.suffix.lower() != ".png":
        raise SceneFormatError(
            f"строка {line_no}: текстура для {key} должна быть файлом PNG: {cleaned!r}"
        )
    return resolved


def parse_scene(path: str | Path) -> Scene:
    """Читает и проверяет файл сцены .cub.

    Исключение OSError при отсутствии/недоступности файла не перехватывается.
    Любое нарушение формата файла приводит к SceneFormatError.
    """
    scene_path = Path(path)
    text = scene_path.read_text(encoding="utf-8")
    lines = text.splitlines()

    textures: dict[str, Path] = {}
    colors: dict[str, Color] = {}
    map_start_idx: int | None = None

    for idx, raw_line in enumerate(lines):
        line_no = idx + 1
        stripped = raw_line.strip()
        if not stripped:
            continue

        if len(textures) + len(colors) == len(ALL_ELEMENT_KEYS):
            map_start_idx = idx
            break

        parts = stripped.split(None, 1)
        key = parts[0]
        if key not in ALL_ELEMENT_KEYS:
            missing = sorted(ALL_ELEMENT_KEYS - textures.keys() - colors.keys())
            if all(ch in MAP_CHARS for ch in raw_line):
                raise SceneFormatError(
                    f"строка {line_no}: карта начинается до задания всех элементов "
                    f"(отсутствуют: {', '.join(missing)})"
                )
            raise SceneFormatError(f"строка {line_no}: неизвестный идентификатор {key!r}")

        if len(parts) < 2 or not parts[1].strip():
            raise SceneFormatError(f"строка {line_no}: отсутствует значение для элемента {key}")

        if key in textures or key in colors:
            raise SceneFormatError(f"строка {line_no}: дублирующийся элемент {key}")

        if key in TEXTURE_KEYS:
            textures[key] = _resolve_texture_path(parts[1], scene_path.parent, line_no, key)
        else:
            colors[key] = parse_color(parts[1], line_no)

    if len(textures) + len(colors) < len(ALL_ELEMENT_KEYS):
        missing = sorted(ALL_ELEMENT_KEYS - textures.keys() - colors.keys())
        raise SceneFormatError(f"отсутствуют обязательные элементы: {', '.join(missing)}")

    if map_start_idx is None:
        raise SceneFormatError("отсутствует карта сцены")

    raw_map: list[tuple[int, str]] = [(i + 1, lines[i]) for i in range(map_start_idx, len(lines))]
    # Пустые строки в конце файла игнорируются
    while raw_map and not raw_map[-1][1].strip():
        raw_map.pop()

    if not raw_map:
        raise SceneFormatError("отсутствует карта сцены")

    game_map, player = _parse_map_rows(raw_map)

    return Scene(
        game_map=game_map,
        player=player,
        textures=textures,
        floor_color=colors["F"],
        ceiling_color=colors["C"],
    )


def _parse_map_rows(raw_map: list[tuple[int, str]]) -> tuple[Map, Player]:
    """Проверяет символы карты, уникальность игрока и замкнутость по 8 направлениям."""
    spawn: tuple[int, int, str] | None = None
    cleaned_rows: list[tuple[int, str]] = []

    for row_idx, (line_no, raw_line) in enumerate(raw_map):
        if not raw_line.strip():
            raise SceneFormatError(f"строка {line_no}: пустая строка внутри карты")

        row_chars: list[str] = []
        for col_idx, ch in enumerate(raw_line):
            col_no = col_idx + 1
            if ch not in MAP_CHARS:
                raise SceneFormatError(
                    f"строка {line_no}, колонка {col_no}: недопустимый символ {ch!r} в карте"
                )
            if ch in PLAYER_CHARS:
                if spawn is not None:
                    raise SceneFormatError(
                        f"строка {line_no}, колонка {col_no}: "
                        f"повторная стартовая позиция игрока {ch!r}"
                    )
                spawn = (col_idx, row_idx, ch)
                row_chars.append("0")
            else:
                row_chars.append(ch)
        cleaned_rows.append((line_no, "".join(row_chars)))

    if spawn is None:
        raise SceneFormatError("на карте отсутствует стартовая позиция игрока (N, S, E или W)")

    max_width = max(len(row) for _, row in cleaned_rows)
    height = len(cleaned_rows)
    padded_grid = tuple(row.ljust(max_width) for _, row in cleaned_rows)

    for row_idx, (line_no, _) in enumerate(cleaned_rows):
        row = padded_grid[row_idx]
        for col_idx, ch in enumerate(row):
            if ch != "0":
                continue
            col_no = col_idx + 1
            if row_idx == 0 or row_idx == height - 1 or col_idx == 0 or col_idx == max_width - 1:
                raise SceneFormatError(
                    f"карта не замкнута: клетка в строке {line_no}, колонке {col_no} "
                    f"лежит на краю карты"
                )
            for dx, dy in NEIGHBOR_OFFSETS:
                if padded_grid[row_idx + dy][col_idx + dx] == " ":
                    raise SceneFormatError(
                        f"карта не замкнута: клетка в строке {line_no}, колонке {col_no} "
                        f"граничит с пустотой"
                    )

    game_map = Map(grid=padded_grid, width=max_width, height=height)
    player = Player.from_spawn(spawn[0], spawn[1], spawn[2])
    return game_map, player
