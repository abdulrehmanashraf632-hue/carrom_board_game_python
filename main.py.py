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