import cv2
import cvzone
import numpy as np
from cvzone.HandTrackingModule import HandDetector

cameraPort = 0
cap = cv2.VideoCapture(cameraPort, cv2.CAP_DSHOW)
cap.set(3, 1280)
cap.set(4, 720)

detector = HandDetector(detectionCon=0.5, minTrackCon=0.5, maxHands=2)

keys = [
    ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
    ["A", "S", "D", "F", "G", "H", "J", "K", "L", ";"],
    ["Z", "X", "C", "V", "B", "N", "M", ",", ".", "BK"],
]


class Button:
    def __init__(self, pos, text, size=[80, 80]) -> None:
        self.pos = pos
        self.size = size
        self.text = text


def draw_button_text(img, btn, label):
    x, y = btn.pos
    if len(label) > 1:
        scale, thickness = 3, 3
        text_size, _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_PLAIN, scale, thickness)
        tx = x + (btn.size[0] - text_size[0]) // 2
        ty = y + (btn.size[1] + text_size[1]) // 2
        cv2.putText(img, label, (tx, ty), cv2.FONT_HERSHEY_PLAIN, scale, (255, 255, 255), thickness)
    else:
        cv2.putText(img, label, (x + 20, y + 65), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 255), 4)


def drawAll(img, btnList):
    for btn in btnList:
        x, y = btn.pos
        w, h = btn.size
        cv2.rectangle(img, btn.pos, (x + w, y + h), (255, 0, 255), cv2.FILLED)
        cvzone.cornerRect(img, (x, y, w, h), 28, rt=0)
        draw_button_text(img, btn, btn.text)
    return img


def ema_point(prev, curr, alpha):
    if prev is None:
        return (float(curr[0]), float(curr[1]))
    return (
        alpha * curr[0] + (1.0 - alpha) * prev[0],
        alpha * curr[1] + (1.0 - alpha) * prev[1],
    )


buttonList = []
for i in range(len(keys)):
    for j, key in enumerate(keys[i]):
        buttonList.append(Button([100 * j + 50, 100 * i + 50], key))
buttonList.append(Button([50, 350], "CAPS", [180, 80]))
buttonList.append(Button([250, 350], "SPACE", [780, 80]))

smooth_alpha = 0.55
smooth_idx = None

while True:
    success, img = cap.read()
    if not success or img is None:
        continue
    img = cv2.flip(img, 1)

    hands, img = detector.findHands(img)
    lmList = hands[0]["lmList"] if hands else []
    img = drawAll(img, buttonList)

    if len(lmList) > 12:
        smooth_idx = ema_point(smooth_idx, lmList[8][:2], smooth_alpha)
        ix, iy = int(round(smooth_idx[0])), int(round(smooth_idx[1]))
        cv2.circle(img, (ix, iy), 8, (255, 0, 255), -1)

        for button in buttonList:
            x, y = button.pos
            w, h = button.size
            if (x < ix < x + w) and (y < iy < y + h):
                cv2.rectangle(img, button.pos, (x + w, y + h), (175, 0, 175), cv2.FILLED)
                draw_button_text(img, button, button.text)
                break
    else:
        smooth_idx = None

    cv2.imshow("Image", img)
    key = cv2.waitKey(1) & 0xFF
    if key == 27 or cv2.getWindowProperty("Image", cv2.WND_PROP_VISIBLE) < 1:
        break

cap.release()
cv2.destroyAllWindows()