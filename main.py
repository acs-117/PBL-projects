"""
main.py
=======
Entry point. Run this file to play:

    python main.py

Handles the overall state machine: MENU -> PLAYING -> GAME OVER, and the
main loop that updates/draws everything each frame.

CONTROLS
--------
Player 1 (cyan ship):   A / D rotate, W thrust, SPACE shoot
Player 2 (orange ship): Left/Right arrows rotate, Up arrow thrust, RIGHT CTRL shoot

Menu:    click PLAY, or press ENTER / SPACE
Restart: R (after game over)
Quit:    ESC

All of the above (keys, colors, speeds, health, fonts, sounds, etc.) can
be changed in config.py without touching this file.
"""

import sys
import pygame

import config as C
from game import (
    screen, clock,
    SoundManager,
    new_game, spawn_asteroid_wave, handle_collisions,
    draw_background, draw_hud, draw_menu, draw_game_over,
    load_highscores, record_scores,
)


def main():
    sound_manager = SoundManager()
    highscores_df = load_highscores()

    player1 = player2 = asteroids = bullets = None
    state = "menu"  # "menu" -> "playing" -> "game_over"
    score_recorded = False

    running = True
    while running:
        clock.tick(C.FPS)

        # ---------------- INPUT ----------------
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == C.KEY_QUIT:
                    running = False

                if state == "menu":
                    if event.key in C.KEY_MENU_CONFIRM:
                        player1, player2, asteroids, bullets = new_game(sound_manager)
                        state = "playing"

                elif state == "playing":
                    if event.key == player1.controls["shoot"]:
                        player1.shoot(bullets)
                    if event.key == player2.controls["shoot"]:
                        player2.shoot(bullets)

                elif state == "game_over":
                    if event.key == C.KEY_RESTART:
                        player1, player2, asteroids, bullets = new_game(sound_manager)
                        state = "playing"
                        score_recorded = False

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if state == "menu":
                    button_rect = draw_menu(screen, highscores_df)
                    if button_rect.collidepoint(event.pos):
                        player1, player2, asteroids, bullets = new_game(sound_manager)
                        state = "playing"

        keys = pygame.key.get_pressed()

        # ---------------- UPDATE + DRAW ----------------
        if state == "menu":
            draw_menu(screen, highscores_df)

        elif state == "playing":
            player1.update(keys)
            player2.update(keys)

            for bullet in bullets:
                bullet.update()
            bullets[:] = [b for b in bullets if b.life > 0]

            for asteroid in asteroids:
                asteroid.update()

            handle_collisions(player1, player2, asteroids, bullets, sound_manager)

            # Spawn a new wave once all asteroids are destroyed
            if not asteroids:
                asteroids[:] = spawn_asteroid_wave(
                    C.STARTING_ASTEROIDS + C.WAVE_ASTEROID_INCREMENT,
                    avoid_points=[player1.pos, player2.pos],
                )

            if player1.lives <= 0 or player2.lives <= 0:
                state = "game_over"
                sound_manager.set_thrust(1, False)
                sound_manager.set_thrust(2, False)

            draw_background(screen)
            for asteroid in asteroids:
                asteroid.draw(screen)
            for bullet in bullets:
                bullet.draw(screen)
            player1.draw(screen)
            player2.draw(screen)
            draw_hud(screen, player1, player2)

        else:  # game_over
            if not score_recorded:
                highscores_df = record_scores(highscores_df, player1.score, player2.score)
                score_recorded = True
            draw_game_over(screen, player1, player2, highscores_df)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
