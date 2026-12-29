"""
ADVANCED CARROM - Python Tkinter only (no pip required)
Run: python advanced_carrom.py

Features:
- Main menu: 2 Players / Player vs Computer
- Three AI difficulty levels
- Polished board, score panel, turn indicator and power meter
- Mouse aiming + keyboard controls
- Aim guide and striker placement
- Pause / resume, restart and return to menu
- Improved collision handling and turn/score logic

Controls:
  Mouse move       Aim
  A / D or arrows  Move striker left / right
  Q / E            Fine tune aim
  Hold left mouse  Charge power; release to shoot
  SPACE            Charge / shoot using keyboard
  P                Pause / resume
  R                Restart
  ESC              Return to menu
"""

import math
import random
import time
import tkinter as tk
from tkinter import messagebox

# --------------------------- CONFIGURATION ---------------------------

HALF = 10.0
COIN_R = 0.50
STRIKER_R = 0.65
POCKET_R = 1.10
POCKET_POS = 9.2
FRICTION = 8.8
WALL_BOUNCE = 0.78
MAX_SPEED = 34.0
BASELINE_Z = -7.5
SCALE = 30
MARGIN = 50
SIZE = int(HALF * 2 * SCALE + MARGIN * 2)
CENTER = SIZE // 2

BG = "#151923"
PANEL = "#202735"
GOLD = "#e6b84a"
WOOD = "#694323"
BOARD = "#e8c99b"
WHITE = "#f7f4e9"
BLACK = "#252932"
RED = "#c83d42"
BLUE = "#42a5f5"


def clamp(value, low, high):
    return max(low, min(high, value))


def to_px(x, z):
    return CENTER + x * SCALE, CENTER - z * SCALE


def to_board(px, py):
    return (px - CENTER) / SCALE, (CENTER - py) / SCALE


# --------------------------- GAME PIECES ----------------------------

class Piece:
    def __init__(self, x, z, radius, mass, fill, kind):
        self.start_x, self.start_z = x, z
        self.radius, self.mass = radius, mass
        self.fill, self.kind = fill, kind
        self.reset()

    def reset(self):
        self.x, self.z = self.start_x, self.start_z
        self.vx = self.vz = 0.0
        self.active = True

    def speed(self):
        return math.hypot(self.vx, self.vz)

    def update(self, dt):
        self.x += self.vx * dt
        self.z += self.vz * dt
        speed = self.speed()
        if speed:
            new_speed = max(0.0, speed - FRICTION * dt)
            if new_speed < 0.055:
                new_speed = 0.0
            factor = new_speed / speed
            self.vx *= factor
            self.vz *= factor

    def bounce_walls(self):
        limit = HALF - self.radius
        if self.x > limit:
            self.x, self.vx = limit, -abs(self.vx) * WALL_BOUNCE
        elif self.x < -limit:
            self.x, self.vx = -limit, abs(self.vx) * WALL_BOUNCE
        if self.z > limit:
            self.z, self.vz = limit, -abs(self.vz) * WALL_BOUNCE
        elif self.z < -limit:
            self.z, self.vz = -limit, abs(self.vz) * WALL_BOUNCE

    def in_pocket(self):
        return any(
            math.hypot(self.x - sx * POCKET_POS,
                       self.z - sz * POCKET_POS) < POCKET_R
            for sx in (-1, 1) for sz in (-1, 1)
        )

    def draw(self, canvas):
        px, py = to_px(self.x, self.z)
        r = self.radius * SCALE
        canvas.create_oval(px-r+3, py-r+4, px+r+3, py+r+4,
                           fill="#98734b", outline="", tags="dynamic")
        canvas.create_oval(px-r, py-r, px+r, py+r,
                           fill=self.fill, outline="#171717", width=2,
                           tags="dynamic")
        canvas.create_oval(px-r*.58, py-r*.58, px+r*.58, py+r*.58,
                           outline="#999999", width=1, tags="dynamic")
        canvas.create_oval(px-r*.48, py-r*.58, px-r*.12, py-r*.22,
                           fill="#ffffff", outline="", stipple="gray50",
                           tags="dynamic")


def collide(a, b):
    dx, dz = b.x-a.x, b.z-a.z
    distance = math.hypot(dx, dz)
    minimum = a.radius+b.radius
    if distance == 0 or distance >= minimum:
        return

    nx, nz = dx/distance, dz/distance
    overlap = minimum-distance
    total_mass = a.mass+b.mass

    a.x -= nx*overlap*(b.mass/total_mass)
    a.z -= nz*overlap*(b.mass/total_mass)
    b.x += nx*overlap*(a.mass/total_mass)
    b.z += nz*overlap*(a.mass/total_mass)

    relative = (b.vx-a.vx)*nx + (b.vz-a.vz)*nz
    if relative >= 0:
        return

    restitution = 0.91
    impulse = -(1+restitution)*relative/(1/a.mass+1/b.mass)
    a.vx -= impulse*nx/a.mass
    a.vz -= impulse*nz/a.mass
    b.vx += impulse*nx/b.mass
    b.vz += impulse*nz/b.mass


# ------------------------------- GAME --------------------------------

class CarromApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Advanced Carrom")
        self.root.attributes("-fullscreen", True)
        self.root.configure(bg=BG)
        self.root.resizable(False, False)
        self.mode = "2p"
        self.difficulty = "Medium"
        self.state = "menu"
        self.keys = set()
        self.mouse = (CENTER, CENTER)
        self.angle = 0.0
        self.power = 0.0
        self.charging = False
        self.current = 1
        self.scores = {1: 0, 2: 0}
        self.pocketed = []
        self.foul = False
        self.ai_plan = None
        self.ai_timer = 0.0
        self.last = time.perf_counter()

        self.build_pieces()
        self.show_menu()

        root.bind("<KeyPress>", self.key_down)
        root.bind("<KeyRelease>", self.key_up)
        self.root.after(16, self.loop)

    def build_pieces(self):
        self.coins = [Piece(0, 0, COIN_R, 1.0, RED, "queen")]
        for i in range(6):
            angle = math.radians(i*60)
            self.coins.append(self.coin(math.sin(angle)*1.05,
                                        math.cos(angle)*1.05, i % 2 == 0))
        for i in range(12):
            angle = math.radians(i*30)
            self.coins.append(self.coin(math.sin(angle)*2.1,
                                        math.cos(angle)*2.1, i % 2 == 0))
        self.striker = Piece(0, BASELINE_Z, STRIKER_R, 1.5, BLUE, "striker")
        self.pieces = self.coins + [self.striker]

    @staticmethod
    def coin(x, z, is_white):
        return Piece(x, z, COIN_R, 1.0,
                     WHITE if is_white else BLACK,
                     "white" if is_white else "black")

    def clear_screen(self):
        for child in self.root.winfo_children():
            child.destroy()

    def show_menu(self):
        self.state = "menu"
        self.clear_screen()
        frame = tk.Frame(self.root, bg=BG, padx=35, pady=28)
        frame.pack()
        tk.Label(frame, text="ADVANCED CARROM", bg=BG, fg=GOLD,
                 font=("Arial", 25, "bold")).pack(pady=(8, 3))
        tk.Label(frame, text="Classic board game • Python Tkinter Edition",
                 bg=BG, fg="#b9c2d0", font=("Arial", 10)).pack(pady=(0, 24))

        self.menu_button(frame, "2 PLAYERS", lambda: self.start_game("2p"))
        self.menu_button(frame, "PLAYER vs COMPUTER",
                         lambda: self.start_game("ai"))
        tk.Label(frame, text="COMPUTER DIFFICULTY", bg=BG, fg="#d7deea",
                 font=("Arial", 10, "bold")).pack(pady=(18, 6))
        self.level_var = tk.StringVar(value=self.difficulty)
        level = tk.Frame(frame, bg=BG)
        level.pack()
        for name in ("Easy", "Medium", "Hard"):
            tk.Radiobutton(level, text=name, value=name,
                           variable=self.level_var, bg=BG, fg="white",
                           selectcolor=PANEL, activebackground=BG,
                           activeforeground=GOLD).pack(side="left", padx=8)

        tk.Label(frame,
                 text="A/D move  •  Q/E aim  •  Hold mouse to shoot  •  P pause",
                 bg=BG, fg="#8f9bad", font=("Arial", 9)).pack(pady=(24, 0))

    def menu_button(self, parent, text, command):
        tk.Button(parent, text=text, command=command, width=25,
                  bg="#303d50", fg="white", activebackground=GOLD,
                  activeforeground="#171717", relief="flat",
                  font=("Arial", 12, "bold"), pady=10,
                  cursor="hand2").pack(pady=7)

    def start_game(self, mode):
        self.mode = mode
        self.difficulty = self.level_var.get()
        self.clear_screen()
        self.build_game_ui()
        self.new_game()
        self.canvas.bind("<Motion>", self.mouse_move)
        self.canvas.bind("<ButtonPress-1>", self.start_charge)
        self.canvas.bind("<ButtonRelease-1>", self.release_charge)

    def build_game_ui(self):
        outer = tk.Frame(self.root, bg=BG, padx=10, pady=8)
        outer.pack()
        top = tk.Frame(outer, bg=PANEL, padx=12, pady=8)
        top.pack(fill="x", pady=(0, 7))
        self.score_label = tk.Label(top, text="", bg=PANEL, fg="white",
                                    font=("Arial", 13, "bold"))
        self.score_label.pack(side="left")
        self.turn_label = tk.Label(top, text="", bg=PANEL, fg=GOLD,
                                   font=("Arial", 12, "bold"))
        self.turn_label.pack(side="right")

        self.message_label = tk.Label(outer, text="", bg=BG, fg="#f4d35e",
                                      font=("Arial", 11, "bold"), height=1)
        self.message_label.pack(fill="x")

        self.canvas = tk.Canvas(outer, width=SIZE, height=SIZE,
                                bg=BG, highlightthickness=0)
        self.canvas.pack()
        self.draw_board()

        bottom = tk.Frame(outer, bg=PANEL, padx=10, pady=8)
        bottom.pack(fill="x", pady=(7, 0))
        self.power_canvas = tk.Canvas(bottom, width=250, height=15,
                                      bg="#465164", highlightthickness=0)
        self.power_canvas.pack(side="left", padx=(0, 10))
        self.power_rect = self.power_canvas.create_rectangle(
            0, 0, 0, 15, fill="#f0a43a", outline="")
        self.power_text = tk.Label(bottom, text="POWER", bg=PANEL,
                                   fg="#cbd4e2", font=("Arial", 8, "bold"))
        self.power_text.pack(side="left")
        tk.Button(bottom, text="PAUSE", command=self.toggle_pause,
                  bg="#303d50", fg="white", relief="flat").pack(side="right", padx=3)
        tk.Button(bottom, text="RESTART", command=self.new_game,
                  bg="#303d50", fg="white", relief="flat").pack(side="right", padx=3)
        tk.Button(bottom, text="MENU", command=self.show_menu,
                  bg="#303d50", fg="white", relief="flat").pack(side="right", padx=3)

        tk.Label(outer,
                 text="Mouse: aim / hold to charge   •   A/D: move   •   Q/E: aim   •   SPACE: charge   •   P: pause   •   R: restart",
                 bg=BG, fg="#9aa6b7", font=("Arial", 8)).pack(pady=(6, 0))

    def draw_board(self):
        c = self.canvas
        c.delete("all")
        c.create_rectangle(0, 0, SIZE, SIZE, fill="#5b391e", outline="")
        c.create_rectangle(MARGIN-5, MARGIN-5, SIZE-MARGIN+5,
                           SIZE-MARGIN+5, fill="#382313", outline="")
        c.create_rectangle(MARGIN, MARGIN, SIZE-MARGIN, SIZE-MARGIN,
                           fill=BOARD, outline="#f4dfbd", width=2)

        # Decorative border lines
        for offset in (0, 1):
            pad = MARGIN + 12 + offset*7
            c.create_rectangle(pad, pad, SIZE-pad, SIZE-pad,
                               outline="#9a7046" if offset == 0 else "#c69a69",
                               width=1)

        # Baselines and circles
        for p in (7.5, -7.5):
            x1, y1 = to_px(-7, p)
            x2, y2 = to_px(7, p)
            c.create_line(x1, y1, x2, y2, fill="#80552f", width=2)
            x1, y1 = to_px(p, -7)
            x2, y2 = to_px(p, 7)
            c.create_line(x1, y1, x2, y2, fill="#80552f", width=2)

        for radius, width in ((2.65, 2), (0.62, 2)):
            x1, y1 = to_px(-radius, radius)
            x2, y2 = to_px(radius, -radius)
            c.create_oval(x1, y1, x2, y2, outline="#80552f", width=width)

        # Baseline circles
        for z in (-7.5, 7.5):
            for x in (-5.5, 5.5):
                px, py = to_px(x, z)
                r = 0.42*SCALE
                c.create_oval(px-r, py-r, px+r, py+r,
                              outline="#9b6237", width=2)

        # Pockets
        for sx in (-1, 1):
            for sz in (-1, 1):
                px, py = to_px(sx*POCKET_POS, sz*POCKET_POS)
                r = POCKET_R*SCALE
                c.create_oval(px-r, py-r, px+r, py+r,
                              fill="#101010", outline="#24180f", width=4)
                c.create_oval(px-r*.65, py-r*.65, px+r*.65, py+r*.65,
                              outline="#51402e", width=2)

    def new_game(self):
        for piece in self.pieces:
            piece.reset()
        self.scores = {1: 0, 2: 0}
        self.current = 1
        self.angle = 0.0
        self.power = 0.0
        self.charging = False
        self.pocketed = []
        self.foul = False
        self.ai_plan = None
        self.state = "aiming"
        self.message_label.config(text="Player 1 starts. Aim and charge your shot.")
        self.draw()
        self.refresh_hud()

    # ---------------------------- INPUT ----------------------------

    def key_down(self, event):
        key = event.keysym.lower()
        self.keys.add(key)
        if key == "p" and self.state in ("aiming", "moving", "paused"):
            self.toggle_pause()
        elif key == "r" and self.state != "menu":
            self.new_game()
        elif key == "escape" and self.state != "menu":
            self.show_menu()
        elif key == "space" and self.state == "aiming" and not self.is_ai_turn():
            self.start_charge(None)

    def key_up(self, event):
        key = event.keysym.lower()
        self.keys.discard(key)
        if key == "space":
            self.release_charge(None)

    def mouse_move(self, event):
        self.mouse = (event.x, event.y)

    def start_charge(self, _event):
        if self.state == "aiming" and not self.is_ai_turn():
            self.charging = True

    def release_charge(self, _event):
        if self.state == "aiming" and self.charging and not self.is_ai_turn():
            self.charging = False
            if self.power > 0.035:
                self.shoot()
            else:
                self.power = 0.0

    def is_ai_turn(self):
        return self.mode == "ai" and self.current == 2

    def toggle_pause(self):
        if self.state in ("aiming", "moving"):
            self.previous_state = self.state
            self.state = "paused"
            self.message_label.config(text="PAUSED — press P or Resume")
            self.pause_button_text()
        elif self.state == "paused":
            self.state = self.previous_state
            self.message_label.config(text="Game resumed")
            self.pause_button_text()

    def pause_button_text(self):
        # The state is also shown in the message area.
        pass

    # ----------------------------- LOOP -----------------------------

    def loop(self):
        now = time.perf_counter()
        dt = min(now-self.last, 1/30)
        self.last = now

        if self.state == "aiming":
            if self.is_ai_turn():
                self.update_ai(dt)
            else:
                self.update_aiming(dt)
            self.draw()
            self.refresh_hud()
        elif self.state == "moving":
            self.update_physics(dt)
            self.draw()
            self.refresh_hud()
        elif self.state == "paused":
            self.draw()
            self.refresh_hud()

        self.root.after(16, self.loop)

    # ----------------------------- AIMING ---------------------------

    def update_aiming(self, dt):
        move = int(("d" in self.keys or "right" in self.keys)) - \
               int(("a" in self.keys or "left" in self.keys))
        self.striker.x = clamp(self.striker.x + move*7.5*dt, -7, 7)

        mx, mz = to_board(*self.mouse)
        dx, dz = mx-self.striker.x, mz-self.striker.z
        if dz > 0.35:
            self.angle = clamp(math.degrees(math.atan2(dx, dz)), -75, 75)

        turn = int("e" in self.keys) - int("q" in self.keys)
        self.angle = clamp(self.angle + turn*48*dt, -75, 75)