"""Утилита рендеринга кадра сцены .cub в PNG и замера FPS без открытия окна."""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from cub3d.app import DEFAULT_HEIGHT, DEFAULT_WIDTH, Renderer  # noqa: E402
from cub3d.errors import CubError  # noqa: E402
from cub3d.parser import parse_scene  # noqa: E402


def main() -> int:
    """Рендерит сцену в PNG и выводит время кадра и FPS."""
    parser = argparse.ArgumentParser(description="Рендер кадра cub3D в PNG без окна.")
    parser.add_argument("scene_file", help="путь к файлу сцены .cub")
    parser.add_argument("output_png", help="путь для сохранения PNG")
    parser.add_argument("--width", type=int, default=DEFAULT_WIDTH)
    parser.add_argument("--height", type=int, default=DEFAULT_HEIGHT)
    parser.add_argument("--column-width", type=int, default=1)
    parser.add_argument(
        "--frames",
        type=int,
        default=1,
        help="сколько кадров отрендерить для замера производительности (по умолчанию 1)",
    )
    args = parser.parse_args()

    try:
        scene = parse_scene(args.scene_file)
        renderer = Renderer(
            scene.textures,
            width=args.width,
            height=args.height,
            column_width=args.column_width,
            convert_surfaces=False,
        )
    except (CubError, OSError) as exc:
        print("Error", file=sys.stderr)
        print(str(exc), file=sys.stderr)
        return 1

    # Прогрев первого кадра, затем замер
    surface = renderer.render_to_surface(scene)
    frame_count = max(1, args.frames)
    start = time.perf_counter()
    for _ in range(frame_count):
        renderer.render(surface, scene)
    elapsed = time.perf_counter() - start

    renderer.save_surface(surface, args.output_png)

    avg_ms = (elapsed / frame_count) * 1000.0
    fps = 1000.0 / avg_ms if avg_ms > 0 else 0.0
    print(
        f"Scene: {args.scene_file} | {args.width}x{args.height} | "
        f"frames={frame_count} | {avg_ms:.2f} ms/frame | {fps:.1f} FPS"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
