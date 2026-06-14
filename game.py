"""
game.py
=======
All the game logic lives here:

  - SoundManager        : loads/plays sound effects + background music
  - Bullet, Ship, Asteroid : the game objects (numpy for position/velocity)
  - spawn_asteroid_wave / new_game : setting up / resetting a round
  - handle_collisions   : bullets vs asteroids vs ships
  - draw_* functions    : background, HUD, main menu, game-over screen
  - highscore helpers   : pandas-based score log (highscores.csv)

main.py imports from here and just runs the state machine / game loop.
Adjust gameplay feel, controls, colors, fonts, and sound files in
config.py - you shouldn't need to edit anything below for that.
"""

import os
import math
import random
from datetime import datetime

import numpy as np
import pandas as pd
import pygame

import config as C


# ============================================================
# PYGAME / DISPLAY SETUP
# ============================================================
pygame.init()
pygame.mixer.init()

screen = pygame.display.set_mode((C.WIDTH, C.HEIGHT))
pygame.display.set_caption(C.TITLE)
clock = pygame.time.Clock()

font_big = pygame.font.SysFont(C.FONT_NAME, C.FONT_SIZE_BIG, bold=True)
font_med = pygame.font.SysFont(C.FONT_NAME, C.FONT_SIZE_MED, bold=True)
font_small = pygame.font.SysFont(C.FONT_NAME, C.FONT_SIZE_SMALL)


# ============================================================
# SOUND MANAGER
# ============================================================
class SoundManager:
    """
    Loads sound effects and music from config.SOUND_DIR / config.SOUND_FILES.
    Any missing file is silently skipped, so the game works with no audio
    files at all.

    Thrust sounds loop on dedicated channels (one per player) so they can
    be started/stopped cleanly as the player holds/releases the thrust key.
    """

    def __init__(self):
        self.sounds = {}
        for name, filename in C.SOUND_FILES.items():
            if name == "music":
                continue  # music is streamed separately, not preloaded as a Sound
            self.sounds[name] = self._load(filename)

        for sfx in self.sounds.values():
            if sfx:
                sfx.set_volume(C.SFX_VOLUME)

        # Dedicated channels for each player's looping thrust sound
        self.thrust_channels = {1: pygame.mixer.Channel(1), 2: pygame.mixer.Channel(2)}

        self._start_music()

    def _load(self, filename):
        path = os.path.join(C.SOUND_DIR, filename)
        if os.path.isfile(path):
            try:
                return pygame.mixer.Sound(path)
            except Exception as e:
                print(f"[sound] could not load {path}: {e}")
        return None

    def _start_music(self):
        path = os.path.join(C.SOUND_DIR, C.SOUND_FILES.get("music", ""))
        if os.path.isfile(path):
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(C.MUSIC_VOLUME)
                pygame.mixer.music.play(loops=-1)
            except Exception as e:
                print(f"[sound] could not load music {path}: {e}")

    def play(self, name):
        sfx = self.sounds.get(name)
        if sfx:
            sfx.play()

    def set_thrust(self, player_num, on):
        """Start/stop the looping thrust sound for player 1 or 2."""
        channel = self.thrust_channels.get(player_num)
        thrust_sfx = self.sounds.get("thrust")
        if not channel or not thrust_sfx:
            return
        if on and not channel.get_busy():
            channel.play(thrust_sfx, loops=-1)
        elif not on and channel.get_busy():
            channel.stop()


# ============================================================
# HELPERS
# ============================================================
def wrap_position(pos):
    """Wrap a numpy [x, y] position around the screen edges, in place."""
    pos[0] %= C.WIDTH
    pos[1] %= C.HEIGHT


def distance(a, b):
    """Straight-line distance between two numpy position vectors."""
    return float(np.linalg.norm(a - b))


def draw_centered_text(surface, text, font, color, y):
    rendered = font.render(text, True, color)
    rect = rendered.get_rect(center=(C.WIDTH // 2, y))
    surface.blit(rendered, rect)


# ============================================================
# GAME OBJECTS
# ============================================================
class Bullet:
    """A single projectile fired by a ship."""

    def __init__(self, pos, vel, color, owner):
        self.pos = np.array(pos, dtype=float)
        self.vel = np.array(vel, dtype=float)
        self.color = color
        self.owner = owner          # the Ship that fired this bullet
        self.life = C.BULLET_LIFETIME
        self.radius = C.BULLET_RADIUS

    def update(self):
        self.pos += self.vel
        wrap_position(self.pos)
        self.life -= 1

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, self.pos.astype(int), self.radius)


class Ship:
    """A player-controlled ship."""

    def __init__(self, player_num, pos, color, controls, sound_manager):
        self.player_num = player_num   # 1 or 2 (used for thrust sound channel)
        self.start_pos = np.array(pos, dtype=float)
        self.pos = self.start_pos.copy()
        self.vel = np.array([0.0, 0.0])
        self.angle = 90.0  # 90 degrees = facing "up" on screen
        self.color = color
        self.controls = controls
        self.sound_manager = sound_manager

        self.radius = C.SHIP_RADIUS
        self.lives = C.PLAYER_HEALTH
        self.score = 0
        self.alive = True
        self.respawn_timer = 0
        self.shoot_cooldown = 0
        self.thrusting = False

    def reset_position(self):
        self.pos = self.start_pos.copy()
        self.vel = np.array([0.0, 0.0])
        self.angle = 90.0

    def direction_vector(self):
        """Unit vector pointing in the direction the ship currently faces."""
        rad = math.radians(self.angle)
        # -sin because pygame's Y axis increases downward
        return np.array([math.cos(rad), -math.sin(rad)])

    def get_nose(self):
        """Point just in front of the ship, where bullets spawn from."""
        return self.pos + self.direction_vector() * (self.radius + 4)

    def update(self, keys):
        if not self.alive:
            self.sound_manager.set_thrust(self.player_num, False)
            self.respawn_timer -= 1
            if self.respawn_timer <= 0:
                self.alive = True
                self.reset_position()
            return

        if keys[self.controls["left"]]:
            self.angle += C.SHIP_TURN_SPEED
        if keys[self.controls["right"]]:
            self.angle -= C.SHIP_TURN_SPEED

        self.thrusting = bool(keys[self.controls["thrust"]])
        self.sound_manager.set_thrust(self.player_num, self.thrusting)

        if self.thrusting:
            self.vel += self.direction_vector() * C.SHIP_ACCEL

        # clamp top speed
        speed = np.linalg.norm(self.vel)
        if speed > C.SHIP_MAX_SPEED:
            self.vel = self.vel / speed * C.SHIP_MAX_SPEED

        self.vel *= C.SHIP_FRICTION
        self.pos += self.vel
        wrap_position(self.pos)

        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1

    def shoot(self, bullets):
        """Fire a bullet if alive and the cooldown has expired."""
        if self.alive and self.shoot_cooldown == 0:
            direction = self.direction_vector()
            vel = direction * C.BULLET_SPEED + self.vel
            bullets.append(Bullet(self.get_nose(), vel, self.color, self))
            self.shoot_cooldown = C.SHOOT_COOLDOWN
            self.sound_manager.play("shoot")

    def hit(self):
        """Destroy the ship and start the respawn countdown."""
        self.lives -= 1
        self.alive = False
        self.respawn_timer = C.RESPAWN_FRAMES
        self.sound_manager.set_thrust(self.player_num, False)
        self.sound_manager.play("hit")

    def draw(self, surface):
        if not self.alive:
            return

        rad = math.radians(self.angle)
        tip = self.pos + np.array([math.cos(rad), -math.sin(rad)]) * (self.radius + 6)
        left = self.pos + np.array([math.cos(rad + 2.5), -math.sin(rad + 2.5)]) * self.radius
        right = self.pos + np.array([math.cos(rad - 2.5), -math.sin(rad - 2.5)]) * self.radius
        pygame.draw.polygon(surface, self.color, [tip, left, right], width=2)

        # simple thrust flame
        if self.thrusting:
            back = self.pos - np.array([math.cos(rad), -math.sin(rad)]) * (self.radius + 10)
            pygame.draw.line(surface, C.YELLOW, self.pos.astype(int), back.astype(int), 2)


class Asteroid:
    """A floating space rock that can be shot and split into smaller pieces."""

    def __init__(self, pos, size, vel=None):
        self.pos = np.array(pos, dtype=float)
        self.size = size  # "large", "medium", or "small"
        self.radius = C.ASTEROID_SIZES[size]

        if vel is None:
            angle = random.uniform(0, 360)
            speed = random.uniform(*C.ASTEROID_SPEED_RANGE)
            rad = math.radians(angle)
            self.vel = np.array([math.cos(rad), -math.sin(rad)]) * speed
        else:
            self.vel = np.array(vel, dtype=float)

        self.angle = random.uniform(0, 360)
        self.spin = random.uniform(*C.ASTEROID_SPIN_RANGE)
        self.shape_offsets = self._generate_shape()

    def _generate_shape(self):
        points = []
        num_points = 10
        for i in range(num_points):
            a = (2 * math.pi / num_points) * i
            r = self.radius * random.uniform(0.8, 1.2)
            points.append((math.cos(a) * r, math.sin(a) * r))
        return points

    def update(self):
        self.pos += self.vel
        wrap_position(self.pos)
        self.angle += self.spin

    def draw(self, surface):
        pts = [(self.pos[0] + ox, self.pos[1] + oy) for ox, oy in self.shape_offsets]
        pygame.draw.polygon(surface, C.ASTEROID_COLOR, pts, width=2)

    def split(self):
        """Return a list of smaller asteroids spawned from this one (if any)."""
        if self.size == "large":
            new_size = "medium"
        elif self.size == "medium":
            new_size = "small"
        else:
            return []  # small asteroids are destroyed completely

        children = []
        for _ in range(2):
            angle = random.uniform(0, 360)
            speed = random.uniform(*C.ASTEROID_SPEED_RANGE) * C.ASTEROID_SPLIT_SPEED_MULTIPLIER
            rad = math.radians(angle)
            vel = np.array([math.cos(rad), -math.sin(rad)]) * speed
            children.append(Asteroid(self.pos.copy(), new_size, vel))
        return children


# ============================================================
# GAME SETUP
# ============================================================
def spawn_asteroid_wave(count, avoid_points, min_dist=150):
    """
    Create `count` large asteroids at random positions, making sure none
    spawn within `min_dist` of any point in `avoid_points` (keeps
    asteroids from spawning on top of the ships).
    """
    asteroids = []
    for _ in range(count):
        while True:
            pos = np.array([random.uniform(0, C.WIDTH), random.uniform(0, C.HEIGHT)])
            if all(distance(pos, a) > min_dist for a in avoid_points):
                break
        asteroids.append(Asteroid(pos, "large"))
    return asteroids


def new_game(sound_manager):
    """Create a fresh (player1, player2, asteroids, bullets) for a new round."""
    player1 = Ship(
        player_num=1,
        pos=(C.WIDTH * 0.3, C.HEIGHT * 0.5),
        color=C.PLAYER1_COLOR,
        controls=C.PLAYER1_CONTROLS,
        sound_manager=sound_manager,
    )
    player2 = Ship(
        player_num=2,
        pos=(C.WIDTH * 0.7, C.HEIGHT * 0.5),
        color=C.PLAYER2_COLOR,
        controls=C.PLAYER2_CONTROLS,
        sound_manager=sound_manager,
    )

    asteroids = spawn_asteroid_wave(
        C.STARTING_ASTEROIDS,
        avoid_points=[player1.pos, player2.pos],
    )
    bullets = []
    return player1, player2, asteroids, bullets


# ============================================================
# COLLISIONS
# ============================================================
def handle_collisions(player1, player2, asteroids, bullets, sound_manager):
    """
    Resolve all collisions for the current frame:
      1. Bullets vs asteroids  -> asteroid splits/destroyed, shooter scores
      2. Ships vs asteroids    -> ship destroyed, asteroid splits
      3. Bullets vs ships      -> ship destroyed, shooter gets a PvP bonus
    """
    new_asteroids = []
    bullets_to_remove = []
    asteroids_to_remove = []

    # 1. Bullets vs asteroids
    for bullet in bullets:
        for asteroid in asteroids:
            if asteroid in asteroids_to_remove or bullet in bullets_to_remove:
                continue
            if distance(bullet.pos, asteroid.pos) < asteroid.radius + bullet.radius:
                bullets_to_remove.append(bullet)
                asteroids_to_remove.append(asteroid)
                new_asteroids.extend(asteroid.split())
                sound_manager.play("explosion")

                if bullet.owner is player1:
                    player1.score += C.ASTEROID_POINTS[asteroid.size]
                elif bullet.owner is player2:
                    player2.score += C.ASTEROID_POINTS[asteroid.size]

    for b in bullets_to_remove:
        if b in bullets:
            bullets.remove(b)
    for a in asteroids_to_remove:
        if a in asteroids:
            asteroids.remove(a)
    asteroids.extend(new_asteroids)

    # 2. Ships vs asteroids
    for ship in (player1, player2):
        if not ship.alive:
            continue
        for asteroid in asteroids:
            if distance(ship.pos, asteroid.pos) < ship.radius + asteroid.radius:
                ship.hit()
                if asteroid in asteroids:
                    asteroids.remove(asteroid)
                    asteroids.extend(asteroid.split())
                    sound_manager.play("explosion")
                break

    # 3. Bullets vs ships (PvP)
    for bullet in list(bullets):
        for ship in (player1, player2):
            if bullet.owner is ship or not ship.alive:
                continue  # ships can't be hit by their own bullets
            if distance(bullet.pos, ship.pos) < ship.radius + bullet.radius:
                ship.hit()
                if bullet in bullets:
                    bullets.remove(bullet)
                if bullet.owner is player1:
                    player1.score += C.PVP_BULLET_BONUS
                elif bullet.owner is player2:
                    player2.score += C.PVP_BULLET_BONUS


# ============================================================
# HIGH SCORES (pandas)
# ============================================================
def load_highscores():
    if os.path.isfile(C.HIGHSCORE_FILE):
        try:
            return pd.read_csv(C.HIGHSCORE_FILE)
        except Exception:
            pass
    return pd.DataFrame(columns=["timestamp", "player", "score"])


def save_highscores(df):
    try:
        df.to_csv(C.HIGHSCORE_FILE, index=False)
    except Exception as e:
        print(f"[highscores] could not save: {e}")


def record_scores(df, p1_score, p2_score):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    new_rows = pd.DataFrame([
        {"timestamp": now, "player": "Player 1", "score": p1_score},
        {"timestamp": now, "player": "Player 2", "score": p2_score},
    ])
    df = pd.concat([df, new_rows], ignore_index=True)
    save_highscores(df)
    return df


def top_scores(df, n=5):
    if df.empty:
        return df
    return df.sort_values("score", ascending=False).head(n)


# ============================================================
# DRAWING: BACKGROUND / HUD / MENU / GAME OVER
# ============================================================
def draw_background(surface):
    surface.fill(C.BACKGROUND_COLOR)


def draw_life_icon(surface, x, y, color):
    pygame.draw.polygon(
        surface, color,
        [(x, y - 10), (x - 8, y + 8), (x + 8, y + 8)],
        width=2,
    )


def draw_hud(surface, player1, player2):
    p1_text = font_med.render(f"P1 Score: {player1.score}", True, C.PLAYER1_COLOR)
    surface.blit(p1_text, (20, 15))
    for i in range(player1.lives):
        draw_life_icon(surface, 24 + i * 26, 55, C.PLAYER1_COLOR)

    p2_text = font_med.render(f"P2 Score: {player2.score}", True, C.PLAYER2_COLOR)
    surface.blit(p2_text, (C.WIDTH - p2_text.get_width() - 20, 15))
    for i in range(player2.lives):
        draw_life_icon(surface, C.WIDTH - 30 - i * 26, 55, C.PLAYER2_COLOR)


def draw_menu(surface, highscores_df):
    surface.fill(C.BACKGROUND_COLOR)
    draw_centered_text(surface, "ASTEROIDS", font_big, C.MENU_TITLE_COLOR, C.HEIGHT // 2 - 180)
    draw_centered_text(surface, "2 Player Edition", font_med, C.MENU_TEXT_COLOR, C.HEIGHT // 2 - 120)

    # "Play" button
    button_rect = pygame.Rect(0, 0, 220, 60)
    button_rect.center = (C.WIDTH // 2, C.HEIGHT // 2 - 30)
    mouse_pos = pygame.mouse.get_pos()
    hovered = button_rect.collidepoint(mouse_pos)
    color = C.MENU_HIGHLIGHT_COLOR if hovered else C.MENU_TEXT_COLOR
    pygame.draw.rect(surface, color, button_rect, width=3, border_radius=8)
    draw_centered_text(surface, "PLAY", font_med, color, button_rect.centery + 2)

    draw_centered_text(surface, "Click PLAY or press ENTER / SPACE to start", font_small,
                        C.GREY, C.HEIGHT // 2 + 50)

    # Controls reminder
    p1_line = "Player 1: A / D rotate, W thrust, SPACE shoot"
    p2_line = "Player 2: Left/Right rotate, Up thrust, RIGHT CTRL shoot"
    draw_centered_text(surface, p1_line, font_small, C.PLAYER1_COLOR, C.HEIGHT // 2 + 90)
    draw_centered_text(surface, p2_line, font_small, C.PLAYER2_COLOR, C.HEIGHT // 2 + 115)

    # Top scores
    draw_centered_text(surface, "Top Scores", font_small, C.GREY, C.HEIGHT // 2 + 160)
    top = top_scores(highscores_df, 3)
    y = C.HEIGHT // 2 + 185
    for _, row in top.iterrows():
        line = f"{row['player']:<10} {int(row['score']):>6}"
        draw_centered_text(surface, line, font_small, C.GREY, y)
        y += 22

    return button_rect


def draw_game_over(surface, player1, player2, highscores_df):
    surface.fill(C.BACKGROUND_COLOR)
    draw_centered_text(surface, "GAME OVER", font_big, C.WHITE, C.HEIGHT // 2 - 160)

    draw_centered_text(surface, f"Player 1 Score: {player1.score}", font_med, C.PLAYER1_COLOR, C.HEIGHT // 2 - 90)
    draw_centered_text(surface, f"Player 2 Score: {player2.score}", font_med, C.PLAYER2_COLOR, C.HEIGHT // 2 - 55)

    if player1.score > player2.score:
        winner_text, winner_color = "Player 1 Wins!", C.PLAYER1_COLOR
    elif player2.score > player1.score:
        winner_text, winner_color = "Player 2 Wins!", C.PLAYER2_COLOR
    else:
        winner_text, winner_color = "It's a Tie!", C.WHITE
    draw_centered_text(surface, winner_text, font_med, winner_color, C.HEIGHT // 2 - 10)

    draw_centered_text(surface, "Top Scores", font_small, C.GREY, C.HEIGHT // 2 + 40)
    top = top_scores(highscores_df, 5)
    y = C.HEIGHT // 2 + 70
    for _, row in top.iterrows():
        line = f"{row['player']:<10} {int(row['score']):>6}   {row['timestamp']}"
        draw_centered_text(surface, line, font_small, C.GREY, y)
        y += 24

    draw_centered_text(surface, "Press R to play again or ESC to quit", font_small, C.WHITE, C.HEIGHT - 50)
