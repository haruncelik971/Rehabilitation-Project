from collections import deque
import json
import math
import os
import random
import socket
import sys
import pygame

# --- AĞ VE EKRAN AYARLARI ---
UDP_IP = "127.0.0.1"
UDP_PORT = 5006

WIDTH, HEIGHT = 1024, 640
GROUND_Y = 500
FPS = 60

ASSET_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets", "duck_hunt", "images"
)

SOUND_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "assets", "duck_hunt", "sounds"
)


def load_sound(base_name, volume=0.7):
    """Ses dosyası varsa (.wav, .ogg, .mp3) yükler, yoksa None döner."""
    if not pygame.mixer.get_init():
        return None
    for ext in (".wav", ".ogg", ".mp3"):
        path = os.path.join(SOUND_DIR, base_name + ext)
        if os.path.exists(path):
            try:
                snd = pygame.mixer.Sound(path)
                snd.set_volume(volume)
                return snd
            except Exception:
                return None
    return None


def load_image(base_name, size=None, remove_white=False):
    """Görsel varsa (.png, .jpg, .jpeg, .jfif) yükler, kenarlardaki beyazlığı tamamen temizler."""
    path = None
    for ext in (".png", ".jpg", ".jpeg", ".jfif"):
        candidate = os.path.join(ASSET_DIR, base_name + ext)
        if os.path.exists(candidate):
            path = candidate
            break
    if not path:
        return None
    try:
        img = pygame.image.load(path).convert_alpha()
        if remove_white:
            # 1. Beyazla karışma olmadan hızlı ön-ölçekleme
            work_size = (280, 280)
            img = pygame.transform.scale(img, work_size)
            w, h = img.get_size()

            def is_near_white(px, min_val=200, max_diff=40):
                r, g, b, _ = px
                return min(r, g, b) >= min_val and (max(r, g, b) - min(r, g, b)) <= max_diff

            # 2. Dış kenarlardan içeri doğru flood-fill ile arka planı şeffaf yap
            visited = [[False] * h for _ in range(w)]
            q = deque()
            for x in range(w):
                q.append((x, 0))
                q.append((x, h - 1))
            for y in range(h):
                q.append((0, y))
                q.append((w - 1, y))

            while q:
                cx, cy = q.popleft()
                if cx < 0 or cx >= w or cy < 0 or cy >= h or visited[cx][cy]:
                    continue
                visited[cx][cy] = True
                if is_near_white(img.get_at((cx, cy))):
                    img.set_at((cx, cy), (0, 0, 0, 0))
                    q.append((cx + 1, cy))
                    q.append((cx - 1, cy))
                    q.append((cx, cy + 1))
                    q.append((cx, cy - 1))

            # 3. Şeffaf sınıra değen 1 piksellik beyaz kenar kalıntılarını temizle
            fringe = []
            for x in range(1, w - 1):
                for y in range(1, h - 1):
                    px = img.get_at((x, y))
                    if px[3] > 0 and is_near_white(px, min_val=150, max_diff=55):
                        if (
                            img.get_at((x + 1, y))[3] == 0
                            or img.get_at((x - 1, y))[3] == 0
                            or img.get_at((x, y + 1))[3] == 0
                            or img.get_at((x, y - 1))[3] == 0
                        ):
                            fringe.append((x, y))
            for fx, fy in fringe:
                img.set_at((fx, fy), (0, 0, 0, 0))

        if size:
            img = pygame.transform.smoothscale(img, size)
        return img
    except Exception:
        return None


class Duck:
    def __init__(self, sprites_right, sprites_left):
        self.golden = random.random() < 0.22
        self.points = 250 if self.golden else 100
        self.x = random.randint(150, WIDTH - 150)
        self.y = GROUND_Y + 20
        direction = random.choice([-1, 1])

        spd_x = random.uniform(2.0, 2.8) if self.golden else random.uniform(1.1, 1.8)
        spd_y = random.uniform(-1.55, -1.15) if self.golden else random.uniform(-1.05, -0.65)
        self.vx = spd_x * direction
        self.vy = spd_y

        self.state = "flying"  # flying | shot | falling
        self.state_timer = 0
        self.anim_timer = 0.0
        self.frame_idx = 0
        self.radius = 36

        self.sprites_right = sprites_right
        self.sprites_left = sprites_left

    def update(self):
        self.anim_timer += 0.20 if self.golden else 0.14
        if self.state == "flying":
            self.x += self.vx
            self.y += self.vy
            if self.x < 45 or self.x > WIDTH - 45:
                self.vx *= -1
            if self.y < -50:
                return "escaped"
        elif self.state == "shot":
            self.state_timer -= 1
            if self.state_timer <= 0:
                self.state = "falling"
        elif self.state == "falling":
            self.y += 9.0
            if self.y > GROUND_Y + 60:
                return "fallen"
        return "alive"

    def draw(self, surface):
        facing_right = self.vx >= 0
        sprites = self.sprites_right if facing_right else self.sprites_left

        if sprites:
            idx = int(self.anim_timer) % len(sprites)
            img = sprites[idx]
            if self.state == "falling":
                img = pygame.transform.rotate(img, -90 if facing_right else 90)
            rect = img.get_rect(center=(int(self.x), int(self.y)))
            surface.blit(img, rect)
            if self.golden and self.state == "flying":
                pygame.draw.circle(surface, (250, 204, 21), (int(self.x), int(self.y)), 42, 2)
        else:
            # Görsel henüz yüklenmediyse yedek çizim
            x, y = int(self.x), int(self.y)
            d = 1 if facing_right else -1
            body_c = (234, 179, 8) if self.golden else (120, 53, 15)
            head_c = (250, 204, 21) if self.golden else (21, 128, 61)
            pygame.draw.ellipse(surface, body_c, (x - 28, y - 15, 56, 30))
            pygame.draw.circle(surface, head_c, (x + d * 24, y - 12), 13)
            pygame.draw.polygon(surface, (249, 115, 22), [(x + d * 34, y - 16), (x + d * 48, y - 12), (x + d * 34, y - 7)])
            flap = int(math.sin(self.anim_timer * 2.5) * 22) if self.state == "flying" else -10
            pygame.draw.polygon(surface, (161, 98, 7), [(x - d * 8, y - 2), (x + d * 10, y - 2), (x - d * 14, y - flap)])


class Particle:
    def __init__(self, x, y, color):
        angle = random.uniform(0, 2 * math.pi)
        spd = random.uniform(2.0, 7.5)
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * spd
        self.vy = math.sin(angle) * spd - 2.0
        self.color = color
        self.life = random.randint(20, 38)
        self.size = random.randint(3, 6)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.22
        self.life -= 1
        return self.life > 0

    def draw(self, surface):
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.size)


class PopupText:
    def __init__(self, x, y, text, color, font):
        self.x = x
        self.y = y
        self.surf = font.render(text, True, color)
        self.life = 35

    def update(self):
        self.y -= 1.4
        self.life -= 1
        return self.life > 0

    def draw(self, surface):
        surface.blit(self.surf, (int(self.x - self.surf.get_width() // 2), int(self.y)))


def main():
    pygame.init()
    try:
        pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    except Exception:
        pass

    sounds = {
        "shot": load_sound("shot", 0.65),
        "hit": load_sound("hit", 0.70),
        "golden_hit": load_sound("golden_hit", 0.80),
        "quack": load_sound("quack", 0.50),
        "miss": load_sound("miss", 0.45),
        "escape": load_sound("escape", 0.55),
        "gameover": load_sound("gameover", 0.70),
    }
    muted = False

    def play_sfx(name):
        if not muted and sounds.get(name):
            sounds[name].play()


    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Ördek Avı (Pygame 60 FPS)")
    clock = pygame.time.Clock()

    font_hud = pygame.font.SysFont("consolas", 22, bold=True)
    font_small = pygame.font.SysFont("consolas", 16, bold=True)
    font_big = pygame.font.SysFont("consolas", 42, bold=True)

    # UDP 5006 (Ana Panel Köprüsü) dinleyici - non-blocking
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((UDP_IP, UDP_PORT))
    sock.setblocking(False)

    # Görselleri yükle (varsa)
    bg_img = load_image("bg", (WIDTH, HEIGHT))
    d1 = load_image("duck_1", (140, 140), remove_white=True)
    d2 = load_image("duck_2", (140, 140), remove_white=True)
    sprites_right = [img for img in (d1, d2) if img is not None]
    sprites_left = [pygame.transform.flip(img, True, False) for img in sprites_right]

    # Oyun durumu
    pitch, roll, force = 0.0, 0.0, 0
    aim_x, aim_y = WIDTH // 2, HEIGHT // 2 - 40
    trigger_ready = True
    score, hits, misses_left = 0, 0, 5
    game_over = False
    shake_frames = 0
    flash_alpha = 0
    spawn_timer = 0

    ducks = [Duck(sprites_right, sprites_left)]
    particles = []
    popups = []

    running = True
    while running:
        # 1. Pencere olayları
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r and game_over:
                    score, hits, misses_left = 0, 0, 5
                    game_over = False
                    ducks = [Duck(sprites_right, sprites_left)]
                    particles.clear()
                    popups.clear()
                elif event.key == pygame.K_m:
                    muted = not muted

        # 2. En güncel UDP sensör paketini oku
        while True:
            try:
                data, _ = sock.recvfrom(1024)
                parsed = json.loads(data.decode("utf-8"))
                pitch = float(parsed.get("pitch", pitch))
                roll = float(parsed.get("roll", roll))
                force = int(parsed.get("force", force))
            except BlockingIOError:
                break
            except Exception:
                break

        # 3. Nişangah ve Tetik (Sık > 380, Bırak < 250)
        clamped_roll = max(-55.0, min(55.0, roll))
        clamped_pitch = max(-50.0, min(50.0, pitch))
        target_x = ((clamped_roll + 55.0) / 110.0) * (WIDTH - 80) + 40
        target_y = ((50.0 - clamped_pitch) / 100.0) * (GROUND_Y - 30) + 30
        aim_x += (target_x - aim_x) * 0.25
        aim_y += (target_y - aim_y) * 0.25

        if not game_over:
            if force >= 380 and trigger_ready:
                trigger_ready = False
                play_sfx("shot")  # <--- SES: Tüfek atışı
                shake_frames = 6
                flash_alpha = 110
                hit_any = False

                for d in ducks:
                    if d.state != "flying":
                        continue
                    dist = math.hypot(aim_x - d.x, aim_y - d.y)
                    if dist <= d.radius + 20:
                        d.state = "shot"
                        d.state_timer = 12
                        d.vx = 0
                        d.vy = 0
                        score += d.points
                        hits += 1
                        hit_any = True
                        play_sfx("golden_hit" if d.golden else "hit")  # <--- SES: İsabet / Altın ördek
                        colors = [(250, 204, 21), (254, 240, 138), (255, 255, 255)] if d.golden else [(161, 98, 7), (21, 128, 61), (255, 255, 255)]
                        for _ in range(18):
                            particles.append(Particle(d.x, d.y, random.choice(colors)))
                        popups.append(PopupText(d.x, d.y - 25, f"+{d.points}!", (74, 222, 128), font_hud))
                        break

                if not hit_any:
                    play_sfx("miss")  # <--- SES: Iska
                    popups.append(PopupText(aim_x, aim_y - 20, "ISKA!", (248, 113, 113), font_hud))
            elif force < 250:
                trigger_ready = True

            # Yeni ördek üret
            spawn_timer += 1
            if spawn_timer >= 150 and len(ducks) < 2:
                ducks.append(Duck(sprites_right, sprites_left))
                play_sfx("quack")  # <--- SES: Ördek çıkışı
                spawn_timer = 0

            # Ördekleri güncelle
            alive_ducks = []
            for d in ducks:
                res = d.update()
                if res == "escaped":
                    misses_left -= 1
                    if misses_left <= 0:
                        game_over = True
                        play_sfx("gameover")  # <--- SES: Seans bitti
                    else:
                        play_sfx("escape")  # <--- SES: Ördek kaçtı
                elif res == "alive":
                    alive_ducks.append(d)
            ducks = alive_ducks

            # Yeni ördek üret
            spawn_timer += 1
            if spawn_timer >= 150 and len(ducks) < 2:
                ducks.append(Duck(sprites_right, sprites_left))
                spawn_timer = 0

            # Ördekleri güncelle
            alive_ducks = []
            for d in ducks:
                res = d.update()
                if res == "escaped":
                    misses_left -= 1
                    if misses_left <= 0:
                        game_over = True
                elif res == "alive":
                    alive_ducks.append(d)
            ducks = alive_ducks

        particles = [p for p in particles if p.update()]
        popups = [p for p in popups if p.update()]

        # 4. Çizim (Ekran sarsıntısı ofseti)
        ox = random.randint(-5, 5) if shake_frames > 0 else 0
        oy = random.randint(-5, 5) if shake_frames > 0 else 0
        if shake_frames > 0:
            shake_frames -= 1

        world = pygame.Surface((WIDTH, HEIGHT))
        if bg_img:
            world.blit(bg_img, (0, 0))
        else:
            # Yedek gökyüzü ve zemin
            world.fill((56, 189, 248))
            pygame.draw.rect(world, (21, 128, 61), (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))

        for d in ducks:
            d.draw(world)
        for p in particles:
            p.draw(world)
        for pop in popups:
            pop.draw(world)

        # Nişangah
        shrink = min(10, int((force / 380.0) * 10))
        r = 28 - shrink
        c_color = (34, 197, 94) if trigger_ready else (148, 163, 184)
        if force > 220 and trigger_ready:
            c_color = (239, 68, 68)
        ix, iy = int(aim_x), int(aim_y)
        pygame.draw.circle(world, c_color, (ix, iy), r, 3)
        pygame.draw.circle(world, (255, 255, 255), (ix, iy), max(4, r - 8), 1)
        pygame.draw.line(world, c_color, (ix - r - 10, iy), (ix + r + 10, iy), 2)
        pygame.draw.line(world, c_color, (ix, iy - r - 10), (ix, iy + r + 10), 2)
        pygame.draw.circle(world, (250, 204, 21), (ix, iy), 3)

        # Ateş parlaması
        if flash_alpha > 0:
            flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            flash.fill((255, 255, 220, flash_alpha))
            world.blit(flash, (0, 0))
            flash_alpha = max(0, flash_alpha - 22)

        screen.blit(world, (ox, oy))

        # Üst Yarı Saydam HUD Barı
        hud = pygame.Surface((WIDTH, 60), pygame.SRCALPHA)
        hud.fill((15, 23, 42, 200))
        screen.blit(hud, (0, 0))

        screen.blit(font_hud.render(f"SKOR: {score}", True, (56, 189, 248)), (20, 17))
        screen.blit(font_hud.render(f"VURULAN: {hits}", True, (74, 222, 128)), (210, 17))
        screen.blit(font_hud.render(f"HAK: {misses_left}", True, (250, 204, 21)), (420, 17))

        # FSR Tetik Barı
        bar_x, bar_y, bar_w, bar_h = WIDTH - 220, 28, 190, 16
        trig_txt = f"TETIK HAZIR ({force})" if trigger_ready else f"GEVSET <250 ({force})"
        trig_col = (74, 222, 128) if trigger_ready else (250, 204, 21)
        screen.blit(font_small.render(trig_txt, True, trig_col), (bar_x, 8))
        pygame.draw.rect(screen, (30, 41, 59), (bar_x, bar_y, bar_w, bar_h))
        fill_w = max(0, min(bar_w, int((force / 1023.0) * bar_w)))
        pygame.draw.rect(screen, trig_col, (bar_x, bar_y, fill_w, bar_h))
        thresh_x = bar_x + int((380 / 1023.0) * bar_w)
        pygame.draw.line(screen, (244, 63, 94), (thresh_x, bar_y - 2), (thresh_x, bar_y + bar_h + 2), 2)

        if game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((15, 23, 42, 185))
            screen.blit(overlay, (0, 0))
            t1 = font_big.render("AV SEANSI TAMAMLANDI", True, (248, 250, 252))
            t2 = font_hud.render(f"TOPLAM SKOR: {score}   |   VURULAN: {hits}", True, (74, 222, 128))
            t3 = font_small.render("Tekrar oynamak icin [R], cikmak icin [ESC] tusuna basin", True, (148, 163, 184))
            screen.blit(t1, (WIDTH // 2 - t1.get_width() // 2, HEIGHT // 2 - 65))
            screen.blit(t2, (WIDTH // 2 - t2.get_width() // 2, HEIGHT // 2))
            screen.blit(t3, (WIDTH // 2 - t3.get_width() // 2, HEIGHT // 2 + 55))

        pygame.display.flip()
        clock.tick(FPS)

    sock.close()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()