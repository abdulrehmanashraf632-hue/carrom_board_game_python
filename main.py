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
        if self.charging:
            self.power = min(1.0, self.power + 0.72*dt)

    def shoot(self):
        speed = self.power*MAX_SPEED
        angle = math.radians(self.angle)
        self.striker.vx = math.sin(angle)*speed
        self.striker.vz = math.cos(angle)*speed
        self.pocketed = []
        self.foul = False
        self.ai_plan = None
        self.charging = False
        self.state = "moving"
        self.message_label.config(text="Shot in motion...")

    # --------------------------- COMPUTER ---------------------------

    def update_ai(self, dt):
        if self.ai_plan is None:
            self.ai_plan = self.make_ai_plan()
            self.ai_timer = 0.9 if self.difficulty == "Easy" else 1.15
            self.striker.x = self.ai_plan["x"]
            self.angle = self.ai_plan["angle"]
            self.message_label.config(text="Computer is lining up a shot...")
        self.ai_timer -= dt
        duration = 0.9 if self.difficulty == "Easy" else 1.15
        self.power = self.ai_plan["power"] * (
            1-max(0.0, self.ai_timer)/duration)
        if self.ai_timer <= 0:
            self.power = self.ai_plan["power"]
            self.shoot()

    def make_ai_plan(self):
        targets = [coin for coin in self.coins
                   if coin.active and coin.kind in ("black", "queen")]
        if not targets:
            targets = [coin for coin in self.coins if coin.active]

        pockets = [(sx*POCKET_POS, sz*POCKET_POS)
                   for sx in (-1, 1) for sz in (-1, 1)]
        best = None

        for start_x in (-6, -4, -2, 0, 2, 4, 6):
            for coin in targets:
                pocket = min(pockets,
                             key=lambda p: math.hypot(p[0]-coin.x, p[1]-coin.z))
                px, pz = pocket
                distance = math.hypot(px-coin.x, pz-coin.z)
                if distance < 0.01:
                    continue
                gx = coin.x-(px-coin.x)/distance*(COIN_R+STRIKER_R)
                gz = coin.z-(pz-coin.z)/distance*(COIN_R+STRIKER_R)
                dx, dz = gx-start_x, gz-BASELINE_Z
                if dz <= 0.4:
                    continue
                angle = math.degrees(math.atan2(dx, dz))
                if abs(angle) > 70:
                    continue
                cdx, cdz = coin.x-start_x, coin.z-BASELINE_Z
                cd = math.hypot(cdx, cdz)
                if cd == 0:
                    continue
                alignment = (cdx*(px-coin.x)+cdz*(pz-coin.z))/(cd*distance)
                if alignment < 0.25:
                    continue
                score = alignment*10-distance*.18-cd*.10
                if best is None or score > best["score"]:
                    best = {"score": score, "x": start_x, "angle": angle,
                            "travel": cd+distance}

        if best is None:
            plan = {"x": random.uniform(-5, 5),
                    "angle": random.uniform(-20, 20), "power": .72}
        else:
            power = math.sqrt(2*FRICTION*best["travel"])/MAX_SPEED*1.12
            plan = {"x": best["x"], "angle": best["angle"],
                    "power": clamp(power, .38, .98)}

        if self.difficulty == "Easy":
            plan["angle"] += random.uniform(-9, 9)
            plan["power"] = clamp(plan["power"]*random.uniform(.65, .9), .3, .8)
        elif self.difficulty == "Medium":
            plan["angle"] += random.uniform(-4, 4)
            plan["power"] = clamp(plan["power"]*random.uniform(.85, 1.0), .35, .95)
        else:
            plan["angle"] += random.uniform(-1.5, 1.5)
            plan["power"] = clamp(plan["power"]*random.uniform(.96, 1.04), .4, 1.0)
        return plan

    # ----------------------------- PHYSICS --------------------------

    def update_physics(self, dt):
        steps = 6
        sub_dt = dt/steps
        for _ in range(steps):
            active = [p for p in self.pieces if p.active]
            for piece in active:
                piece.update(sub_dt)
            for i in range(len(active)):
                for j in range(i+1, len(active)):
                    collide(active[i], active[j])
            for piece in active:
                if piece.in_pocket():
                    self.pocket(piece)
                else:
                    piece.bounce_walls()

        if not any(piece.speed() > 0.06
                   for piece in self.pieces if piece.active):
            for piece in self.pieces:
                if piece.active and piece.speed() <= 0.06:
                    piece.vx = piece.vz = 0.0
            self.end_turn()

    def pocket(self, piece):
        piece.active = False
        piece.vx = piece.vz = 0.0
        if piece is self.striker:
            self.foul = True
        else:
            self.pocketed.append(piece.kind)

    # ---------------------------- SCORING ----------------------------

    def end_turn(self):
        player = self.current
        other = 2 if player == 1 else 1
        keep_turn = False
        messages = []

        for kind in self.pocketed:
            if kind == "queen":
                self.scores[player] += 3
                keep_turn = True
                messages.append("QUEEN pocketed: +3")
            else:
                owner = 1 if kind == "white" else 2
                self.scores[owner] += 1
                if owner == player:
                    keep_turn = True
                messages.append(f"{kind.title()} coin: +1 to Player {owner}")

        if self.foul:
            self.scores[player] = max(0, self.scores[player]-1)
            keep_turn = False
            messages.append("FOUL: striker pocketed (-1)")

        if not any(coin.active for coin in self.coins):
            self.striker.active = False
            if self.scores[1] > self.scores[2]:
                result = "PLAYER 1 WINS!"
            elif self.scores[2] > self.scores[1]:
                result = "COMPUTER WINS!" if self.mode == "ai" else "PLAYER 2 WINS!"
            else:
                result = "MATCH DRAW!"
            self.state = "gameover"
            self.message_label.config(text=f"GAME OVER — {result}   |   Press R to replay")
            return

        if not keep_turn:
            self.current = other

        self.striker.reset()
        self.power = 0.0
        self.charging = False
        self.ai_plan = None
        self.state = "aiming"
        self.message_label.config(
            text=("  •  ".join(messages)+"  |  " if messages else "")+
                 f"{self.player_name(self.current)}'s turn")

    # ----------------------------- DRAWING ---------------------------

    def draw(self):
        self.canvas.delete("dynamic")
        if self.state == "aiming":
            self.draw_aim_guide()
        for piece in self.pieces:
            if piece.active:
                piece.draw(self.canvas)
        if self.state == "paused":
            self.canvas.create_rectangle(180, 290, SIZE-180, 410,
                                         fill="#111722", outline=GOLD,
                                         width=2, tags="dynamic")
            self.canvas.create_text(CENTER, 335, text="PAUSED",
                                    fill=GOLD, font=("Arial", 28, "bold"),
                                    tags="dynamic")
            self.canvas.create_text(CENTER, 375, text="Press P to continue",
                                    fill="white", font=("Arial", 12),
                                    tags="dynamic")

    def draw_aim_guide(self):
        striker = self.striker
        angle = math.radians(self.angle)
        dx, dz = math.sin(angle), math.cos(angle)
        x1, y1 = to_px(striker.x, striker.z)
        x2, y2 = to_px(striker.x+dx*5.5, striker.z+dz*5.5)
        self.canvas.create_line(x1, y1, x2, y2, fill=GOLD, width=3,
                                dash=(7, 5), tags="dynamic")
        # Small direction marker
        self.canvas.create_oval(x2-4, y2-4, x2+4, y2+4,
                                fill=GOLD, outline="", tags="dynamic")

    def player_name(self, player):
        if player == 2 and self.mode == "ai":
            return "Computer"
        return f"Player {player}"

    def refresh_hud(self):
        second = "Computer" if self.mode == "ai" else "Player 2"
        self.score_label.config(
            text=f"  P1 WHITE: {self.scores[1]}     {second.upper()}: {self.scores[2]}  ")
        if self.state == "gameover":
            self.turn_label.config(text="MATCH FINISHED")
        elif self.state == "paused":
            self.turn_label.config(text="PAUSED")
        else:
            colour = "WHITE" if self.current == 1 else "BLACK"
            self.turn_label.config(
                text=f"{self.player_name(self.current).upper()}  •  {colour}")
        self.power_canvas.coords(self.power_rect, 0, 0,
                                 250*self.power, 15)


if __name__ == "__main__":
    root = tk.Tk()
    app = CarromApp(root)
    root.mainloop()