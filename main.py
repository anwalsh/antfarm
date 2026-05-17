"""Ant Colony Simulation"""

from __future__ import annotations

import argparse
import signal
import sys

import pygame

from src.antfarm.ui import canvas
from src.antfarm.world.world import Simulation, seed_world


# ── Layout helpers ────────────────────────────────────────────────────────────


def _make_btn_rect(game_w: int, win_h: int) -> pygame.Rect:
    return pygame.Rect(game_w + (canvas.PANEL_W - 120) // 2, win_h - 68, 120, 38)


# ── Slider callback ───────────────────────────────────────────────────────────


def _on_slider_changed(index: int, sim: Simulation, sliders: list[canvas.SliderDef]) -> None:
    """React to a slider value change.

    Index mapping:
        0 — Ants  : reconcile ant population to the new target.
        1 — Food  : reconcile food count to the new target.
        2 — Speed : read each frame in sim.step(); no immediate action needed.
    """
    if index == 0:
        sim.reconcile_ants(sliders[index].value)
    elif index == 1:
        sim.reconcile_food(sliders[index].value)


# ── Entry point ───────────────────────────────────────────────────────────────


def main(seed: int = 42) -> None:
    signal.signal(signal.SIGINT, lambda *_: (pygame.quit(), sys.exit(0)))

    pygame.init()
    pygame.display.set_caption("Ant Colony")
    screen: pygame.Surface = pygame.display.set_mode(
        (canvas.WIN_W, canvas.WIN_H), pygame.RESIZABLE
    )
    clock = pygame.time.Clock()

    # ── Viewport state (updated on VIDEORESIZE) ───────────────────────────────
    win_w: int = canvas.WIN_W
    win_h: int = canvas.WIN_H
    game_w: int = canvas.GAME_W
    game_h: int = canvas.GAME_H

    # ── Assets ────────────────────────────────────────────────────────────────
    raw_assets: dict[str, pygame.Surface] = canvas.load_assets()
    assets: dict[str, pygame.Surface] = canvas.scale_assets(
        raw_assets, canvas.CELL_SIZE, canvas.CELL_SIZE
    )

    # ── World & simulation ────────────────────────────────────────────────────
    grid: list[list[int]] = canvas.generate_terrain(seed)
    sim: Simulation = seed_world(seed, grid, canvas.DEFAULT_ANTS, canvas.DEFAULT_FOOD)

    # Terrain is baked once at full resolution; scaled_terrain is rebuilt on resize.
    terrain_surf: pygame.Surface = canvas.build_terrain(grid, seed)
    scaled_terrain: pygame.Surface = pygame.transform.scale(terrain_surf, (game_w, game_h))

    # ── Fonts ─────────────────────────────────────────────────────────────────
    title_font = pygame.font.SysFont("monospace", 15, bold=True)
    font = pygame.font.SysFont("monospace", 14, bold=True)
    small_font = pygame.font.SysFont("monospace", 13)

    # ── Panel sliders ─────────────────────────────────────────────────────────
    sliders: list[canvas.SliderDef] = [
        canvas.SliderDef("Ants", canvas.DEFAULT_ANTS, 1, 100),
        canvas.SliderDef("Food", canvas.DEFAULT_FOOD, 1, 200),
        canvas.SliderDef("Speed", canvas.DEFAULT_SPEED, 1, 20),
    ]

    btn_rect: pygame.Rect = _make_btn_rect(game_w, win_h)

    # ── Interaction state ─────────────────────────────────────────────────────
    dragging_slider: int | None = None  # index of the slider currently being dragged

    # ── Main loop ─────────────────────────────────────────────────────────────
    running: bool = True
    while running:
        mpos: tuple[int, int] = pygame.mouse.get_pos()
        btn_hover: bool = btn_rect.collidepoint(mpos)

        # Recompute slider track rects every frame so they follow window resizes.
        track_rects: list[pygame.Rect] = canvas.slider_rects(
            sliders, game_w, small_font.get_height()
        )

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_c and (event.mod & pygame.KMOD_CTRL):
                    running = False

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if btn_hover:
                    running = False
                else:
                    # Begin dragging whichever slider track the click landed on.
                    for i, rect in enumerate(track_rects):
                        if rect.collidepoint(event.pos):
                            dragging_slider = i
                            sliders[i].value = canvas.value_from_mouse_x(
                                event.pos[0], rect, sliders[i].lo, sliders[i].hi
                            )
                            _on_slider_changed(i, sim, sliders)
                            break

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                dragging_slider = None

            elif event.type == pygame.MOUSEMOTION and dragging_slider is not None:
                i = dragging_slider
                sliders[i].value = canvas.value_from_mouse_x(
                    event.pos[0], track_rects[i], sliders[i].lo, sliders[i].hi
                )
                _on_slider_changed(i, sim, sliders)

            elif event.type == pygame.VIDEORESIZE:
                win_w = max(canvas.PANEL_W + canvas.MIN_GAME_W, event.w)
                win_h = max(canvas.MIN_GAME_H, event.h)
                game_w = win_w - canvas.PANEL_W
                game_h = win_h
                scaled_terrain = pygame.transform.scale(terrain_surf, (game_w, game_h))
                cell_w = max(1, int(canvas.CELL_SIZE * game_w / canvas.GAME_W))
                cell_h = max(1, int(canvas.CELL_SIZE * game_h / canvas.GAME_H))
                assets = canvas.scale_assets(raw_assets, cell_w, cell_h)
                btn_rect = _make_btn_rect(game_w, win_h)

        # ── Simulation tick ───────────────────────────────────────────────────
        sim.step(speed=sliders[2].value, fps=canvas.FPS)

        # ── Render ────────────────────────────────────────────────────────────
        sx: float = game_w / canvas.GAME_W
        sy: float = game_h / canvas.GAME_H

        screen.blit(scaled_terrain, (0, 0))

        for f in sim.foods:
            screen.blit(
                assets["food"],
                (int(f.col * canvas.CELL_SIZE * sx), int(f.row * canvas.CELL_SIZE * sy)),
            )

        screen.blit(
            assets["colony"],
            (
                int(sim.colony.col * canvas.CELL_SIZE * sx),
                int(sim.colony.row * canvas.CELL_SIZE * sy),
            ),
        )

        for a in sim.ants:
            screen.blit(
                assets["ant"],
                (int(a.col * canvas.CELL_SIZE * sx), int(a.row * canvas.CELL_SIZE * sy)),
            )

        canvas.draw_panel(
            screen,
            seed,
            sliders,
            btn_rect,
            btn_hover,
            title_font,
            font,
            small_font,
            game_w,
            win_h,
        )

        pygame.display.flip()
        clock.tick(canvas.FPS)

    pygame.quit()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ant Colony Simulation")
    parser.add_argument("--seed", type=int, default=42, help="World generation seed")
    args = parser.parse_args()
    main(seed=args.seed)
