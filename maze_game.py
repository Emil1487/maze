import pygame
import sys
import copy
import math
import os

# ============================================================
#  ИНИЦИАЛИЗАЦИЯ
# ============================================================

pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 600, 600
TILE = 40
COLS = WIDTH // TILE
ROWS = HEIGHT // TILE
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Gravity Maze")
clock = pygame.time.Clock()

# --- Шрифты ---
font_big = pygame.font.SysFont(None, 72)
font_mid = pygame.font.SysFont(None, 48)
font_small = pygame.font.SysFont(None, 32)
font_btn = pygame.font.SysFont(None, 36)
font_tiny = pygame.font.SysFont(None, 24)

# ============================================================
#  ЗАГРУЗКА ЗВУКОВ
# ============================================================

SOUNDS_DIR = os.path.join(os.path.dirname(__file__), "sounds")


def load_sound(filename, volume=0.5):
    """Загружает звук. Если файл не найден — возвращает None."""
    path = os.path.join(SOUNDS_DIR, filename)
    if os.path.exists(path):
        sound = pygame.mixer.Sound(path)
        sound.set_volume(volume)
        return sound
    else:
        print(f"[WARNING] Sound not found: {path}")
        return None


def play_sound(sound):
    """Воспроизвести звук, если он загружен."""
    if sound is not None:
        sound.play()


# --- Загрузка звуков ---
snd_gravity = load_sound("gravity_switch.wav", 0.4)
snd_key = load_sound("key_pickup.wav", 0.6)
snd_death = load_sound("death.wav", 0.5)
snd_win = load_sound("level_complete.wav", 0.6)
snd_click = load_sound("button_click.wav", 0.3)
snd_hover = load_sound("button_hover.wav", 0.15)

# --- Фоновая музыка ---
bg_music_path = os.path.join(SOUNDS_DIR, "background.ogg")
if os.path.exists(bg_music_path):
    pygame.mixer.music.load(bg_music_path)
    pygame.mixer.music.set_volume(0.25)
    pygame.mixer.music.play(-1)
else:
    print(f"[WARNING] Music not found: {bg_music_path}")

# ============================================================
#  КЛАСС КНОПКИ
# ============================================================

class Button:
    def __init__(self, x, y, width, height, text,
                 color=(60, 60, 80),
                 hover_color=(90, 90, 130),
                 text_color=(255, 255, 255),
                 border_color=(150, 150, 200),
                 font=None):
        self.rect = pygame.Rect(x - width // 2, y - height // 2, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color
        self.border_color = border_color
        self.font = font or font_btn
        self.is_hovered = False
        self.was_hovered = False
        self.scale_anim = 0.0

    def update(self, mouse_pos):
        self.was_hovered = self.is_hovered
        self.is_hovered = self.rect.collidepoint(mouse_pos)
        target = 1.0 if self.is_hovered else 0.0
        self.scale_anim += (target - self.scale_anim) * 0.15
        if self.is_hovered and not self.was_hovered:
            play_sound(snd_hover)

    def draw(self, surface):
        expand = int(self.scale_anim * 4)
        draw_rect = self.rect.inflate(expand * 2, expand * 2)
        bg = self.hover_color if self.is_hovered else self.color
        shadow_rect = draw_rect.move(3, 3)
        pygame.draw.rect(surface, (10, 10, 15), shadow_rect, border_radius=8)
        pygame.draw.rect(surface, bg, draw_rect, border_radius=8)
        border_width = 3 if self.is_hovered else 2
        pygame.draw.rect(surface, self.border_color, draw_rect,
                         width=border_width, border_radius=8)
        text_surf = self.font.render(self.text, True, self.text_color)
        text_x = draw_rect.centerx - text_surf.get_width() // 2
        text_y = draw_rect.centery - text_surf.get_height() // 2
        surface.blit(text_surf, (text_x, text_y))

    def is_clicked(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                play_sound(snd_click)
                return True
        return False

# ============================================================
#  КЛАСС ПОЛЗУНКА
# ============================================================

class Slider:
    def __init__(self, x, y, width, height=12):
        self.track_rect = pygame.Rect(x, y, width, height)
        self.value = 0
        self.max_value = 0
        self.dragging = False
        self.handle_hovered = False
        self.handle_width = 30
        self.handle_height = height + 8

    def set_max(self, max_val):
        self.max_value = max(0, max_val)
        if self.value > self.max_value:
            self.value = self.max_value

    def get_handle_rect(self):
        if self.max_value <= 0:
            hx = self.track_rect.x
        else:
            usable = self.track_rect.width - self.handle_width
            hx = self.track_rect.x + int(usable * self.value / self.max_value)
        hy = self.track_rect.centery - self.handle_height // 2
        return pygame.Rect(hx, hy, self.handle_width, self.handle_height)

    def handle_event(self, event):
        if self.max_value <= 0:
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            handle = self.get_handle_rect()
            if handle.collidepoint(event.pos):
                self.dragging = True
                return False
            if self.track_rect.collidepoint(event.pos):
                self._set_value_from_x(event.pos[0])
                self.dragging = True
                return True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
        if event.type == pygame.MOUSEMOTION and self.dragging:
            old = self.value
            self._set_value_from_x(event.pos[0])
            return self.value != old
        return False

    def _set_value_from_x(self, mouse_x):
        usable = self.track_rect.width - self.handle_width
        if usable <= 0:
            self.value = 0
            return
        relative = mouse_x - self.track_rect.x - self.handle_width // 2
        ratio = relative / usable
        ratio = max(0.0, min(1.0, ratio))
        self.value = round(ratio * self.max_value)

    def update(self, mouse_pos):
        handle = self.get_handle_rect()
        self.handle_hovered = handle.collidepoint(mouse_pos)

    def draw(self, surface):
        if self.max_value <= 0:
            return
        pygame.draw.rect(surface, (40, 40, 55), self.track_rect, border_radius=6)
        pygame.draw.rect(surface, (70, 70, 90), self.track_rect, width=1, border_radius=6)
        handle = self.get_handle_rect()
        if self.dragging:
            color = (140, 140, 200)
        elif self.handle_hovered:
            color = (120, 120, 180)
        else:
            color = (90, 90, 140)
        pygame.draw.rect(surface, color, handle, border_radius=5)
        pygame.draw.rect(surface, (170, 170, 220), handle, width=2, border_radius=5)
        cx, cy = handle.centerx, handle.centery
        for dy in (-2, 0, 2):
            pygame.draw.line(surface, (200, 200, 230),
                             (cx - 4, cy + dy), (cx + 4, cy + dy), 1)

# ============================================================
#  УРОВНИ
# ============================================================

LEVELS = [
    [
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        [1,0,0,0,1,0,0,0,0,0,0,0,0,0,1],
        [1,0,1,0,1,0,1,1,1,0,1,1,1,0,1],
        [1,0,1,0,0,0,0,0,1,0,0,0,1,0,1],
        [1,0,1,1,1,1,1,0,1,1,1,0,1,0,1],
        [1,0,0,0,0,0,1,0,0,0,0,0,1,0,1],
        [1,1,1,0,1,0,1,1,1,1,1,1,1,0,1],
        [1,4,0,0,1,0,0,0,0,0,0,0,0,0,1],
        [1,0,1,1,1,0,1,1,1,1,1,0,1,1,1],
        [1,0,0,0,0,0,1,2,2,2,1,0,0,0,1],
        [1,1,1,1,1,0,1,0,0,0,1,1,1,0,1],
        [1,0,0,0,0,0,0,0,1,0,0,0,0,0,1],
        [1,0,1,1,1,1,1,1,1,1,1,1,1,0,1],
        [1,0,0,0,0,0,0,0,0,0,0,0,0,3,1],
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    ],
    [
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
        [1,0,1,1,1,1,1,0,1,1,1,1,1,0,1],
        [1,0,1,2,2,2,0,0,0,2,2,2,1,0,1],
        [1,0,1,2,0,0,0,1,0,0,0,2,1,0,1],
        [1,0,0,0,0,1,0,4,0,1,0,0,0,0,1],
        [1,0,1,0,1,1,1,0,1,1,1,0,1,0,1],
        [1,0,1,0,0,0,0,0,0,0,0,0,1,0,1],
        [1,0,1,0,1,1,1,0,1,1,1,0,1,0,1],
        [1,0,0,0,0,1,0,0,0,1,0,0,0,0,1],
        [1,0,1,2,0,0,0,1,0,0,0,2,1,0,1],
        [1,0,1,2,2,2,0,0,0,2,2,2,1,0,1],
        [1,0,1,1,1,1,1,0,1,1,1,1,1,0,1],
        [1,0,0,0,0,0,0,3,0,0,0,0,0,0,1],
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    ],
    [
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        [1,0,0,0,0,0,1,0,1,0,0,0,0,0,1],
        [1,0,1,1,1,0,1,0,1,0,1,1,1,0,1],
        [1,0,1,0,0,0,0,0,0,0,0,0,1,0,1],
        [1,0,1,0,1,1,1,2,1,1,1,0,1,0,1],
        [1,0,0,0,1,0,0,2,0,0,1,0,0,0,1],
        [1,1,1,0,1,0,4,0,0,0,1,0,1,1,1],
        [1,2,2,0,2,2,0,0,0,2,2,0,2,2,1],
        [1,1,1,0,1,0,0,0,0,0,1,0,1,1,1],
        [1,0,0,0,1,0,0,2,0,0,1,0,0,0,1],
        [1,0,1,0,1,1,1,2,1,1,1,0,1,0,1],
        [1,0,1,0,0,0,0,0,0,0,0,0,1,0,1],
        [1,0,1,1,1,0,1,0,1,0,1,1,1,0,1],
        [1,0,0,0,0,0,1,3,1,0,0,0,0,0,1],
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    ],
    [
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
        [1,0,1,0,1,0,1,0,1,0,1,0,1,0,1],
        [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
        [1,0,1,0,1,0,1,0,1,0,1,0,1,0,1],
        [1,0,0,0,0,0,0,4,0,0,0,0,0,0,1],
        [1,0,1,0,1,0,1,0,1,0,1,0,1,0,1],
        [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
        [1,2,1,0,1,0,1,0,1,0,1,0,1,2,1],
        [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
        [1,0,1,0,1,0,1,0,1,0,1,0,1,0,1],
        [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
        [1,0,1,0,1,0,1,0,1,0,1,0,1,0,1],
        [1,0,0,0,0,0,0,3,0,0,0,0,0,0,1],
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    ],
    [
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        [1,0,0,0,0,1,0,0,0,1,0,0,0,0,1],
        [1,0,1,1,0,1,0,1,0,1,0,1,1,0,1],
        [1,0,0,1,0,0,0,1,0,0,0,1,0,0,1],
        [1,1,0,1,1,1,0,1,0,1,1,1,0,1,1],
        [1,0,0,0,0,0,0,4,0,0,0,0,0,0,1],
        [1,0,1,1,1,1,1,1,1,1,1,1,1,0,1],
        [1,0,0,0,0,0,2,2,2,0,0,0,0,0,1],
        [1,0,1,1,1,1,1,1,1,1,1,1,1,0,1],
        [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
        [1,1,0,1,1,1,0,1,0,1,1,1,0,1,1],
        [1,0,0,1,0,0,0,1,0,0,0,1,0,0,1],
        [1,0,1,1,0,1,0,1,0,1,0,1,1,0,1],
        [1,0,0,0,0,1,0,3,0,1,0,0,0,0,1],
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    ],
    [
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
        [1,0,2,2,2,0,1,1,1,0,2,2,2,0,1],
        [1,0,2,0,0,0,0,0,0,0,0,0,2,0,1],
        [1,0,2,0,1,1,1,0,1,1,1,0,2,0,1],
        [1,0,0,0,1,0,0,0,0,0,1,0,0,0,1],
        [1,1,1,0,1,0,4,1,0,0,1,0,1,1,1],
        [1,0,0,0,0,0,1,0,1,0,0,0,0,0,1],
        [1,1,1,0,1,0,0,1,0,0,1,0,1,1,1],
        [1,0,0,0,1,0,0,0,0,0,1,0,0,0,1],
        [1,0,2,0,1,1,1,0,1,1,1,0,2,0,1],
        [1,0,2,0,0,0,0,0,0,0,0,0,2,0,1],
        [1,0,2,2,2,0,1,1,1,0,2,2,2,0,1],
        [1,0,0,0,0,0,0,3,0,0,0,0,0,0,1],
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    ],
    [
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        [1,0,0,2,0,0,0,0,0,0,0,2,0,0,1],
        [1,0,1,1,1,0,1,1,1,0,1,1,1,0,1],
        [1,0,0,0,1,0,0,0,0,0,1,0,0,0,1],
        [1,2,1,0,1,0,1,2,1,0,1,0,1,2,1],
        [1,0,0,0,0,0,1,0,1,0,0,0,0,0,1],
        [1,0,1,0,1,1,1,0,1,1,1,0,1,0,1],
        [1,0,1,0,0,0,0,4,0,0,0,0,1,0,1],
        [1,0,1,0,1,1,1,0,1,1,1,0,1,0,1],
        [1,0,0,0,0,0,1,0,1,0,0,0,0,0,1],
        [1,2,1,0,1,0,1,2,1,0,1,0,1,2,1],
        [1,0,0,0,1,0,0,0,0,0,1,0,0,0,1],
        [1,0,1,1,1,0,1,1,1,0,1,1,1,0,1],
        [1,0,0,2,0,0,0,3,0,0,0,2,0,0,1],
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    ],
    [
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
        [1,0,0,0,1,0,0,0,0,0,1,0,0,0,1],
        [1,0,1,0,0,0,1,0,1,0,0,0,1,0,1],
        [1,0,0,0,1,0,0,0,0,0,1,0,0,0,1],
        [1,1,0,1,1,2,1,0,1,2,1,1,0,1,1],
        [1,0,0,0,2,0,0,0,0,0,2,0,0,0,1],
        [1,0,1,0,1,0,1,4,1,0,1,0,1,0,1],
        [1,0,0,0,0,0,0,0,0,0,0,0,0,0,1],
        [1,0,1,0,1,0,1,0,1,0,1,0,1,0,1],
        [1,0,0,0,2,0,0,0,0,0,2,0,0,0,1],
        [1,1,0,1,1,2,1,0,1,2,1,1,0,1,1],
        [1,0,0,0,1,0,0,0,0,0,1,0,0,0,1],
        [1,0,1,0,0,0,1,0,1,0,0,0,1,0,1],
        [1,0,0,0,1,0,0,3,0,0,1,0,0,0,1],
        [1,1,1,1,1,1,1,1,1,1,1,1,1,1,1],
    ],
]

COLORS = {
    1: (50, 50, 50),
    2: (220, 50, 50),
    3: (50, 200, 50),
    4: (255, 215, 0),
}

# ============================================================
#  КЛАСС ШАРИКА
# ============================================================

class Ball:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.radius = TILE // 2 - 4
        self.has_key = False

    def update(self, gx, gy, level):
        accel = 0.4
        friction = 0.92
        self.vx = self.vx * friction + gx * accel
        self.vy = self.vy * friction + gy * accel
        self.x += self.vx
        self.resolve_collisions('x', level)
        self.y += self.vy
        self.resolve_collisions('y', level)

    def resolve_collisions(self, axis, level):
        r = self.radius
        for row_i, row in enumerate(level):
            for col_i, cell in enumerate(row):
                if cell != 1:
                    continue
                wall = pygame.Rect(col_i * TILE, row_i * TILE, TILE, TILE)
                ball_rect = pygame.Rect(self.x - r, self.y - r, r * 2, r * 2)
                if ball_rect.colliderect(wall):
                    if axis == 'x':
                        if self.vx > 0:
                            self.x = wall.left - r
                        else:
                            self.x = wall.right + r
                        self.vx = 0
                    else:
                        if self.vy > 0:
                            self.y = wall.top - r
                        else:
                            self.y = wall.bottom + r
                        self.vy = 0

    def check_tiles(self, level):
        col = int(self.x // TILE)
        row = int(self.y // TILE)
        if 0 <= row < len(level) and 0 <= col < len(level[0]):
            cell = level[row][col]
            if cell == 2:
                play_sound(snd_death)
                return 'die'
            if cell == 4:
                self.has_key = True
                level[row][col] = 0
                play_sound(snd_key)
            if cell == 3 and self.has_key:
                play_sound(snd_win)
                return 'win'
        return None

    def draw(self, surface):
        color = (255, 215, 0) if self.has_key else (100, 180, 255)
        pygame.draw.circle(surface, color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surface, (255, 255, 255),
                           (int(self.x), int(self.y)), self.radius, 2)

# ============================================================
#  ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================================

def clamp(value, min_val, max_val):
    if value < min_val:
        return min_val
    if value > max_val:
        return max_val
    return value


def draw_text_centered(surface, text, font, color, y):
    rendered = font.render(text, True, color)
    x = WIDTH // 2 - rendered.get_width() // 2
    surface.blit(rendered, (x, y))


def draw_level_tiles(surface, level):
    for row_i, row in enumerate(level):
        for col_i, cell in enumerate(row):
            if cell in COLORS:
                rect = pygame.Rect(col_i * TILE, row_i * TILE, TILE, TILE)
                pygame.draw.rect(surface, COLORS[cell], rect)
                if cell == 1:
                    pygame.draw.rect(surface, (80, 80, 80), rect, 1)


def draw_arrow(surface, gx, gy):
    cx, cy = WIDTH - 30, 30
    pygame.draw.circle(surface, (255, 255, 255), (cx, cy), 16, 2)
    end = (cx + int(gx * 12), cy + int(gy * 12))
    pygame.draw.line(surface, (255, 100, 100), (cx, cy), end, 3)

# ============================================================
#  ЭКРАН: ГЛАВНОЕ МЕНЮ
# ============================================================

def main_ui():
    MAX_VISIBLE = 5
    BUTTON_SPACING = 70
    LEVELS_Y = 480

    btn_play = Button(WIDTH // 2, 300, 240, 55, "PLAY")
    btn_quit = Button(WIDTH // 2, 380, 240, 55, "EXIT",
                      color=(80, 40, 40),
                      hover_color=(130, 60, 60),
                      border_color=(200, 100, 100))
    btn_editor = Button(458, 380, 45, 45, "E",
                        color=(40, 70, 60),
                        hover_color=(60, 120, 90),
                        border_color=(100, 200, 150),
                        font=font_mid)

    slider_width = (MAX_VISIBLE - 1) * BUTTON_SPACING + 60
    slider_x = WIDTH // 2 - slider_width // 2
    slider_y = LEVELS_Y + 38
    slider = Slider(slider_x, slider_y, slider_width, 12)

    while True:
        mouse_pos = pygame.mouse.get_pos()
        total_levels = len(LEVELS)
        scroll_positions = max(0, total_levels - MAX_VISIBLE)
        slider.set_max(scroll_positions)
        start_index = slider.value
        visible_count = min(MAX_VISIBLE, total_levels)

        level_buttons = []
        for i in range(visible_count):
            level_idx = start_index + i
            if level_idx >= total_levels:
                break
            group_width = (visible_count - 1) * BUTTON_SPACING
            bx = WIDTH // 2 - group_width // 2 + i * BUTTON_SPACING
            btn = Button(bx, LEVELS_Y, 60, 50, str(level_idx + 1),
                         color=(40, 60, 80),
                         hover_color=(60, 100, 140),
                         border_color=(100, 160, 220))
            level_buttons.append((level_idx, btn))

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if btn_play.is_clicked(event):
                return ('play', 0)
            if btn_quit.is_clicked(event):
                pygame.quit()
                sys.exit()
            if btn_editor.is_clicked(event):
                return ('editor', 0)
            for level_idx, btn in level_buttons:
                if btn.is_clicked(event):
                    return ('play', level_idx)
            if event.type == pygame.MOUSEWHEEL:
                if mouse_pos[1] > 430:
                    slider.value = clamp(slider.value - event.y, 0, scroll_positions)
            slider.handle_event(event)

        btn_play.update(mouse_pos)
        btn_quit.update(mouse_pos)
        btn_editor.update(mouse_pos)
        slider.update(mouse_pos)
        for _, btn in level_buttons:
            btn.update(mouse_pos)

        screen.fill((20, 20, 30))
        draw_text_centered(screen, "GRAVITY MAZE", font_big, (100, 180, 255), 100)

        pulse = (math.sin(pygame.time.get_ticks() / 400) + 1) / 2
        brightness = int(100 + 155 * pulse)
        draw_text_centered(screen, "Change gravity to solve the maze!",
                           font_small, (brightness, brightness, brightness), 190)

        btn_play.draw(screen)
        btn_quit.draw(screen)
        btn_editor.draw(screen)

        if btn_editor.is_hovered:
            tip = font_tiny.render("Level Editor", True, (100, 200, 150))
            screen.blit(tip, (btn_editor.rect.centerx - tip.get_width() // 2,
                              btn_editor.rect.top - 22))

        draw_text_centered(screen, "SELECT LEVEL:", font_small, (150, 150, 180), 425)

        for _, btn in level_buttons:
            btn.draw(screen)

        if total_levels > 0:
            end_idx = min(start_index + visible_count, total_levels)
            range_text = f"{start_index + 1}-{end_idx} / {total_levels}"
            range_surf = font_tiny.render(range_text, True, (100, 100, 130))
            screen.blit(range_surf, (WIDTH // 2 - range_surf.get_width() // 2, LEVELS_Y + 60))

        slider.draw(screen)

        t = pygame.time.get_ticks() / 500
        bx = WIDTH // 2 + int(math.sin(t) * 60)
        by = 560 + int(math.cos(t * 1.3) * 15)
        pygame.draw.circle(screen, (100, 180, 255), (bx, by), 14)
        pygame.draw.circle(screen, (255, 255, 255), (bx, by), 14, 2)

        pygame.display.flip()
        clock.tick(FPS)

# ============================================================
#  ЭКРАН: ПРОИГРЫШ
# ============================================================

def lose(level_num):
    death_time = pygame.time.get_ticks()

    btn_restart = Button(WIDTH // 2, 320, 240, 55, "RESTART",
                         color=(80, 60, 30),
                         hover_color=(140, 100, 40),
                         border_color=(220, 170, 50))
    btn_menu = Button(WIDTH // 2, 400, 240, 55, "MAIN MENU",
                      color=(60, 60, 80),
                      hover_color=(90, 90, 130),
                      border_color=(150, 150, 200))

    while True:
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if btn_restart.is_clicked(event):
                return 'restart'
            if btn_menu.is_clicked(event):
                return 'menu'
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:
                    return 'restart'
                if event.key == pygame.K_ESCAPE:
                    return 'menu'

        btn_restart.update(mouse_pos)
        btn_menu.update(mouse_pos)

        elapsed = (pygame.time.get_ticks() - death_time) / 1000
        red = clamp(int(elapsed * 80), 0, 60)
        screen.fill((red, 8, 8))

        shake = int(math.sin(pygame.time.get_ticks() / 50) * max(0, 8 - elapsed * 4))
        title = font_big.render("YOU DIED", True, (255, 50, 50))
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2 + shake, 140))

        draw_text_centered(screen, f"Level {level_num + 1}", font_small, (180, 100, 100), 210)

        btn_restart.draw(screen)
        btn_menu.draw(screen)

        for i in range(15):
            x = i * TILE
            pygame.draw.polygon(screen, (220, 50, 50), [
                (x, HEIGHT), (x + TILE // 2, HEIGHT - 30), (x + TILE, HEIGHT)])

        pygame.display.flip()
        clock.tick(FPS)

# ============================================================
#  ЭКРАН: ПОБЕДА
# ============================================================

def win_screen(level_num):
    is_last_level = (level_num >= len(LEVELS) - 1)

    buttons = []
    y_offset = 300

    if not is_last_level:
        btn_next = Button(WIDTH // 2, y_offset, 280, 55, "NEXT LEVEL",
                          color=(30, 80, 50),
                          hover_color=(50, 140, 80),
                          border_color=(80, 220, 120))
        buttons.append(('next', btn_next))
        y_offset += 70

    btn_restart = Button(WIDTH // 2, y_offset, 280, 55, "PLAY AGAIN",
                         color=(80, 60, 30),
                         hover_color=(140, 100, 40),
                         border_color=(220, 170, 50))
    buttons.append(('restart', btn_restart))
    y_offset += 70

    btn_menu = Button(WIDTH // 2, y_offset, 280, 55, "MAIN MENU",
                      color=(60, 60, 80),
                      hover_color=(90, 90, 130),
                      border_color=(150, 150, 200))
    buttons.append(('menu', btn_menu))

    while True:
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            for action, btn in buttons:
                if btn.is_clicked(event):
                    return action
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN and not is_last_level:
                    return 'next'
                if event.key == pygame.K_r:
                    return 'restart'
                if event.key == pygame.K_ESCAPE:
                    return 'menu'

        for _, btn in buttons:
            btn.update(mouse_pos)

        screen.fill((10, 30, 10))

        if is_last_level:
            draw_text_centered(screen, "ALL LEVELS", font_big, (255, 215, 0), 100)
            draw_text_centered(screen, "COMPLETE!", font_big, (255, 215, 0), 160)
        else:
            draw_text_centered(screen, "LEVEL CLEAR!", font_big, (50, 255, 50), 120)
            draw_text_centered(screen, f"Level {level_num + 1} completed",
                               font_small, (150, 220, 150), 190)

        t = pygame.time.get_ticks()
        for i in range(12):
            sx = int(WIDTH / 2 + math.cos(t / 300 + i * 0.5) * (80 + i * 15))
            sy = int(250 + math.sin(t / 400 + i) * 30)
            size = 2 + int((math.sin(t / 200 + i) + 1) * 2)
            pygame.draw.circle(screen, (255, 215, 0), (sx, sy), size)

        for _, btn in buttons:
            btn.draw(screen)

        pygame.display.flip()
        clock.tick(FPS)

# ============================================================
#  ОСНОВНОЙ ИГРОВОЙ ЦИКЛ
# ============================================================

def main(level_num):
    level = copy.deepcopy(LEVELS[level_num])
    ball = Ball(1.5 * TILE, 1.5 * TILE)
    gravity_x, gravity_y = 0, 1

    btn_menu = Button(55, 575, 100, 40, "MENU",
                      color=(60, 60, 80),
                      hover_color=(90, 90, 130),
                      border_color=(150, 150, 200))

    while True:
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if btn_menu.is_clicked(event):
                return 'menu'
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return 'menu'
                elif event.key == pygame.K_LEFT:
                    gravity_x, gravity_y = -1, 0
                    play_sound(snd_gravity)
                elif event.key == pygame.K_RIGHT:
                    gravity_x, gravity_y = 1, 0
                    play_sound(snd_gravity)
                elif event.key == pygame.K_UP:
                    gravity_x, gravity_y = 0, -1
                    play_sound(snd_gravity)
                elif event.key == pygame.K_DOWN:
                    gravity_x, gravity_y = 0, 1
                    play_sound(snd_gravity)

        btn_menu.update(mouse_pos)

        ball.update(gravity_x, gravity_y, level)
        result = ball.check_tiles(level)

        if result == 'die':
            return 'die'
        elif result == 'win':
            return 'win'

        screen.fill((20, 20, 30))
        draw_level_tiles(screen, level)
        ball.draw(screen)
        draw_arrow(screen, gravity_x, gravity_y)

        key_text = "KEY: YES" if ball.has_key else "KEY: ---"
        key_color = (50, 255, 50) if ball.has_key else (255, 100, 100)
        key_surf = font_small.render(key_text, True, key_color)
        screen.blit(key_surf, (10, 8))

        lvl_surf = font_small.render(f"Level {level_num + 1}/{len(LEVELS)}",
                                     True, (180, 180, 200))
        screen.blit(lvl_surf, (WIDTH - lvl_surf.get_width() - 10, HEIGHT - 30))

        btn_menu.draw(screen)

        pygame.display.flip()
        clock.tick(FPS)

# ============================================================
#  РЕДАКТОР УРОВНЕЙ
# ============================================================

def level_editor():
    editor_level = []
    for r in range(ROWS):
        row = []
        for c in range(COLS):
            if r == 0 or r == ROWS - 1 or c == 0 or c == COLS - 1:
                row.append(1)
            else:
                row.append(0)
        editor_level.append(row)

    current_tile = 1
    TILE_NAMES = {0: "Empty", 1: "Wall", 2: "Spikes", 3: "Exit", 4: "Key"}
    TILE_DRAW_COLORS = {0: (30, 30, 40), 1: (50, 50, 50), 2: (220, 50, 50),
                        3: (50, 200, 50), 4: (255, 215, 0)}

    palette_buttons = []
    palette_labels = [".", "W", "X", "O", "K"]
    palette_bg = [(30,30,40),(50,50,50),(150,30,30),(30,130,30),(170,140,0)]
    palette_hv = [(60,60,70),(80,80,80),(200,60,60),(60,180,60),(220,180,30)]
    for i in range(5):
        bx = 25 + i * 48
        btn = Button(bx, 20, 42, 34, palette_labels[i],
                     color=palette_bg[i], hover_color=palette_hv[i],
                     border_color=(180, 180, 200), font=font_small)
        palette_buttons.append(btn)

    btn_play_test = Button(320, 20, 70, 34, "PLAY",
                           color=(30,80,50), hover_color=(50,140,80),
                           border_color=(80,220,120), font=font_small)
    btn_clear = Button(400, 20, 70, 34, "CLR",
                       color=(80,40,40), hover_color=(130,60,60),
                       border_color=(200,100,100), font=font_small)
    btn_save = Button(475, 20, 70, 34, "SAVE",
                      color=(40,60,80), hover_color=(60,100,140),
                      border_color=(100,160,220), font=font_small)
    btn_back = Button(550, 20, 70, 34, "BACK",
                      color=(60,60,80), hover_color=(90,90,130),
                      border_color=(150,150,200), font=font_small)

    all_buttons = palette_buttons + [btn_play_test, btn_clear, btn_save, btn_back]
    MAP_OFFSET_Y = 45
    notification = ""
    notification_time = 0
    drawing = False
    erasing = False

    while True:
        mouse_pos = pygame.mouse.get_pos()
        now = pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            for i, btn in enumerate(palette_buttons):
                if btn.is_clicked(event):
                    current_tile = i

            if btn_back.is_clicked(event):
                return 'menu'

            if btn_clear.is_clicked(event):
                for r in range(ROWS):
                    for c in range(COLS):
                        if r == 0 or r == ROWS-1 or c == 0 or c == COLS-1:
                            editor_level[r][c] = 1
                        else:
                            editor_level[r][c] = 0
                notification = "Map cleared!"
                notification_time = now

            if btn_save.is_clicked(event):
                has_key = any(cell == 4 for row in editor_level for cell in row)
                has_exit = any(cell == 3 for row in editor_level for cell in row)
                if not has_key or not has_exit:
                    notification = "Need KEY and EXIT!"
                    notification_time = now
                else:
                    LEVELS.append(copy.deepcopy(editor_level))
                    notification = f"Saved as Level {len(LEVELS)}!"
                    notification_time = now

            if btn_play_test.is_clicked(event):
                has_key = any(cell == 4 for row in editor_level for cell in row)
                has_exit = any(cell == 3 for row in editor_level for cell in row)
                if not has_key or not has_exit:
                    notification = "Need KEY and EXIT!"
                    notification_time = now
                else:
                    LEVELS.append(copy.deepcopy(editor_level))
                    test_idx = len(LEVELS) - 1
                    test_result = main(test_idx)
                    LEVELS.pop()
                    now = pygame.time.get_ticks()
                    if test_result == 'win':
                        notification = "Level beatable!"
                    elif test_result == 'die':
                        notification = "You died!"
                    else:
                        notification = "Returned."
                    notification_time = now

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return 'menu'
                if pygame.K_0 <= event.key <= pygame.K_4:
                    current_tile = event.key - pygame.K_0

            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    drawing = True
                elif event.button == 3:
                    erasing = True
            if event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1:
                    drawing = False
                elif event.button == 3:
                    erasing = False

        if drawing or erasing:
            mx, my = mouse_pos
            grid_col = mx // TILE
            grid_row = (my - MAP_OFFSET_Y) // TILE
            if (0 <= grid_row < ROWS and 0 <= grid_col < COLS and my > MAP_OFFSET_Y):
                if not (grid_row == 0 or grid_row == ROWS-1 or grid_col == 0 or grid_col == COLS-1):
                    on_button = any(b.rect.collidepoint(mouse_pos) for b in all_buttons)
                    if not on_button:
                        editor_level[grid_row][grid_col] = 0 if erasing else current_tile

        for btn in all_buttons:
            btn.update(mouse_pos)

        screen.fill((15, 15, 20))
        pygame.draw.rect(screen, (25, 25, 35), (0, 0, WIDTH, MAP_OFFSET_Y))
        pygame.draw.line(screen, (60, 60, 80), (0, MAP_OFFSET_Y), (WIDTH, MAP_OFFSET_Y), 2)

        for i, btn in enumerate(palette_buttons):
            if i == current_tile:
                highlight = btn.rect.inflate(6, 6)
                pygame.draw.rect(screen, (255, 255, 100), highlight, width=2, border_radius=10)

        for btn in all_buttons:
            btn.draw(screen)

        for row_i, row in enumerate(editor_level):
            for col_i, cell in enumerate(row):
                rx, ry = col_i * TILE, row_i * TILE + MAP_OFFSET_Y
                rect = pygame.Rect(rx, ry, TILE, TILE)
                color = TILE_DRAW_COLORS.get(cell, (30, 30, 40))
                pygame.draw.rect(screen, color, rect)
                pygame.draw.rect(screen, (40, 40, 50), rect, 1)
                cx, cy = rect.centerx, rect.centery
                if cell == 2:
                    pygame.draw.polygon(screen, (255, 80, 80),
                                        [(cx, cy-10), (cx-8, cy+8), (cx+8, cy+8)])
                elif cell == 3:
                    pygame.draw.circle(screen, (100, 255, 100), (cx, cy), 10)
                    pygame.draw.circle(screen, (200, 255, 200), (cx, cy), 10, 2)
                elif cell == 4:
                    pygame.draw.polygon(screen, (255, 230, 50),
                                        [(cx, cy-10), (cx+8, cy), (cx, cy+10), (cx-8, cy)])

        mx, my = mouse_pos
        grid_col, grid_row = mx // TILE, (my - MAP_OFFSET_Y) // TILE
        if 0 <= grid_row < ROWS and 0 <= grid_col < COLS and my > MAP_OFFSET_Y:
            hover_rect = pygame.Rect(grid_col * TILE, grid_row * TILE + MAP_OFFSET_Y, TILE, TILE)
            pygame.draw.rect(screen, (255, 255, 255), hover_rect, 2)

        info_y = MAP_OFFSET_Y + ROWS * TILE + 5
        if info_y < HEIGHT - 5:
            tile_name = TILE_NAMES.get(current_tile, "?")
            info = font_tiny.render(f"Tile: {current_tile} ({tile_name}) | LMB: paint  RMB: erase",
                                    True, (130, 130, 150))
            screen.blit(info, (10, info_y))

        if notification and now - notification_time < 2500:
            c = clamp(int(255 * (1.0 - (now - notification_time) / 2500)), 0, 255)
            if c > 0:
                notif_surf = font_mid.render(notification, True, (c, c, c))
                screen.blit(notif_surf, (WIDTH // 2 - notif_surf.get_width() // 2,
                                         MAP_OFFSET_Y + ROWS * TILE // 2 - 20))

        pygame.display.flip()
        clock.tick(FPS)

# ============================================================
#  ТОЧКА ВХОДА
# ============================================================

def run_game():
    while True:
        action, start_level = main_ui()
        if action == 'editor':
            level_editor()
            continue
        current_level = start_level
        while True:
            result = main(current_level)
            if result == 'win':
                win_action = win_screen(current_level)
                if win_action == 'next':
                    current_level += 1
                elif win_action == 'restart':
                    continue
                else:
                    break
            elif result == 'die':
                if lose(current_level) == 'restart':
                    continue
                else:
                    break
            else:
                break


if __name__ == '__main__':
    run_game()
