import random
import tkinter as tk


class WristPilotGame:
    def __init__(self, parent, on_close_callback=None):
        self.on_close_callback = on_close_callback
        self.window = tk.Toplevel(parent)
        self.window.title("Oyun 1 - Uzay Gemisi (Rehabilitasyon Egzersizi)")
        self.window.geometry("800x500")
        self.window.resizable(False, False)
        self.window.configure(bg="#0f172a")
        self.window.protocol("WM_DELETE_WINDOW", self.close_game)

        # Oyun durumu
        self.width = 800
        self.height = 440
        self.running = True
        self.game_over = False
        self.score = 0
        self.lives = 3

        # Sensör verileri
        self.pitch = 0.0
        self.force = 0
        self.shield_active = False

        # Oyuncu (Uzay Gemisi) konumu
        self.player_x = 120
        self.player_y = self.height // 2
        self.player_radius = 20

        # Engeller ve yıldızlar
        self.obstacles = []
        self.stars = []
        self.spawn_counter = 0

        self.setup_ui()
        self.game_loop()

    def setup_ui(self):
        # Üst Bilgi Çubuğu
        top_bar = tk.Frame(self.window, bg="#1e293b", height=60)
        top_bar.pack(fill="x")

        self.score_lbl = tk.Label(
            top_bar, text="Skor: 0", font=("Arial", 14, "bold"), fg="#38bdf8", bg="#1e293b"
        )
        self.score_lbl.pack(side="left", padx=20, pady=12)

        self.lives_lbl = tk.Label(
            top_bar, text="Can: ❤❤❤", font=("Arial", 14, "bold"), fg="#f43f5e", bg="#1e293b"
        )
        self.lives_lbl.pack(side="left", padx=20)

        self.shield_lbl = tk.Label(
            top_bar, text="Kalkan: KAPALI (Sık: >350)", font=("Arial", 11, "bold"), fg="#94a3b8", bg="#1e293b"
        )
        self.shield_lbl.pack(side="right", padx=20)

        # Oyun Alanı (Canvas)
        self.canvas = tk.Canvas(
            self.window, width=self.width, height=self.height, bg="#0f172a", highlightthickness=0
        )
        self.canvas.pack()

        # Arka plan yıldızları
        for _ in range(35):
            sx = random.randint(0, self.width)
            sy = random.randint(0, self.height)
            self.stars.append(self.canvas.create_oval(sx, sy, sx + 2, sy + 2, fill="#475569", outline=""))

        # Oyuncu çizimi
        self.shield_item = self.canvas.create_oval(0, 0, 0, 0, outline="#22d3ee", width=3, state="hidden")
        self.player_item = self.canvas.create_polygon(0, 0, 0, 0, 0, 0, fill="#38bdf8", outline="white", width=2)

    def update_sensor(self, pitch, roll, force):
        """Ana panelden gelen anlık sensör verilerini alır."""
        self.pitch = pitch
        self.force = force
        self.shield_active = force >= 350

    def spawn_obstacle(self):
        size = random.randint(24, 42)
        y = random.randint(30, self.height - 30)
        speed = random.uniform(4.5, 7.5)
        item = self.canvas.create_oval(
            self.width, y - size // 2, self.width + size, y + size // 2,
            fill="#ef4444", outline="#fca5a5", width=2
        )
        self.obstacles.append({"id": item, "x": self.width, "y": y, "r": size // 2, "speed": speed})

    def game_loop(self):
        if not self.running:
            return

        if not self.game_over:
            # 1. Pitch açısını (-60..+60 derece) ekran yüksekliğine dönüştür
            clamped_pitch = max(-60.0, min(60.0, self.pitch))
            target_y = ((60.0 - clamped_pitch) / 120.0) * (self.height - 60) + 30
            # Yumuşak geçiş (titremeyi azaltır)
            self.player_y += (target_y - self.player_y) * 0.25

            # Oyuncu ve kalkanı çiz
            x, y, r = self.player_x, self.player_y, self.player_radius
            self.canvas.coords(self.player_item, x + r, y, x - r, y - r + 4, x - r, y + r - 4)

            if self.shield_active:
                self.canvas.coords(self.shield_item, x - r - 10, y - r - 10, x + r + 10, y + r + 10)
                self.canvas.itemconfig(self.shield_item, state="normal")
                self.shield_lbl.config(text=f"Kalkan: AKTİF ({self.force})", fg="#22d3ee")
            else:
                self.canvas.itemconfig(self.shield_item, state="hidden")
                self.shield_lbl.config(text=f"Kalkan: KAPALI ({self.force})", fg="#94a3b8")

            # 2. Yeni engel üret
            self.spawn_counter += 1
            if self.spawn_counter >= 32:
                self.spawn_obstacle()
                self.spawn_counter = 0

            # 3. Engelleri hareket ettir ve çarpışma kontrolü yap
            remaining = []
            for obs in self.obstacles:
                obs["x"] -= obs["speed"]
                self.canvas.move(obs["id"], -obs["speed"], 0)

                # Çarpışma mesafesi
                dx = self.player_x - obs["x"]
                dy = self.player_y - obs["y"]
                dist = (dx * dx + dy * dy) ** 0.5
                hit_radius = (self.player_radius + 10 if self.shield_active else self.player_radius) + obs["r"]

                if dist < hit_radius:
                    self.canvas.delete(obs["id"])
                    if self.shield_active:
                        self.score += 20
                    else:
                        self.lives -= 1
                        self.lives_lbl.config(text="Can: " + "❤" * max(0, self.lives))
                        if self.lives <= 0:
                            self.trigger_game_over()
                    continue

                if obs["x"] + obs["r"] < 0:
                    self.canvas.delete(obs["id"])
                    self.score += 10
                else:
                    remaining.append(obs)

            self.obstacles = remaining
            self.score_lbl.config(text=f"Skor: {self.score}")

        self.window.after(30, self.game_loop)  # ~33 FPS

    def trigger_game_over(self):
        self.game_over = True
        self.canvas.create_text(
            self.width // 2, self.height // 2 - 20,
            text="SEANS TAMAMLANDI", fill="#f8fafc", font=("Arial", 28, "bold")
        )
        self.canvas.create_text(
            self.width // 2, self.height // 2 + 25,
            text=f"Toplam Skor: {self.score}", fill="#38bdf8", font=("Arial", 18, "bold")
        )
        tk.Button(
            self.window, text="Tekrar Oyna", command=self.restart_game,
            bg="#10b981", fg="white", font=("Arial", 12, "bold"), width=15
        ).place(x=self.width // 2 - 75, y=self.height // 2 + 95)

    def restart_game(self):
        for obs in self.obstacles:
            self.canvas.delete(obs["id"])
        self.obstacles.clear()
        self.canvas.delete("all")

        # Arka plan ve oyuncuyu sıfırdan çiz
        for _ in range(35):
            sx = random.randint(0, self.width)
            sy = random.randint(0, self.height)
            self.canvas.create_oval(sx, sy, sx + 2, sy + 2, fill="#475569", outline="")
        self.shield_item = self.canvas.create_oval(0, 0, 0, 0, outline="#22d3ee", width=3, state="hidden")
        self.player_item = self.canvas.create_polygon(0, 0, 0, 0, 0, 0, fill="#38bdf8", outline="white", width=2)

        self.score = 0
        self.lives = 3
        self.game_over = False
        self.score_lbl.config(text="Skor: 0")
        self.lives_lbl.config(text="Can: ❤❤❤")

        # Tekrar Oyna butonunu kaldır
        for widget in self.window.winfo_children():
            if isinstance(widget, tk.Button):
                widget.destroy()

    def close_game(self):
        self.running = False
        if self.on_close_callback:
            self.on_close_callback()
        self.window.destroy()