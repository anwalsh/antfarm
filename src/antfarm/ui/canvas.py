from __future__ import annotations

import os
import random
from collections.abc import Callable
from dataclasses import dataclass

import pygame

# ─────────────────────────────── Layout ──────────────────────────────────────
CELL_SIZE: int = 20
GRID_COLS: int = 100
GRID_ROWS: int = 100
GAME_W: int = GRID_COLS * CELL_SIZE  # 2000
GAME_H: int = GRID_ROWS * CELL_SIZE  # 2000
PANEL_W: int = 220
WIN_W: int = GAME_W + PANEL_W  # 2220
WIN_H: int = GAME_H  # 2000
FPS: int = 60
MIN_GAME_W: int = 200
MIN_GAME_H: int = 200

# ─────────────────────────── Terrain IDs ─────────────────────────────────────
GRASS: int = 0
DIRT: int = 1
TREE: int = 2
ROCK: int = 3

GRASS_SHADES: list[tuple[int, int, int]] = [
    (82, 120, 66),
    (70, 106, 55),
    (94, 134, 77),
    (78, 114, 62),
    (86, 124, 70),
]
DIRT_SHADES: list[tuple[int, int, int]] = [
    (134, 110, 78),
    (116, 94, 64),
    (148, 124, 90),
    (126, 103, 72),
]
TREE_SHADE: tuple[int, int, int] = (22, 56, 22)
TREE_MID: tuple[int, int, int] = (34, 80, 34)
TREE_HIGH: tuple[int, int, int] = (52, 102, 52)
ROCK_DARK: tuple[int, int, int] = (86, 86, 84)
ROCK_MID: tuple[int, int, int] = (114, 114, 112)
ROCK_LIGHT: tuple[int, int, int] = (148, 148, 144)

# ─────────────────────────────── UI colours ──────────────────────────────────
PANEL_BG: tuple[int, int, int] = (26, 26, 26)
DIV_C: tuple[int, int, int] = (52, 52, 52)
TITLE_C: tuple[int, int, int] = (172, 224, 148)
SEED_C: tuple[int, int, int] = (100, 140, 90)
LABEL_C: tuple[int, int, int] = (180, 180, 180)
VALUE_C: tuple[int, int, int] = (132, 204, 124)
TRACK_C: tuple[int, int, int] = (56, 56, 56)
FILL_C: tuple[int, int, int] = (84, 152, 84)
THUMB_C: tuple[int, int, int] = (148, 204, 136)
THUMB_BD: tuple[int, int, int] = (110, 164, 100)
BTN_C: tuple[int, int, int] = (152, 44, 44)
BTN_HOV: tuple[int, int, int] = (196, 60, 60)
BTN_TXT: tuple[int, int, int] = (255, 255, 255)

# ────────────────────────── Simulation defaults ───────────────────────────────
DEFAULT_ANTS: int = 20
DEFAULT_FOOD: int = 50
DEFAULT_SPEED: int = 5

# ──────────────────────────── Panel slider layout ─────────────────────────────
SLIDER_START_Y: int = 74  # y of the first slider row inside the panel
SLIDER_SPACING: int = 56  # pixels between the top of consecutive slider rows

ASSETS_DIR: str = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

_SPRITE_SIZE: int = 10


# ─────────────────────────────── Data types ──────────────────────────────────


@dataclass
class SliderDef:
    """Mutable descriptor for a single panel slider."""

    label: str
    value: int
    lo: int
    hi: int


def _ant_surf() -> pygame.Surface:
    """Top-down 10×10 ant: head, thorax, abdomen, 3 leg pairs, antennae."""
    s = pygame.Surface((_SPRITE_SIZE, _SPRITE_SIZE), pygame.SRCALPHA)
    body: tuple[int, int, int] = (50, 25, 8)
    leg: tuple[int, int, int] = (75, 45, 18)
    pygame.draw.ellipse(s, body, (3, 6, 4, 3))  # abdomen
    pygame.draw.ellipse(s, body, (4, 4, 3, 2))  # thorax
    pygame.draw.ellipse(s, body, (3, 1, 4, 3))  # head
    pygame.draw.line(s, body, (4, 2), (2, 0))  # antennae
    pygame.draw.line(s, body, (6, 2), (8, 0))
    for py, lx in [(4, 2), (5, 1), (7, 2)]:  # three leg pairs
        pygame.draw.line(s, leg, (4, py), (lx, py))
        pygame.draw.line(s, leg, (6, py), (_SPRITE_SIZE - lx, py))
    return s


def _colony_surf() -> pygame.Surface:
    """Top-down 10×10 dirt mound with entrance hole."""
    s = pygame.Surface((_SPRITE_SIZE, _SPRITE_SIZE), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (105, 70, 38), (0, 1, 10, 8))  # outer mound
    pygame.draw.ellipse(s, (80, 52, 26), (1, 5, 8, 4))  # shadow base
    pygame.draw.ellipse(s, (140, 100, 58), (1, 1, 5, 3))  # highlight
    pygame.draw.ellipse(s, (22, 14, 6), (3, 4, 4, 3))  # entrance hole
    return s


def _food_surf() -> pygame.Surface:
    """Top-down 10×10 leaf/seed fragment."""
    s = pygame.Surface((_SPRITE_SIZE, _SPRITE_SIZE), pygame.SRCALPHA)
    pygame.draw.ellipse(s, (150, 190, 68), (1, 2, 8, 6))
    pygame.draw.ellipse(s, (116, 154, 44), (2, 3, 5, 4))
    pygame.draw.line(s, (96, 134, 36), (5, 2), (5, 7))
    return s


def load_assets() -> dict[str, pygame.Surface]:
    """Load (or generate) raw 10×10 sprite PNGs; return un-scaled surfaces.

    Call :func:`scale_assets` to obtain render-ready surfaces at the current
    cell dimensions.
    """
    os.makedirs(ASSETS_DIR, exist_ok=True)
    makers: dict[str, Callable[[], pygame.Surface]] = {
        "ant": _ant_surf,
        "colony": _colony_surf,
        "food": _food_surf,
    }
    out: dict[str, pygame.Surface] = {}
    for name, fn in makers.items():
        path = os.path.join(ASSETS_DIR, f"{name}.png")
        if not os.path.exists(path):
            pygame.image.save(fn(), path)
        out[name] = pygame.image.load(path).convert_alpha()
    return out


def scale_assets(
    raw: dict[str, pygame.Surface],
    cell_w: int,
    cell_h: int,
) -> dict[str, pygame.Surface]:
    """Scale raw sprite surfaces to the current rendered cell dimensions.

    Re-call this after any window resize so sprites stay pixel-aligned with
    the scaled terrain.
    """
    cw, ch = max(1, cell_w), max(1, cell_h)
    return {name: pygame.transform.scale(surf, (cw, ch)) for name, surf in raw.items()}


def generate_terrain(seed: int) -> list[list[int]]:
    """Return a 2-D grid of terrain tile IDs generated from ``seed``."""
    rng = random.Random(seed)
    g: list[list[int]] = [[GRASS] * GRID_COLS for _ in range(GRID_ROWS)]

    # Dirt patches — organic circles with fuzzy edges
    for _ in range(rng.randint(6, 12)):
        cx, cy = rng.randint(3, GRID_COLS - 4), rng.randint(3, GRID_ROWS - 4)
        r = rng.randint(2, 5)
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r and rng.random() < 0.75:
                    gx, gy = cx + dx, cy + dy
                    if 0 <= gx < GRID_COLS and 0 <= gy < GRID_ROWS:
                        g[gy][gx] = DIRT

    # Tree clusters
    for _ in range(rng.randint(8, 16)):
        cx, cy = rng.randint(1, GRID_COLS - 2), rng.randint(1, GRID_ROWS - 2)
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                nx, ny = cx + dx, cy + dy
                if 0 <= nx < GRID_COLS and 0 <= ny < GRID_ROWS and rng.random() < 0.55:
                    g[ny][nx] = TREE

    # Rock groups
    for _ in range(rng.randint(5, 12)):
        cx, cy = rng.randint(0, GRID_COLS - 1), rng.randint(0, GRID_ROWS - 1)
        if g[cy][cx] != TREE:
            g[cy][cx] = ROCK
            for _ in range(rng.randint(0, 3)):
                nx = cx + rng.randint(-1, 1)
                ny = cy + rng.randint(-1, 1)
                if 0 <= nx < GRID_COLS and 0 <= ny < GRID_ROWS and g[ny][nx] != TREE:
                    g[ny][nx] = ROCK

    return g


def build_terrain(grid: list[list[int]], seed: int) -> pygame.Surface:
    """Pre-render the static terrain to a full-resolution surface.

    The returned surface is ``GAME_W × GAME_H`` pixels.  Scale it with
    ``pygame.transform.scale`` before blitting when the viewport differs.
    """
    rng = random.Random(seed ^ 0xDEAD)
    surf = pygame.Surface((GAME_W, GAME_H))
    for row in range(GRID_ROWS):
        for col in range(GRID_COLS):
            x, y = col * CELL_SIZE, row * CELL_SIZE
            t = grid[row][col]
            rect = pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)
            if t == GRASS:
                surf.fill(rng.choice(GRASS_SHADES), rect)
            elif t == DIRT:
                surf.fill(rng.choice(DIRT_SHADES), rect)
            elif t == TREE:
                surf.fill(TREE_SHADE, rect)
                cx, cy = x + CELL_SIZE // 2, y + CELL_SIZE // 2
                pygame.draw.circle(surf, TREE_MID, (cx, cy), CELL_SIZE // 2)
                pygame.draw.circle(
                    surf, TREE_HIGH, (cx - 2, cy - 2), max(1, CELL_SIZE // 4)
                )
            elif t == ROCK:
                surf.fill(ROCK_DARK, rect)
                pygame.draw.ellipse(
                    surf, ROCK_MID, (x + 1, y + 1, CELL_SIZE - 2, CELL_SIZE - 2)
                )
                pygame.draw.ellipse(
                    surf, ROCK_LIGHT, (x + 1, y + 1, CELL_SIZE // 2, CELL_SIZE // 3)
                )
    return surf


def slider_rects(
    sliders: list[SliderDef],
    game_w: int,
    font_height: int,
) -> list[pygame.Rect]:
    """Return the draggable track :class:`pygame.Rect` for each slider.

    These rects are used for mouse hit-testing in the main loop.  They match
    the geometry drawn by :func:`draw_slider`.
    """
    x: int = game_w + 16
    w: int = PANEL_W - 32
    rects: list[pygame.Rect] = []
    for i in range(len(sliders)):
        y = SLIDER_START_Y + i * SLIDER_SPACING
        ty = y + font_height + 4
        rects.append(pygame.Rect(x, ty, w, 8))
    return rects


def value_from_mouse_x(
    mx: int,
    rect: pygame.Rect,
    lo: int,
    hi: int,
) -> int:
    """Convert a mouse x-position over a slider track to a clamped integer value."""
    frac: float = max(0.0, min(1.0, (mx - rect.x) / rect.width))
    return lo + round(frac * (hi - lo))


def draw_slider(
    surf: pygame.Surface,
    slider: SliderDef,
    x: int,
    y: int,
    w: int,
    font: pygame.font.Font,
) -> None:
    """Draw a single labelled slider onto ``surf``."""
    surf.blit(font.render(slider.label, True, LABEL_C), (x, y))
    val_s = font.render(str(slider.value), True, VALUE_C)
    surf.blit(val_s, (x + w - val_s.get_width(), y))

    ty: int = y + font.get_height() + 4
    pygame.draw.rect(surf, TRACK_C, (x, ty, w, 8), border_radius=4)

    fw: int = int((slider.value - slider.lo) / max(slider.hi - slider.lo, 1) * w)
    if fw > 0:
        pygame.draw.rect(surf, FILL_C, (x, ty, fw, 8), border_radius=4)

    tx: int = x + fw
    pygame.draw.circle(surf, THUMB_C, (tx, ty + 4), 8)
    pygame.draw.circle(surf, THUMB_BD, (tx, ty + 4), 8, 2)


def draw_panel(
    surf: pygame.Surface,
    seed: int,
    sliders: list[SliderDef],
    btn_rect: pygame.Rect,
    btn_hovered: bool,
    title_font: pygame.font.Font,
    font: pygame.font.Font,
    small_font: pygame.font.Font,
    game_w: int,
    win_h: int,
) -> None:
    """Draw the right-hand control panel onto ``surf``."""
    px: int = game_w
    pygame.draw.rect(surf, PANEL_BG, (px, 0, PANEL_W, win_h))
    pygame.draw.line(surf, DIV_C, (px, 0), (px, win_h), 2)

    title_s = title_font.render("ANT COLONY", True, TITLE_C)
    surf.blit(title_s, (px + (PANEL_W - title_s.get_width()) // 2, 14))

    seed_s = small_font.render(f"seed: {seed}", True, SEED_C)
    surf.blit(seed_s, (px + (PANEL_W - seed_s.get_width()) // 2, 36))

    pygame.draw.line(surf, DIV_C, (px + 12, 58), (px + PANEL_W - 12, 58))

    slider_y: int = SLIDER_START_Y
    for slider in sliders:
        draw_slider(surf, slider, px + 16, slider_y, PANEL_W - 32, small_font)
        slider_y += SLIDER_SPACING

    pygame.draw.line(
        surf, DIV_C, (px + 12, win_h - 88), (px + PANEL_W - 12, win_h - 88)
    )

    color = BTN_HOV if btn_hovered else BTN_C
    pygame.draw.rect(surf, color, btn_rect, border_radius=8)
    btn_s = font.render("QUIT", True, BTN_TXT)
    surf.blit(btn_s, btn_s.get_rect(center=btn_rect.center))
