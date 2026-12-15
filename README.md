# Alt Snap Answer

Tap **Alt** at one corner → move cursor → tap **Alt** at the opposite
corner → that screenshot is **saved to a batch**. Repeat Alt–Alt to save
image 2, 3, … then press **L** to send **all saved images together**
to the AI in one request → mini answer pops up directly below your cursor.
**No tab switching** — you stay in the app you are already looking at.

## Why two modes?

Antigravity has no public API, so a Python script cannot send it a
picture and read its answer back into an overlay.

- **Gemini mode (default, no tab switching):** the screenshot goes to
  the Gemini API in the background (same Google model family
  Antigravity uses) and the answer appears below your cursor.
- **Antigravity mode (optional, manual):** only if you change MODE in
  the script. Copies the screenshot for Ctrl+V in Antigravity.

## Setup (Windows)

1. Install Python 3 from python.org (tick "Add python.exe to PATH").
2. For the overlay answer: get a free Gemini API key at
   https://aistudio.google.com/apikey , copy `.env.example` to `.env`,
   and paste the key in. This one-time setup is what makes the
   no-tab-switching overlay work.
3. Double-click `run.bat`. First run installs the libraries.
4. To run with no terminal window at all, double-click `run-hidden.bat` instead (uses `pythonw`). Quit with F10; if it ever gets stuck, end `pythonw.exe` in Task Manager. Use `run.bat` when you want to see logs/errors.
4. Keep that console window open while you use it.

## Answer format

Answers stay very short (max 40 words, max 2 lines). For multiple-choice
questions, line 1 is only the correct choice identifiers — labels as shown
(A/B/C/D or 1/2/3), or `Option 2, 4, 6, 7` when the choices have no labels
(checkboxes/radio buttons, numbered top to bottom). Line 2 adds just a few
keywords (max 8 words), never the full option text.

## Choose the answering AI: Gemini, Claude, or Antigravity

Set `AI_MODE` in `.env`:

- `AI_MODE=gemini` (default): Gemini API, free-tier key from
  https://aistudio.google.com/apikey in `GEMINI_API_KEY`.
- `AI_MODE=claude`: Claude API. Put `ANTHROPIC_API_KEY=...` in `.env`
  (key from https://console.anthropic.com) and optionally
  `CLAUDE_MODEL=claude-sonnet-4-5`. Claude API billing is separate from
  a Claude chat subscription; there is no free tier like Gemini's.
- `AI_MODE=antigravity`: automatic Antigravity mode. Alt-Alt saves
  images, L sends them to the official Antigravity CLI (`agy`) in
  headless mode, and the answer appears below your cursor — no manual
  paste, no tab switching. One-time setup: install the Antigravity CLI
  from https://antigravity.google, run `agy` once in a terminal and sign
  in with your Google account. Optionally set `ANTIGRAVITY_MODEL` in
  `.env` to a slug from `agy models` (for example
  `gemini-4-neon-medium`). Each call is a full agent run, so it is slower
  and uses more quota than the Gemini API mode.
- `AI_MODE=antigravity-manual`: Alt-Alt copies the screenshot to the
  clipboard; you paste it into the Antigravity agent chat yourself.

Your `.env` with real keys stays on your machine only: `.gitignore`
blocks it from GitHub. Only the empty `.env.example` template is shared.

## Linux

```bash
git clone https://github.com/hovthanh20052008-spec/alt-snap-answer.git
cd alt-snap-answer
cp .env.example .env   # then paste your API key into .env
./run.sh
```

`run.sh` creates `.venv`, installs `requirements.txt`, and starts the app.
You also need Tkinter (`sudo apt install python3-tk` on Debian/Ubuntu).
For Antigravity clipboard mode install `xclip` (X11) or `wl-clipboard`
(Wayland).

**X11 vs Wayland:** global Alt/L/M hotkeys, screenshots, and cursor
tracking work on X11. Wayland compositors usually block global hotkeys
and screen capture for ordinary apps, so on Wayland the hotkeys may not
fire; log into an X11 session if Alt-Alt does nothing.

## Controls

| Action | What happens |
|---|---|
| Tap Alt alone | Save Point 1 (toast appears at cursor) |
| Move + tap Alt alone | Save Point 2 and save the capture to the batch (repeat for more images, max 10) |
| L | Send ALL saved images to the AI in one request |
| Move mouse | Answer box follows the cursor while visible |
| M | Close answer box immediately |
| Esc | Cancel Point 1 / clear saved batch / close answer box |
| Click answer box | Close it |
| P | Pause / resume all hotkeys (except P, Shift+/, F10) |
| G | Switch AI live: Gemini (fast) <-> Antigravity (agy) |
| F10 | Quit |
| Shift+/ | Show/hide the help panel directly at the bottom-right corner (hidden by default): key symbols (Alt–Alt / L / M / Esc / F10) plus clickable Send / Close / Quit buttons |

"Tap Alt alone" means press and release Alt by itself, quickly.
Alt+Tab and other combos do **not** trigger it.

## Test it in 1 minute

Open any question, code error, or text on screen. Tap Alt at its
top-left corner, move to its bottom-right corner, tap Alt again — toast
says "Saved 1". Capture a second region the same way ("Saved 2"), then press **L**. Nothing shows while it thinks; then one mini answer below your cursor using both images, without
leaving the screen you are on. On error the batch is kept: L retries,
Esc clears it.

## Troubleshooting

- **Nothing happens on Alt tap:** some apps swallow Alt, or the app you
  are over runs as admin — run `run.bat` as administrator too. Also make
  sure you release Alt quickly and press no other key with it.
- **Wrong region captured:** display scaling. The script sets DPI
  awareness; if it is still off, set Windows display scale to 100% and
  test again.
- **"Gemini API error 400/403":** the key in `.env` is wrong or the file
  is still named `.env.example`. It must be exactly `.env`.
- **Answer box off-screen:** it flips near edges automatically; if your
  second monitor is involved, capture on the main display first.

## Want Antigravity to build / extend it?

`ANTIGRAVITY_PROMPT.txt` is a ready-to-paste prompt describing this
exact app. Paste it into Antigravity's agent chat in an empty folder.
