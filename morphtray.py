import ctypes
import sys

def ensure_admin():
    if not ctypes.windll.shell32.IsUserAnAdmin():
        ctypes.windll.shell32.ShellExecuteW(
            None, "runas", sys.executable, f'"{sys.argv[0]}"', None, 0
        )
        sys.exit(0)

ensure_admin()

import colorsys
import threading
import time
import dxcam
import numpy as np
import pystray
from pystray import Menu, MenuItem as Item
from PIL import Image, ImageDraw

# --- Configuration ---
DLL_PATH = r"C:\Windows\System32\DriverStore\FileRepository\acpibridge1.inf_amd64_2a0208b3676c8a9c\InsydeDCHU.dll" 
TARGET_FPS = 20
SMOOTHING = 1.0
SATURATION_BOOST = 1.45
BRIGHTNESS_BOOST = 1.8
MIN_BRIGHTNESS = 0.15
DELTA_THRESHOLD = 1

# --- Hardware Interface ---
dchu = ctypes.WinDLL(DLL_PATH)
dchu.SetDCHU_Data.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_ubyte), ctypes.c_int]
dchu.SetDCHU_Data.restype = ctypes.c_int
hw_lock = threading.Lock()

def set_keyboard_rgb(r: int, g: int, b: int):
    buf = (ctypes.c_ubyte * 4)(g, r, b, 0xF0)
    with hw_lock:
        dchu.SetDCHU_Data(0x67, buf, 4)

def set_hardware_brightness(level: int):
    # level: 0 (off) to 255 (max)
    buf = (ctypes.c_ubyte * 4)(level, 0x00, 0x00, 0xF4)
    with hw_lock:
        dchu.SetDCHU_Data(0x67, buf, 4)

# --- App State ---
sync_enabled = threading.Event()
sync_enabled.set()          # Start with ambient sync ON
stop_event = threading.Event()
current_brightness = 100    # Percentage (0, 25, 50, 75, 100)

def boost_color(r: float, g: float, b: float):
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    s = min(1.0, s * SATURATION_BOOST)
    v = min(1.0, max(MIN_BRIGHTNESS, v * BRIGHTNESS_BOOST))
    nr, ng, nb = colorsys.hsv_to_rgb(h, s, v)
    return nr * 255.0, ng * 255.0, nb * 255.0

def sync_worker():
    camera = dxcam.create(output_color="RGB")
    target_r = target_g = target_b = 0.0
    curr_r = curr_g = curr_b = 0.0
    last_sent = (-1, -1, -1)
    frame_time = 1.0 / TARGET_FPS

    try:
        while not stop_event.is_set():
            if not sync_enabled.is_set():
                time.sleep(0.1)
                continue

            t0 = time.perf_counter()
            frame = camera.grab()
            if frame is not None:
                sample = frame[::16, ::16]
                avg_r, avg_g, avg_b = sample.mean(axis=(0, 1))
                target_r, target_g, target_b = boost_color(avg_r, avg_g, avg_b)

            curr_r += (target_r - curr_r) * SMOOTHING
            curr_g += (target_g - curr_g) * SMOOTHING
            curr_b += (target_b - curr_b) * SMOOTHING

            if abs(target_r - curr_r) < 1.5: curr_r = target_r
            if abs(target_g - curr_g) < 1.5: curr_g = target_g
            if abs(target_b - curr_b) < 1.5: curr_b = target_b

            out = (int(round(curr_r)), int(round(curr_g)), int(round(curr_b)))
            if any(abs(a - b) >= DELTA_THRESHOLD for a, b in zip(out, last_sent)):
                set_keyboard_rgb(*out)
                last_sent = out

            elapsed = time.perf_counter() - t0
            if elapsed < frame_time:
                time.sleep(frame_time - elapsed)
    finally:
        camera.release()

# --- System Tray Icon & Menu ---
def make_icon(active: bool) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    fill = (0, 210, 130, 255) if active else (120, 120, 120, 255)
    draw.ellipse((6, 6, 58, 58), fill=fill, outline=(255, 255, 255, 255), width=4)
    return img

def toggle_sync(icon, item):
    if sync_enabled.is_set():
        sync_enabled.clear()
        icon.icon = make_icon(False)
    else:
        sync_enabled.set()
        icon.icon = make_icon(True)
    icon.update_menu()

def set_brightness_percent(percent: int):
    def _handler(icon, item):
        global current_brightness
        current_brightness = percent
        level = int(round(percent * 255 / 100))
        set_hardware_brightness(level)
        icon.update_menu()
    return _handler

def on_quit(icon, item):
    stop_event.set()
    icon.stop()

def main():
    set_hardware_brightness(255)

    worker = threading.Thread(target=sync_worker, daemon=True)
    worker.start()

    brightness_menu = Menu(
        *[
            Item(
                f"{pct}%",
                set_brightness_percent(pct),
                checked=lambda item, p=pct: current_brightness == p,
                radio=True,
            )
            for pct in (100, 75, 50, 25, 0)
        ]
    )

    menu = Menu(
        Item("Ambient Sync", toggle_sync, checked=lambda item: sync_enabled.is_set(), default=True),
        Item("Brightness", brightness_menu),
        Menu.SEPARATOR,
        Item("Quit", on_quit),
    )

    icon = pystray.Icon("GigabyteAmbientRGB", make_icon(True), "Ambient Keyboard RGB", menu)
    icon.run()

if __name__ == "__main__":
    main()