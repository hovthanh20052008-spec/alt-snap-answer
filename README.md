# Alt Snap Answer

Capture any region of your screen and get a short AI answer **right below
your cursor** — no tab switching, no pasting images into a chat.

Tap **Alt** at one corner (a red dot marks it) → move the cursor → tap
**Alt** at the opposite corner → the capture is saved to a batch
("Saved 1"). Repeat Alt–Alt to save more images (up to 10), then press
**L** to send **all saved images together** in one AI request. Nothing
shows while the AI thinks; the answer appears below your cursor and
follows the mouse until you close it with **M**.

## Quick start (Windows)

1. Install Python 3 from https://www.python.org (tick
   "Add python.exe to PATH"). The `py` launcher is used automatically
   when available, so the Microsoft Store `python` alias is not a problem.
2. Get a free Gemini API key at https://aistudio.google.com/apikey
3. Copy `.env.example` to `.env` and paste your key:

   ```ini
   AI_MODE=gemini
   GEMINI_API_KEY=your_key_here
   ```

4. Double-click **`run-hidden.bat`** to run with no terminal window
   (recommended), or **`run.bat`** to run with a console for logs/errors.
   The first `run.bat` run installs the libraries from
   `requirements.txt`.
5. Quit anytime with **F10**. If it ever gets stuck, end `pythonw.exe`
   in Task Manager. Do not run both launchers at the same time.

Your real `.env` stays on your machine only: `.gitignore` blocks it from
GitHub. Only the empty `.env.example` template is shared. Never commit,
screenshot, or share your API key.

## Controls

| Key | What happens |
|---|---|
| Tap Alt alone | Mark corner 1 — a red dot stays at that spot |
| Move + tap Alt alone | Mark corner 2 and save the capture to the batch ("Saved 1", "Saved 2", … max 10) |
| **L** | Send ALL saved images to the AI in one request; answer appears below the cursor |
| **M** | Close the answer box **and** the help panel immediately |
| **Esc** | Cancel corner 1 / clear the saved batch / close the answer box |
| **Shift+P** | Pause / resume all hotkeys (except Shift+P, Shift+/, F10) — shows "Paused" / "Running"; plain `p` types normally |
| **G** | Switch AI live, cycling Gemini -> OpenAI -> Antigravity — shows which one you switched to |
| **Shift+/** | Show/hide the help panel at the compact panel in the bottom-right corner; the bottom line shows the current model, e.g. `Using: Gemini Flash-Lite (fast)`, and updates live when you press **G** or **Shift+P** — no need to close and reopen the panel. A second line shows today's API usage: requests and tokens used, plus estimated requests left today for Gemini's free tier. For OpenAI, set `OPENAI_CREDIT_USD` in `.env` to your monthly API credit and the panel estimates the balance and requests left; Antigravity shows today's requests/tokens (set `ANTIGRAVITY_WEEKLY_REQUESTS` for an estimated remainder, real quota % lives in `agy`) |
| **9** | Toggle answer length: Short (max 40 words / Option labels) <-> Long (full deep explanation) |
| **0** | Cycle panel + answer box size: Small (tight) -> Medium -> Large |
| **F10** | Quit |
| Click answer box | Close it |

"Tap Alt alone" means press and release Alt by itself, quickly.
Alt+Tab and other Alt combos do **not** trigger a capture.

All hotkeys are global: typing `l`, `m`, `g`, or `?` in another app
also triggers them while Alt Snap Answer is running (plain `p` is safe —
pause is **Shift+P**). Press **Shift+P** to pause
when you need to type normally, and **Shift+P** again to resume.

On error the batch is kept, so **L** retries and **Esc** clears it.
Captures are also saved as PNG files in the `captures/` folder.

## Answer format (math uses plain Unicode symbols like × ÷ √ π ≤, never LaTeX) and language

Answers stay very short: max 40 words, max 2 lines, no intro and no
restating the question.

- Multiple choice: line 1 is only the correct choice identifiers —
  labels as shown (A/B/C/D or 1/2/3), or `Option 2, 4, 6, 7` when the
  choices have no labels (checkboxes/radio buttons, numbered top to
  bottom). Line 2 adds just a few keywords (max 8 words), never the full
  option text.
- Language follows the question: Vietnamese question → Vietnamese answer
  with full diacritics; English question → English answer; any other
  language, code, or unclear text → English answer.
- The app interface (panel, toasts, status) is in English.

## Choose the answering AI

Set `AI_MODE` in `.env`, or press **G** while running to switch between
Gemini, OpenAI, Antigravity and Server (license) without restarting.

- **`AI_MODE=gemini`** (default, fastest): Gemini API with your free-tier
  key in `GEMINI_API_KEY`. Primary model `gemini-3.5-flash-lite`, with
  `gemini-4-hydrogen` as automatic fallback on errors/overload.
  Typically answers in a few seconds. If a model gives no answer within 25 seconds, the app automatically switches to the fallback model (Antigravity mode likewise falls back to Gemini after 25 seconds).
- **`AI_MODE=antigravity`**: sends the batch to the official Antigravity
  CLI (`agy`) in headless mode and shows the answer below your cursor —
  no manual paste, no API key needed. One-time setup: install the
  Antigravity CLI from https://antigravity.google, run `agy` once in a
  terminal, and sign in with your Google account. Optionally set
  `ANTIGRAVITY_MODEL` in `.env` to an exact slug from `agy models`, for
  example:

  ```ini
  AI_MODE=antigravity
  ANTIGRAVITY_MODEL=gemini-4-hydrogen-medium
  ```

  Each call is a full agent run, so it is slower (around 10 seconds) and
  uses more Antigravity quota than Gemini mode. Press **G** to jump back
  to Gemini when Antigravity feels slow.
- **`AI_MODE=server`** (customer/license mode): no API key on this machine.
  The app sends the images plus your license key to a quota server, which
  holds the real Gemini/OpenAI keys, deducts credits (Short 1/image,
  Long 5/image, daily max per plan) and hard-stops when quota runs out.
  Set in `.env`:

  ```ini
  AI_MODE=server
  LICENSE_KEY=ASN-your-license-key
  QUOTA_SERVER_URL=http://127.0.0.1:8787
  ```

  The Shift+/ panel shows your plan and credits left after each answer.
- **`AI_MODE=openai`**: OpenAI API, called directly like Gemini, so it
  is fast (a few seconds). Put `OPENAI_API_KEY=...` in `.env` (key from
  https://platform.openai.com) and optionally
  `OPENAI_MODEL=gpt-6-luna` (the cheapest current small model; set a
  bigger model for harder questions). There is no free API tier:
  normally you buy prepaid credit (minimum $5), **but ChatGPT Pro
  includes monthly API credits** — claim them and link your Pro
  subscription to your API organization, then the app spends those
  credits instead of a card.
- **`AI_MODE=claude`**: Claude API. Put `ANTHROPIC_API_KEY=...` in `.env`
  (key from https://console.anthropic.com) and optionally
  `CLAUDE_MODEL=claude-sonnet-4-5`. Claude API billing is separate from a
  Claude chat subscription; there is no free tier like Gemini's.
- **`AI_MODE=antigravity-manual`**: Alt–Alt copies the screenshot to the
  clipboard; you paste it into the Antigravity agent chat yourself.

## Test it in 1 minute

1. Run `run-hidden.bat`.
2. Open any question, code error, or text on screen.
3. Tap Alt at its top-left corner — red dot appears. Move to the
   bottom-right corner, tap Alt again — toast says "Saved 1".
4. Optionally capture a second region the same way ("Saved 2").
5. Press **L**. One mini answer appears below your cursor using all
   saved images, without leaving the screen you are on.
6. Press **Shift+/** to see the help panel and the current model,
   **G** to switch AI (the panel's `Using:` line updates live),
   **Shift+P** to pause/resume, and **M** to close the answer and panel.

## Linux

```bash
git clone https://github.com/hovthanh20052008-spec/alt-snap-answer.git
cd alt-snap-answer
cp .env.example .env   # then paste your API key into .env
./run.sh
```

`run.sh` creates `.venv`, installs `requirements.txt`, and starts the
app. You also need Tkinter (`sudo apt install python3-tk` on
Debian/Ubuntu). For Antigravity clipboard mode install `xclip` (X11) or
`wl-clipboard` (Wayland).

**X11 vs Wayland:** global hotkeys, screenshots, and cursor tracking work
on X11. Wayland compositors usually block global hotkeys and screen
capture for ordinary apps, so on Wayland the hotkeys may not fire; log
into an X11 session if Alt–Alt does nothing.

## Troubleshooting

- **"Python was not found; run without arguments to install from the
  Microsoft Store":** the `python` command is hitting the Microsoft Store
  alias. `run.bat` prefers the `py -3` launcher automatically; if you
  still see this, install Python from python.org or disable the alias in
  Settings > Apps > Advanced app settings > App execution aliases.
- **Nothing happens on Alt tap:** some apps swallow Alt, or the app you
  are over runs as admin — run `run.bat` as administrator too. Also make
  sure you release Alt quickly and press no other key with it, and that
  the app is not paused (press **Shift+P**).
- **Typing triggers the app:** hotkeys are global by design. Press **Shift+P**
  to pause while typing, **Shift+P** again to resume.
- **Wrong region captured:** display scaling. The script sets DPI
  awareness; if it is still off, set Windows display scale to 100% and
  test again.
- **"Gemini API error 400/403":** the key in `.env` is wrong, or the file
  is still named `.env.example`. It must be exactly `.env`, with no spaces
  or quotes around the key.
- **Answer is slow / no answer:** each model gets 25 seconds; with no
  answer in 25 seconds the app automatically switches model
  (Flash-Lite -> Hydrogen, Antigravity -> Gemini). Run `run.bat` to see
  `Sending...`, `Answer in X s`, and model-switch lines in the terminal.
  Press **G** to switch to Gemini (fast) yourself, or set a faster
  `ANTIGRAVITY_MODEL` slug such as `gemini-4-hydrogen-low`.
- **App seems dead / hotkeys stop working:** check you did not quit with
  F10 and are not paused (**Shift+P**). Unexpected errors are written to
  `alt-snap-error.log` next to the script instead of crashing silently.
- **Answer box off-screen:** it flips near edges automatically; if your
  second monitor is involved, capture on the main display first.

## Want Antigravity to build / extend it?

`ANTIGRAVITY_PROMPT.txt` is a ready-to-paste prompt describing this exact
app. Paste it into Antigravity's agent chat in an empty folder.
`CODEX_PROMPT.txt` does the same for Codex.
