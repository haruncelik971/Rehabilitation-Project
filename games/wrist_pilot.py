import math
import random
import tkinter as tk


class WristPilotGame:
    def __init__(self, parent, on_close_callback=None):
        self.on_close_callback = on_close_callback
        self.window = tk.Toplevel(parent)
        self.window.title("Oyun 1 - Bilek Pilotu (Gelişmiş Arcade)")
        self.window.geometry("860x540")
        self.window.resizable(False, False)
        self.window.configure(bg="#060b19")
        self.window.protocol("WM_DELETE_WINDOW", self.close_game)

        # Oyun alanı boyutları
        self.width = 860
        self.height = 470
        self.running = True
        self.game_over = False
        self.score = 0
        self.lives = 3
        self.frame_count = 0
        self.flash_frames = 0

        # Sensör verileri
        self.pitch = 0.0
        self.force = 0
        self.shield_active = False

        # Oyuncu konumu
        self.player_x = 130
        self.player_y = self.height // 2
        self.player_radius = 22

        # Dinamik nesne listeleri
        self.stars = []
        self.obstacles = []
        self.particles = []
        self.popups = []
        self.spawn_counter = 0

        self.setup_ui()
        self.init_starfield()
        self.init_player_graphics()
        self.game_loop()

    def setup_ui(self):
        # Modern Üst HUD Barı
        top_bar = tk.Frame(self.window, bg="#0f172a", height=70)
        top_bar.pack(fill="x")
        top_bar.pack_propagate(False)

        self.score_lbl = tk.Label(
            top_bar, text="SKOR: 0", font=("Consolas", 16, "bold"), fg="#38bdf8", bg="#0f172a"
        )
        self.score_lbl.pack(side="left", padx=20)

        self.lives_lbl = tk.Label(
            top_bar, text="❤❤❤", font=("Arial", 16, "bold"), fg="#f43f5e", bg="#0f172a"
        )
        self.lives_lbl.pack(side="left", padx=15)

        # Sağ tarafta canlı FSR Kalkan Güç Göstergesi
        shield_frame = tk.Frame(top_bar, bg="#0f172a")
        shield_frame.pack(side="right", padx=20)

        self.shield_lbl = tk.Label(
            shield_frame, text="KALKAN GÜCÜ (Sık: >350)", font=("Consolas", 10, "bold"), fg="#94a3b8", bg="#0f172a"
        )
        self.shield_lbl.pack(anchor="e")

        self.force_canvas = tk.Canvas(
            shield_frame, width=180, height=14, bg="#1e293b", highlightthickness=1, highlightbackground="#334155"
        )
        self.force_canvas.pack(pady=(3, 0))
        self.force_bar_rect = self.force_canvas.create_rectangle(0, 0, 0, 14, fill="#38bdf8", outline="")
        # 350 eşik çizgisi (180 * 350 / 1023 ≈ 62 px)
        self.force_canvas.create_line(62, 0, 62, 14, fill="#facc15", width=2)

        # Ana Oyun Alanı
        self.canvas = tk.Canvas(
            self.window, width=self.width, height=self.height, bg="#060b19", highlightthickness=0
        )
        self.canvas.pack()

    def init_starfield(self):
        self.stars.clear()
        # 3 katmanlı kayan yıldızlar (hız, boyut, renk)
        layers = [
            (25, 0.8, 1.5, "#334155"),
            (20, 2.0, 2.2, "#64748b"),
            (12, 3.8, 3.0, "#cbd5e1"),
        ]
        for count, speed, size, color in layers:
            for _ in range(count):
                x = random.uniform(0, self.width)
                y = random.uniform(0, self.height)
                item = self.canvas.create_oval(x, y, x + size, y + size, fill=color, outline="")
                self.stars.append({"id": item, "x": x, "y": y, "speed": speed, "size": size})

    def init_player_graphics(self):
        # Kalkan halkaları (dış parlama + iç halka)
        self.shield_outer = self.canvas.create_oval(0, 0, 0, 0, outline="#0ea5e9", width=2, state="hidden")
        self.shield_inner = self.canvas.create_oval(0, 0, 0, 0, outline="#67e8f9", width=3, state="hidden")

        # Motor alevi
        self.flame_outer = self.canvas.create_polygon(0, 0, 0, 0, 0, 0, fill="#f97316", outline="")
        self.flame_inner = self.canvas.create_polygon(0, 0, 0, 0, 0, 0, fill="#fde047", outline="")

        # Uzay gemisi parçaları (kanatlar, ana gövde, kokpit)
        self.ship_wings = self.canvas.create_polygon(0, 0, 0, 0, 0, 0, fill="#0284c7", outline="#7dd3fc", width=1)
        self.ship_body = self.canvas.create_polygon(0, 0, 0, 0, 0, 0, fill="#e2e8f0", outline="#38bdf8", width=2)
        self.ship_cockpit = self.canvas.create_oval(0, 0, 0, 0, fill="#22d3ee", outline="#ffffff", width=1)

    def draw_player(self):
        x, y = self.player_x, self.player_y
        flicker = random.randint(6, 16)

        # Motor alevi animasyonu
        self.canvas.coords(
            self.flame_outer,
            x - 22, y - 7,
            x - 22 - flicker - 8, y,
            x - 22, y + 7
        )
        self.canvas.coords(
            self.flame_inner,
            x - 22, y - 4,
            x - 22 - flicker, y,
            x - 22, y + 4
        )

        # Kanatlar
        self.canvas.coords(
            self.ship_wings,
            x + 4, y,
            x - 20, y - 22,
            x - 14, y,
            x - 20, y + 22
        )
        # Ana gövde
        self.canvas.coords(
            self.ship_body,
            x + 26, y,
            x - 18, y - 11,
            x - 24, y - 6,
            x - 24, y + 6,
            x - 18, y + 11
        )
        # Kokpit camı
        self.canvas.coords(self.ship_cockpit, x - 2, y - 5, x + 12, y + 5)

        # Kalkan efekti (nabız gibi hafif büyüyüp küçülür)
        if self.shield_active:
            pulse = math.sin(self.frame_count * 0.35) * 3
            r1 = 34 + pulse
            r2 = 39 + pulse
            self.canvas.coords(self.shield_inner, x - r1, y - r1, x + r1, y + r1)
            self.canvas.coords(self.shield_outer, x - r2, y - r2, x + r2, y + r2)
            self.canvas.itemconfig(self.shield_inner, state="normal")
            self.canvas.itemconfig(self.shield_outer, state="normal")
            self.shield_lbl.config(text=f"KALKAN AKTİF ({self.force})", fg="#22d3ee")
            self.force_canvas.itemconfig(self.force_bar_rect, fill="#22d3ee")
        else:
            self.canvas.itemconfig(self.shield_inner, state="hidden")
            self.canvas.itemconfig(self.shield_outer, state="hidden")
            self.shield_lbl.config(text=f"KALKAN KAPALI ({self.force})", fg="#94a3b8")
            self.force_canvas.itemconfig(self.force_bar_rect, fill="#38bdf8")

        # Üst bardaki FSR doluluk çubuğunu güncelle
        bar_w = max(0, min(180, int((self.force / 1023.0) * 180)))
        self.force_canvas.coords(self.force_bar_rect, 0, 0, bar_w, 14)

    def update_sensor(self, pitch, roll, force):
        self.pitch = pitch
        self.force = force
        self.shield_active = force >= 350

    def spawn_obstacle(self):
        radius = random.randint(16, 26)
        x = self.width + radius + 10
        y = random.randint(35, self.height - 35)
        speed = random.uniform(4.5, 7.8)

        # Köşeli asteroid poligonu oluştur
        points = []
        vertices = random.randint(7, 10)
        for i in range(vertices):
            angle = (2 * math.pi * i) / vertices
            r_var = radius * random.uniform(0.72, 1.15)
            points.extend([x + math.cos(angle) * r_var, y + math.sin(angle) * r_var])

        poly = self.canvas.create_polygon(points, fill="#7f1d1d", outline="#f87171", width=2)
        crater = self.canvas.create_oval(
            x - radius * 0.3, y - radius * 0.3, x + radius * 0.2, y + radius * 0.2,
            fill="#450a0a", outline=""
        )
        self.obstacles.append({
            "ids": [poly, crater], "x": x, "y": y, "r": radius, "speed": speed
        })

    def spawn_explosion(self, x, y, color_list, count=14):
        for _ in range(count):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2.0, 7.0)
            size = random.randint(3, 6)
            color = random.choice(color_list)
            item = self.canvas.create_oval(x, y, x + size, y + size, fill=color, outline="")
            self.particles.append({
                "id": item,
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed,
                "life": random.randint(10, 20),
            })

    def spawn_popup(self, x, y, text, color):
        item = self.canvas.create_text(x, y, text=text, fill=color, font=("Consolas", 13, "bold"))
        self.popups.append({"id": item, "life": 22})

    def update_effects(self):
        # Yıldızları kaydır
        for s in self.stars:
            s["x"] -= s["speed"]
            if s["x"] < -5:
                s["x"] = self.width + 5
                s["y"] = random.uniform(0, self.height)
            self.canvas.coords(s["id"], s["x"], s["y"], s["x"] + s["size"], s["y"] + s["size"])

        # Parçacıkları hareket ettir
        alive_particles = []
        for p in self.particles:
            p["life"] -= 1
            if p["life"] <= 0:
                self.canvas.delete(p["id"])
            else:
                self.canvas.move(p["id"], p["vx"], p["vy"])
                alive_particles.append(p)
        self.particles = alive_particles

        # Uçan puan yazılarını yukarı kaydır
        alive_popups = []
        for pop in self.popups:
            pop["life"] -= 1
            if pop["life"] <= 0:
                self.canvas.delete(pop["id"])
            else:
                self.canvas.move(pop["id"], 0, -1.8)
                alive_popups.append(pop)
        self.popups = alive_popups

        # Hasar anında kısa ekran parlaması
        if self.flash_frames > 0:
            self.flash_frames -= 1
            self.canvas.configure(bg="#2b0c15" if self.flash_frames % 2 == 1 else "#060b19")
        else:
            self.canvas.configure(bg="#060b19")

    def game_loop(self):
        if not self.running:
            return

        self.frame_count += 1
        self.update_effects()

        if not self.game_over:
            # Pitch açısını yumuşak şekilde yüksekliğe çevir
            clamped_pitch = max(-60.0, min(60.0, self.pitch))
            target_y = ((60.0 - clamped_pitch) / 120.0) * (self.height - 70) + 35
            self.player_y += (target_y - self.player_y) * 0.25
            self.draw_player()

            # Yeni meteor üret
            self.spawn_counter += 1
            if self.spawn_counter >= 30:
                self.spawn_obstacle()
                self.spawn_counter = 0

            # Meteorları hareket ettir ve çarpışma kontrolü yap
            remaining = []
            for obs in self.obstacles:
                obs["x"] -= obs["speed"]
                for item_id in obs["ids"]:
                    self.canvas.move(item_id, -obs["speed"], 0)

                dx = self.player_x - obs["x"]
                dy = self.player_y - obs["y"]
                dist = (dx * dx + dy * dy) ** 0.5
                hit_radius = (34 if self.shield_active else self.player_radius) + obs["r"]

                if dist < hit_radius:
                    for item_id in obs["ids"]:
                        self.canvas.delete(item_id)
                    if self.shield_active:
                        self.score += 20
                        self.spawn_explosion(obs["x"], obs["y"], ["#22d3ee", "#38bdf8", "#fde047", "#ffffff"])
                        self.spawn_popup(obs["x"], obs["y"], "+20!", "#22d3ee")
                    else:
                        self.lives -= 1
                        self.flash_frames = 6
                        self.spawn_explosion(obs["x"], obs["y"], ["#ef4444", "#f97316", "#facc15"])
                        self.spawn_popup(self.player_x, self.player_y - 25, "-1 CAN", "#f43f5e")
                        self.lives_lbl.config(text="❤" * max(0, self.lives))
                        if self.lives <= 0:
                            self.trigger_game_over()
                    continue

                if obs["x"] + obs["r"] < -10:
                    for item_id in obs["ids"]:
                        self.canvas.delete(item_id)
                    self.score += 10
                else:
                    remaining.append(obs)

            self.obstacles = remaining
            self.score_lbl.config(text=f"SKOR: {self.score}")

        self.window.after(30, self.game_loop)

    def trigger_game_over(self):
        self.game_over = True
        self.canvas.create_rectangle(
            self.width // 2 - 210, self.height // 2 - 85,
            self.width // 2 + 210, self.height // 2 + 95,
            fill="#0f172a", outline="#38bdf8", width=2
        )
        self.canvas.create_text(
            self.width // 2, self.height // 2 - 35,
            text="SEANS TAMAMLANDI", fill="#f8fafc", font=("Consolas", 24, "bold")
        )
        self.canvas.create_text(
            self.width // 2, self.height // 2 + 10,
            text=f"TOPLAM SKOR: {self.score}", fill="#38bdf8", font=("Consolas", 16, "bold")
        )
        tk.Button(
            self.window, text="Tekrar Oyna", command=self.restart_game,
            bg="#10b981", fg="white", font=("Arial", 12, "bold"), width=16, cursor="hand2"
        ).place(x=self.width // 2 - 80, y=self.height // 2 + 105)

    def restart_game(self):
        self.obstacles.clear()
        self.particles.clear()
        self.popups.clear()
        self.canvas.delete("all")

        self.init_starfield()
        self.init_player_graphics()

        self.score = 0
        self.lives = 3
        self.game_over = False
        self.flash_frames = 0
        self.score_lbl.config(text="SKOR: 0")
        self.lives_lbl.config(text="❤❤❤")

        for widget in self.window.winfo_children():
            if isinstance(widget, tk.Button):
                widget.destroy()

    def close_game(self):
        self.running = False
        if self.on_close_callback:
            self.on_close_callback()
        self.window.destroy()