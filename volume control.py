# -*- coding: utf-8 -*-
"""
Created on Sat Nov 22 14:11:57 2025

@author: Sidhartha
"""

import cv2
import mediapipe as mp
import math
import ctypes
import time

# --- Mediapipe setup ---
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.6,
    min_tracking_confidence=0.6
)
mp_draw = mp.solutions.drawing_utils

# --- Windows constants & funcs ---
user32 = ctypes.windll.user32
HWND_BROADCAST = 0xFFFF
WM_APPCOMMAND = 0x0319

APPCOMMAND_VOLUME_MUTE = 8
APPCOMMAND_VOLUME_DOWN = 9
APPCOMMAND_VOLUME_UP = 10

VK_VOLUME_UP = 0xAF
VK_VOLUME_DOWN = 0xAE
KEYEVENTF_KEYUP = 0x0002


def send_volume_apppcmd(cmd):
    """Send WM_APPCOMMAND using PostMessage (non-blocking)."""
    lparam = cmd << 16
    hwnd = user32.GetForegroundWindow()
    if hwnd == 0:
        hwnd = HWND_BROADCAST
    # non-blocking
    user32.PostMessageW(hwnd, WM_APPCOMMAND, 0, lparam)


def send_volume_keybd(cmd_vk):
    """Fallback using keybd_event."""
    user32.keybd_event(cmd_vk, 0, 0, 0)                  # keydown
    user32.keybd_event(cmd_vk, 0, KEYEVENTF_KEYUP, 0)    # keyup


def volume_up():
    try:
        send_volume_apppcmd(APPCOMMAND_VOLUME_UP)
    except Exception:
        send_volume_keybd(VK_VOLUME_UP)


def volume_down():
    try:
        send_volume_apppcmd(APPCOMMAND_VOLUME_DOWN)
    except Exception:
        send_volume_keybd(VK_VOLUME_DOWN)


def volume_mute_toggle():
    try:
        send_volume_apppcmd(APPCOMMAND_VOLUME_MUTE)
    except Exception:
        pass


def main():
    cap = cv2.VideoCapture(0)

    last_action_time = 0
    DEBOUNCE = 0.7   # seconds between actions (increased)

    DIST_DOWN = 30        # px -> decrease
    DIST_UP = 150         # px -> increase
    DIST_MUTE_LOW = 70    # px -> mute window
    DIST_MUTE_HIGH = 120  # px -> mute window

    last_gesture = "none"  # "up", "down", "mute", "none"

    while True:
        ret, img = cap.read()
        if not ret:
            break

        img = cv2.flip(img, 1)
        h, w, _ = img.shape
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)

        action_text = ""
        current_gesture = "none"

        if results.multi_hand_landmarks:
            hand = results.multi_hand_landmarks[0]

            # thumb tip (4), index tip (8)
            x1, y1 = int(hand.landmark[4].x * w), int(hand.landmark[4].y * h)
            x2, y2 = int(hand.landmark[8].x * w), int(hand.landmark[8].y * h)

            cv2.circle(img, (x1, y1), 7, (0, 255, 0), -1)
            cv2.circle(img, (x2, y2), 7, (0, 255, 0), -1)
            cv2.line(img, (x1, y1), (x2, y2), (255, 0, 0), 2)

            dist = math.hypot(x2 - x1, y2 - y1)
            now = time.time()

            # Decide which gesture region we're in (but don't trigger yet)
            if dist < DIST_DOWN:
                current_gesture = "down"
            elif DIST_MUTE_LOW <= dist <= DIST_MUTE_HIGH:
                current_gesture = "mute"
            elif dist > DIST_UP:
                current_gesture = "up"
            else:
                current_gesture = "none"

            # EDGE TRIGGER:
            # Only trigger when gesture changes from previous one
            if current_gesture != "none" and current_gesture != last_gesture:
                if (now - last_action_time) > DEBOUNCE:
                    if current_gesture == "down":
                        volume_down()
                        action_text = "Volume Down"
                    elif current_gesture == "up":
                        volume_up()
                        action_text = "Volume Up"
                    elif current_gesture == "mute":
                        volume_mute_toggle()
                        action_text = "Mute / Unmute"

                    last_action_time = now

            last_gesture = current_gesture

            cv2.putText(
                img,
                f"Dist: {int(dist)}",
                (10, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (255, 255, 0),
                2
            )

        if action_text:
            cv2.putText(
                img,
                action_text,
                (10, 90),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2
            )

        cv2.putText(img, "q - Quit", (10, h - 20),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
        cv2.putText(img, "Thumb-Index: Close=Down, Far=Up, Mid=Mute",
                    (10, h - 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)

        cv2.imshow("Gesture Volume Control", img)
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
