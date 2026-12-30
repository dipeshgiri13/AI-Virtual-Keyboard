# AI Virtual Keyboard

A real-time hand-gesture virtual keyboard available as both a **Python desktop app** and a **browser-based web app** (deployable to Vercel or Netlify).

## Features
- On-screen QWERTY layout with uppercase letters, punctuation (`;`, `,`, `.`), and backspace (`b`).
- Index finger hover detection (highlights keys in dark purple).
- Adaptive middle-finger pinch-to-click detection (highlights keys in green) with click cooldown.
- On-screen text bar displaying typed text.
- **Desktop version (`virtual_keyboard.py`)**: Sends real OS keystrokes via `pynput` into any active app or browser.
- **Web version (`web/`)**: Runs 100% in the browser using `@mediapipe/tasks-vision` and HTML5 Canvas, with Copy & Clear buttons.

## 1. Run the Desktop Version (Python)

```powershell
uv venv --python 3.12 .venv
.\.venv\Scripts\activate
uv pip install -r requirements.txt
python virtual_keyboard.py
```

Press **Esc** or close the `"Image"` window to exit.

## 2. Run the Web Version Locally

```powershell
.\.venv\Scripts\python.exe run_web.py
```

This prints `http://localhost:8080` in your terminal and automatically opens it in your browser. Allow camera access and click **Start Camera**.

## 3. Deploy the Web Version (Vercel / Netlify)
- **Vercel**: Import your GitHub repo and set **Root Directory** to `web` (no build command needed).
- **Netlify**: Connect your GitHub repo and set **Publish directory** to `web` (no build command needed).
