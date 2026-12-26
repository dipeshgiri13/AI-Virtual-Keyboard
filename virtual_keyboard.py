import cv2
import cvzone
import numpy as np

cameraPort = 0
cap = cv2.VideoCapture(cameraPort, cv2.CAP_DSHOW)
cap.set(3, 1280)
cap.set(4, 720)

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


buttonList = []
for i in range(len(keys)):
    for j, key in enumerate(keys[i]):
        buttonList.append(Button([100 * j + 50, 100 * i + 50], key))
buttonList.append(Button([50, 350], "CAPS", [180, 80]))
buttonList.append(Button([250, 350], "SPACE", [780, 80]))

while True:
    success, img = cap.read()
    if not success or img is None:
        continue
    img = cv2.flip(img, 1)
    img = drawAll(img, buttonList)

    cv2.imshow("Image", img)
    key = cv2.waitKey(1) & 0xFF
    if key == 27 or cv2.getWindowProperty("Image", cv2.WND_PROP_VISIBLE) < 1:
        break

cap.release()
cv2.destroyAllWindows()