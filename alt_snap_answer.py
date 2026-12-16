"""
Alt Snap Answer
---------------
Tap Alt (alone, like a click) at one corner of what you want to ask about.
Move the cursor to the opposite corner and tap Alt again.
The script screenshots that rectangle and:

  MODE "gemini" (default, no tab switching) or "claude"
                     -> sends the picture to the Gemini or Claude API in the
                        background and shows a mini answer in a small
                        box directly below your cursor, on the same
                        screen. You never leave the app you are in.
                        (Antigravity has no public API, so an external
                        script cannot read its answer back into an
                        overlay. That is why the overlay uses the API.)
  MODE "antigravity" -> sends the saved pictures to the official
                        Antigravity CLI (agy) in headless mode and shows
                        its answer below your cursor. Needs agy installed
                        and signed in once (run `agy` in a terminal).
  MODE "antigravity-manual" -> copies the picture to the clipboard
                        for Ctrl+V in Antigravity yourself.

Controls:
  Tap Alt alone   set point 1 / set point 2 and save the capture to the batch
                  (repeat Alt-Alt to save image 2, 3, ... up to 10)
  L               send ALL saved images to the AI in one request
  M               close the answer box immediately
  Esc             cancel point 1 / clear the saved batch / close the box
  F10             quit
  Shift+/         show/hide the help panel at the bottom-right corner
  Shift+P         pause / resume all hotkeys (except Shift+P, Shift+/, F10)
  G               switch AI: Gemini -> OpenAI -> Antigravity (cycle)

While visible, the answer box follows the mouse cursor.

Alt+Tab and other Alt combos are NOT triggered: the tap only counts
when Alt is pressed and released by itself, quickly.
"""

import base64
import io
import os
import queue
import sys
import threading
import time
import tkinter as tk
import traceback
from pathlib import Path

def _log_error(where):
    """Append the current traceback to alt-snap-error.log next to the script."""
    try:
        log = Path(__file__).with_name("alt-snap-error.log")
        with log.open("a", encoding="utf-8") as fh:
            fh.write(f"\n[{time.strftime('%Y-%m-%d %H:%M:%S')}] {where}\n")
            fh.write(traceback.format_exc())
    except Exception:
        pass
    traceback.print_exc()


# ---------------------------------------------------------------- config
MODE = os.environ.get("AI_MODE", "gemini").strip().lower()  # gemini | openai | claude | antigravity | server; set AI_MODE in .env
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-4-5")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-6-luna")  # cheapest current small tier
GEMINI_MODEL = "gemini-3.5-flash-lite"    # primary: fast, high free quota, enough for simple questions
FALLBACK_MODEL = "gemini-4-hydrogen"      # used if the primary model errors or is overloaded
ANSWER_LANGUAGE = ("Vietnamese question -> answer in Vietnamese with full diacritics (có dấu); "
                   "English question -> answer in English; "
                   "any other language, code, or unclear text -> answer in English")
MAX_ANSWER_WORDS = 40
OVERLAY_SECONDS = 45          # auto-close the answer box after this
MAX_BATCH_IMAGES = 10         # most captures saved before L sends them
MODEL_TIMEOUT = 25            # seconds per model; no answer in 25s -> switch model
SAVE_CAPTURES = True          # keep every screenshot in captures/

AI_PROMPT = (
    "Look at these screenshots in order (image 1, image 2, ...). Together they show "
    "one question or problem, possibly split across screens. Answer it using all of them. "
    f"Reply in the {ANSWER_LANGUAGE}. Be very brief: maximum {MAX_ANSWER_WORDS} words, "
    "maximum 2 lines total. Line 1: the direct answer only, nothing else. "
    "Line 2 (only if truly needed): one very short reason. "
    "No introduction, no restating the question, no bullet list, no markdown. "
    "Multiple choice / options shown: Line 1 is ONLY the correct choice identifiers, "
    "even if the full answer would be long. Use labels exactly as shown (A/B/C/D or 1/2/3). "
    "If choices have no labels (checkboxes, radio buttons, or a list), number them from "
    "top to bottom starting at 1 and reply like Option 2, 4, 6, 7. "
    "Line 2: only a few keywords, maximum 8 words total, naming what those choices say; "
    "no full option text, no explanation. "
    "Code or error: give only the fix. " + "Math: never use LaTeX or $...$; write formulas with plain Unicode symbols "
    "(\u00d7 \u00f7 \u221a \u03c0 \u2264 \u2265 \u2260 \u00b1 \u00b0 \u00b2 \u00b3 \u221e \u2192), fractions as a/b, "
    "powers as x\u00b2 or x^n, roots as \u221a(x). Example: x = -9/5. " 
    "If the screenshots contain no clear question, say in one short line what they show."
)

AI_PROMPT_LONG = (
    "Look at these screenshots in order (image 1, image 2, ...). Together they show "
    "one question or problem, possibly split across screens. Answer it using all of them. "
    f"Reply in the {ANSWER_LANGUAGE}. Give a full, deep answer: start with the direct "
    "answer, then explain the reasoning step by step, cover edge cases, and for code or "
    "errors show the complete fix with a brief explanation. For multiple choice, name the "
    "correct choice(s) first, then explain why each is right and why the others are wrong. "
    "Use short paragraphs or a simple list. No introduction, no restating the question. "
    "Aim for completeness over brevity, but stay focused on what the screenshots ask. " + "Math: never use LaTeX or $...$; write formulas with plain Unicode symbols "
    "(\u00d7 \u00f7 \u221a \u03c0 \u2264 \u2265 \u2260 \u00b1 \u00b0 \u00b2 \u00b3 \u221e \u2192), fractions as a/b, "
    "powers as x\u00b2 or x^n, roots as \u221a(x). Example: x = -9/5. "
)

BASE_DIR = Path(__file__).resolve().parent
CAPTURE_DIR = BASE_DIR / "captures"

# Make cursor coordinates and screenshot pixels line up on scaled displays.
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(2)  # per-monitor aware
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def load_env_file():
    """Tiny .env reader so the key can live next to the script."""
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env_file()
MODE = os.environ.get("AI_MODE", MODE).strip().lower()
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", CLAUDE_MODEL)
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", OPENAI_MODEL)
LICENSE_KEY = os.environ.get("LICENSE_KEY", "").strip()  # customer license ASN-... (server mode)
QUOTA_SERVER_URL = os.environ.get("QUOTA_SERVER_URL", "http://127.0.0.1:8787").strip().rstrip("/")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "").strip()
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()
if ANTHROPIC_API_KEY == "paste_your_key_here":
    ANTHROPIC_API_KEY = ""
if OPENAI_API_KEY == "paste_your_key_here":
    OPENAI_API_KEY = ""
if GEMINI_API_KEY == "paste_your_key_here":
    GEMINI_API_KEY = ""

ui_queue = queue.Queue()
SIZES = [  # press 0 to cycle: small (tight) -> medium -> large
    {"name": "Small", "answer": 9, "panel": 8, "pad": 4, "wrap": 260},
    {"name": "Medium", "answer": 11, "panel": 9, "pad": 8, "wrap": 340},
    {"name": "Large", "answer": 14, "panel": 12, "pad": 12, "wrap": 440},
]
state = {"point1": None, "busy": False, "batch": [], "size": 0, "answer_mode": "short",
         "paused": False,
         "mode": MODE if MODE in ("gemini", "openai", "antigravity", "claude") else "gemini"}


def current_prompt():
    return AI_PROMPT_LONG if state.get("answer_mode") == "long" else AI_PROMPT


def max_answer_tokens():
    return 900 if state.get("answer_mode") == "long" else 600  # thinking tokens count toward the cap; 160 caused empty answers on hard questions

# ------------------------------------------------------------- usage log
# Local daily counter per API mode, shown in the Shift+/ panel. The APIs
# do not expose remaining quota to a normal key, so "left" for Gemini is
# estimated from the free-tier daily limit; OpenAI/Claude show requests
# and tokens used today (check credits on their dashboards).
USAGE_FILE = BASE_DIR / "usage.json"
DAILY_LIMITS = {"gemini": 500}  # approx. Flash-Lite free-tier requests/day


def _load_usage():
    import json
    try:
        data = json.loads(USAGE_FILE.read_text(encoding="utf-8"))
    except Exception:
        data = {}
    today = time.strftime("%Y-%m-%d")
    if data.get("date") != today:
        keep = {"date": today}
        if data.get("month") == today[:7]:
            keep["month"] = data["month"]
            keep["month_totals"] = data.get("month_totals", {})
        data = keep
    if data.get("month") != today[:7]:
        data["month"] = today[:7]
        data["month_totals"] = {}
    return data


def record_usage(mode, tokens=0):
    import json
    try:
        data = _load_usage()
        for bucket in (data, data.setdefault("month_totals", {})):
            entry = bucket.setdefault(mode, {"requests": 0, "tokens": 0})
            entry["requests"] += 1
            entry["tokens"] += int(tokens or 0)
        USAGE_FILE.write_text(json.dumps(data), encoding="utf-8")
    except Exception:
        pass


def usage_line(mode):
    data = _load_usage()
    entry = data.get(mode, {"requests": 0, "tokens": 0})
    used, tokens = entry["requests"], entry["tokens"]
    line = f"Today: {used} requests, {tokens:,} tokens"
    if mode == "server":
        left = state.get("credits_left")
        plan = (state.get("plan") or "license").title()
        return f"{plan} license" + (f"  \u2022  {left:,} credits left" if isinstance(left, int) else "  \u2022  credits: ask once to see")
    if mode == "gemini":
        return line + f"  \u2022  ~{max(0, DAILY_LIMITS['gemini'] - used)} left today"
    if mode == "openai":
        month = data.get("month_totals", {}).get(
            "openai", {"requests": 0, "tokens": 0})
        # Rough blended estimate for gpt-6-luna image questions.
        spent = month["tokens"] * 0.20 / 1_000_000
        try:
            credit = float(os.environ.get("OPENAI_CREDIT_USD", "") or 0)
        except ValueError:
            credit = 0
        if credit > 0:
            left = max(0.0, credit - spent)
            per_req = spent / month["requests"] if month["requests"] else 0.0005
            est = int(left / per_req) if per_req > 0 else 0
            return line + f"  \u2022  ~${left:.2f} credit left (~{est:,} requests)"
        return line + f"  \u2022  ~${spent:.3f} used this month (set OPENAI_CREDIT_USD)"
    if mode == "antigravity":
        try:
            limit = int(os.environ.get("ANTIGRAVITY_WEEKLY_REQUESTS", "") or 0)
        except ValueError:
            limit = 0
        month = data.get("month_totals", {}).get(
            "antigravity", {"requests": 0, "tokens": 0})
        if limit > 0:
            return line + f"  \u2022  ~{max(0, limit - month['requests'])} left (est.)"
        return line + "  \u2022  quota %: see agy"
    return line + "  \u2022  credits: see dashboard"


# ---------------------------------------------------------------- helpers
def cursor_pos():
    if sys.platform == "win32":
        import ctypes

        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        pt = POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y
    from pynput.mouse import Controller
    x, y = Controller().position
    return int(x), int(y)


def capture_region(p1, p2):
    """Screenshot the rectangle between two cursor points. Returns PNG bytes."""
    import mss
    from PIL import Image

    left = min(p1[0], p2[0])
    top = min(p1[1], p2[1])
    width = abs(p2[0] - p1[0])
    height = abs(p2[1] - p1[1])
    if width < 20 or height < 20:
        raise ValueError("Region too small. Move further between the two Alt taps.")

    with getattr(mss, "MSS", mss.mss)() as sct:  # mss.MSS is the current name
        shot = sct.grab({"left": left, "top": top, "width": width, "height": height})
    img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")

    if SAVE_CAPTURES:
        CAPTURE_DIR.mkdir(exist_ok=True)
        name = time.strftime("capture-%Y%m%d-%H%M%S.png")
        img.save(CAPTURE_DIR / name)

    # Downscale big captures: image tokens scale with size, text stays readable
    if max(img.size) > 1280:
        img.thumbnail((1280, 1280), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def ask_gemini(png_list):
    if not GEMINI_API_KEY:
        raise RuntimeError(
            "No GEMINI_API_KEY yet. One-time setup: get a free key at "
            "aistudio.google.com/apikey, rename .env.example to .env, "
            "paste the key in, restart run.bat. After that, answers "
            "appear below your cursor with no tab switching."
        )
    import requests

    payload = {
        "contents": [{
            "parts": [{"text": current_prompt()}] + [
                {"inline_data": {
                    "mime_type": "image/png",
                    "data": base64.b64encode(png).decode("ascii"),
                }}
                for png in png_list
            ]
        }],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": max_answer_tokens()},
    }
    last_error = None
    for model in (GEMINI_MODEL, FALLBACK_MODEL):
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent"
        )
        try:
            resp = requests.post(
                url,
                json=payload,
                headers={"x-goog-api-key": GEMINI_API_KEY},
                timeout=MODEL_TIMEOUT,
            )
        except requests.RequestException as exc:
            # 30s with no answer (or network error): switch to the next model
            last_error = f"{model} no answer in {MODEL_TIMEOUT}s ({exc.__class__.__name__})"
            print(f"{last_error} -> switching model", flush=True)
            continue
        if resp.status_code == 200:
            data = resp.json()
            parts = data["candidates"][0]["content"]["parts"]
            record_usage("gemini",
                         data.get("usageMetadata", {}).get("totalTokenCount", 0))
            return "".join(p.get("text", "") for p in parts).strip()
        last_error = f"Gemini API error {resp.status_code} ({model}): {resp.text[:200]}"
        if resp.status_code not in (403, 404, 429, 500, 502, 503, 504):
            break  # tier, quota and server-overload errors fall back to the other model
    raise RuntimeError(last_error)



def ask_claude(png_list):
    """Send the batch to the Claude API (needs ANTHROPIC_API_KEY in .env)."""
    if not ANTHROPIC_API_KEY:
        raise RuntimeError(
            "No ANTHROPIC_API_KEY yet. Get a key at console.anthropic.com, "
            "add ANTHROPIC_API_KEY=... and AI_MODE=claude to .env, then restart. "
            "Claude API billing is separate from a Claude chat subscription."
        )
    import requests

    content = [
        {"type": "image", "source": {
            "type": "base64", "media_type": "image/png",
            "data": base64.b64encode(png).decode("ascii"),
        }}
        for png in png_list
    ] + [{"type": "text", "text": current_prompt()}]
    resp = requests.post(
        "https://api.anthropic.com/v1/messages",
        json={"model": CLAUDE_MODEL, "max_tokens": max_answer_tokens(),
              "messages": [{"role": "user", "content": content}]},
        headers={"x-api-key": ANTHROPIC_API_KEY,
                 "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
        timeout=MODEL_TIMEOUT,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"Claude API error {resp.status_code}: {resp.text[:200]}")
    data = resp.json()
    usage = data.get("usage", {})
    record_usage("claude", usage.get("input_tokens", 0)
                 + usage.get("output_tokens", 0))
    blocks = data.get("content", [])
    return "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()


def ask_openai(png_list):
    """Send the batch to the OpenAI API (needs OPENAI_API_KEY in .env).

    ChatGPT Pro includes monthly API credits that can be claimed and
    linked to an API organization; otherwise the API is prepaid credit
    (minimum $5), separate from a ChatGPT subscription.
    """
    if not OPENAI_API_KEY:
        raise RuntimeError(
            "No OPENAI_API_KEY yet. Create a key at platform.openai.com, "
            "add OPENAI_API_KEY=... to .env, restart. ChatGPT Pro users: "
            "claim the included monthly API credits first."
        )
    import requests

    content = [{"type": "input_text", "text": current_prompt()}] + [
        {"type": "input_image",
         "image_url": "data:image/png;base64,"
                      + base64.b64encode(png).decode("ascii")}
        for png in png_list
    ]
    resp = requests.post(
        "https://api.openai.com/v1/responses",
        json={"model": OPENAI_MODEL, "max_output_tokens": max_answer_tokens(),
              "input": [{"role": "user", "content": content}]},
        headers={"Authorization": f"Bearer {OPENAI_API_KEY}",
                 "content-type": "application/json"},
        timeout=MODEL_TIMEOUT,
    )
    if resp.status_code != 200:
        raise RuntimeError(f"OpenAI API error {resp.status_code}: {resp.text[:200]}")
    data = resp.json()
    record_usage("openai", data.get("usage", {}).get("total_tokens", 0))
    if data.get("output_text"):
        return str(data["output_text"]).strip()
    texts = []
    for item in data.get("output", []):
        for block in item.get("content", []):
            if block.get("type") in ("output_text", "text"):
                texts.append(block.get("text", ""))
    return "".join(texts).strip()



def ask_server(png_list):
    """Customer mode: send images + license key to the quota server.

    The server holds the real Gemini/OpenAI keys, deducts credits
    (Short 1/image, Long 5/image) and hard-stops when quota is out.
    The customer app never sees an API key.
    """
    import base64
    if not LICENSE_KEY or LICENSE_KEY == "paste_your_license_here":
        raise RuntimeError("Set LICENSE_KEY=ASN-... in .env (your license from the seller).")
    images = [base64.b64encode(png).decode() for png in png_list]
    mode = state.get("answer_mode", "short")
    try:
        resp = requests.post(
            QUOTA_SERVER_URL + "/v1/ask",
            json={"images": images, "mode": mode},
            headers={"X-License-Key": LICENSE_KEY},
            timeout=MODEL_TIMEOUT + 10,
        )
    except requests.RequestException as exc:
        raise RuntimeError(f"Cannot reach quota server ({QUOTA_SERVER_URL}): {exc}") from exc
    try:
        data = resp.json()
    except ValueError:
        data = {}
    if resp.status_code == 402:
        raise RuntimeError("Out of quota / license expired. Renew to keep using.")
    if resp.status_code == 429:
        raise RuntimeError("Daily max reached. Try again tomorrow.")
    if resp.status_code == 401:
        raise RuntimeError("License key invalid. Check LICENSE_KEY in .env.")
    if resp.status_code != 200:
        raise RuntimeError(f"Quota server error {resp.status_code}: {data.get('error', resp.text[:120])}")
    state["credits_left"] = data.get("credits_left")
    state["plan"] = data.get("plan")
    return (data.get("answer") or "").strip()


def ask_ai(png_list):
    mode = state.get("mode", MODE)  # G key cycles gemini -> openai -> antigravity -> server live
    if mode == "server":
        return ask_server(png_list)
    if mode == "openai":
        return ask_openai(png_list)
    if mode == "claude":
        return ask_claude(png_list)
    if mode == "antigravity":
        try:
            return ask_antigravity(png_list)
        except Exception as exc:
            if not GEMINI_API_KEY:
                raise
            print(f"{exc} -> switching to Gemini (fast)", flush=True)
            return ask_gemini(png_list)
    return ask_gemini(png_list)



def ask_antigravity(png_list):
    """Auto-send the batch to Antigravity via the official agy CLI.

    Alt-Alt saves images, L runs `agy -p` headless with the image files,
    and the answer comes back to the overlay below the cursor. No manual
    paste, no tab switching. Sign-in stays inside agy (run `agy` once in
    a terminal and sign in with your Google account first).
    """
    import json
    import shutil
    import subprocess
    import tempfile

    agy = shutil.which("agy")
    if not agy:
        raise RuntimeError(
            "Antigravity CLI (agy) not found. Install it from "
            "antigravity.google, run `agy` once in a terminal to sign in, "
            "then restart this app."
        )
    with tempfile.TemporaryDirectory(prefix="alt-snap-") as tmp:
        paths = []
        for i, png in enumerate(png_list, 1):
            path = Path(tmp) / f"capture-{i}.png"
            path.write_bytes(png)
            paths.append(str(path))
        prompt = (
            "Look at these image files in order: " + ", ".join(paths) + ". "
            "Do not run shell commands and do not edit files. " + current_prompt()
        )
        cmd = [agy, "-p", prompt, "--mode", "plan",
               "--output-format", "json", "--print-timeout", f"{MODEL_TIMEOUT}s"]
        model = os.environ.get("ANTIGRAVITY_MODEL", "").strip()
        if model:
            cmd += ["--model", model]
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace",
                                  timeout=MODEL_TIMEOUT + 5,
                                  creationflags=creationflags)
        except subprocess.TimeoutExpired:
            raise RuntimeError(
                f"Antigravity no answer in {MODEL_TIMEOUT}s")
    if proc.returncode != 0:
        raise RuntimeError(f"agy failed: {(proc.stderr or proc.stdout)[:200]}")
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        record_usage("antigravity")
        return proc.stdout.strip()
    if data.get("status") not in (None, "SUCCESS"):
        raise RuntimeError(f"agy status {data.get('status')}: {str(data)[:200]}")
    usage = data.get("usage") or {}
    total = usage.get("total_tokens") or sum(
        v for v in usage.values() if isinstance(v, (int, float)))
    record_usage("antigravity", total)
    return str(data.get("response", "")).strip()


def copy_image_to_clipboard(png_bytes):
    """Put the screenshot on the clipboard for Ctrl+V in Antigravity."""
    if sys.platform.startswith("linux"):
        import shutil
        import subprocess
        # Wayland: wl-copy; X11: xclip. Install with your package manager.
        if shutil.which("wl-copy"):
            subprocess.run(["wl-copy", "--type", "image/png"], input=png_bytes, check=True)
            return
        if shutil.which("xclip"):
            subprocess.run(["xclip", "-selection", "clipboard", "-t", "image/png"],
                           input=png_bytes, check=True)
            return
        raise RuntimeError("Install wl-clipboard (Wayland) or xclip (X11) for clipboard mode.")
    if sys.platform != "win32":
        raise RuntimeError("Clipboard mode supports Windows and Linux in this script.")
    import win32clipboard
    from PIL import Image

    img = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="BMP")
    dib = buf.getvalue()[14:]  # strip BMP file header -> CF_DIB data

    win32clipboard.OpenClipboard()
    try:
        win32clipboard.EmptyClipboard()
        win32clipboard.SetClipboardData(win32clipboard.CF_DIB, dib)
    finally:
        win32clipboard.CloseClipboard()


def process_capture(p1, p2):
    """Alt-Alt only SAVES the capture to the batch; L sends everything."""
    x, y = p2
    try:
        png = capture_region(p1, p2)
        if state.get("mode", MODE) in ("gemini", "openai", "claude", "antigravity"):
            if len(state["batch"]) >= MAX_BATCH_IMAGES:
                ui_queue.put((
                    "show", x, y,
                    "Full. L sends, Esc clears.",
                    3,
                ))
                return
            state["batch"].append(png)
            n = len(state["batch"])
            ui_queue.put((
                "show", x, y,
                f"Saved {n}",
                2,
            ))
        else:
            copy_image_to_clipboard(png)
            ui_queue.put((
                "show", x, y,
                "Screenshot copied.\n"
                "Click the Antigravity agent chat, press Ctrl+V, then ask:\n"
                "\"Answer the question in this image, short answer first.\"",
                20,
            ))
    except Exception:  # capture failed: short toast only
        ui_queue.put(("show", x, y, "Not saved", 2))
    finally:
        state["busy"] = False


SUP=str.maketrans("0123456789+-=()n","⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿ")
SUB=str.maketrans("0123456789+-=()aehijklmnoprstuvx","₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ")
SYM={r"\times":"×",r"\div":"÷",r"\pm":"±",r"\mp":"∓",r"\le":"≤",r"\leq":"≤",r"\ge":"≥",r"\geq":"≥",r"\neq":"≠",r"\ne":"≠",r"\approx":"≈",r"\pi":"π",r"\infty":"∞",r"\rightarrow":"→",r"\leftarrow":"←",r"\Rightarrow":"⇒",r"\Leftrightarrow":"⇔",r"\cdot":"·",r"\alpha":"α",r"\beta":"β",r"\gamma":"γ",r"\delta":"δ",r"\epsilon":"ε",r"\theta":"θ",r"\lambda":"λ",r"\mu":"μ",r"\sigma":"σ",r"\phi":"φ",r"\omega":"ω",r"\Delta":"Δ",r"\Omega":"Ω",r"\sum":"∑",r"\prod":"∏",r"\int":"∫",r"\in":"∈",r"\notin":"∉",r"\subset":"⊂",r"\subseteq":"⊆",r"\cup":"∪",r"\cap":"∩",r"\emptyset":"∅",r"\forall":"∀",r"\exists":"∃",r"\perp":"⊥",r"\parallel":"∥",r"\angle":"∠",r"\triangle":"△",r"\cong":"≅",r"\sim":"∼",r"\propto":"∝",r"\circ":"°",r"\degree":"°",r"\ldots":"…",r"\cdots":"⋯",r"\pm":"±"}
KEEP={"sin","cos","tan","cot","sec","csc","log","ln","lim","max","min","exp","det","gcd","mod"}
def clean_math(text):
    if not text: return text
    # innermost-first so nested \frac{\sqrt{2}}{2} works
    for _ in range(8):
        new=re.sub(r"\\d?frac\{([^{}]+)\}\{([^{}]+)\}",r"(\1)/(\2)",text)
        new=re.sub(r"\\sqrt\[([^{}]+)\]\{([^{}]+)\}",r"\1√(\2)",new)
        new=re.sub(r"\\sqrt\{([^{}]+)\}",r"√(\1)",new)
        new=re.sub(r"\\(?:text|mathrm|mathbf|mathit|operatorname)\{([^{}]+)\}",r"\1",new)
        if new==text: break
        text=new
    text=re.sub(r"\\(?:left|right)\s*","",text)
    for k in sorted(SYM,key=len,reverse=True):
        text=re.sub(re.escape(k)+r"(?![a-zA-Z])",SYM[k],text)
    for name in KEEP:
        text=re.sub(r"\\"+name+r"(?![a-zA-Z])",name,text)
    text=re.sub(r"\^\{([^{}]+)\}",lambda m:"^"+m.group(1) if any(c not in "0123456789+-=()n" for c in m.group(1)) else m.group(1).translate(SUP),text)
    text=re.sub(r"\^([0-9+\-n])",lambda m:m.group(1).translate(SUP),text)
    text=re.sub(r"_\{([^{}]+)\}",lambda m:"_"+m.group(1) if any(c not in "0123456789+-=()aehijklmnoprstuvx" for c in m.group(1)) else m.group(1).translate(SUB),text)
    text=re.sub(r"_([0-9])",lambda m:m.group(1).translate(SUB),text)
    # strip only paired math delimiters, keep $HOME / prices and code braces
    text=re.sub(r"\$\$(.+?)\$\$",r"\1",text,flags=re.S)
    text=re.sub(r"\$([^$\n]+)\$",r"\1",text)
    text=text.replace("^°","°")
    text=re.sub(r"\\[,;:! ]"," ",text)
    return text.strip()


def process_send_batch():
    """L: send every saved image in ONE Gemini request, answer below cursor."""
    x, y = cursor_pos()
    images = list(state["batch"])
    started = time.time()
    print(f"Sending {len(images)} image(s) via {state.get('mode', MODE)}...", flush=True)
    try:
        ui_queue.put(("hide",))  # no Thinking box: overlay appears only with the answer
        answer = clean_math(ask_ai(images))
        print(f"Answer in {time.time() - started:.1f}s", flush=True)
        ui_queue.put(("refresh_status",))  # panel usage updates live
        state["batch"] = []  # clear only after a successful answer
        if answer:
            hist = state.setdefault("history", [])
            hist.append(answer)
            del hist[:-20]  # keep last 20 answers
            state["history_idx"] = len(hist)
            try:
                with (BASE_DIR / "answers-history.txt").open("a", encoding="utf-8") as fh:
                    fh.write(time.strftime("[%Y-%m-%d %H:%M:%S] ") + answer.replace("\n", " / ") + "\n")
            except Exception:
                pass
        ui_queue.put(("show", x, y, answer or "(empty answer)", OVERLAY_SECONDS))
    except Exception as exc:  # keep the batch so L can retry
        print(f"Send failed after {time.time() - started:.1f}s: {exc}", flush=True)
        ui_queue.put((
            "show", x, y,
            f"Error: {exc}\nKept {len(images)} image(s): L retries, Esc clears.",
            20,
        ))
    finally:
        state["busy"] = False


def trigger_send():
    """Send the saved batch (L key or the panel's Send button)."""
    if state["busy"] or not state["batch"]:
        return
    state["busy"] = True
    threading.Thread(target=process_send_batch, daemon=True).start()


# ---------------------------------------------------------------- hotkeys
def start_listener():
    from pynput import keyboard

    alt_down_at = [None]
    alt_combo = [False]  # another key was pressed while Alt was held

    def _on_press(key):
        if key in (keyboard.Key.alt_l, keyboard.Key.alt_r, keyboard.Key.alt):
            if alt_down_at[0] is None:
                alt_down_at[0] = time.time()
                alt_combo[0] = False
            return
        if alt_down_at[0] is not None:
            alt_combo[0] = True  # e.g. Alt+Tab -> not a tap

        char = getattr(key, "char", None)
        if char == "P" and alt_down_at[0] is None:  # Shift+P only; plain p types normally
            state["paused"] = not state["paused"]
            x, y = cursor_pos()
            ui_queue.put(("refresh_status",))  # panel updates live, no reopen
            ui_queue.put(("show", x, y,
                          "Paused" if state["paused"] else "Running",
                          2))
        elif char == "9" and alt_down_at[0] is None:
            state["answer_mode"] = ("long" if state.get("answer_mode") == "short"
                                    else "short")
            ui_queue.put(("refresh_status",))
            x, y = cursor_pos()
            ui_queue.put(("show", x, y,
                          "Answer: Long (deep)" if state["answer_mode"] == "long"
                          else "Answer: Short", 2))
        elif char == "0" and alt_down_at[0] is None:
            state["size"] = (state.get("size", 0) + 1) % len(SIZES)
            ui_queue.put(("resize",))
            x, y = cursor_pos()
            ui_queue.put(("show", x, y,
                          f"Size: {SIZES[state['size']]['name']}", 2))
        elif char == "?" and alt_down_at[0] is None:
            ui_queue.put(("toggle_help",))  # Shift+/ shows/hides the panel directly
        elif key == keyboard.Key.f10:
            ui_queue.put(("quit",))
        elif state["paused"]:
            return  # paused: Alt/L/M/G/Esc do nothing until Shift+P resumes
        elif char in ("g", "G") and alt_down_at[0] is None:
            cycle = ["gemini", "openai", "antigravity", "server"]
            current = state["mode"] if state["mode"] in cycle else "gemini"
            state["mode"] = cycle[(cycle.index(current) + 1) % len(cycle)]
            labels = {"gemini": "Gemini (fast)", "openai": "OpenAI",
                      "antigravity": "Antigravity", "server": "Server (license)"}
            x, y = cursor_pos()
            ui_queue.put(("refresh_status",))  # panel updates live, no reopen
            ui_queue.put(("show", x, y, labels[state["mode"]], 2))
        elif char in ("m", "M") and alt_down_at[0] is None:
            ui_queue.put(("close_all",))  # M closes answer box AND help panel
        elif key == keyboard.Key.esc:
            state["point1"] = None
            ui_queue.put(("dot_hide",))
            if not state["busy"]:
                state["batch"] = []  # Esc clears unsent captures
            ui_queue.put(("hide",))
        elif char == "H" and alt_down_at[0] is None:
            ui_queue.put(("history_list",))  # Shift+H: pick from recent answers
        elif char == "h" and alt_down_at[0] is None:
            hist = state.get("history") or []
            if hist:
                idx = state.get("history_idx", len(hist)) - 1
                if idx < 0:
                    idx = len(hist) - 1
                state["history_idx"] = idx
                x, y = cursor_pos()
                ui_queue.put(("show", x, y,
                              f"({idx + 1}/{len(hist)}) " + hist[idx],
                              OVERLAY_SECONDS))
        elif char in ("l", "L") and alt_down_at[0] is None:
            trigger_send()  # typing l with nothing saved: trigger_send does nothing

    def _on_release(key):
        if key not in (keyboard.Key.alt_l, keyboard.Key.alt_r, keyboard.Key.alt):
            return
        started, combo = alt_down_at[0], alt_combo[0]
        alt_down_at[0] = None
        if started is None or combo or time.time() - started > 0.6:
            return  # held too long or used as a modifier: ignore

        if state["busy"] or state["paused"]:
            return
        pos = cursor_pos()
        if state["point1"] is None:
            state["point1"] = pos
            ui_queue.put(("dot", pos[0], pos[1]))  # red dot marks corner 1
        else:
            p1, state["point1"] = state["point1"], None
            ui_queue.put(("dot_hide",))
            state["busy"] = True
            threading.Thread(target=process_capture, args=(p1, pos), daemon=True).start()

    def on_press(key):
        try:
            _on_press(key)
        except Exception:
            _log_error("hotkey press")

    def on_release(key):
        try:
            _on_release(key)
        except Exception:
            _log_error("hotkey release")

    listener = keyboard.Listener(on_press=on_press, on_release=on_release)
    listener.daemon = True
    listener.start()
    return listener


# ---------------------------------------------------------------- overlay
class Overlay:
    """Small always-on-top answer box that follows the cursor while visible."""

    def __init__(self, root):
        self.root = root
        self.win = tk.Toplevel(root)
        self.win.overrideredirect(True)          # no title bar
        self.win.attributes("-topmost", True)
        self.win.configure(bg="#1e1e2e")
        self.label = tk.Label(
            self.win, text="", justify="left", anchor="nw",
            wraplength=380, padx=12, pady=10,
            bg="#1e1e2e", fg="#f5f5f5", font=("Segoe UI", 11),
        )
        self.label.pack()
        self.label.bind("<Button-1>", lambda _e: self.hide())
        self.win.withdraw()
        # Small red dot marking corner 1 after the first Alt tap.
        self.dot = tk.Toplevel(root)
        self.dot.overrideredirect(True)
        self.dot.attributes("-topmost", True)
        canvas = tk.Canvas(self.dot, width=14, height=14,
                           highlightthickness=0, bg="#ff3355")
        canvas.pack()
        canvas.create_oval(1, 1, 13, 13, fill="#ff3355", outline="white", width=2)
        self.dot.withdraw()
        self._after_id = None
        self.visible = False
        self._follow_cursor()

    def _place(self, cursor_x, cursor_y):
        self.win.update_idletasks()
        w, h = self.win.winfo_reqwidth(), self.win.winfo_reqheight()
        sw, sh = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        x = cursor_x - w // 2                   # centered below the cursor
        y = cursor_y + 24
        x = max(0, min(x, sw - w))              # keep fully on screen
        if y + h > sh:
            y = max(0, cursor_y - h - 24)       # flip above near bottom edge
        self.win.geometry(f"+{x}+{y}")

    def _follow_cursor(self):
        if self.visible:
            x, y = cursor_pos()
            self._place(x, y)
        self.root.after(30, self._follow_cursor)

    def show(self, cursor_x, cursor_y, text, seconds):
        self.label.config(text=text)
        self.visible = True
        self.win.deiconify()
        self._place(cursor_x, cursor_y)
        self.win.lift()
        if self._after_id:
            self.root.after_cancel(self._after_id)
            self._after_id = None
        if seconds:
            self._after_id = self.root.after(seconds * 1000, self.hide)

    def set_size(self, size):
        self.label.config(font=("Segoe UI", size["answer"]),
                          padx=size["pad"], pady=max(2, size["pad"] - 2),
                          wraplength=size["wrap"])

    def hide(self):
        self.visible = False
        self.win.withdraw()

    def show_dot(self, x, y):
        self.dot.geometry(f"14x14+{x - 7}+{y - 7}")
        self.dot.deiconify()
        self.dot.lift()

    def hide_dot(self):
        self.dot.withdraw()



class HelpButton:
    """Help panel at the bottom-right corner, toggled directly by Shift+/.

    Panel shows: Alt-Alt capture/save, L send, M close answer,
    Esc clear saved images, F10 quit, Shift+/ hide panel — plus
    clickable Send/Close/Quit buttons. No ? button to click first.
    """

    HELP_TEXT = (
        "Alt x2 Capture    L Send\n"
        "M Close           Esc Clear\n"
        "Shift+/ Panel     Shift+P Pause\n"
        "G Switch  9 Short/Long  0 Size"
    )

    def __init__(self, root, overlay):
        self.root = root
        self.overlay = overlay
        self.panel = tk.Toplevel(root)
        self.panel.overrideredirect(True)
        self.panel.attributes("-topmost", True)
        self.panel.configure(bg="#1e1e2e")
        self.help_label = tk.Label(
            self.panel, text=self.HELP_TEXT, justify="left", anchor="nw",
            padx=10, pady=7, bg="#1e1e2e", fg="#f5f5f5",
            font=("Consolas", 8),
        )
        self.help_label.pack()
        self.status = tk.Label(
            self.panel, text="", justify="left", anchor="nw",
            padx=10, pady=0, bg="#1e1e2e", fg="#a6e3a1",
            font=("Segoe UI", 9, "bold"), wraplength=300,
        )
        self.status.pack(anchor="w", pady=(0, 6))
        self.buttons = []
        row = tk.Frame(self.panel, bg="#1e1e2e")
        row.pack(padx=7, pady=(0, 7))
        for label, cmd in (
            ("Send", self._send),
            ("Close", lambda: (self.overlay.hide(), self.toggle_panel(force_close=True))),
            ("Quit", self.root.destroy),
        ):
            button = tk.Button(
                row, text=label, command=cmd, cursor="hand2",
                bg="#313244", fg="#f5f5f5", activebackground="#45475a",
                activeforeground="#ffffff", relief="flat",
                font=("Segoe UI", 8), padx=5, pady=1,
            )
            button.pack(side="left", padx=2)
            self.buttons.append(button)
        self.panel.withdraw()  # hidden until Shift+/ is pressed
        self.panel_open = False

    def set_size(self, size):
        self.help_label.config(font=("Consolas", size["panel"]),
                               padx=size["pad"] + 2, pady=size["pad"])
        self.status.config(font=("Segoe UI", size["panel"], "bold"),
                           padx=size["pad"] + 2, wraplength=size["wrap"])
        for button in self.buttons:
            button.config(font=("Segoe UI", size["panel"]),
                          padx=size["pad"], pady=max(1, size["pad"] // 3))
        if self.panel_open:
            self._place_panel()

    def toggle_visibility(self):
        """Shift+/: show the panel at the bottom-right, or hide it."""
        self.toggle_panel()

    def _send(self):
        self.toggle_panel(force_close=True)
        trigger_send()

    def _status_text(self):
        mode = state.get("mode", MODE)
        if mode == "antigravity":
            slug = os.environ.get("ANTIGRAVITY_MODEL", "").strip()
            name = f"Antigravity ({slug})" if slug else "Antigravity (default)"
        elif mode == "openai":
            name = f"OpenAI ({OPENAI_MODEL})"
        elif mode == "claude":
            name = f"Claude ({CLAUDE_MODEL})"
        elif mode == "server":
            name = "Server (license key)"
        else:
            name = "Gemini Flash-Lite (fast)"
        text = f"Using: {name}  \u2022  {state.get('answer_mode', 'short').title()} answer"
        if state.get("paused"):
            text += "  •  Paused"
        return text + "\n" + usage_line(mode)

    def _place_panel(self):
        self.panel.update_idletasks()
        pw, ph = self.panel.winfo_reqwidth(), self.panel.winfo_reqheight()
        sw, sh = self.panel.winfo_screenwidth(), self.panel.winfo_screenheight()
        x = max(0, sw - pw - 16)          # bottom-right corner
        y = max(0, sh - ph - 56)          # above the taskbar
        self.panel.geometry(f"+{x}+{y}")

    def refresh_status(self):
        """G/P while the panel is open: update the Using line immediately,
        without closing and reopening the panel."""
        self.status.configure(text=self._status_text())
        if self.panel_open:
            self._place_panel()  # width may change with the model name
            self.panel.lift()

    def toggle_panel(self, force_close=False):
        if self.panel_open or force_close:
            self.panel.withdraw()
            self.panel_open = False
            return
        self.status.configure(text=self._status_text())
        self.panel.deiconify()
        self._place_panel()
        self.panel.lift()
        self.panel_open = True

def main():
    print(f"Alt Snap Answer running in '{MODE}' mode.")
    print("Alt-Alt saves a capture to the batch (repeat for more). L sends all saved images to the AI. Answer follows the mouse; M closes it, Esc clears, F10 quits.")
    if MODE == "gemini" and not GEMINI_API_KEY:
        print("WARNING: no GEMINI_API_KEY in .env yet.")
    if MODE == "openai" and not OPENAI_API_KEY:
        print("WARNING: no OPENAI_API_KEY in .env yet.")
    if MODE == "claude" and not ANTHROPIC_API_KEY:
        print("WARNING: no ANTHROPIC_API_KEY in .env yet.")
        print("Free key: https://aistudio.google.com/apikey")
        print("Rename .env.example to .env, paste the key, restart.")

    root = tk.Tk()
    root.withdraw()
    overlay = Overlay(root)
    help_button = HelpButton(root, overlay)  # Shift+/ toggles the panel
    overlay.set_size(SIZES[state.get("size", 0)])  # start Small
    help_button.set_size(SIZES[state.get("size", 0)])
    start_listener()


    def show_history_picker():
        hist = state.get("history") or []
        win = tk.Toplevel(root)
        win.title("Recent answers — click to view")
        win.attributes("-topmost", True)
        if not hist:
            tk.Label(win, text="No answers yet.", font=("Segoe UI", 11)).pack(padx=20, pady=16)
        for i in range(len(hist) - 1, -1, -1):
            preview = hist[i].replace("\n", " / ")
            if len(preview) > 70:
                preview = preview[:70] + "…"
            def pick(idx=i):
                state["history_idx"] = idx
                x, y = cursor_pos()
                overlay.show(x, y, f"({idx + 1}/{len(hist)}) " + hist[idx], OVERLAY_SECONDS)
                win.destroy()
            tk.Button(win, text=f"{i + 1}. {preview}", font=("Segoe UI", 10),
                      anchor="w", width=72, command=pick).pack(fill="x", padx=8, pady=2)
        win.update_idletasks()
        x = (win.winfo_screenwidth() - win.winfo_reqwidth()) // 2
        y = (win.winfo_screenheight() - win.winfo_reqheight()) // 2
        win.geometry(f"+{x}+{y}")

    def poll():
        try:
            while True:
                msg = ui_queue.get_nowait()
                if msg[0] == "show":
                    overlay.show(msg[1], msg[2], msg[3], msg[4])
                elif msg[0] == "history_list":
                    show_history_picker()
                elif msg[0] == "toggle_help":
                    help_button.toggle_visibility()
                elif msg[0] == "resize":
                    overlay.set_size(SIZES[state.get("size", 0)])
                    help_button.set_size(SIZES[state.get("size", 0)])
                elif msg[0] == "refresh_status":
                    help_button.refresh_status()
                elif msg[0] == "close_all":
                    overlay.hide()
                    help_button.toggle_panel(force_close=True)
                elif msg[0] == "dot":
                    overlay.show_dot(msg[1], msg[2])
                elif msg[0] == "dot_hide":
                    overlay.hide_dot()
                elif msg[0] == "hide":
                    overlay.hide()
                elif msg[0] == "quit":
                    root.destroy()
                    return
        except queue.Empty:
            pass
        except Exception:
            _log_error("ui poll")
        root.after(50, poll)

    poll()
    root.mainloop()


if __name__ == "__main__":
    main()
