import cv2, cvzone, numpy as np
from cvzone.HandTrackingModule import HandDetector
from time import time
from pynput import keyboard
from pynput.keyboard import Controller, Key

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

finalText = ""
is_uppercase = True

keyboard = Controller()


def get_button_label(text):
    if text == "CAPS":
        return "CAPS" if is_uppercase else "caps"
    if len(text) == 1 and text.isalpha():
        return text.upper() if is_uppercase else text.lower()
    return text


def draw_button_text(img, btn, label):
    x, y = btn.pos
    if len(label) > 1:
        scale = 3
        thickness = 3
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
        label = get_button_label(btn.text)
        color = (200, 0, 200) if (btn.text == "CAPS" and not is_uppercase) else (255, 0, 255)
        cv2.rectangle(img, btn.pos, (x + w, y + h), color, cv2.FILLED)
        cvzone.cornerRect(img, (x, y, w, h), 28, rt=0)
        draw_button_text(img, btn, label)

    return img

def drawAllTransparent(img, btnList):
    imgNew = np.zeros_like(img, np.uint8)
    
    for btn in btnList:
        x, y = btn.pos
        w, h = btn.size
        cv2.rectangle(imgNew, btn.pos, (x + w, y + h), (255, 0, 255), cv2.FILLED)
        cv2.putText(imgNew, btn.text, (x + 20, y + 65), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 255), 4)

    out = img.copy()
    alpha = 0.15
    mask = imgNew.astype(bool)
    out[mask] = cv2.addWeighted(img, alpha, imgNew, 1 - alpha, 0)[mask]

    return out

class Button():
    def __init__(self, pos, text, size = [80, 80]) -> None:
        self.pos = pos
        self.size = size
        self.text = text
        x, y = self.pos
        w, h = self.size
        '''
        cv2.rectangle(img, self.pos, (x + w, y + h), (255, 0, 255), cv2.FILLED)
        cv2.putText(img, self.text, (x + 20, y + 65), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 255), 4)
        '''
    '''
    def draw(self, img):
        x, y = self.pos
        w, h = self.size
        cv2.rectangle(img, self.pos, (x + w, y + h), (255, 0, 255), cv2.FILLED)
        cv2.putText(img, self.text, (x + 20, y + 65), cv2.FONT_HERSHEY_PLAIN, 4, (255, 255, 255), 4)

        return img
    '''


#myButton = Button([100, 100], "Q")
buttonList = []

for i in range(0, len(keys)):
    for j, key in enumerate(keys[i]):
        buttonList.append(Button([100 * j + 50, 100 * i + 50], key))

buttonList.append(Button([50, 350], "CAPS", [180, 80]))
buttonList.append(Button([250, 350], "SPACE", [780, 80]))

is_pinched = False
last_click_time = 0.0
click_cooldown = 0.22
smooth_alpha = 0.55
smooth_idx = None
smooth_mid = None
smooth_palm = None


def ema_point(prev, curr, alpha):
    if prev is None:
        return (float(curr[0]), float(curr[1]))
    return (
        alpha * curr[0] + (1.0 - alpha) * prev[0],
        alpha * curr[1] + (1.0 - alpha) * prev[1],
    )


while True:
    success, img = cap.read()
    if not success or img is None:
        continue
    img = cv2.flip(img, 1) #since webcam displays mirror image

    hands, img = detector.findHands(img)
    lmList = hands[0]["lmList"] if hands else []

    #img = myButton.draw(img)

    img = drawAll(img, buttonList)
    #img = drawAllTransparent(img, buttonList)

    if len(lmList) > 12:
        smooth_idx = ema_point(smooth_idx, lmList[8][:2], smooth_alpha)
        smooth_mid = ema_point(smooth_mid, lmList[12][:2], smooth_alpha)
        raw_palm, _, _ = detector.findDistance(lmList[0][:2], lmList[9][:2])
        smooth_palm = raw_palm if smooth_palm is None else (smooth_alpha * raw_palm + (1.0 - smooth_alpha) * smooth_palm)

        ix, iy = int(round(smooth_idx[0])), int(round(smooth_idx[1]))
        mx, my = int(round(smooth_mid[0])), int(round(smooth_mid[1]))

        press_threshold = max(25.0, min(45.0, smooth_palm * 0.26))
        release_threshold = press_threshold * 1.35

        pinch_len, _, _ = detector.findDistance((ix, iy), (mx, my))

        just_pressed = False
        if not is_pinched and pinch_len < press_threshold:
            is_pinched = True
            just_pressed = True
        elif is_pinched and pinch_len > release_threshold:
            is_pinched = False

        guide_color = (0, 255, 0) if is_pinched else (255, 0, 255)
        cv2.circle(img, (ix, iy), 8, guide_color, -1)
        cv2.circle(img, (mx, my), 6, guide_color, -1)
        cv2.line(img, (ix, iy), (mx, my), guide_color, 2)

        for button in buttonList:
            x, y = button.pos
            w, h = button.size

            #according to mediapipe manual:
            #index 8 =  index finger tip 
            #index 12 = middle finger tip

            #if distance between 8 and 12 is small then it is a click
            if (x < ix < x + w) and (y < iy < y + h):
                label = get_button_label(button.text)
                #hovering over
                cv2.rectangle(img, button.pos, (x + w, y + h), (175, 0, 175), cv2.FILLED)
                draw_button_text(img, button, label)

                #clicking
                if is_pinched:
                    cv2.rectangle(img, button.pos, (x + w, y + h), (0, 255, 0), cv2.FILLED)
                    draw_button_text(img, button, label)

                    now = time()
                    if just_pressed and (now - last_click_time) >= click_cooldown:
                        last_click_time = now
                        if button.text == "BK":
                            if len(finalText) > 0:
                                finalText = finalText[:-1]
                                keyboard.press(Key.backspace)
                                keyboard.release(Key.backspace)
                        elif button.text == "CAPS":
                            is_uppercase = not is_uppercase
                        elif button.text == "SPACE":
                            finalText += " "
                            keyboard.press(Key.space)
                            keyboard.release(Key.space)
                        else:
                            char = get_button_label(button.text)
                            finalText += char
                            keyboard.press(char)
                            keyboard.release(char)
                break
    else:
        smooth_idx = None
        smooth_mid = None
        smooth_palm = None
        is_pinched = False

    cv2.rectangle(img, (50, 460), (1030, 560), (175, 0, 175), cv2.FILLED)
    visible_text = finalText[-22:]
    cv2.putText(img, visible_text, (60, 530), cv2.FONT_HERSHEY_PLAIN, 5, (255, 255, 255), 5)
    if int(time() * 2) % 2 == 0:
        (text_w, _), _ = cv2.getTextSize(visible_text, cv2.FONT_HERSHEY_PLAIN, 5, 5)
        cursor_x = 64 + text_w
        cv2.line(img, (cursor_x, 480), (cursor_x, 540), (255, 255, 255), 4)
    #cv2.rectangle(img, (750, 350), (880, 450), (175, 100, 175), cv2.FILLED)
    #cv2.putText(img, "BK", (770, 430), cv2.FONT_HERSHEY_PLAIN, 5, (255, 255, 255), 5)

    cv2.imshow("Image", img)
    key = cv2.waitKey(1) & 0xFF
    if key == 27 or cv2.getWindowProperty("Image", cv2.WND_PROP_VISIBLE) < 1:
        break

cap.release()
cv2.destroyAllWindows()

