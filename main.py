import random
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, PushMatrix, PopMatrix, Rectangle, Rotate
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.camera import Camera
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.widget import Widget
from kivy.utils import platform

if platform == "android":
    from android.permissions import Permission, request_permissions


class GameCanvas(Widget):
    def __init__(self, mode="race", on_exit=None, **kwargs):
        super().__init__(**kwargs)
        self.mode = mode
        self.on_exit = on_exit

        self.car_x = Window.width * 0.5
        self.car_y = Window.height * 0.25
        self.car_w = 60
        self.car_h = 110
        self.car_angle = 0
        self.speed = 0.0
        self.max_speed = 180.0
        self.score = 0
        self.air_time = 0.0
        self.flip_angle = 0.0

        self.controls = {
            "left": False,
            "right": False,
            "gas": False,
            "brake": False,
            "nitro": False,
        }

        self.items = []
        self.spawn_timer = 0.0

        self.hud_label = Label(
            text="Speed: 0 km/h | Score: 0",
            size_hint=(None, None),
            size=(420, 50),
            pos_hint={"center_x": 0.5, "top": 0.98},
            font_size="20sp",
            bold=True,
            color=(1, 1, 1, 1),
        )
        self.add_widget(self.hud_label)

        self.status_label = Label(
            text=f"{mode.upper()} MODE",
            size_hint=(None, None),
            size=(300, 40),
            pos_hint={"center_x": 0.5, "top": 0.91},
            font_size="18sp",
            bold=True,
            color=(1, 0.9, 0.2, 1),
        )
        self.add_widget(self.status_label)

        self._build_controls()
        Clock.schedule_interval(self.update, 1.0 / 60.0)

    def _make_hold_btn(self, text, key, bg_color):
        btn = Button(
            text=text,
            background_normal="",
            background_color=bg_color,
            font_size="18sp",
            bold=True,
        )
        btn.bind(on_press=lambda *_: self._set_ctrl(key, True))
        btn.bind(on_release=lambda *_: self._set_ctrl(key, False))
        return btn

    def _set_ctrl(self, key, state):
        self.controls[key] = state

    def _build_controls(self):
        # Back button
        back_btn = Button(
            text="MENU",
            size_hint=(None, None),
            size=(110, 50),
            pos=(15, Window.height - 65),
            background_normal="",
            background_color=(0.8, 0.2, 0.2, 0.85),
            bold=True,
        )
        back_btn.bind(on_release=lambda *_: self.exit_game())
        self.add_widget(back_btn)

        # Left / Right steering
        steer_box = BoxLayout(
            spacing=12,
            size_hint=(None, None),
            size=(240, 85),
            pos=(20, 20),
        )
        steer_box.add_widget(self._make_hold_btn("LEFT", "left", (0.15, 0.15, 0.15, 0.75)))
        steer_box.add_widget(self._make_hold_btn("RIGHT", "right", (0.15, 0.15, 0.15, 0.75)))
        self.add_widget(steer_box)

        # Pedals + Nitro (+ Flip in Stunt mode)
        pedal_box = BoxLayout(
            spacing=10,
            size_hint=(None, None),
            size=(340, 85),
            pos=(Window.width - 360, 20),
        )
        pedal_box.add_widget(self._make_hold_btn("BRAKE", "brake", (0.8, 0.2, 0.2, 0.75)))
        pedal_box.add_widget(self._make_hold_btn("GAS", "gas", (0.1, 0.7, 0.2, 0.75)))
        pedal_box.add_widget(self._make_hold_btn("NITRO", "nitro", (0.1, 0.5, 0.95, 0.85)))

        if self.mode == "stunt":
            flip_btn = Button(
                text="FLIP",
                background_normal="",
                background_color=(0.95, 0.6, 0.1, 0.85),
                font_size="18sp",
                bold=True,
            )
            flip_btn.bind(on_press=lambda *_: self.do_flip())
            pedal_box.add_widget(flip_btn)

        self.add_widget(pedal_box)

    def do_flip(self):
        if self.air_time > 0:
            self.flip_angle += 180
            self.score += 250
            self.status_label.text = "STUNT FLIP! +250"

    def spawn_item(self):
        x = random.randint(100, max(120, int(Window.width - 100)))
        if self.mode == "race":
            kind = random.choice(["checkpoint", "obstacle"])
        else:
            kind = "ramp"
        self.items.append({"x": x, "y": Window.height + 60, "kind": kind})

    def update(self, dt):
        # Acceleration & braking
        if self.controls["nitro"]:
            self.speed = min(self.max_speed + 80, self.speed + 160 * dt)
        elif self.controls["gas"]:
            self.speed = min(self.max_speed, self.speed + 95 * dt)
        elif self.controls["brake"]:
            self.speed = max(0.0, self.speed - 140 * dt)
        else:
            self.speed = max(0.0, self.speed - 40 * dt)

        # Steering
        steer_speed = 320 * dt
        if self.controls["left"]:
            self.car_x = max(60, self.car_x - steer_speed)
            self.car_angle = 12
        elif self.controls["right"]:
            self.car_x = min(Window.width - 60, self.car_x + steer_speed)
            self.car_angle = -12
        else:
            self.car_angle = 0

        # Air time (Stunt Mode)
        if self.air_time > 0:
            self.air_time = max(0.0, self.air_time - dt)
            if self.air_time == 0:
                self.flip_angle = 0
                self.status_label.text = "CLEAN LANDING!"

        # Spawn & move objects
        if self.speed > 15:
            self.spawn_timer += dt
            if self.spawn_timer >= 1.4:
                self.spawn_timer = 0.0
                self.spawn_item()

        move_y = self.speed * 3.5 * dt
        remaining = []
        for item in self.items:
            item["y"] -= move_y
            hit_x = abs(item["x"] - self.car_x) < 55
            hit_y = abs(item["y"] - self.car_y) < 65

            if hit_x and hit_y:
                if item["kind"] == "checkpoint":
                    self.score += 100
                    self.status_label.text = "CHECKPOINT! +100"
                elif item["kind"] == "obstacle" and self.air_time <= 0:
                    self.speed = max(0.0, self.speed - 90)
                    self.status_label.text = "CRASH! SLOWED DOWN"
                elif item["kind"] == "ramp":
                    self.air_time = 1.6
                    self.score += 150
                    self.status_label.text = "AIRBORNE! TAP FLIP!"
                continue

            if item["y"] > -80:
                remaining.append(item)

        self.items = remaining
        self.hud_label.text = f"Speed: {int(self.speed)} km/h | Score: {self.score}"
        self.draw()

    def draw(self):
        self.canvas.before.clear()
        with self.canvas.before:
            # Draw checkpoints, obstacles, or ramps
            for item in self.items:
                if item["kind"] == "checkpoint":
                    Color(0.1, 0.9, 0.3, 0.85)
                    Ellipse(pos=(item["x"] - 30, item["y"] - 30), size=(60, 60))
                elif item["kind"] == "obstacle":
                    Color(0.95, 0.2, 0.2, 0.9)
                    Rectangle(pos=(item["x"] - 30, item["y"] - 20), size=(60, 40))
                elif item["kind"] == "ramp":
                    Color(1.0, 0.75, 0.1, 0.9)
                    Rectangle(pos=(item["x"] - 40, item["y"] - 25), size=(80, 50))

            # Draw car (scales up slightly when jumping off a ramp)
            scale = 1.35 if self.air_time > 0 else 1.0
            w = self.car_w * scale
            h = self.car_h * scale

            PushMatrix()
            Rotate(
                angle=self.car_angle + self.flip_angle,
                origin=(self.car_x, self.car_y),
            )
            # Car body
            Color(0.1, 0.6, 1.0, 1) if self.mode == "race" else Color(1.0, 0.3, 0.1, 1)
            Rectangle(pos=(self.car_x - w / 2, self.car_y - h / 2), size=(w, h))
            # Windshield
            Color(0.1, 0.1, 0.15, 0.95)
            Rectangle(
                pos=(self.car_x - w * 0.36, self.car_y + h * 0.08),
                size=(w * 0.72, h * 0.25),
            )
            # Nitro flame
            if self.controls["nitro"]:
                Color(1.0, 0.5, 0.0, 0.95)
                Ellipse(
                    pos=(self.car_x - w * 0.2, self.car_y - h * 0.72),
                    size=(w * 0.4, h * 0.3),
                )
            PopMatrix()

    def exit_game(self):
        Clock.unschedule(self.update)
        if self.on_exit:
            self.on_exit()


class MenuScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        layout = BoxLayout(orientation="vertical", padding=40, spacing=20)
        layout.add_widget(
            Label(
                text="AR CAMERA CAR SIMULATOR",
                font_size="28sp",
                bold=True,
                size_hint=(1, 0.3),
            )
        )

        race_btn = Button(
            text="MODE 1: RACE MODE",
            font_size="22sp",
            bold=True,
            background_normal="",
            background_color=(0.1, 0.55, 0.95, 1),
        )
        race_btn.bind(on_release=lambda *_: self.start_mode("race"))
        layout.add_widget(race_btn)

        stunt_btn = Button(
            text="MODE 2: CAR STUNT MODE",
            font_size="22sp",
            bold=True,
            background_normal="",
            background_color=(0.95, 0.4, 0.1, 1),
        )
        stunt_btn.bind(on_release=lambda *_: self.start_mode("stunt"))
        layout.add_widget(stunt_btn)

        self.add_widget(layout)

    def start_mode(self, mode):
        game_screen = self.manager.get_screen("game")
        game_screen.load_game(mode)
        self.manager.current = "game"


class GameScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.root_layout = FloatLayout()
        self.add_widget(self.root_layout)
        self.camera = None

    def load_game(self, mode):
        self.root_layout.clear_widgets()
        try:
            self.camera = Camera(index=0, resolution=(640, 480), play=True)
            self.camera.allow_stretch = True
            self.camera.keep_ratio = False
            self.root_layout.add_widget(self.camera)
        except Exception:
            pass

        game = GameCanvas(mode=mode, on_exit=self.go_back)
        self.root_layout.add_widget(game)

    def go_back(self):
        if self.camera:
            self.camera.play = False
        self.manager.current = "menu"


class ARCarSimApp(App):
    def build(self):
        if platform == "android":
            request_permissions([Permission.CAMERA])
        sm = ScreenManager()
        sm.add_widget(MenuScreen(name="menu"))
        sm.add_widget(GameScreen(name="game"))
        return sm


if __name__ == "__main__":
    ARCarSimApp().run()
