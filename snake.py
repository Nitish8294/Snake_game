import pygame
import sys
import random
import os
import math
import time

pygame.init()

# Window and grid
WIDTH, HEIGHT = 900, 600
CELL = 22
COLUMNS = WIDTH // CELL
ROWS = HEIGHT // CELL
DEFAULT_FPS = 8
MAX_FPS = 25

# Colors (modern palette)
BLACK = (12, 14, 18)
WHITE = (235, 236, 240)
GRID = (36, 40, 46)
HEAD = (88, 163, 255)
BODY = (86, 204, 153)
FOOD = (255, 99, 108)
ACCENT = (255, 206, 84)
GLASS = (255, 255, 255, 30)

# Colorblind palette
CB_HEAD = (0, 123, 165)
CB_BODY = (0, 158, 96)
CB_FOOD = (255, 140, 0)

# Funny/quips
EAT_QUIPS = [
    "Nom nom! That apple had it coming.",
    "Yum — instant noodle vibes.",
    "Crunch! Score +1. Ego -0.",
    "Snack time. Snake wins.",
    "This one's gluten-free. Probably."
]

DEATH_QUIPS = [
    "Ouch. That's gotta hurt.",
    "Too much snack, not enough smarts.",
    "Snake.exe has stopped working.",
    "You hugged yourself. Literally.",
    "Game over. Try not to cry."
]

# Confetti colors for celebrations
CONFETTI = [(255, 99, 108), (255, 206, 84), (88, 163, 255), (86, 204, 153), (180, 120, 255)]

# Files
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HIGHSCORE_FILE = os.path.join(BASE_DIR, "highscore.txt")
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")


def load_settings():
    try:
        import json

        with open(SETTINGS_FILE, "r") as f:
            s = json.load(f)
            return s
    except Exception:
        return {"sound": True, "colorblind": False, "first_run": True}


def save_settings(s):
    try:
        import json

        with open(SETTINGS_FILE, "w") as f:
            json.dump(s, f)
    except Exception:
        pass

# Pygame setup
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Snake — Modern")
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("Segoe UI", 18)
BIG = pygame.font.SysFont("Segoe UI", 48, bold=True)
SMALL = pygame.font.SysFont("Segoe UI", 14)


def load_highscore():
    try:
        with open(HIGHSCORE_FILE, "r") as f:
            return int(f.read().strip() or 0)
    except Exception:
        return 0


def save_highscore(value):
    try:
        with open(HIGHSCORE_FILE, "w") as f:
            f.write(str(int(value)))
    except Exception:
        pass


def draw_gradient_bg():
    for i in range(HEIGHT):
        t = i / HEIGHT
        r = int(18 * (1 - t) + 36 * t)
        g = int(20 * (1 - t) + 46 * t)
        b = int(30 * (1 - t) + 70 * t)
        pygame.draw.line(screen, (r, g, b), (0, i), (WIDTH, i))


def draw_rounded_rect(surface, rect, color, radius=8):
    x, y, w, h = rect
    pygame.draw.rect(surface, color, (x + radius, y, w - 2 * radius, h))
    pygame.draw.rect(surface, color, (x, y + radius, w, h - 2 * radius))
    pygame.draw.circle(surface, color, (x + radius, y + radius), radius)
    pygame.draw.circle(surface, color, (x + w - radius, y + radius), radius)
    pygame.draw.circle(surface, color, (x + radius, y + h - radius), radius)
    pygame.draw.circle(surface, color, (x + w - radius, y + h - radius), radius)


def random_food(snake):
    free = [(x, y) for x in range(COLUMNS) for y in range(ROWS) if (x, y) not in snake]
    return random.choice(free) if free else None


def lerp(a, b, t):
    return a + (b - a) * t


def render_text(text, font, color):
    return font.render(text, True, color)


def center_blit(surf, y_offset=0):
    rect = surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 + y_offset))
    screen.blit(surf, rect)


class Particle:
    def __init__(self, pos, vel, color, size, life):
        self.pos = list(pos)
        self.vel = list(vel)
        self.color = color
        self.size = size
        self.life = life
        self.gravity = 180

    def update(self, dt):
        self.life -= dt
        self.pos[0] += self.vel[0] * dt
        self.pos[1] += self.vel[1] * dt
        # apply simple gravity
        self.vel[1] += self.gravity * dt

    def draw(self):
        if self.life > 0:
            a = max(0, min(255, int(255 * (self.life / 1.0))))
            surf = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
            pygame.draw.circle(surf, (*self.color, a), (self.size, self.size), self.size)
            screen.blit(surf, (self.pos[0] - self.size, self.pos[1] - self.size))


def game_loop(starting_fps=DEFAULT_FPS):
    highscore = load_highscore()
    fps = starting_fps
    # load user settings
    settings = load_settings()
    sound_on = settings.get("sound", True)
    colorblind = settings.get("colorblind", False)
    first_run = settings.get("first_run", True)
    settings_open = False

    # active colors based on accessibility setting
    head_color = CB_HEAD if colorblind else HEAD
    body_color = CB_BODY if colorblind else BODY
    food_color = CB_FOOD if colorblind else FOOD

    # initial snake (len 3), head at index 0
    snake = [(COLUMNS // 2 + i, ROWS // 2) for i in range(2, -1, -1)]
    prev_snake = list(snake)
    direction = (1, 0)
    food = random_food(snake)
    score = 0
    paused = False
    game_over = False
    show_grid = False

    particles = []
    toast = None
    toast_timer = 0.0

    move_interval = 1.0 / fps
    time_since_move = 0.0
    last_time = time.time()
    # HUD button rects
    pause_rect = pygame.Rect(WIDTH - 200, 10, 90, 36)
    settings_rect = pygame.Rect(WIDTH - 100, 10, 90, 36)

    while True:
        now = time.time()
        dt = now - last_time
        last_time = now
        time_since_move += dt

        # first-run tutorial overlay
        if first_run and not settings_open:
            # simple modal: show instructions until user dismisses
            draw_gradient_bg()
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((6, 6, 8, 180))
            screen.blit(overlay, (0, 0))
            h1 = render_text("Welcome to Snack Edition!", BIG, ACCENT)
            center_blit(h1, -60)
            lines = [
                "Use Arrow keys or WASD to move the snake.",
                "Eat the colorful snacks — don't run into yourself.",
                "Press P to pause. Click or press Space to continue.",
            ]
            for i, l in enumerate(lines):
                t = render_text(l, SMALL, WHITE)
                center_blit(t, -10 + i * 28)

            btn_w, btn_h = 160, 44
            bx, by = WIDTH // 2 - btn_w // 2, HEIGHT // 2 + 80
            draw_rounded_rect(screen, (bx, by, btn_w, btn_h), (30, 30, 36, 220), 12)
            bt = render_text("Got it! Start snacking", FONT, ACCENT)
            screen.blit(bt, (bx + btn_w // 2 - bt.get_width() // 2, by + btn_h // 2 - bt.get_height() // 2))

            pygame.display.flip()

            waiting = True
            while waiting:
                for ev2 in pygame.event.get():
                    if ev2.type == pygame.QUIT:
                        save_highscore(highscore)
                        pygame.quit()
                        sys.exit()
                    if ev2.type == pygame.KEYDOWN:
                        if ev2.key in (pygame.K_SPACE, pygame.K_RETURN):
                            waiting = False
                    if ev2.type == pygame.MOUSEBUTTONDOWN and ev2.button == 1:
                        mx, my = ev2.pos
                        if bx <= mx <= bx + btn_w and by <= my <= by + btn_h:
                            waiting = False
                clock.tick(30)

            first_run = False
            settings["first_run"] = False
            save_settings(settings)

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                save_highscore(highscore)
                pygame.quit()
                sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    save_highscore(highscore)
                    pygame.quit()
                    sys.exit()
                if ev.key == pygame.K_p:
                    paused = not paused
                if ev.key == pygame.K_g:
                    show_grid = not show_grid
                if ev.key == pygame.K_r and game_over:
                    return True, fps  # restart
                if ev.key == pygame.K_m and game_over:
                    return False, fps  # back to menu
                if not game_over and not paused:
                    if ev.key in (pygame.K_UP, pygame.K_w) and direction != (0, 1):
                        direction = (0, -1)
                    elif ev.key in (pygame.K_DOWN, pygame.K_s) and direction != (0, -1):
                        direction = (0, 1)
                    elif ev.key in (pygame.K_LEFT, pygame.K_a) and direction != (1, 0):
                        direction = (-1, 0)
                    elif ev.key in (pygame.K_RIGHT, pygame.K_d) and direction != (-1, 0):
                        direction = (1, 0)
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                mx, my = ev.pos
                if pause_rect.collidepoint(mx, my):
                    paused = not paused
                if settings_rect.collidepoint(mx, my):
                    settings_open = not settings_open

        # movement tick
        stepped = False
        # settings modal
        if settings_open:
            # draw modal and block until closed
            draw_gradient_bg()
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((6, 6, 8, 200))
            screen.blit(overlay, (0, 0))

            mw, mh = 520, 260
            mx, my = WIDTH // 2 - mw // 2, HEIGHT // 2 - mh // 2
            draw_rounded_rect(screen, (mx, my, mw, mh), (28, 30, 34, 230), 12)
            title = render_text("Settings", BIG, WHITE)
            screen.blit(title, (mx + 20, my + 18))

            # options
            s1 = render_text(f"Sound: {'On' if sound_on else 'Off'} (click)", FONT, WHITE)
            screen.blit(s1, (mx + 28, my + 100))
            s2 = render_text(f"Colorblind Mode: {'On' if colorblind else 'Off'} (click)", FONT, WHITE)
            screen.blit(s2, (mx + 28, my + 140))

            # buttons
            btn_close = (mx + mw - 120, my + mh - 64, 96, 44)
            draw_rounded_rect(screen, btn_close, (40, 40, 46, 220), 10)
            btxt = render_text("Close", FONT, ACCENT)
            screen.blit(btxt, (btn_close[0] + btn_close[2] // 2 - btxt.get_width() // 2, btn_close[1] + btn_close[3] // 2 - btxt.get_height() // 2))
            rs = (mx + 28, my + mh - 64, 160, 44)
            draw_rounded_rect(screen, rs, (40, 40, 46, 220), 10)
            rstxt = render_text("Reset Highscore", SMALL, ACCENT)
            screen.blit(rstxt, (rs[0] + 12, rs[1] + rs[3] // 2 - rstxt.get_height() // 2))

            pygame.display.flip()

            blocking = True
            while blocking:
                for ev2 in pygame.event.get():
                    if ev2.type == pygame.QUIT:
                        save_highscore(highscore)
                        pygame.quit()
                        sys.exit()
                    if ev2.type == pygame.KEYDOWN:
                        if ev2.key in (pygame.K_ESCAPE, pygame.K_RETURN):
                            blocking = False
                    if ev2.type == pygame.MOUSEBUTTONDOWN and ev2.button == 1:
                        mx2, my2 = ev2.pos
                        # toggle sound
                        if mx + 28 <= mx2 <= mx + 28 + 300 and my + 100 <= my2 <= my + 100 + 28:
                            sound_on = not sound_on
                            settings["sound"] = sound_on
                            save_settings(settings)
                        # toggle colorblind
                        if mx + 28 <= mx2 <= mx + 28 + 420 and my + 140 <= my2 <= my + 140 + 28:
                            colorblind = not colorblind
                            settings["colorblind"] = colorblind
                            # apply palette change immediately
                            head_color = CB_HEAD if colorblind else HEAD
                            body_color = CB_BODY if colorblind else BODY
                            food_color = CB_FOOD if colorblind else FOOD
                            save_settings(settings)
                        # reset highscore
                        if rs[0] <= mx2 <= rs[0] + rs[2] and rs[1] <= my2 <= rs[1] + rs[3]:
                            save_highscore(0)
                        # close
                        if btn_close[0] <= mx2 <= btn_close[0] + btn_close[2] and btn_close[1] <= my2 <= btn_close[1] + btn_close[3]:
                            blocking = False
                clock.tick(30)

            settings_open = False
        if not paused and not game_over and time_since_move >= move_interval:
            stepped = True
            time_since_move -= move_interval
            prev_snake = list(snake)
            head = (snake[0][0] + direction[0], snake[0][1] + direction[1])
            head = (head[0] % COLUMNS, head[1] % ROWS)  # wrap-around

            if head in snake:
                game_over = True
                if score > highscore:
                    highscore = score
                    save_highscore(highscore)
                # death quip and confetti
                toast = random.choice(DEATH_QUIPS)
                toast_timer = 2.4
                cx = head[0] * CELL + CELL / 2
                cy = head[1] * CELL + CELL / 2
                for _ in range(48):
                    ang = random.random() * math.tau
                    spd = random.uniform(40, 220)
                    c = random.choice(CONFETTI)
                    particles.append(Particle((cx, cy), (math.cos(ang) * spd, math.sin(ang) * spd * 0.9 - 60), c, random.randint(2, 7), 1.6))
            else:
                snake.insert(0, head)
                if head == food:
                    score += 1
                    food = random_food(snake)
                    # spawn confetti particles at food location
                    fx = head[0] * CELL + CELL / 2
                    fy = head[1] * CELL + CELL / 2
                    for _ in range(18):
                        ang = random.random() * math.tau
                        spd = random.uniform(30, 140)
                        c = random.choice(CONFETTI)
                        particles.append(Particle((fx, fy), (math.cos(ang) * spd, math.sin(ang) * spd * 0.7 - 40), c, random.randint(2, 6), 1.2))
                    # show a funny quip toast
                    toast = random.choice(EAT_QUIPS)
                    toast_timer = 1.6
                    if score % 5 == 0:
                        fps = min(MAX_FPS, fps + 1)
                        move_interval = 1.0 / fps
                else:
                    snake.pop()

        # update particles
        for p in particles[:]:
            p.update(dt)
            if p.life <= 0:
                particles.remove(p)

        # update toast
        if toast is not None:
            toast_timer -= dt
            if toast_timer <= 0:
                toast = None

        # render
        draw_gradient_bg()

        if show_grid:
            for x in range(0, WIDTH, CELL):
                pygame.draw.line(screen, GRID, (x, 0), (x, HEIGHT))
            for y in range(0, HEIGHT, CELL):
                pygame.draw.line(screen, GRID, (0, y), (WIDTH, y))

        # interpolation factor for smooth movement
        t = min(1.0, time_since_move / max(1e-6, move_interval)) if not stepped else 0.0

        # draw food with subtle pulse
        if food:
            fx = food[0] * CELL + CELL // 2
            fy = food[1] * CELL + CELL // 2
            pulse = 1.0 + 0.08 * math.sin(time.time() * 6)
            s = int(CELL * 0.7 * pulse)
            pygame.draw.circle(screen, food_color, (fx, fy), s // 2)

        # draw snake segments with interpolation between prev_snake and snake
        for i in range(len(snake)):
            # determine prev and next positions for segment i
            try:
                prev = prev_snake[i]
            except Exception:
                prev = snake[i]
            curr = snake[i]
            px = lerp(prev[0] * CELL + CELL / 2, curr[0] * CELL + CELL / 2, t)
            py = lerp(prev[1] * CELL + CELL / 2, curr[1] * CELL + CELL / 2, t)
            color = head_color if i == 0 else body_color
            # shadow
            shadow_surf = pygame.Surface((CELL + 6, CELL + 6), pygame.SRCALPHA)
            pygame.draw.circle(shadow_surf, (0, 0, 0, 60), (shadow_surf.get_width() // 2, shadow_surf.get_height() // 2), CELL // 2 + 2)
            screen.blit(shadow_surf, (px - shadow_surf.get_width() // 2 + 2, py - shadow_surf.get_height() // 2 + 4))
            # body circle
            pygame.draw.circle(screen, color, (int(px), int(py)), CELL // 2 - 1)
            # draw eyes on head
            if i == 0:
                eye_offset = CELL * 0.18
                pupil_offset = CELL * 0.03
                dx, dy = direction
                ex1 = int(px - eye_offset + dx * 3)
                ey1 = int(py - eye_offset + dy * 3)
                ex2 = int(px + eye_offset + dx * 3)
                ey2 = int(py - eye_offset + dy * 3)
                pygame.draw.circle(screen, WHITE, (ex1, ey1), max(2, CELL // 10))
                pygame.draw.circle(screen, WHITE, (ex2, ey2), max(2, CELL // 10))
                pygame.draw.circle(screen, (20, 20, 24), (ex1 + int(dx * pupil_offset), ey1 + int(dy * pupil_offset)), max(1, CELL // 16))
                pygame.draw.circle(screen, (20, 20, 24), (ex2 + int(dx * pupil_offset), ey2 + int(dy * pupil_offset)), max(1, CELL // 16))

        # draw particles
        for p in particles:
            p.draw()

        # HUD
        hud_surf = render_text(f"Score: {score}", FONT, WHITE)
        screen.blit(hud_surf, (14, 12))
        hs_surf = render_text(f"High: {highscore}", SMALL, WHITE)
        screen.blit(hs_surf, (14, 36))

        speed_surf = render_text(f"Speed: {fps}", SMALL, WHITE)
        screen.blit(speed_surf, (WIDTH - 110, 14))

        # HUD buttons (pause/settings)
        draw_rounded_rect(screen, (pause_rect.x, pause_rect.y, pause_rect.w, pause_rect.h), (30, 30, 36, 220), 8)
        ptxt = render_text("Resume" if paused else "Pause", SMALL, WHITE)
        screen.blit(ptxt, (pause_rect.x + pause_rect.w // 2 - ptxt.get_width() // 2, pause_rect.y + pause_rect.h // 2 - ptxt.get_height() // 2))

        draw_rounded_rect(screen, (settings_rect.x, settings_rect.y, settings_rect.w, settings_rect.h), (30, 30, 36, 220), 8)
        stxt = render_text("Settings", SMALL, WHITE)
        screen.blit(stxt, (settings_rect.x + settings_rect.w // 2 - stxt.get_width() // 2, settings_rect.y + settings_rect.h // 2 - stxt.get_height() // 2))

        # draw toast if present
        if toast:
            w = min(WIDTH - 80, 550)
            h = 44
            surf = pygame.Surface((w, h), pygame.SRCALPHA)
            draw_rounded_rect(surf, (0, 0, w, h), (20, 20, 24, 210), 10)
            txt = render_text(toast, SMALL, WHITE)
            surf.blit(txt, (12, h // 2 - txt.get_height() // 2))
            screen.blit(surf, (WIDTH // 2 - w // 2, 72))

        if paused:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((10, 10, 10, 140))
            screen.blit(overlay, (0, 0))
            s = render_text("PAUSED", BIG, ACCENT)
            center_blit(s)
            info = render_text("Press P to resume", SMALL, WHITE)
            center_blit(info, 70)

        if game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            screen.blit(overlay, (0, 0))
            over = render_text("GAME OVER", BIG, ACCENT)
            center_blit(over)
            info = render_text("R = Restart    M = Menu    ESC = Quit", SMALL, WHITE)
            center_blit(info, 70)

        pygame.display.flip()
        clock.tick(60)


def menu():
    selected_fps = DEFAULT_FPS
    btns = [
        ("Play", (WIDTH // 2 - 90, HEIGHT // 2 - 20, 180, 48)),
        ("Easy", (WIDTH // 2 - 200, HEIGHT // 2 + 60, 120, 40)),
        ("Normal", (WIDTH // 2 - 60, HEIGHT // 2 + 60, 120, 40)),
        ("Hard", (WIDTH // 2 + 80, HEIGHT // 2 + 60, 120, 40)),
    ]

    while True:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_SPACE:
                    return selected_fps
                if ev.key == pygame.K_c:
                    save_highscore(0)
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                mx, my = ev.pos
                for label, rect in btns:
                    x, y, w, h = rect
                    if x <= mx <= x + w and y <= my <= y + h:
                        if label == "Play":
                            return selected_fps
                        if label == "Easy":
                            selected_fps = 6
                        if label == "Normal":
                            selected_fps = DEFAULT_FPS
                        if label == "Hard":
                            selected_fps = 14

        draw_gradient_bg()

        # title card (funny)
        title = render_text("S N A K E — The Snack Edition", BIG, WHITE)
        center_blit(title, -90)
        subtitle = render_text("Eat apples, not feelings. Arrows/WASD to boop.", SMALL, WHITE)
        center_blit(subtitle, -40)

        # buttons
        mx, my = pygame.mouse.get_pos()
        for label, rect in btns:
            x, y, w, h = rect
            hovered = x <= mx <= x + w and y <= my <= y + h
            color = (255, 255, 255, 18) if not hovered else (255, 255, 255, 40)
            surf = pygame.Surface((w, h), pygame.SRCALPHA)
            draw_rounded_rect(surf, (0, 0, w, h), (30, 30, 36, 200), 10)
            screen.blit(surf, (x, y))
            txt = render_text(label, FONT, WHITE if not hovered else ACCENT)
            screen.blit(txt, (x + w // 2 - txt.get_width() // 2, y + h // 2 - txt.get_height() // 2))

        # footer
        hs = render_text(f"High Score: {load_highscore()}  •  Made with snack & love", SMALL, WHITE)
        screen.blit(hs, (WIDTH // 2 - hs.get_width() // 2, HEIGHT - 40))

        pygame.display.flip()
        clock.tick(60)


def main():
    while True:
        fps = menu()
        restart, fps = game_loop(starting_fps=fps)
        if not restart:
            continue


if __name__ == "__main__":
    main()