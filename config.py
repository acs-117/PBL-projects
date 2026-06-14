"""
config.py
=========
EVERYTHING you'd want to tweak lives in this file: controls, speeds,
health, colors, fonts, and sound file paths. The other files
(game.py / main.py) just read these values - you shouldn't need to
touch them to adjust difficulty, looks, or controls.
"""

import os
import pygame

# ============================================================
# WINDOW / TIMING
# ============================================================
WIDTH, HEIGHT = 1000, 700
FPS = 60
TITLE = "Asteroids - 2 Player Edition"

# ============================================================
# FILE PATHS
# ============================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HIGHSCORE_FILE = os.path.join(BASE_DIR, "highscores.csv")
SOUND_DIR = os.path.join(BASE_DIR, "sounds")

# ============================================================
# SOUND FILES
# ============================================================
# Drop your own audio files into the "sounds" folder using these
# filenames. Any file that's missing is simply skipped (silent),
# so the game runs fine with none, some, or all of them.
#
# Supported formats: .wav and .ogg work everywhere. .mp3 works for
# music on most systems but is less reliable for short sound effects.
SOUND_FILES = {
    "thrust": "thrust.wav",        # looping engine sound while a ship accelerates
    "shoot": "shoot.wav",          # played once each time a ship fires
    "explosion": "explosion.wav",  # played when an asteroid is destroyed/split
    "hit": "hit.wav",               # played when a ship is hit by an asteroid/bullet
    "music": "music.ogg",          # looping background music
}

MUSIC_VOLUME = 0.4    # 0.0 (silent) to 1.0 (full volume)
SFX_VOLUME = 0.6      # volume for all sound effects (thrust/shoot/explosion/hit)

# ============================================================
# FONT
# ============================================================
# FONT_NAME = None uses pygame's default font. Set it to a system font
# name (e.g. "consolas", "couriernew", "arial") to change the look.
FONT_NAME = "monospace"
FONT_SIZE_BIG = 64     # titles / "GAME OVER"
FONT_SIZE_MED = 28     # scores / menu items
FONT_SIZE_SMALL = 20   # hints / leaderboard rows

# ============================================================
# COLORS  (R, G, B)
# ============================================================
BACKGROUND_COLOR = (8, 8, 18)
WHITE = (255, 255, 255)
GREY = (200, 200, 200)
YELLOW = (255, 230, 90)

PLAYER1_COLOR = (80, 220, 255)   # cyan
PLAYER2_COLOR = (255, 160, 60)   # orange

ASTEROID_COLOR = (200, 200, 200)
BULLET_COLOR_P1 = PLAYER1_COLOR
BULLET_COLOR_P2 = PLAYER2_COLOR

MENU_TITLE_COLOR = (255, 230, 90)
MENU_TEXT_COLOR = WHITE
MENU_HIGHLIGHT_COLOR = (90, 255, 130)

# ============================================================
# CONTROLS
# ============================================================
PLAYER1_CONTROLS = {
    "left": pygame.K_a,       # rotate left
    "right": pygame.K_d,      # rotate right
    "thrust": pygame.K_w,     # thrust forward
    "shoot": pygame.K_SPACE,  # fire
}

PLAYER2_CONTROLS = {
    "left": pygame.K_LEFT,
    "right": pygame.K_RIGHT,
    "thrust": pygame.K_UP,
    "shoot": pygame.K_RCTRL,
}

# Menu / global keys
KEY_RESTART = pygame.K_r
KEY_QUIT = pygame.K_ESCAPE
KEY_MENU_CONFIRM = (pygame.K_RETURN, pygame.K_SPACE)  # either starts the game from the menu

# ============================================================
# PLAYER / SHIP SETTINGS
# ============================================================
PLAYER_HEALTH = 3              # starting lives for each player
SHIP_RADIUS = 18               # collision radius (also used for drawing size)

SHIP_TURN_SPEED = 4.5          # degrees rotated per frame
SHIP_ACCEL = 0.15              # acceleration per frame while thrusting (= "player speed")
SHIP_FRICTION = 0.99           # velocity multiplier per frame (closer to 1.0 = less drag)
SHIP_MAX_SPEED = 8             # top speed cap

RESPAWN_FRAMES = FPS * 2       # invulnerable/respawn delay after being hit

# ============================================================
# SHOOTING / BULLETS
# ============================================================
SHOOT_COOLDOWN = 15            # frames between shots (lower = faster fire rate = "shooting speed")
BULLET_SPEED = 9
BULLET_LIFETIME = 60           # frames before a bullet disappears
BULLET_RADIUS = 3

PVP_BULLET_BONUS = 150         # points for hitting the other player with a bullet

# ============================================================
# ASTEROIDS
# ============================================================
ASTEROID_SIZES = {"large": 40, "medium": 25, "small": 14}   # collision radii
ASTEROID_SPEED_RANGE = (1, 3)  # min/max starting speed for large asteroids
ASTEROID_SPIN_RANGE = (-1.5, 1.5)
ASTEROID_POINTS = {"large": 20, "medium": 50, "small": 100}
ASTEROID_SPLIT_SPEED_MULTIPLIER = 1.6  # how much faster child asteroids move

STARTING_ASTEROIDS = 4          # how many large asteroids appear in wave 1
WAVE_ASTEROID_INCREMENT = 1      # extra asteroids added to each new wave
