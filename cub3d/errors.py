"""Исключения приложения cub3D."""


class CubError(Exception):
    """Базовое исключение для всех ошибок cub3D."""


class SceneFormatError(CubError):
    """Ошибка формата файла сцены .cub или отсутствующей текстуры."""
