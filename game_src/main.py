"""
Space Invaders Game (Pygbag Web-Ready Edition - FPS-Optimized + Throttled Audio + Restart)
Author: Kaleb Jeng
Date: 2/24/2026

ART CREDITS:
https://opengameart.org/content/assets-for-a-space-invader-like-game
https://opengameart.org/content/space-background-1

PYGBAG NOTES:
- Rename/keep this file as `main.py` inside your game folder.
- Uses `.ogg` audio files (`alienshoot1.ogg` and
  `dream-protocol-space-invaders-classic-arcade-game-116826.ogg`) with cooldown
  throttling to avoid WebAudio voice piling/stutter.
- On web (emscripten), finishing or dying calls `handleGameOver(points)` on the parent page.
- Press ENTER on death/victory to restart cleanly; press ESC or close window to quit.
"""
# Imports and Initializations --------------------------------------------------
import asyncio
import math
import sys
from math import floor
from random import choice, randint, randrange
import pygame

IS_WEB = (sys.platform == "emscripten")

# Set to True to skip Waves 1-12 and jump straight into Level 13 boss testing.
BOSS_ONLY_TEST = False

pygame.init()
try:
    pygame.mixer.init()
except Exception:
    pass

# Constants --------------------------------------------------------------------
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
kills_to_power = 50
enemy_fire_rate = 60 * 2 - 1
player_max_speed = 10
bullet_color = (255, 255, 51)
split_bullet_color = (255, 176, 0)
bullet_size = (5, 5)
power_length = 60 * 5

# Pygame Setup & File Loading --------------------------------------------------
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption('Space Invaders!')

BG_IMG = pygame.image.load("Images/stars.png").convert()
if BG_IMG.get_size() != (SCREEN_WIDTH, SCREEN_HEIGHT):
    BG_IMG = pygame.transform.smoothscale(BG_IMG, (SCREEN_WIDTH, SCREEN_HEIGHT))

PLAYER_IMGS = [
    pygame.image.load("Images/player.png"),
    pygame.image.load("Images/player_1.png"),
    pygame.image.load("Images/player_flash.png"),
]
for i in range(len(PLAYER_IMGS)):
    PLAYER_IMGS[i] = PLAYER_IMGS[i].convert_alpha()
PLAYER_MASKS = [pygame.mask.from_surface(img) for img in PLAYER_IMGS]

GREEN_ENEMY_IMGS = [
    pygame.image.load("Images/green.png"),
    pygame.image.load("Images/green_1.png"),
]
for i in range(len(GREEN_ENEMY_IMGS)):
    GREEN_ENEMY_IMGS[i] = GREEN_ENEMY_IMGS[i].convert_alpha()

YELLOW_ENEMY_IMGS = [
    pygame.image.load("Images/yellow.png"),
    pygame.image.load("Images/yellow_1.png"),
]
for i in range(len(YELLOW_ENEMY_IMGS)):
    YELLOW_ENEMY_IMGS[i] = YELLOW_ENEMY_IMGS[i].convert_alpha()

RED_ENEMY_IMGS = [
    pygame.image.load("Images/red.png"),
    pygame.image.load("Images/red_1.png"),
]
for i in range(len(RED_ENEMY_IMGS)):
    RED_ENEMY_IMGS[i] = RED_ENEMY_IMGS[i].convert_alpha()

GREEN_ENEMY_MASKS = [pygame.mask.from_surface(img) for img in GREEN_ENEMY_IMGS]
YELLOW_ENEMY_MASKS = [pygame.mask.from_surface(img) for img in YELLOW_ENEMY_IMGS]
RED_ENEMY_MASKS = [pygame.mask.from_surface(img) for img in RED_ENEMY_IMGS]

BOSS_1_IMGS = [
    pygame.image.load("Images/Emerald Vanguard/1.png"),
    pygame.image.load("Images/Emerald Vanguard/2.png"),
    pygame.image.load("Images/Emerald Vanguard/3.png"),
    pygame.image.load("Images/Emerald Vanguard/4.png"),
]
for i in range(len(BOSS_1_IMGS)):
    BOSS_1_IMGS[i] = BOSS_1_IMGS[i].convert_alpha()
    w, h = BOSS_1_IMGS[i].get_width(), BOSS_1_IMGS[i].get_height()
    BOSS_1_IMGS[i] = pygame.transform.scale(BOSS_1_IMGS[i], (int(w * 0.25), int(h * 0.25)))

BOSS_2_IMGS = [
    pygame.image.load("Images/Crimson Blaster/1.png"),
    pygame.image.load("Images/Crimson Blaster/2.png"),
    pygame.image.load("Images/Crimson Blaster/3.png"),
    pygame.image.load("Images/Crimson Blaster/4.png"),
]
for i in range(len(BOSS_2_IMGS)):
    BOSS_2_IMGS[i] = BOSS_2_IMGS[i].convert_alpha()
    w, h = BOSS_2_IMGS[i].get_width(), BOSS_2_IMGS[i].get_height()
    BOSS_2_IMGS[i] = pygame.transform.scale(BOSS_2_IMGS[i], (int(w * 0.25), int(h * 0.25)))

clock = pygame.time.Clock()

# Fonts
font_name = pygame.font.match_font('consolas')
my_font = pygame.font.Font(font_name, 30)
level_font = pygame.font.Font(None, 30)

# Audio (throttled .ogg playback for Pygbag WebAudio stability) ----------------
SHOOT_SOUND_PATH = "alienshoot1.ogg"
MUSIC_PATH = "dream-protocol-space-invaders-classic-arcade-game-116826.ogg"
AUDIO_READY = pygame.mixer.get_init() is not None

try:
    SHOOT_SOUND = pygame.mixer.Sound(SHOOT_SOUND_PATH) if AUDIO_READY else None
    if SHOOT_SOUND is not None:
        SHOOT_SOUND.set_volume(0.35)
except Exception:
    SHOOT_SOUND = None

try:
    MUSIC_SOUND = pygame.mixer.Sound(MUSIC_PATH) if AUDIO_READY else None
    if MUSIC_SOUND is not None:
        MUSIC_SOUND.set_volume(0.25)
except Exception:
    MUSIC_SOUND = None

_last_shoot_sound_ms = 0
SHOOT_COOLDOWN_MS = 85

def play_shoot_sound():
    global _last_shoot_sound_ms
    if SHOOT_SOUND is None:
        return
    now = pygame.time.get_ticks()
    if now - _last_shoot_sound_ms < SHOOT_COOLDOWN_MS:
        return
    _last_shoot_sound_ms = now
    try:
        SHOOT_SOUND.play()
    except Exception:
        pass

def start_music():
    if not AUDIO_READY or MUSIC_SOUND is None:
        return
    try:
        pygame.mixer.stop()
        MUSIC_SOUND.play(-1)
    except Exception:
        pass

def stop_audio():
    if not AUDIO_READY:
        return
    try:
        pygame.mixer.stop()
    except Exception:
        pass

# HUD Text Cache ---------------------------------------------------------------
_text_cache = {}

def get_cached_text(text, color=(255, 255, 255), font=None):
    if font is None:
        font = my_font
    key = (id(font), text, color)
    surf = _text_cache.get(key)
    if surf is None:
        surf = font.render(text, True, color)
        if len(_text_cache) > 256:
            _text_cache.clear()
        _text_cache[key] = surf
    return surf

# Variables --------------------------------------------------------------------
enemy_killed = 0
power_count = 0
power_killed = 0

power_on = False
count = 0
non_power_kills = 0
enemies_not_killed = 0
deaths = 0
points = 0
points_per_green = 10
points_per_yellow = 25
points_per_red = 50
points_per_boss_hit = 10
points_per_boss_kill = 500
points_per_wipe_kill = 10
points_per_powerup = 25

split_bullets = 0
status = 1
start11 = False
update_speed = 1
power_chance = 1
power_chance_before_switch = 0
level_13_setup = False
current_boss = None
boss = 1
spawn_boss = False
total_bosses = 2
boss_kills = 0

boss_names = [
    "",
    "EMERALD VANGUARD",
    "CRIMSON BLASTER",
    "COBALT SENTRY",
    "AMBER SPLITTER",
    "AMETHYST DISRUPTOR",
    "SOLAR FLARE",
    "PLATINUM SENTINEL",
    "ONYX PHANTOM",
    "FROSTBITE WEAVER",
    "CORAL SWARM",
    "MIDAS TITAN",
    "SUPERNOVA ARCHON",
    "GLITCH",
]

# Helper for Web Leaderboard & Mobile Controls Bridge -------------------------
def submit_score_to_web(score):
    """Calls JavaScript handleGameOver(score) on the host webpage when running in Pygbag."""
    if IS_WEB:
        try:
            import platform
            win = platform.window
            if hasattr(win, "parent") and hasattr(win.parent, "handleGameOver"):
                win.parent.handleGameOver(int(score))
            elif hasattr(win, "handleGameOver"):
                win.handleGameOver(int(score))
        except Exception as e:
            print(f"Leaderboard callback error: {e}")

def get_mobile_controls():
    default = {"left": False, "right": False, "up": False, "down": False, "fire": False, "enter": False}
    if not IS_WEB:
        return default
    try:
        import platform
        win = platform.window
        ctrl = getattr(getattr(win, "parent", None), "mobileControls", None) or getattr(win, "mobileControls", None)
        if ctrl is None:
            return default
        return {k: bool(getattr(ctrl, k, False)) for k in default}
    except Exception:
        return default

# Sprite Groups ----------------------------------------------------------------
player_group = pygame.sprite.Group()
bullet_group = pygame.sprite.Group()
wipe_bullet_group = pygame.sprite.Group()
enemy_bullet_group = pygame.sprite.Group()
enemy_group = pygame.sprite.Group()
bar_group = pygame.sprite.Group()
heart_group = pygame.sprite.Group()
power_group = pygame.sprite.Group()
boss_shield_group = pygame.sprite.Group()
boss_bullet_group = pygame.sprite.Group()
boss_group = pygame.sprite.Group()

# Bullet Cache -----------------------------------------------------------------
_bullet_cache = {}

def get_bullet_assets(size, color):
    key = (size, color)
    if key not in _bullet_cache:
        surf = pygame.Surface(size)
        surf.fill(color)
        mask = pygame.mask.from_surface(surf)
        _bullet_cache[key] = (surf, mask)
    return _bullet_cache[key]

# Swept Collision Helper -------------------------------------------------------
def _segment_hits_rect(x0, y0, x1, y1, rect, pad=4):
    expanded = rect.inflate(pad * 2, pad * 2)
    if expanded.collidepoint(x0, y0) or expanded.collidepoint(x1, y1):
        return True
    steps = max(1, int(math.hypot(x1 - x0, y1 - y0) // max(4, pad)))
    for i in range(1, steps):
        t = i / steps
        if expanded.collidepoint(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t):
            return True
    return False

# Bullet & Collision Optimization Helpers --------------------------------------
MAX_PLAYER_BULLETS = 120
MAX_ENEMY_BULLETS = 80
MAX_BOSS_BULLETS = 120
MAX_WIPE_BULLETS = 60

def _build_spatial_grid(sprites, cell_size=96):
    grid = {}
    for sp in sprites:
        if not sp.alive():
            continue
        r = sp.rect
        x0 = r.left // cell_size
        x1 = r.right // cell_size
        y0 = r.top // cell_size
        y1 = r.bottom // cell_size
        for cx in range(x0, x1 + 1):
            for cy in range(y0, y1 + 1):
                grid.setdefault((cx, cy), []).append(sp)
    return grid

def _query_grid(grid, rect, cell_size=96):
    seen = set()
    out = []
    x0 = rect.left // cell_size
    x1 = rect.right // cell_size
    y0 = rect.top // cell_size
    y1 = rect.bottom // cell_size
    for cx in range(x0, x1 + 1):
        for cy in range(y0, y1 + 1):
            for sp in grid.get((cx, cy), ()):
                sid = id(sp)
                if sid not in seen and sp.alive():
                    seen.add(sid)
                    out.append(sp)
    return out

def _trim_oldest(group, max_len):
    n = len(group)
    if n <= max_len:
        return
    overflow = n - max_len
    for sp in list(group)[:overflow]:
        sp.kill()

def resolve_wave_collisions():
    """Single-pass spatial-grid collision resolution for bullets, enemies, and player."""
    global enemy_killed, power_count, power_killed, power_on, non_power_kills, points, deaths, enemies_not_killed

    enemies = [e for e in enemy_group if e.alive()]
    bullets = [b for b in bullet_group if b.alive()]
    enemy_bullets = [b for b in enemy_bullet_group if b.alive()]

    if enemies and bullets:
        enemy_grid = _build_spatial_grid(enemies, 96)
        hit_enemies = set()
        for b in bullets:
            if not b.alive():
                continue
            candidates = _query_grid(enemy_grid, b.rect, 96)
            for e in candidates:
                if id(e) in hit_enemies or not e.alive():
                    continue
                if e.rect.colliderect(b.rect):
                    hit_enemies.add(id(e))
                    enemy_killed += 1
                    if isinstance(e, Enemy_Red):
                        points += points_per_red
                    elif isinstance(e, Enemy_Yellow):
                        points += points_per_yellow
                    else:
                        points += points_per_green
                    if b.powered:
                        power_killed += 1
                    else:
                        b.kill()
                        non_power_kills += 1
                        if non_power_kills == kills_to_power:
                            non_power_kills = 0
                            power_on = True
                    e.kill()
                    break

    bullets = [b for b in bullets if b.alive()]
    enemy_bullets = [b for b in enemy_bullets if b.alive()]
    if bullets and enemy_bullets:
        eb_grid = _build_spatial_grid(enemy_bullets, 64)
        for b in bullets[:40]:
            if not b.alive():
                continue
            for eb in _query_grid(eb_grid, b.rect, 64):
                if eb.alive() and eb.rect.colliderect(b.rect):
                    eb.kill()
                    if not b.powered:
                        b.kill()
                        break

    enemy_bullets = [b for b in enemy_bullets if b.alive()]
    if player is not None and player.alive():
        p_rect = player.rect
        for eb in enemy_bullets:
            if eb.alive() and eb.rect.colliderect(p_rect):
                deaths += 1
                player.flash()
                bullet_group.empty()
                eb.kill()
                break
        for e in enemies:
            if e.alive() and e.rect.colliderect(p_rect) and pygame.sprite.collide_mask(e, player):
                player.flash()
                deaths += 1
                bullet_group.empty()
                e.kill()

def resolve_boss_collisions():
    """Secondary spatial-grid collision resolution for enemies/bullets in Level 13."""
    global enemy_killed, points, deaths

    bullets = [b for b in bullet_group if b.alive()]
    enemies = [e for e in enemy_group if e.alive()]
    shields = [s for s in boss_shield_group if s.alive()]
    bosses = [b for b in boss_group if b.alive()]
    b_bullets = [b for b in boss_bullet_group if b.alive()]
    e_bullets = [b for b in enemy_bullet_group if b.alive()]

    if bullets and enemies:
        enemy_grid = _build_spatial_grid(enemies, 96)
        hit_enemies = set()
        for b in bullets:
            if not b.alive():
                continue
            for e in _query_grid(enemy_grid, b.rect, 96):
                if id(e) in hit_enemies or not e.alive():
                    continue
                if e.rect.colliderect(b.rect):
                    hit_enemies.add(id(e))
                    enemy_killed += 1
                    points += (
                        points_per_red if isinstance(e, Enemy_Red)
                        else (points_per_yellow if isinstance(e, Enemy_Yellow) else points_per_green)
                    )
                    if not b.powered:
                        b.kill()
                    e.kill()
                    break

    if bullets and e_bullets:
        eb_grid = _build_spatial_grid(e_bullets, 64)
        for b in bullets[:40]:
            if not b.alive():
                continue
            for eb in _query_grid(eb_grid, b.rect, 64):
                if eb.alive() and eb.rect.colliderect(b.rect):
                    eb.kill()
                    if not b.powered:
                        b.kill()
                        break

    if player is not None and player.alive():
        p_rect = player.rect
        for bb in b_bullets:
            if bb.alive() and bb.rect.colliderect(p_rect):
                deaths += 1
                player.flash()
                bullet_group.empty()
                boss_bullet_group.empty()
                break
        for eb in e_bullets:
            if eb.alive() and eb.rect.colliderect(p_rect):
                deaths += 1
                player.flash()
                bullet_group.empty()
                eb.kill()
                break
        for s in shields:
            if s.alive() and s.rect.colliderect(p_rect) and pygame.sprite.collide_mask(s, player):
                deaths += 1
                player.flash()
                bullet_group.empty()
                break
        for boss_obj in bosses:
            if boss_obj.alive() and boss_obj.rect.colliderect(p_rect) and pygame.sprite.collide_mask(boss_obj, player):
                deaths += 1
                player.flash()
                bullet_group.empty()
                break
        for e in enemies:
            if e.alive() and e.rect.colliderect(p_rect) and pygame.sprite.collide_mask(e, player):
                deaths += 1
                player.flash()
                bullet_group.empty()
                e.kill()
                break

# Object Setup -----------------------------------------------------------------
class Player(pygame.sprite.Sprite):
    def __init__(self, x, y, speed):
        super().__init__()
        self.images = PLAYER_IMGS
        self.masks = PLAYER_MASKS
        self.image_idx = 0
        self.image = PLAYER_IMGS[0]
        self.speed = speed
        self.rect = PLAYER_IMGS[0].get_rect()
        self.rect.center = (x, y)
        self.mask = PLAYER_MASKS[0]
        self.flash_timer = 0
        self.shoot_timer = 0
        self.shoot_cooldown = 0
        player_group.add(self)

    def _set_image(self, idx):
        if self.image_idx != idx:
            self.image_idx = idx
            self.image = self.images[idx]
            self.mask = self.masks[idx]

    def flash(self):
        self._set_image(2)
        self.flash_timer = 6

    def shoot(self):
        global split_bullets, status
        if self.shoot_cooldown > 0:
            return
        self.shoot_cooldown = 8 if status == 13 else 4

        if split_bullets > 0:
            split_bullets -= 1
            if status == 13:
                SplitBullet(self.rect.centerx, self.rect.centery, 12, 0, split_bullet_color)
            else:
                SplitBullet(self.rect.centerx, self.rect.centery, 5, 0, split_bullet_color)
        else:
            if status == 13:
                Bullet(self.rect.centerx, self.rect.centery, 12, bullet_color)
            else:
                Bullet(self.rect.centerx, self.rect.centery, 5, bullet_color, bullet_size == (15, 15))

        if status != 12:
            play_shoot_sound()
        if self.flash_timer == 0:
            self._set_image(1)
        self.shoot_timer = 6

    def update(self):
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1

        if self.rect.centery > SCREEN_HEIGHT:
            self.rect.centery = SCREEN_HEIGHT
        if self.rect.centery < 0:
            self.rect.centery = 0
        if self.rect.centerx > SCREEN_WIDTH:
            self.rect.centerx = SCREEN_WIDTH
        if self.rect.centerx < 0:
            self.rect.centerx = 0

        if self.flash_timer > 0:
            self.flash_timer -= 1
            if self.flash_timer == 0:
                self._set_image(1 if self.shoot_timer > 0 else 0)
        elif self.shoot_timer > 0:
            self.shoot_timer -= 1
            if self.shoot_timer == 0:
                self._set_image(0)
        else:
            self._set_image(0)


class BasicBullet(pygame.sprite.Sprite):
    def __init__(self, x, y, size, speed, sidespeed, color, powered=False):
        super().__init__()
        cached_surf, cached_mask = get_bullet_assets(size, color)
        self.image = cached_surf
        self.mask = cached_mask
        self.speed = speed
        self.sidespeed = sidespeed
        self.color = color
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.powered = powered
        self.x = x
        self.y = y
        self.prev_x = x
        self.prev_y = y

    def update(self, kill=True, vx=False, vy=False):
        self.prev_x = self.rect.centerx
        self.prev_y = self.rect.centery
        if (
            self.rect.bottom < 0
            or self.rect.top > SCREEN_HEIGHT
            or self.rect.left > SCREEN_WIDTH
            or self.rect.right < 0
        ) and kill:
            self.kill()
        else:
            if (not vx) and (not vy):
                self.y -= self.speed
                self.x += self.sidespeed
                self.rect.centery = self.y
                self.rect.centerx = self.x
            else:
                self.y += vy
                self.x += vx
                self.rect.centery = self.y
                self.rect.centerx = self.x


class Bullet(BasicBullet):
    def __init__(self, x, y, speed, color, powered=False):
        super().__init__(x, y, bullet_size, speed, 0, color, powered)
        bullet_group.add(self)

    def update(self):
        super().update()


class SplitBullet(BasicBullet):
    def __init__(self, x, y, speed, sidespeed, color, split=True):
        super().__init__(x, y, bullet_size, speed, sidespeed, color, (bullet_size == (15, 15)))
        if split:
            SplitBullet(x, y, speed, speed * 0.75, color, False)
            SplitBullet(x, y, speed, speed * -0.75, color, False)
        bullet_group.add(self)

    def update(self):
        super().update()


class WipeBullet(BasicBullet):
    def __init__(self, x, y, speed, color, enemy):
        super().__init__(x, y, (5, 5), speed, 0, color)
        self.enemy = enemy
        self.x = x
        self.y = y
        wipe_bullet_group.add(self)

    def update(self):
        dx = self.enemy.rect.centerx - self.rect.centerx
        dy = self.enemy.rect.centery - self.rect.centery
        distance = math.hypot(dx, dy)

        if distance > 0:
            distance_ratio = distance / (SCREEN_WIDTH / 2)
            current_speed = self.speed * (0.4 + (distance_ratio ** 2)) * 2 + 1
            current_speed = min(current_speed, self.speed * 3)
            vx = (dx / distance) * current_speed
            vy = (dy / distance) * current_speed
        else:
            vx, vy = 0, 0

        super().update(False, vx, vy)
        if self.rect.colliderect(self.enemy.rect):
            global points
            self.enemy.kill()
            points += points_per_wipe_kill
            self.kill()


class EnemyBullet(BasicBullet):
    def __init__(self, x, y, speed, color):
        super().__init__(x, y, (5, 5), speed, 0, (247, 174, 6))
        enemy_bullet_group.add(self)

    def update(self):
        super().update()
        if not self.alive():
            return
        if self.rect.colliderect(player.rect):
            global deaths
            deaths += 1
            player.flash()
            bullet_group.empty()
            self.kill()


class Enemy(pygame.sprite.Sprite):
    def __init__(self, x, y, images, speed, masks=None):
        super().__init__()
        self.images = images
        self.masks = masks if masks is not None else [pygame.mask.from_surface(img) for img in images]
        self.image = self.images[0]
        self.image_count = 0
        self.speed_multiplier = 1
        self.move_count = 0
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.x, self.y = x, y
        self.speed = speed
        self.current_image = 0
        enemy_group.add(self)
        self.mask = self.masks[0]

    def animate(self):
        self.current_image += 0.1
        image_num = floor(self.current_image) % 2
        self.image = self.images[image_num]
        if image_num != self.image_count:
            self.mask = self.masks[image_num]
            self.image_count = image_num

    def on_screen(self):
        if self.rect.top > SCREEN_HEIGHT:
            enemy_group.remove(self)
            self.kill()

    def check_hit(self):
        return

    def update(self, right=False, left=False):
        self.animate()
        self.on_screen()
        if not self.alive():
            return
        self.check_hit()
        if not self.alive():
            return
        self.move_count += 1
        if self.rect.centery > SCREEN_HEIGHT:
            global enemies_not_killed
            enemies_not_killed += 1
            self.kill()
            enemy_group.remove(self)
            return
        self.u += update_speed
        self.y += floor(self.current_image) % 2 * self.speed_multiplier
        self.x += self.direction * self.speed_multiplier
        self.rect.y = self.y
        self.rect.x = self.x
        if (right != False) and (left != False):
            if self.rect.centerx > right:
                self.direction = -1
            elif self.rect.centerx < left:
                self.direction = 1


class Enemy_Green(Enemy):
    def __init__(self, x, y, speed=1):
        super().__init__(x, y, GREEN_ENEMY_IMGS, speed, GREEN_ENEMY_MASKS)
        self.u = 0
        self.direction = 0

    def update(self):
        super().update()


class Enemy_Yellow(Enemy):
    def __init__(self, x, y, speed=1, x_direction=1):
        super().__init__(x, y, YELLOW_ENEMY_IMGS, speed, YELLOW_ENEMY_MASKS)
        if x < 500:
            x_direction = -1
        self.direction = x_direction
        self.u = 0

    def update(self):
        super().update(0.9 * SCREEN_WIDTH, 0.1 * SCREEN_WIDTH)


class Enemy_Red(Enemy):
    def __init__(self, x, y, speed=1, x_direction=1):
        super().__init__(x, y, RED_ENEMY_IMGS, speed, RED_ENEMY_MASKS)
        self.direction = x_direction
        self.u = 0
        self.count = randint(0, enemy_fire_rate)

    def update(self):
        super().update(player.rect.centerx, player.rect.centerx)
        if not self.alive():
            return
        self.count += 1
        if self.count > enemy_fire_rate:
            EnemyBullet(self.rect.centerx, self.rect.centery, -5, bullet_color)
            self.count = 0
            play_shoot_sound()


class Bar(pygame.sprite.Sprite):
    def __init__(self, x=80, y=30, width=150, height=15, color=(255, 255, 255)):
        super().__init__()
        self.image = pygame.Surface((width, height))
        self.image.fill(color)
        self.rect = self.image.get_rect()
        self.rect.left = x
        self.rect.top = y
        bar_group.add(self)


class Progress_Bar(Bar):
    def __init__(self, x=80, y=30, width=10, height=15, color=(255, 51, 255)):
        super().__init__(x, y, width, height, color)
        self.length = 0
        self._last_state = None
        self._base_surf = pygame.Surface((150, 15))

    def update(self):
        global power_count, power_length, status, current_boss
        fill_color = (255, 51, 255)
        if status != 13:
            if power_count > 0:
                self.length = 150 * power_count / power_length
            else:
                self.length = 150 * non_power_kills / kills_to_power
        else:
            if level_13_setup and current_boss is not None:
                self.length = 150 * max(0, current_boss.health) / current_boss.maxhealth
                fill_color = current_boss.color

        bar_width = max(1, min(150, int(self.length)))
        state = (bar_width, fill_color)
        if state != self._last_state:
            self._last_state = state
            self._base_surf.fill(fill_color)
            self.image = self._base_surf.subsurface((0, 0, bar_width, 15))
            self.rect = self.image.get_rect(topleft=(80, 30))


class Heart(pygame.sprite.Sprite):
    def __init__(self, version):
        super().__init__()
        self.image = pygame.Surface((30, 30))
        self.image.fill((255, 51, 51))
        self.rect = self.image.get_rect()
        self.rect.left = 800 + version * 30 * 2
        self.rect.top = 22.5
        self.version = version
        heart_group.add(self)

    def update(self):
        global status
        if status == 13:
            self.rect.left = 800 + (self.version - 2) * 30 * 2
            if enemies_not_killed + deaths > 4 - self.version:
                self.kill()
        else:
            if enemies_not_killed + deaths > 2 - self.version:
                self.kill()


class PowerUp(pygame.sprite.Sprite):
    def __init__(self, effect, color=(51, 255, 51), speed=-2):
        super().__init__()
        self.color = color
        self.base_image = pygame.Surface((20, 20))
        self.base_image.fill(color)
        self.flash_image = pygame.Surface((20, 20))
        self.flash_image.fill((0, 255, 255))
        self.image = self.base_image
        self.rect = self.image.get_rect()
        self.rect.left = randrange(100, 900)
        self.rect.top = randrange(0, 200)
        self.speed = speed
        self.effect = effect
        self.current_image = 0
        self.magnetized = False
        power_group.add(self)

    def on_screen(self):
        if self.rect.top > SCREEN_HEIGHT:
            self.kill()

    def update(self):
        self.on_screen()
        if not self.alive():
            return
        if self.magnetized:
            self.xdirection = -1 if self.rect.centerx > player.rect.centerx else 1
            self.ydirection = -1 if self.rect.centery > player.rect.centery else 1
            self.rect.centerx -= self.speed * self.xdirection * 2
            self.rect.centery -= self.speed * self.ydirection * 2
        else:
            self.rect.y -= self.speed

        self.current_image += 0.1
        self.image = self.flash_image if (0.3 > self.current_image % 1) else self.base_image

        if self.rect.colliderect(player.rect):
            global points
            self.effect()
            points += points_per_powerup
            self.kill()


class shield(pygame.sprite.Sprite):
    def __init__(self, color=(15, 0, 115), x=-200, y=-200, radius=20):
        super().__init__()
        self.base_color = color
        self.red_diff = (0 - 15) / 4
        self.green_diff = (200 - 0) / 4
        self.blue_diff = (200 - 115) / 4
        self.radius = radius
        self.gap = 2
        self.surface_radius = int(radius + (9 * self.gap) + 4)
        self.surface_size = self.surface_radius * 2
        self.normal_image = self._build_surface(flashing=False)
        self.flash_image = self._build_surface(flashing=True)
        self.normal_mask = pygame.mask.from_surface(self.normal_image)
        self.flash_mask = pygame.mask.from_surface(self.flash_image)
        self.image = self.normal_image
        self.mask = self.normal_mask
        self.rect = self.image.get_rect(center=(x, y))
        power_group.add(self)
        self.current_image = 0

    def _build_surface(self, flashing=False):
        surf = pygame.Surface((self.surface_size, self.surface_size), pygame.SRCALPHA)
        local_center = (self.surface_radius, self.surface_radius)
        alpha_layers = [40, 70, 85, 135, 160, 180, 200, 210, 215, 220]
        base_r, base_g, base_b = self.base_color
        for i in range(10):
            current_radius = int(self.radius + (i * self.gap))
            current_alpha = alpha_layers[i]
            if flashing:
                draw_color = (0, 150, 150, current_alpha)
            elif i >= 5:
                gradient_step = i - 6
                r = max(min(int(base_r + (gradient_step * self.red_diff)), 255), 0)
                g = max(min(int(base_g + (gradient_step * self.green_diff)), 255), 0)
                b = max(min(int(base_b + (gradient_step * self.blue_diff)), 255), 0)
                draw_color = (r, g, b, current_alpha)
            else:
                draw_color = (base_r, base_g, base_b, current_alpha)
            pygame.draw.circle(surf, draw_color, local_center, current_radius, width=2)
        return surf

    def update(self):
        self.current_image += 0.01
        is_flashing = (0.02 > self.current_image % 1)
        if is_flashing:
            self.image = self.flash_image
            self.mask = self.flash_mask
        else:
            self.image = self.normal_image
            self.mask = self.normal_mask
        self.rect.center = (player.rect.centerx, player.rect.centery)
        self.check_hit()

    def check_hit(self):
        if pygame.sprite.spritecollide(self, enemy_bullet_group, True, pygame.sprite.collide_circle):
            self.kill()
            return
        if status == 13:
            for bullet in list(boss_bullet_group):
                if self.rect.colliderect(bullet.rect):
                    for bullet2 in list(boss_bullet_group):
                        if math.hypot(bullet2.rect.centerx - self.rect.centerx, bullet2.rect.centery - self.rect.centery) < 30:
                            bullet2.kill()
                    self.kill()
                    return
        if pygame.sprite.spritecollide(self, enemy_group, True, pygame.sprite.collide_circle):
            self.kill()


# Power-Up Functions -----------------------------------------------------------
def wipe(time=3):
    enemys = enemy_group.sprites()
    for enemy in enemys:
        WipeBullet(randrange(100, SCREEN_WIDTH - 100), SCREEN_HEIGHT * 6 / 7 + enemy.rect.centery, 5, (51, 255, 51), enemy)
    if time > 0:
        wipe(time - 1)


def new_life():
    global deaths, status
    lives = deaths + enemies_not_killed
    if status == 13:
        if lives == 1:
            deaths -= 1
            Heart(4)
        elif lives == 2:
            deaths -= 1
            Heart(3)
        elif lives == 3:
            deaths -= 1
            Heart(2)
        elif lives == 4:
            deaths -= 1
            Heart(1)
    else:
        if lives == 1:
            deaths -= 1
            Heart(2)
        elif lives == 2:
            deaths -= 1
            Heart(1)


def shield_player():
    shield()


def faster():
    global player
    player.speed = min(player.speed * 1.1, player_max_speed)


def laser():
    global power_on, non_power_kills
    power_on = True
    non_power_kills = 0


def split():
    global split_bullets
    split_bullets = 10 if split_bullets <= 0 else split_bullets + 10
    if power_count > 0:
        split_bullets *= 2


def slowfield():
    for enemy in enemy_group.sprites():
        enemy.speed_multiplier = enemy.speed_multiplier * 0.7


def magnetize():
    for powerup in power_group.sprites():
        powerup.magnetized = True


# Wave Functions ---------------------------------------------------------------
def W1():
    global status
    status = 1
    bullet_group.empty()
    for rows in range(1, 3):
        for cols in range(-2, 3):
            Enemy_Green(cols * 80 + 500, rows * 100 + 50)


def W2():
    global status
    status = 2
    bullet_group.empty()
    for rows in range(1, 3):
        for cols in range(-2, 3):
            Enemy_Green(cols * 80 + 500, rows * 100 + 50)
    Enemy_Yellow((cols + 1) * 80 + 500, 200)
    Enemy_Yellow(500 - 240, 200)


def W3():
    global status
    status = 3
    bullet_group.empty()
    rows = 0
    for cols in range(5, -1, -1):
        Enemy_Green(cols * 60 + 530, rows + 50)
        Enemy_Green(cols * -60 + 470, rows + 50)
        rows += 60
    for rows in range(1, 4):
        for cols in range(-1, 1):
            Enemy_Yellow(cols * 60 + 530, rows * 60 + 50)


def W4():
    global status
    status = 4
    bullet_group.empty()
    for rows in range(1, 3):
        for cols in range(-2, 3):
            Enemy_Green(cols * 80 + 500, rows * 100 - 50)
    rows += 1
    for cols in range(-2, 3):
        Enemy_Yellow(cols * 80 + 500, rows * 100 - 50)
    Enemy_Red(200, 80)
    Enemy_Red(800, 80)


def W5():
    global status
    status = 5
    bullet_group.empty()
    for rows in range(1, 3):
        for cols in range(-2, 3):
            Enemy_Green(cols * 80 + 500, rows * 100 - 50)
    rows += 1
    for cols in range(-2, 3):
        Enemy_Red(cols * 80 + 500, rows * 100 - 50)


def W6():
    global status
    status = 6
    bullet_group.empty()
    for rows in range(1, 3):
        for cols in range(-2, 3):
            Enemy_Green(cols * 80 + 500, rows * 100 - 50)
    rows += 1
    for cols in range(-2, 4):
        Enemy_Yellow(cols * 80 + 500 - 40, rows * 100 - 50)
    Enemy_Red(200, -20)
    Enemy_Red(800, -20)


def W7():
    global status
    status = 7
    bullet_group.empty()
    for rows in range(3, 6):
        for cols in range(-2, 3):
            Enemy_Yellow(cols * 80 + 500, rows * 80 - 100)
    for rows in range(1, 3):
        for cols in range(-2, 2):
            Enemy_Red(cols * 80 + 500 + 40, rows * 80 - 100)


def W8():
    global status
    status = 8
    bullet_group.empty()
    for rows in range(0, 1):
        for cols in range(-2, 3):
            Enemy_Red(cols * 80 + 500, rows * 70 - 100)
    rows += 1
    for cols in range(-2, 3):
        Enemy_Yellow(cols * 80 + 500, rows * 70 - 100)
    for rows in range(2, 7):
        for cols in range(-2, 3):
            Enemy_Green(cols * 80 + 500, rows * 70 - 100)


def W9():
    global status
    status = 9
    bullet_group.empty()
    for _ in range(10):
        Enemy_Green(randrange(100, 901), randrange(50, 300))
        Enemy_Yellow(randrange(100, 901), randrange(50, 300))
    for _ in range(12):
        Enemy_Red(randrange(100, 901), randrange(50, 300))


def W10():
    global status
    status = 10
    bullet_group.empty()
    for _ in range(30):
        Enemy_Green(randrange(100, 901), randrange(50, 300))
    for _ in range(20):
        Enemy_Yellow(randrange(100, 901), randrange(50, 300))
    for _ in range(12):
        Enemy_Red(randrange(100, 901), randrange(50, 300))


def W11():
    global status, start11
    status = 11
    bullet_group.empty()
    start11 = True
    PowerUp(wipe)


async def W12():
    global status, start11, power_chance, power_chance_before_switch
    status = 12
    bullet_group.empty()
    power_group.empty()
    start11 = False
    power_chance_before_switch = power_chance
    power_chance = 0.0001
    await flash_timed_message("Congrats!!! You Won!!!", 1)
    stop_audio()
    await flash_timed_message("Con$/@ts!?! &* 120n!?#", 0.1)
    await flash_timed_message("C~n$/@ts!?! &* 120^!?#", 0.1)
    await flash_timed_message("9~`$/@:é!%! &* 120^!?#?", 1)
    Enemy_Green(2 * 80 + 500, 0 * 100 + 50)

    for label in (
        "ERROR 0X70080201: ALL WAVES CLEARED",
        "SYS KERNAL ERROR",
        "SOURCE FILE FOUND",
    ):
        text_surface = get_cached_text(label, (0, 200, 0))
        for _ in range(80):
            screen.fill((0, 0, 0))
            screen.blit(text_surface, (50, 50))
            pygame.display.flip()
            await asyncio.sleep(0 if IS_WEB else 1 / 60)


# Async UI Helpers (required for Pygbag) ---------------------------------------
async def changing_message(message_1, message_2, font, position, color=(0, 200, 0)):
    loop_run = True
    t = 0
    while loop_run:
        mob = get_mobile_controls()
        for event in pygame.event.get():
            if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN:
                loop_run = False
        if mob["enter"]:
            loop_run = False
        screen.fill((0, 0, 0))
        t += 0.017
        text_surface = get_cached_text(message_1 if (t % 1) < 0.5 else message_2, color, font)
        screen.blit(text_surface, position)
        pygame.display.flip()
        await asyncio.sleep(0 if IS_WEB else 1 / 60)


async def flash(duration, color):
    times = int(round(duration * 60, 0))
    for _ in range(times):
        screen.fill(color)
        pygame.display.flip()
        await asyncio.sleep(0 if IS_WEB else 1 / 60)


async def flash_message(message, color=(255, 255, 255)):
    msg_font = pygame.font.Font(None, 50)
    text_surface = msg_font.render(message, True, color)
    text_rect = text_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
    screen.blit(text_surface, text_rect)
    pygame.display.flip()
    while True:
        mob = get_mobile_controls()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                return
        if mob["enter"]:
            return
        await asyncio.sleep(0)


async def wait_for_restart_or_quit(message, color=(255, 255, 255)):
    """Displays an end-of-run overlay. Returns True on ENTER (restart), False on ESC/QUIT."""
    msg_font = pygame.font.Font(None, 48)
    sub_font = pygame.font.Font(None, 28)

    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 175))
    screen.blit(overlay, (0, 0))

    title = msg_font.render(message, True, color)
    title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 22))
    hint = sub_font.render("Press ENTER to Restart  |  ESC to Quit", True, (180, 210, 255))
    hint_rect = hint.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 28))

    screen.blit(title, title_rect)
    screen.blit(hint, hint_rect)
    pygame.display.flip()

    while True:
        mob = get_mobile_controls()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    return True
                if event.key == pygame.K_ESCAPE:
                    return False
        if mob["enter"]:
            return True
        await asyncio.sleep(0)


async def timed_message(message, time_frames, color, position=(50, 50), background=False, background_color=(0, 0, 0)):
    text_surface = get_cached_text(message, color)
    for _ in range(time_frames):
        if background != False:
            screen.fill(background_color)
        screen.blit(text_surface, position)
        pygame.display.flip()
        await asyncio.sleep(0 if IS_WEB else 1 / 60)


async def flash_timed_message(message, duration, color=(255, 255, 255)):
    text_surface = get_cached_text(message, color)
    text_rect = text_surface.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
    time_frames = int(duration * 60)
    for _ in range(time_frames):
        screen.fill((0, 0, 0))
        screen.blit(text_surface, text_rect)
        pygame.display.flip()
        await asyncio.sleep(0 if IS_WEB else 1 / 60)


async def introduction():
    await changing_message("Press Enter to Start Game:", "Press Enter to Start Game", my_font, (50, 50))
    for _ in range(2):
        await flash(5 / 60, (0, 255, 255))
        await flash(3 / 60, (255, 0, 255))
        await flash(5 / 60, (0, 255, 0))
    await timed_message("OVERRIDING TERMINAL", 80, (0, 200, 0), (50, 50), True)
    await timed_message("ERROR 0X80070005: ACCESS DENIED.", 60, (0, 200, 0), (50, 50), True)
    await flash(1, (0, 0, 0))
    messages = [
        "Hi there...", "You want to play?", "Very well...",
        "Move using the arrow keys or WASD",
        "Press Space to shoot", "Collect power ups",
        "Green kills all enemies", "Red gives new life",
        "Pink recharges the laser", "Purple slows down enemies",
        "Silver pulls powerups towards you", "Navy gives you a shield",
        "Yellow increases your speed", "Orange lets you fire 3 bullets",
        "Good luck...",
    ]
    for m in messages:
        await flash_message(m)
        await flash(5 / 60, (0, 0, 0))
    await flash(1, (0, 0, 0))


# Boss Classes (Level 13) ------------------------------------------------------
def green_spawns():
    for rows in range(1, 3):
        for cols in range(-2, 3):
            Enemy_Green(cols * 80 + 500, rows * 100 - 50)


def yellow_spawns():
    for rows in range(1, 3):
        for cols in range(-2, 3):
            Enemy_Yellow(cols * 80 + 500, rows * 100 - 50, 1, 1 if randrange(10) < 5 else -1)


def red_spawns():
    for rows in range(1, 3):
        for cols in range(-2, 3):
            Enemy_Red(cols * 80 + 500, rows * 100 - 50)


class PlayerRange:
    def __init__(self, top, bottom, left, right):
        self.top = top
        self.bottom = bottom
        self.left = left
        self.right = right


class BossShield(pygame.sprite.Sprite):
    def __init__(self, boss_obj, x=-200, y=-200, radius=120):
        super().__init__()
        self.color = boss_obj.color
        self.r, self.g, self.b = boss_obj.color
        self.boss = boss_obj
        self.radius = radius
        self.gap = 2
        self.surface_radius = int(radius + (9 * self.gap) + 4)
        self.surface_size = self.surface_radius * 2
        self.normal_image = self._build_surface(flashing=False)
        self.flash_image = self._build_surface(flashing=True)
        self.normal_mask = pygame.mask.from_surface(self.normal_image)
        self.flash_mask = pygame.mask.from_surface(self.flash_image)
        self.image = self.normal_image
        self.mask = self.normal_mask
        self.rect = self.image.get_rect(center=(x, y))
        boss_shield_group.add(self)
        self.current_image = 0

    def _build_surface(self, flashing=False):
        surf = pygame.Surface((self.surface_size, self.surface_size), pygame.SRCALPHA)
        local_center = (self.surface_radius, self.surface_radius)
        alpha_layers = [10, 25, 50, 60, 70, 90, 110, 140, 200, 220]
        for i in range(10):
            current_radius = int(self.radius + (i * self.gap))
            draw_color = (0, 150, 150, alpha_layers[i]) if flashing else (self.r, self.g, self.b, alpha_layers[i])
            pygame.draw.circle(surf, draw_color, local_center, current_radius, width=self.gap)
        return surf

    def update(self):
        self.current_image += 0.01
        if 0.02 > self.current_image % 1:
            self.image = self.flash_image
            self.mask = self.flash_mask
        else:
            self.image = self.normal_image
            self.mask = self.normal_mask
        self.rect.center = (self.boss.rect.centerx, self.boss.rect.centery)
        self.check_hit()

    def check_hit(self):
        if not self.alive():
            return
        for b in list(bullet_group):
            if not b.alive():
                continue
            px = getattr(b, "prev_x", b.rect.centerx)
            py = getattr(b, "prev_y", b.rect.centery)
            if _segment_hits_rect(px, py, b.rect.centerx, b.rect.centery, self.rect, pad=6):
                if pygame.sprite.collide_mask(self, b) or self.rect.colliderect(b.rect.inflate(12, 12)):
                    b.kill()


class BossBullet(pygame.sprite.Sprite):
    def __init__(self, x, y, speed, color, size, direction="D"):
        super().__init__()
        cached_surf, cached_mask = get_bullet_assets(size, color)
        self.image = cached_surf
        self.mask = cached_mask
        self.direction = direction
        self.speed = speed
        self.color = color
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        boss_bullet_group.add(self)

    def update(self):
        if (
            self.rect.bottom < 0
            or self.rect.top > SCREEN_HEIGHT
            or self.rect.right < 0
            or self.rect.left > SCREEN_WIDTH
        ):
            self.kill()
            return

        if self.direction == "D":
            self.rect.y += self.speed
        elif self.direction == "U":
            self.rect.y -= self.speed
        elif self.direction == "R":
            self.rect.x += self.speed
        elif self.direction == "L":
            self.rect.x -= self.speed

        if self.rect.colliderect(player.rect):
            global deaths
            deaths += 1
            player.flash()
            bullet_group.empty()
            boss_bullet_group.empty()
            self.kill()


class Boss(pygame.sprite.Sprite):
    def __init__(self, x, y, health, color, images, standard_speed):
        super().__init__()
        self.images = images
        self.masks = [pygame.mask.from_surface(img) for img in images]
        self.image = self.images[3]
        self.image_number = 3
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.standard_speed = standard_speed
        self.maxhealth = health
        self.health = health
        self.color = color
        self.shield = BossShield(self)
        self.mask = self.masks[3]
        boss_group.add(self)

    def update(self):
        self.check_hit()
        self.check_death()

    def set_image(self, num):
        center = self.rect.center
        self.image = self.images[num]
        self.image_number = num
        self.mask = self.masks[num]
        self.rect = self.image.get_rect(center=center)

    def check_hit(self):
        global points, deaths
        shield_alive = getattr(self, "shield", None) is not None and self.shield.alive()
        if not shield_alive:
            for b in list(bullet_group):
                if b.alive() and self.rect.colliderect(b.rect) and pygame.sprite.collide_mask(self, b):
                    b.kill()
                    self.health -= 1
                    points += points_per_boss_hit
        if player is not None and player.alive() and self.rect.colliderect(player.rect) and pygame.sprite.collide_mask(self, player):
            deaths += 1
            player.flash()
            bullet_group.empty()

    def check_death(self):
        if self.health <= 0:
            self.kill()
            if getattr(self, "shield", None) is not None:
                self.shield.kill()
                self.shield = None
            global boss_kills, spawn_boss, points
            boss_kills += 1
            points += points_per_boss_kill
            spawn_boss = True
            return 1
        return 0

    def move_to(self, x, y, speed="standard"):
        if speed == "standard":
            speed = self.standard_speed
        if self.rect.centery < y:
            self.rect.centery = min(self.rect.centery + speed, y)
        elif self.rect.centery > y:
            self.rect.centery = max(self.rect.centery - speed, y)
        if self.rect.centerx < x:
            self.rect.centerx = min(self.rect.centerx + speed, x)
        elif self.rect.centerx > x:
            self.rect.centerx = max(self.rect.centerx - speed, x)
        return self.rect.centerx == x and self.rect.centery == y

    def teleport_to(self, x, y):
        self.rect.centerx = x
        self.rect.centery = y


class Emerald_Vanguard(Boss):
    def __init__(self, x, y, speed=7):
        super().__init__(x, y, 30, (0, 215, 0), BOSS_1_IMGS, speed)
        self.frame_count = 0
        self.shooting = False
        self.target_x = player.rect.centerx
        self.target_y = y
        self.phase = 0
        self.round = 0
        self.intro = False
        self.phase_1_first = True
        self.phase_1_shoot_rate = 90
        self.phase_1_shoot_length = 20
        self.phase_1_stage = 0
        self.phase_1A_at_target = True
        self.phase_2_stage = 0
        self.phase_3_stage = 0
        self.phase_3_first = True
        self.phase_3_shoot_rate = 90
        self.phase_3_shoot_length = 20
        self.phase_3_shoot_offset = 6
        self.phase_4_stage = 0
        self.phase_4B_first = True
        self.phase_4B_start_health = self.health
        self.phase_4B_timer = 0
        self.phase_4C_first = True
        self.phase_4C_timer = 0

    def update(self):
        super().update()
        self.frame_count += 1

    def shoot(self):
        play_shoot_sound()
        if self.image_number == 3:
            BossBullet(self.rect.centerx - 18, self.rect.centery + 110, 12, self.color, (7, 14))
            BossBullet(self.rect.centerx + 18, self.rect.centery + 110, 12, self.color, (7, 14))
        elif self.image_number == 2:
            BossBullet(self.rect.centerx - 18, self.rect.centery - 110, 12, self.color, (7, 14), "U")
            BossBullet(self.rect.centerx + 18, self.rect.centery - 110, 12, self.color, (7, 14), "U")
        elif self.image_number == 1:
            BossBullet(self.rect.centerx - 110, self.rect.centery - 18, 12, self.color, (14, 7), "L")
            BossBullet(self.rect.centerx - 110, self.rect.centery + 18, 12, self.color, (14, 7), "L")
        elif self.image_number == 0:
            BossBullet(self.rect.centerx + 110, self.rect.centery - 18, 12, self.color, (14, 7), "R")
            BossBullet(self.rect.centerx + 110, self.rect.centery + 18, 12, self.color, (14, 7), "R")

    def P1(self):
        if self.phase_1_first:
            self.P1_first_frame = self.frame_count
            self.phase_1_first = False
            if self.round == 0:
                green_spawns()
            elif self.round == 1:
                yellow_spawns()
            else:
                red_spawns()
        if self.phase_1_stage == 0:
            self.P1A()
        if self.frame_count - self.P1_first_frame >= 15 * 60:
            offscreen = self.P1B()
            self.phase_1_stage += 1
            if offscreen:
                self.teleport_to(0, -150)
                self.phase = 2

    def P1A(self):
        if self.phase_1A_at_target:
            self.shooting = True
            self.target_x = player.rect.centerx
            self.move_to(self.target_x, 100)
        else:
            self.shooting = True
            self.phase_1A_at_target = self.move_to(self.target_x, 100)
        if self.frame_count % self.phase_1_shoot_rate < self.phase_1_shoot_length and self.shooting:
            self.shoot()

    def P1B(self):
        self.shooting = False
        return self.move_to(self.rect.centerx, -150)

    def P2(self):
        s = self.phase_2_stage
        if s == 0 and self.move_to(0, 100, 10):
            self.phase_2_stage += 1
        elif s == 1:
            self.shoot()
            if self.move_to(SCREEN_WIDTH - 120, 100, 10):
                self.phase_2_stage += 1
        elif s == 2 and self.move_to(SCREEN_WIDTH - 120, -150, 10):
            self.phase_2_stage += 1
            self.set_image(0)
            self.teleport_to(-150, SCREEN_HEIGHT)
        elif s == 3 and self.move_to(100, SCREEN_HEIGHT, 10):
            self.phase_2_stage += 1
        elif s == 4:
            self.shoot()
            if self.move_to(100, 120, 10):
                self.phase_2_stage += 1
        elif s == 5 and self.move_to(-150, 120, 10):
            self.phase_2_stage += 1
            self.set_image(2)
            self.teleport_to(SCREEN_WIDTH, SCREEN_HEIGHT + 150)
        elif s == 6 and self.move_to(SCREEN_WIDTH, SCREEN_HEIGHT - 100, 10):
            self.phase_2_stage += 1
        elif s == 7:
            self.shoot()
            if self.move_to(120, SCREEN_HEIGHT - 100, 10):
                self.phase_2_stage += 1
        elif s == 8 and self.move_to(120, SCREEN_HEIGHT + 150, 10):
            self.phase_2_stage += 1
            self.set_image(1)
            self.teleport_to(SCREEN_WIDTH + 150, 0)
        elif s == 9 and self.move_to(SCREEN_WIDTH - 100, 0, 10):
            self.phase_2_stage += 1
        elif s == 10:
            self.shoot()
            if self.move_to(SCREEN_WIDTH - 100, SCREEN_HEIGHT - 120, 10):
                self.phase_2_stage += 1
        elif s == 11 and self.move_to(SCREEN_WIDTH + 150, SCREEN_HEIGHT - 120, 10):
            self.phase_2_stage += 1
            self.phase = 3

    def P3(self):
        if self.phase_3_stage == 0 and self.move_to(SCREEN_WIDTH - 100, SCREEN_HEIGHT / 2):
            self.phase_3_stage += 1
        if self.phase_3_first:
            self.P3_first_frame = self.frame_count
            self.phase_3_first = False
            if self.round == 0:
                green_spawns()
            elif self.round == 1:
                yellow_spawns()
            else:
                red_spawns()
        if self.phase_3_stage == 1:
            self.P3B()
        if self.frame_count - self.P3_first_frame >= 7.5 * 60 and self.phase_3_stage < 3:
            offscreen = self.move_to(SCREEN_WIDTH + 150, self.rect.centery)
            if self.phase_3_stage == 1:
                self.phase_3_stage += 1
            if offscreen:
                self.phase_3_stage += 1
                self.set_image(0)
                self.teleport_to(-150, SCREEN_HEIGHT / 2)
        if self.phase_3_stage == 3 and self.move_to(100, SCREEN_HEIGHT / 2):
            self.P3_first_frame = self.frame_count
            self.phase_3_stage += 1
        if self.phase_3_stage == 4:
            self.P3E()
        if self.frame_count - self.P3_first_frame >= 7.5 * 60 and 3 < self.phase_3_stage < 6:
            offscreen = self.move_to(-150, self.rect.centery)
            if self.phase_3_stage == 4:
                self.phase_3_stage += 1
            if offscreen:
                self.set_image(3)
                self.teleport_to(SCREEN_WIDTH / 2, -150)
                self.phase = 4

    def P3B(self):
        self.shooting = True
        self.move_to(SCREEN_WIDTH - 100, player.rect.centery + self.phase_3_shoot_offset, 5)
        frame_cycle = self.frame_count % self.phase_3_shoot_rate
        if frame_cycle < self.phase_3_shoot_length and self.shooting:
            if frame_cycle == 0:
                self.phase_3_shoot_offset *= -1
            self.shoot()

    def P3E(self):
        self.shooting = True
        self.move_to(100, player.rect.centery + self.phase_3_shoot_offset, 5)
        frame_cycle = self.frame_count % self.phase_3_shoot_rate
        if frame_cycle < self.phase_3_shoot_length and self.shooting:
            if frame_cycle == 0:
                self.phase_3_shoot_offset *= -1
            self.shoot()

    def P4(self):
        if self.phase_4_stage == 0 and self.move_to(SCREEN_WIDTH / 2, 100):
            self.phase_4_stage += 1
        if self.phase_4_stage == 1 and self.P4B():
            self.phase_4_stage += 1
        if self.phase_4_stage == 2 and self.P4C():
            self.reset_phase_4()
            self.phase = 1

    def P4B(self):
        if self.phase_4B_first:
            if getattr(self, "shield", None) is not None:
                self.shield.kill()
                self.shield = None
            self.phase_4B_start_health = self.health
            self.phase_4B_first = False
            self.phase_4B_timer = 15 * 60
        if self.health <= self.phase_4B_start_health - 10 or self.phase_4B_timer <= 0:
            bullet_group.empty()
            self.reset_phases()
            return True
        self.phase_4B_timer -= 1
        return False

    def P4C(self):
        if self.phase_4C_first:
            self.phase_4C_first = False
            self.phase_4C_timer = int(60 * 1.5)
        if self.phase_4C_timer <= 0:
            return True
        self.phase_4C_timer -= 1
        return False

    def reset_phases(self):
        self.shield = BossShield(self)
        self.round += 1
        self.phase_1_first = True
        self.phase_1_stage = 0
        self.phase_1A_at_target = True
        self.phase_2_stage = 0
        self.phase_3_stage = 0
        self.phase_3_first = True
        self.phase_3_shoot_offset = 6

    def reset_phase_4(self):
        self.phase_4_stage = 0
        self.phase_4B_first = True
        self.phase_4B_start_health = self.health
        self.phase_4B_timer = 0
        self.phase_4C_first = True
        self.phase_4C_timer = 0


class Crimson_Blaster(Emerald_Vanguard):
    def __init__(self, x, y, speed=7):
        Boss.__init__(self, x, y, 30, (254, 29, 40), BOSS_2_IMGS, speed)
        self.frame_count = 0
        self.shooting = False
        self.target_x = player.rect.centerx
        self.target_y = y
        self.phase = 0
        self.round = 0
        self.intro = False
        self.phase_1_first = True
        self.phase_1_shoot_rate = 35
        self.phase_1_shoot_length = 10
        self.phase_1_shoot_count = 0
        self.phase_1_stage = 0
        self.phase_1A_at_target = True
        self.phase_2_stage = 0
        self.phase_3_stage = 0
        self.phase_3_first = True
        self.phase_3_shoot_rate = 90
        self.phase_3_shoot_length = 20
        self.phase_3_shoot_offset = 6
        self.phase_4_stage = 0
        self.phase_4B_first = True
        self.phase_4B_start_health = self.health
        self.phase_4B_timer = 0
        self.phase_4C_first = True
        self.phase_4C_timer = 0

    def shoot(self):
        play_shoot_sound()
        if self.image_number == 3:
            BossBullet(self.rect.centerx - 29, self.rect.centery + 100, 15, self.color, (18, 36))
            BossBullet(self.rect.centerx + 28, self.rect.centery + 100, 15, self.color, (18, 36))
        elif self.image_number == 2:
            BossBullet(self.rect.centerx + 29, self.rect.centery - 100, 15, self.color, (18, 36), "U")
            BossBullet(self.rect.centerx - 28, self.rect.centery - 100, 15, self.color, (18, 36), "U")
        elif self.image_number == 1:
            BossBullet(self.rect.centerx - 100, self.rect.centery - 29, 15, self.color, (36, 18), "L")
            BossBullet(self.rect.centerx - 100, self.rect.centery + 28, 15, self.color, (36, 18), "L")
        elif self.image_number == 0:
            BossBullet(self.rect.centerx + 100, self.rect.centery - 28, 15, self.color, (36, 18), "R")
            BossBullet(self.rect.centerx + 100, self.rect.centery + 29, 15, self.color, (36, 18), "R")

    def P1(self):
        if self.phase_1_first:
            self.P1_first_frame = self.frame_count
            self.phase_1_first = False
            red_spawns()
        if self.phase_1_stage == 0:
            self.P1A()
        if self.frame_count - self.P1_first_frame >= 15 * 60:
            offscreen = self.P1B()
            self.phase_1_stage += 1
            if offscreen:
                self.teleport_to(0, -150)
                self.phase = 2

    def P1A(self):
        if self.phase_1A_at_target:
            self.shooting = True
            self.target_x = player.rect.centerx
            self.move_to(self.target_x, 100)
        else:
            self.shooting = True
            self.phase_1A_at_target = self.move_to(self.target_x, 100)
        frame_cycle = self.frame_count % self.phase_1_shoot_rate
        if frame_cycle == 0:
            self.phase_1_shoot_count += 1
        if frame_cycle < self.phase_1_shoot_length and self.phase_1_shoot_count % 4 != 0:
            self.shoot()


player = None


def reset_game_state():
    global enemy_killed, power_count, power_killed, power_on, count
    global non_power_kills, enemies_not_killed, deaths, points
    global split_bullets, status, start11, power_chance, power_chance_before_switch
    global level_13_setup, current_boss, boss, spawn_boss, boss_kills
    global bullet_color, bullet_size

    enemy_killed = 0
    power_count = 0
    power_killed = 0
    power_on = False
    count = 0
    non_power_kills = 0
    enemies_not_killed = 0
    deaths = 0
    points = 0
    split_bullets = 0
    status = 1
    start11 = False
    power_chance = 1
    power_chance_before_switch = 0
    level_13_setup = False
    current_boss = None
    boss = 1
    spawn_boss = False
    boss_kills = 0
    bullet_color = (255, 255, 51)
    bullet_size = (5, 5)

    for grp in (
        player_group,
        bullet_group,
        wipe_bullet_group,
        enemy_bullet_group,
        enemy_group,
        bar_group,
        heart_group,
        power_group,
        boss_shield_group,
        boss_bullet_group,
        boss_group,
    ):
        grp.empty()


# Main Async Entry Point -------------------------------------------------------
async def main():
    global player, status, power_chance, power_chance_before_switch
    global count, power_count, power_on, split_bullets, bullet_color, bullet_size
    global boss, spawn_boss, boss_kills, current_boss, level_13_setup, start11

    testing = False
    intro = False
    level_13_transition = False
    mobile_fire_cooldown = 0

    while True:
        reset_game_state()
        player = Player(SCREEN_WIDTH / 2, SCREEN_HEIGHT * 6 / 7, 4)
        Bar()
        bar2 = Progress_Bar()
        Heart(0)
        Heart(1)
        Heart(2)

        start_music()

        length = 60 * 5
        count = 0

        if intro and not BOSS_ONLY_TEST:
            await introduction()
            intro = False

        restarting = False
        player_direction = 0

        if not BOSS_ONLY_TEST:
            W1()

            # --- WAVES 1 TO 12 LOOP ---
            run = True
            while run:
                mob = get_mobile_controls()
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        stop_audio()
                        return
                    elif event.type == pygame.KEYUP:
                        player_direction = 0
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                        player.shoot()

                if mob["fire"] and mobile_fire_cooldown <= 0:
                    player.shoot()
                    mobile_fire_cooldown = 10
                elif mobile_fire_cooldown > 0:
                    mobile_fire_cooldown -= 1

                if len(enemy_group) == 0:
                    if status == 1:
                        power_chance += 0.2
                        W2()
                    elif status == 2:
                        power_chance += 0.2
                        W3()
                    elif status == 3:
                        power_chance += 0.3
                        W4()
                    elif status == 4:
                        power_chance += 0.4
                        W5()
                    elif status == 5:
                        power_chance += 0.5
                        W6()
                    elif status == 6:
                        power_chance += 0.6
                        W7()
                    elif status == 7:
                        power_chance += 0.7
                        W8()
                    elif status == 8:
                        power_chance += 0.8
                        W9()
                    elif status == 9:
                        power_chance += 0.9
                        W10()
                    elif status == 10:
                        power_chance += 0.6
                        W11()
                        await flash_message("Warning! FINAL WAVE! Survive 90 Seconds!")
                    elif status == 11 and count > length:
                        power_chance += 0.4
                        await W12()
                    elif status == 12:
                        status = 13
                        power_chance = power_chance_before_switch
                        bullet_group.empty()
                        enemy_bullet_group.empty()
                        run = False
                        for _ in range(4):
                            new_life()

                if enemies_not_killed + deaths > 2:
                    submit_score_to_web(points)
                    if await wait_for_restart_or_quit(f"You Died! Score: {points}", (255, 100, 100)):
                        restarting = True
                        run = False
                    else:
                        stop_audio()
                        return

                if restarting:
                    break

                if start11:
                    count += 1
                    length = 60 * 5 if testing else 60 * 90
                    amount_of_enemies_wave_11 = 1 if testing else 25
                    if count > length:
                        time_surface = get_cached_text("0:00", (255, 255, 255))
                    else:
                        time_str = f"{int((length - count) / 3600)}:{int(((length - count) / 60) % 60):02d}"
                        time_surface = get_cached_text(time_str, (255, 255, 255))
                    time_rect = time_surface.get_rect(center=(SCREEN_WIDTH // 2, 30))

                    if count < length and len(enemy_group) < amount_of_enemies_wave_11:
                        option = choice([1, 2, 3])
                        if option == 1:
                            Enemy_Green(randrange(100, 901), randrange(50, 300))
                        elif option == 2:
                            Enemy_Yellow(randrange(100, 901), randrange(50, 300))
                        else:
                            Enemy_Red(randrange(100, 901), randrange(50, 300))

                keys = pygame.key.get_pressed()
                move_left = keys[pygame.K_a] or keys[pygame.K_LEFT] or mob["left"]
                move_right = keys[pygame.K_d] or keys[pygame.K_RIGHT] or mob["right"]
                if move_left and not move_right:
                    player_direction = player.speed * -1
                elif move_right and not move_left:
                    player_direction = player.speed
                else:
                    player_direction = 0

                if keys[pygame.K_ESCAPE]:
                    stop_audio()
                    return

                if power_on:
                    power_count = power_length
                    power_on = False
                    if split_bullets > 0:
                        split_bullets = min(split_bullets * 10, 100)

                if power_count > 0:
                    power_count -= 1
                    bullet_color = (255, 51, 255)
                    bullet_size = (15, 15)
                    if power_count % 2 == 0:
                        player.shoot()
                else:
                    bullet_color = (255, 255, 51)
                    bullet_size = (5, 5)

                player.rect.centerx += player_direction
                screen.blit(BG_IMG, (0, 0))

                if start11:
                    screen.blit(time_surface, time_rect)

                if randrange(int(6000 / power_chance)) == 500:
                    PowerUp(wipe)
                if randrange(int(3500 / power_chance)) == 500:
                    PowerUp(new_life, (255, 51, 51))
                if randrange(int(4000 / power_chance)) == 500:
                    PowerUp(laser, (255, 51, 255))
                if randrange(int(4000 / power_chance)) == 500:
                    PowerUp(slowfield, (140, 20, 210))
                if randrange(int(4000 / power_chance)) == 500:
                    PowerUp(magnetize, (207, 207, 207))
                if randrange(int(1500 / power_chance)) == 500:
                    PowerUp(shield_player, (15, 0, 105))
                if randrange(int(3000 / power_chance)) == 500:
                    PowerUp(faster, (255, 255, 0))
                if randrange(int(3000 / power_chance)) == 500:
                    PowerUp(split, (255, 176, 0))

                _trim_oldest(bullet_group, MAX_PLAYER_BULLETS)
                _trim_oldest(enemy_bullet_group, MAX_ENEMY_BULLETS)
                _trim_oldest(wipe_bullet_group, MAX_WIPE_BULLETS)

                bullet_group.update()
                enemy_bullet_group.update()
                wipe_bullet_group.update()
                enemy_group.update()
                player_group.update()
                resolve_wave_collisions()
                bar_group.update()
                bar2.update()
                heart_group.update()
                power_group.update()

                power_group.draw(screen)
                heart_group.draw(screen)
                enemy_bullet_group.draw(screen)
                wipe_bullet_group.draw(screen)
                bullet_group.draw(screen)
                enemy_group.draw(screen)
                bar_group.draw(screen)
                player_group.draw(screen)

                if status == 12:
                    level_surface = get_cached_text("L#v*/ 12X?.2f", (255, 255, 255))
                    speed_surface = get_cached_text("Speed: NaN", (255, 255, 255))
                else:
                    level_surface = get_cached_text(f"Level {status}", (255, 255, 255))
                    speed_surface = get_cached_text(f"Speed: {player.speed / 4:.2f}", (255, 255, 255))
                points_surface = get_cached_text(f"{points}", (255, 255, 255))
                screen.blit(level_surface, (15, SCREEN_HEIGHT - 45))
                screen.blit(points_surface, points_surface.get_rect(topright=(SCREEN_WIDTH - 50, 80)))
                screen.blit(speed_surface, (SCREEN_WIDTH - 200, SCREEN_HEIGHT - 45))

                pygame.display.flip()
                await asyncio.sleep(0 if IS_WEB else 1 / 60)

            if restarting:
                continue

            # --- LEVEL 13 TRANSITION ---
            if level_13_transition:
                await flash(2, (0, 0, 0))
                await timed_message("SHIP UPGRADED", 100, (0, 200, 0), (50, 50), True)
                await timed_message("S#I4 U*~ :}|&", 30, (0, 200, 0), (50, 50), True)
                waiting = True
                while waiting:
                    mob = get_mobile_controls()
                    for event in pygame.event.get():
                        if event.type == pygame.KEYDOWN:
                            if event.key == pygame.K_y:
                                waiting = False
                            elif event.key == pygame.K_n:
                                submit_score_to_web(points)
                                if await wait_for_restart_or_quit(f"Run Ended! Score: {points}", (255, 255, 255)):
                                    restarting = True
                                    waiting = False
                                else:
                                    stop_audio()
                                    return
                    if mob["enter"]:
                        waiting = False
                    if restarting:
                        break
                    screen.fill((0, 0, 0))
                    screen.blit(get_cached_text("Would you like to enter Level 13? (Y/N)", (0, 200, 0)), (50, 50))
                    pygame.display.flip()
                    await asyncio.sleep(0 if IS_WEB else 1 / 60)

            if restarting:
                continue

        # --- LEVEL 13 BOSS LOOP ---
        power_chance = (power_chance_before_switch - 1) if power_chance_before_switch > 0 else 2
        if power_chance <= 0:
            power_chance = 2

        player_ranges = [
            0,
            PlayerRange(50, SCREEN_HEIGHT - 50, 50, SCREEN_WIDTH - 50),
            PlayerRange(50, SCREEN_HEIGHT - 50, 50, SCREEN_WIDTH - 50),
        ]
        run = True
        status = 13
        bullet_color = (255, 255, 51)
        bullet_size = (5, 5)
        player.speed = 8
        boss_testing = False
        spawn_boss = False
        boss_kills = 0
        boss = 1
        boss_1 = Emerald_Vanguard(SCREEN_WIDTH / 2, -150)
        Heart(3)
        Heart(4)
        current_boss = boss_1
        level_13_setup = True
        player_rise = 0

        while run:
            mob = get_mobile_controls()
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    stop_audio()
                    return
                elif event.type == pygame.KEYUP:
                    player_direction = 0
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    player.shoot()

            if mob["fire"] and mobile_fire_cooldown <= 0:
                player.shoot()
                mobile_fire_cooldown = 8
            elif mobile_fire_cooldown > 0:
                mobile_fire_cooldown -= 1

            keys = pygame.key.get_pressed()
            move_left = keys[pygame.K_a] or keys[pygame.K_LEFT] or mob["left"]
            move_right = keys[pygame.K_d] or keys[pygame.K_RIGHT] or mob["right"]
            if move_left and not move_right:
                player_direction = player.speed * -1
            elif move_right and not move_left:
                player_direction = player.speed
            else:
                player_direction = 0

            move_up = keys[pygame.K_w] or keys[pygame.K_UP] or mob["up"]
            move_down = keys[pygame.K_s] or keys[pygame.K_DOWN] or mob["down"]
            if move_up and not move_down:
                player_rise = player.speed * -1
            elif move_down and not move_up:
                player_rise = player.speed
            else:
                player_rise = 0

            if keys[pygame.K_ESCAPE]:
                stop_audio()
                return

            magnitude = math.hypot(player_direction, player_rise)
            if magnitude > player.speed:
                player_direction = (player_direction / magnitude) * player.speed
                player_rise = (player_rise / magnitude) * player.speed

            player.rect.centerx += player_direction
            player.rect.centery += player_rise

            rng = player_ranges[min(boss, len(player_ranges) - 1)]
            if player.rect.centery < rng.top:
                player.rect.centery = min(player.rect.centery + player.speed, rng.top)
            if player.rect.centery > rng.bottom:
                player.rect.centery = max(player.rect.centery - player.speed, rng.bottom)
            if player.rect.centerx < rng.left:
                player.rect.centerx = min(player.rect.centerx + player.speed, rng.left)
            if player.rect.centerx > rng.right:
                player.rect.centerx = max(player.rect.centerx - player.speed, rng.right)

            screen.blit(BG_IMG, (0, 0))

            for cb in boss_group.sprites():
                current_boss = cb
                if not cb.intro:
                    if cb.frame_count > 120:
                        cb.intro = cb.move_to(SCREEN_WIDTH / 2, 100, 1)
                        if cb.intro:
                            cb.phase = 1
                else:
                    if cb.phase == 1:
                        cb.P1()
                    elif cb.phase == 2:
                        cb.P2()
                    elif cb.phase == 3:
                        cb.P3()
                    elif cb.phase == 4:
                        cb.P4()

            if spawn_boss:
                boss += 1
                if boss_kills == 1:
                    spawn_boss = False
                    Crimson_Blaster(SCREEN_WIDTH / 2, -150)

            if boss_kills == total_bosses:
                run = False

            if randrange(int(5000 / power_chance)) == 500:
                PowerUp(new_life, (255, 51, 51))
            if randrange(int(4000 / power_chance)) == 500:
                PowerUp(magnetize, (207, 207, 207))
            if randrange(int(3000 / power_chance)) == 500:
                PowerUp(shield_player, (15, 0, 105))
            if randrange(int(4000 / power_chance)) == 500:
                PowerUp(slowfield, (140, 20, 210))
            if randrange(int(3000 / power_chance)) == 500:
                PowerUp(split, (255, 176, 0))

            if enemies_not_killed + deaths > 4 and not boss_testing:
                submit_score_to_web(points)
                if await wait_for_restart_or_quit(f"You Died! Score: {points}", (255, 100, 100)):
                    restarting = True
                    run = False
                else:
                    stop_audio()
                    return

            if restarting:
                break

            _trim_oldest(bullet_group, MAX_PLAYER_BULLETS)
            _trim_oldest(enemy_bullet_group, MAX_ENEMY_BULLETS)
            _trim_oldest(boss_bullet_group, MAX_BOSS_BULLETS)

            bullet_group.update()
            boss_shield_group.update()
            enemy_bullet_group.update()
            boss_bullet_group.update()
            enemy_group.update()
            resolve_boss_collisions()
            heart_group.update()
            bar_group.update()
            power_group.update()
            boss_group.update()
            player_group.update()

            enemy_bullet_group.draw(screen)
            boss_bullet_group.draw(screen)
            bullet_group.draw(screen)
            enemy_group.draw(screen)
            heart_group.draw(screen)
            bar_group.draw(screen)
            power_group.draw(screen)
            boss_shield_group.draw(screen)
            boss_group.draw(screen)
            player_group.draw(screen)

            level_surface = get_cached_text(f"Level 13: {boss_names[min(boss, len(boss_names) - 1)]}", (255, 255, 255))
            speed_surface = get_cached_text(f"Speed: {player.speed / 4:.2f}", (255, 255, 255))
            points_surface = get_cached_text(f"{points}", (255, 255, 255))
            screen.blit(level_surface, (15, SCREEN_HEIGHT - 45))
            screen.blit(points_surface, points_surface.get_rect(topright=(SCREEN_WIDTH - 50, 80)))
            screen.blit(speed_surface, (SCREEN_WIDTH - 200, SCREEN_HEIGHT - 45))

            pygame.display.flip()
            await asyncio.sleep(0 if IS_WEB else 1 / 60)

        if restarting:
            continue

        # --- VICTORY OUTRO ---
        submit_score_to_web(points)
        for _ in range(90):
            await asyncio.sleep(0 if IS_WEB else 1 / 60)
        await timed_message(":)", 120, (0, 200, 0), (50, 50), True)
        await timed_message(";)", 40, (0, 200, 0), (50, 50), True)
        if not await wait_for_restart_or_quit(f"You Won! Score: {points}", (74, 222, 128)):
            stop_audio()
            return


asyncio.run(main())