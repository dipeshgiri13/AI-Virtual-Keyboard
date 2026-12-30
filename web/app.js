import {
  FilesetResolver,
  HandLandmarker,
} from "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/vision_bundle.mjs";

const video = document.getElementById("webcam");
const canvas = document.getElementById("canvas");
const ctx = canvas.getContext("2d");
const startBtn = document.getElementById("startBtn");
const copyBtn = document.getElementById("copyBtn");
const clearBtn = document.getElementById("clearBtn");
const statusEl = document.getElementById("status");
const typedOutput = document.getElementById("typedOutput");

const KEYS = [
  ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
  ["A", "S", "D", "F", "G", "H", "J", "K", "L", ";"],
  ["Z", "X", "C", "V", "B", "N", "M", ",", ".", "BK"],
];

const buttons = [];
for (let i = 0; i < KEYS.length; i++) {
  for (let j = 0; j < KEYS[i].length; j++) {
    buttons.push({
      x: 100 * j + 50,
      y: 100 * i + 50,
      w: 80,
      h: 80,
      text: KEYS[i][j],
    });
  }
}
buttons.push({ x: 50, y: 350, w: 180, h: 80, text: "CAPS" });
buttons.push({ x: 250, y: 350, w: 780, h: 80, text: "SPACE" });

let handLandmarker = null;
let running = false;
let lastVideoTime = -1;
let finalText = "";
let isUppercase = true;
let isPinched = false;
let lastClickTime = 0;
const CLICK_COOLDOWN_MS = 220;
const SMOOTH_ALPHA = 0.55;
let smoothIdx = null;
let smoothMid = null;
let smoothPalm = null;

function emaPoint(prev, curr, alpha) {
  if (!prev) return { x: curr.x, y: curr.y };
  return {
    x: alpha * curr.x + (1 - alpha) * prev.x,
    y: alpha * curr.y + (1 - alpha) * prev.y,
  };
}

function updateOutput(text) {
  finalText = text;
  typedOutput.value = finalText;
}

function getButtonLabel(text) {
  if (text === "CAPS") return isUppercase ? "CAPS" : "caps";
  if (text.length === 1 && /[a-zA-Z]/.test(text)) {
    return isUppercase ? text.toUpperCase() : text.toLowerCase();
  }
  return text;
}

function drawRoundedButton(btn, fillColor) {
  const label = getButtonLabel(btn.text);
  ctx.fillStyle = fillColor;
  ctx.fillRect(btn.x, btn.y, btn.w, btn.h);

  ctx.strokeStyle = "#ffffff";
  ctx.lineWidth = 3;
  ctx.strokeRect(btn.x, btn.y, btn.w, btn.h);

  ctx.fillStyle = "#ffffff";
  ctx.font = label.length > 1 ? "bold 36px monospace" : "bold 46px monospace";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(label, btn.x + btn.w / 2, btn.y + btn.h / 2);
  ctx.textAlign = "start";
  ctx.textBaseline = "alphabetic";
}

function drawTextBar() {
  ctx.fillStyle = "rgb(175, 0, 175)";
  ctx.fillRect(50, 460, 980, 100);
  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 50px monospace";
  const visibleText = finalText.slice(-26);
  ctx.fillText(visibleText, 65, 526);

  if (Math.floor(performance.now() / 500) % 2 === 0) {
    const textWidth = ctx.measureText(visibleText).width;
    const cursorX = 68 + textWidth;
    ctx.fillRect(cursorX, 482, 4, 54);
  }
}

function dist(a, b) {
  return Math.hypot(b.x - a.x, b.y - a.y);
}

function drawPinchGuide(p1, p2, pinched) {
  const color = pinched ? "rgb(0, 255, 0)" : "rgb(255, 0, 255)";
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.arc(p1.x, p1.y, 8, 0, Math.PI * 2);
  ctx.fill();

  ctx.beginPath();
  ctx.arc(p2.x, p2.y, 6, 0, Math.PI * 2);
  ctx.fill();

  ctx.strokeStyle = color;
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.moveTo(p1.x, p1.y);
  ctx.lineTo(p2.x, p2.y);
  ctx.stroke();
}

async function initHandLandmarker() {
  try {
    const vision = await FilesetResolver.forVisionTasks(
      "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm"
    );
    handLandmarker = await HandLandmarker.createFromOptions(vision, {
      baseOptions: {
        modelAssetPath:
          "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task",
        delegate: "GPU",
      },
      runningMode: "VIDEO",
      numHands: 2,
      minHandDetectionConfidence: 0.5,
      minHandPresenceConfidence: 0.5,
      minTrackingConfidence: 0.5,
    });
    statusEl.textContent = "Model ready. Click 'Start Camera'.";
  } catch (err) {
    statusEl.textContent = `Model load error: ${err.message}`;
  }
}

async function startCamera() {
  if (!handLandmarker) {
    statusEl.textContent = "Still loading model, please wait...";
    return;
  }
  if (running) return;

  try {
    const stream = await navigator.mediaDevices.getUserMedia({
      video: { width: 1280, height: 720, facingMode: "user" },
      audio: false,
    });
    video.srcObject = stream;
    await video.play();
    running = true;
    startBtn.textContent = "Camera Running";
    statusEl.textContent = "Camera active";
    requestAnimationFrame(renderLoop);
  } catch (err) {
    statusEl.textContent = `Camera error: ${err.message}`;
  }
}

function renderLoop() {
  if (!running) return;

  const w = canvas.width;
  const h = canvas.height;

  // Draw mirrored webcam frame
  ctx.save();
  ctx.translate(w, 0);
  ctx.scale(-1, 1);
  ctx.drawImage(video, 0, 0, w, h);
  ctx.restore();

  // Draw base keyboard
  for (const btn of buttons) {
    const baseColor =
      btn.text === "CAPS" && !isUppercase ? "rgb(200, 0, 200)" : "rgb(255, 0, 255)";
    drawRoundedButton(btn, baseColor);
  }

  if (video.currentTime !== lastVideoTime) {
    lastVideoTime = video.currentTime;
    const result = handLandmarker.detectForVideo(video, performance.now());

    if (result.landmarks && result.landmarks.length > 0) {
      // Mirror x coordinates to match flipped canvas
      const lmList = result.landmarks[0].map((lm) => ({
        x: (1 - lm.x) * w,
        y: lm.y * h,
      }));

      smoothIdx = emaPoint(smoothIdx, lmList[8], SMOOTH_ALPHA);
      smoothMid = emaPoint(smoothMid, lmList[12], SMOOTH_ALPHA);
      const rawPalm = dist(lmList[0], lmList[9]);
      smoothPalm =
        smoothPalm === null
          ? rawPalm
          : SMOOTH_ALPHA * rawPalm + (1 - SMOOTH_ALPHA) * smoothPalm;

      const pressThreshold = Math.max(25, Math.min(45, smoothPalm * 0.26));
      const releaseThreshold = pressThreshold * 1.35;
      const pinchLen = dist(smoothIdx, smoothMid);

      let justPressed = false;
      if (!isPinched && pinchLen < pressThreshold) {
        isPinched = true;
        justPressed = true;
      } else if (isPinched && pinchLen > releaseThreshold) {
        isPinched = false;
      }

      drawPinchGuide(smoothIdx, smoothMid, isPinched);

      for (const btn of buttons) {
        if (
          smoothIdx.x > btn.x &&
          smoothIdx.x < btn.x + btn.w &&
          smoothIdx.y > btn.y &&
          smoothIdx.y < btn.y + btn.h
        ) {
          drawRoundedButton(btn, "rgb(175, 0, 175)");

          if (isPinched) {
            drawRoundedButton(btn, "rgb(0, 255, 0)");
            const now = performance.now();
            if (justPressed && now - lastClickTime >= CLICK_COOLDOWN_MS) {
              lastClickTime = now;
              if (btn.text === "BK") {
                updateOutput(finalText.slice(0, -1));
              } else if (btn.text === "CAPS") {
                isUppercase = !isUppercase;
              } else if (btn.text === "SPACE") {
                updateOutput(finalText + " ");
              } else {
                updateOutput(finalText + getButtonLabel(btn.text));
              }
            }
          }
          break;
        }
      }
    } else {
      smoothIdx = null;
      smoothMid = null;
      smoothPalm = null;
      isPinched = false;
    }
  }

  drawTextBar();
  requestAnimationFrame(renderLoop);
}

startBtn.addEventListener("click", startCamera);
copyBtn.addEventListener("click", async () => {
  if (!finalText) return;
  await navigator.clipboard.writeText(finalText);
  statusEl.textContent = "Copied to clipboard!";
});
clearBtn.addEventListener("click", () => {
  updateOutput("");
});

initHandLandmarker();
