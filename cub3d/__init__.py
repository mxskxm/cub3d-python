"""Пакет cub3D: парсер .cub, модель сцены, DDA-рейкастинг и отрисовка."""

from cub3d.errors import CubError, SceneFormatError
from cub3d.parser import parse_color, parse_scene
from cub3d.raycast import (
    RayHit,
    camera_x,
    cast_ray,
    ray_direction,
    texture_column,
    wall_facing,
    wall_slice_bounds,
)
from cub3d.scene import Color, Map, Player, Scene

__all__ = [
    "Color",
    "CubError",
    "Map",
    "Player",
    "RayHit",
    "Scene",
    "SceneFormatError",
    "camera_x",
    "cast_ray",
    "parse_color",
    "parse_scene",
    "ray_direction",
    "texture_column",
    "wall_facing",
    "wall_slice_bounds",
]
