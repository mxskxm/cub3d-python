"""Точка входа CLI для запуска игры cub3D."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from cub3d.app import DEFAULT_HEIGHT, DEFAULT_WIDTH, App
from cub3d.errors import CubError
from cub3d.parser import parse_scene


def build_arg_parser() -> argparse.ArgumentParser:
    """Создаёт парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        prog="python main.py",
        description="cub3D — игра от первого лица методом рейкастинга.",
    )
    parser.add_argument("scene_file", help="путь к файлу сцены формата .cub")
    parser.add_argument(
        "--width",
        type=int,
        default=DEFAULT_WIDTH,
        help=f"ширина окна в пикселях (по умолчанию {DEFAULT_WIDTH})",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=DEFAULT_HEIGHT,
        help=f"высота окна в пикселях (по умолчанию {DEFAULT_HEIGHT})",
    )
    parser.add_argument(
        "--column-width",
        type=int,
        default=1,
        help="ширина одной вертикальной полосы стены в пикселях (по умолчанию 1)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Разбирает аргументы, загружает сцену и запускает приложение."""
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if args.width <= 0 or args.height <= 0 or args.column_width <= 0:
        print("Error", file=sys.stderr)
        print("Параметры width, height и column-width должны быть больше 0", file=sys.stderr)
        return 1

    try:
        scene = parse_scene(args.scene_file)
        app = App(
            scene=scene,
            scene_label=args.scene_file,
            width=args.width,
            height=args.height,
            column_width=args.column_width,
        )
        app.run()
    except (CubError, OSError) as exc:
        print("Error", file=sys.stderr)
        print(str(exc), file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
