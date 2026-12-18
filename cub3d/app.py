"""Отрисовка кадра и интерактивное окно приложения (единственный модуль с pygame)."""

from __future__ import annotations

from pathlib import Path

import pygame

from cub3d.errors import SceneFormatError
from cub3d.raycast import (
    camera_x,
    cast_ray,
    ray_direction,
    texture_column,
    wall_slice_bounds,
)
from cub3d.scene import DEFAULT_MOVE_SPEED, DEFAULT_ROT_SPEED, Scene

DEFAULT_WIDTH: int = 960
DEFAULT_HEIGHT: int = 600


class Renderer:
    """Рендерер кадра на поверхность pygame.Surface (работает и без открытого окна)."""

    def __init__(
        self,
        texture_paths: dict[str, Path],
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
        column_width: int = 1,
        convert_surfaces: bool = False,
    ) -> None:
        if width <= 0 or height <= 0:
            raise ValueError("Размеры кадра должны быть положительными")
        if column_width <= 0:
            raise ValueError("Ширина полосы column_width должна быть положительной")

        self.width = width
        self.height = height
        self.column_width = column_width
        self._columns: dict[str, list[pygame.Surface]] = {}
        self._tex_sizes: dict[str, tuple[int, int]] = {}
        self._load_textures(texture_paths, convert_surfaces)

    def _load_textures(self, texture_paths: dict[str, Path], convert_surfaces: bool) -> None:
        """Загружает текстуры PNG и заранее нарезает каждую на столбцы шириной 1 пиксель."""
        for key in ("NO", "SO", "WE", "EA"):
            path = texture_paths[key]
            try:
                surface = pygame.image.load(str(path))
            except pygame.error as exc:
                raise SceneFormatError(
                    f"не удалось загрузить текстуру {key} ({path}): {exc}"
                ) from exc

            if convert_surfaces and pygame.display.get_surface() is not None:
                surface = surface.convert()

            tex_w, tex_h = surface.get_size()
            if tex_w <= 0 or tex_h <= 0:
                raise SceneFormatError(f"пустая текстура {key}: {path}")

            self._tex_sizes[key] = (tex_w, tex_h)
            self._columns[key] = [surface.subsurface((col, 0, 1, tex_h)) for col in range(tex_w)]

    def render(self, surface: pygame.Surface, scene: Scene) -> None:
        """Рисует потолок, пол и все вертикальные полосы стен сцены на surface."""
        width = self.width
        height = self.height
        half_h = height // 2
        col_w = self.column_width

        surface.fill(scene.ceiling_color, (0, 0, width, half_h))
        surface.fill(scene.floor_color, (0, half_h, width, height - half_h))

        game_map = scene.game_map
        player = scene.player
        pos_x = player.x
        pos_y = player.y

        columns_by_face = self._columns
        sizes_by_face = self._tex_sizes
        scale = pygame.transform.scale
        blit = surface.blit

        for x in range(0, width, col_w):
            cam_x = camera_x(x, width)
            ray_x, ray_y = ray_direction(player, cam_x)
            hit = cast_ray(game_map, pos_x, pos_y, ray_x, ray_y)

            facing = hit.facing
            tex_w, tex_h = sizes_by_face[facing]
            tex_x = texture_column(hit.wall_x, hit.side, ray_x, ray_y, tex_w)
            col_surf = columns_by_face[facing][tex_x]

            line_height, draw_start, _ = wall_slice_bounds(hit.distance, height)
            strip_w = min(col_w, width - x)

            if line_height <= height:
                scaled = scale(col_surf, (strip_w, line_height))
                blit(scaled, (x, draw_start))
            else:
                # Стена ближе 1 клетки: масштабируем только видимую часть столбца текстуры
                raw_top = half_h - line_height // 2
                tex_y0 = int((-raw_top) * tex_h / line_height)
                tex_y1 = int((height - raw_top) * tex_h / line_height)
                if tex_y0 < 0:
                    tex_y0 = 0
                elif tex_y0 >= tex_h:
                    tex_y0 = tex_h - 1
                if tex_y1 <= tex_y0:
                    tex_y1 = min(tex_h, tex_y0 + 1)
                elif tex_y1 > tex_h:
                    tex_y1 = tex_h

                visible_slice = col_surf.subsurface((0, tex_y0, 1, tex_y1 - tex_y0))
                scaled = scale(visible_slice, (strip_w, height))
                blit(scaled, (x, 0))

    def render_to_surface(self, scene: Scene) -> pygame.Surface:
        """Создаёт новую поверхность и рендерит на неё кадр без открытия окна."""
        surface = pygame.Surface((self.width, self.height))
        self.render(surface, scene)
        return surface

    @staticmethod
    def save_surface(surface: pygame.Surface, output_path: str | Path) -> None:
        """Сохраняет отрендеренную поверхность в PNG-файл."""
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        pygame.image.save(surface, str(out))


class App:
    """Интерактивное окно приложения cub3D."""

    def __init__(
        self,
        scene: Scene,
        scene_label: str = "scene.cub",
        width: int = DEFAULT_WIDTH,
        height: int = DEFAULT_HEIGHT,
        column_width: int = 1,
        move_speed: float = DEFAULT_MOVE_SPEED,
        rot_speed: float = DEFAULT_ROT_SPEED,
    ) -> None:
        self.scene = scene
        self.scene_label = scene_label
        self.width = width
        self.height = height
        self.column_width = column_width
        self.move_speed = move_speed
        self.rot_speed = rot_speed

    def run(self) -> None:
        """Запускает главный игровой цикл до нажатия Esc или закрытия окна."""
        pygame.init()
        try:
            screen = pygame.display.set_mode((self.width, self.height))
            pygame.display.set_caption(f"cub3D — {self.scene_label}")
            renderer = Renderer(
                self.scene.textures,
                width=self.width,
                height=self.height,
                column_width=self.column_width,
                convert_surfaces=True,
            )
            clock = pygame.time.Clock()
            title_timer = 0.0
            running = True

            while running:
                dt = min(clock.tick() / 1000.0, 0.1)

                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        running = False

                keys = pygame.key.get_pressed()
                forward = (1.0 if keys[pygame.K_w] else 0.0) - (1.0 if keys[pygame.K_s] else 0.0)
                strafe = (1.0 if keys[pygame.K_d] else 0.0) - (1.0 if keys[pygame.K_a] else 0.0)
                turn = (1.0 if keys[pygame.K_RIGHT] else 0.0) - (
                    1.0 if keys[pygame.K_LEFT] else 0.0
                )

                if turn != 0.0:
                    self.scene.player.rotate(turn * self.rot_speed * dt)
                if forward != 0.0 or strafe != 0.0:
                    self.scene.player.move(
                        self.scene.game_map,
                        forward=forward,
                        strafe=strafe,
                        dt=dt,
                        speed=self.move_speed,
                    )

                renderer.render(screen, self.scene)
                pygame.display.flip()

                title_timer += dt
                if title_timer >= 0.25:
                    fps = clock.get_fps()
                    pygame.display.set_caption(f"cub3D — {self.scene_label} · {fps:.0f} FPS")
                    title_timer = 0.0
        finally:
            pygame.quit()
