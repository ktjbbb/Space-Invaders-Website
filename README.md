<img width="960" height="540" alt="Space Invaders" src="https://github.com/user-attachments/assets/fdb8c4b2-d2b6-4b92-8983-d37c38706129" />

# Space Invaders

Space Invaders is a browser-ready arcade shooter built with **Python**, **Pygame**, and **Pygbag**, wrapped in a custom **HTML/CSS/JS** site designed for hosting on GitHub Pages with leaderboard support.

## Inspiration

Classic arcade games like Space Invaders are timeless because they are easy to play. I originally wanted to simply build the game, but kept adding many additions to the game before deciding to create a website to host it! I created it using pygame and was able to learn lots about game development.

## What It Does

- Runs a full 12-wave arcade campaign leading up to a multi-phase **Level 13** boss encounter:
  - **Emerald Vanguard** — Directional cannon attacks, edge sweeps, and phase-based enemy spawns.
  - **Crimson Blaster** — Faster, heavier dual-cannon volleys with tighter firing rhythms.
- Features **8 power-ups** to mix up gameplay:
  - **Green (Wipe):** Launches homing missiles that clear enemies on screen.
  - **Red (New Life):** Restores a lost life.
  - **Pink (Laser):** Supercharges the player's laser.
  - **Purple (Slowfield):** Slows down enemies.
  - **Silver (Magnetize):** Pulls power-ups directly toward the you.
  - **Navy (Shield):** Protects the ship against incoming bullets.
  - **Yellow (Faster):** Boosts ship speed.
  - **Orange (Split):** Fires three-way spread shots.
- Runs directly in the browser via **Pygbag** (WebAssembly) with `.ogg` audio.
- Connects game-over and victory events to the host webpage via `handleGameOver(score)` for leaderboard tracking, and includes a built-in `mobileControls` bridge for touch-screen play.
- Supports restarts (`ENTER` to restart, `ESC` to quit).

## Tech Stack (Languages, Libraries & Tools)

### Languages
- **Python 3:** The game itself: game loop, waves, bosses, power-ups and async web integration (`main.py`).
- **HTML5:** The host website (`index.html`) and Pygbag-generated game frame (`game/index.html`).
- **CSS3:** The fancy lookingness (`style.css`).
- **JavaScript (ES6+):** Leaderboard(`handleGameOver`) and UI logic (`script.js`).

### Python Libraries & Frameworks
- **Pygame:** 2D rendering, sprite groups, mask/rect collisions, font rendering, keyboard input, and `.ogg` audio playback.
- **Pygbag:** Compiles and packages the Pygame project into WebAssembly (`game_src.apk` / `game_src.tar.gz`) to run natively inside modern browsers (this was what i would say is the most important for the host website).
- **Python Standard Library:**
  - `asyncio` — Non-blocking frame loops required for Pygbag/Emscripten web execution.
  - `math` — Vector math, homing missile movement, and swept-segment collision checks.
  - `random` (`choice`, `randint`, `randrange`) — Wave spawning, enemy fire timing, and power-up drop chances.
  - `sys` — Platform detection (`sys.platform == "emscripten"`) for web-specific hooks.

### Assets & Hosting
- **Audio:** Retro shoot sound (`alienshoot1.ogg`) and background music (`dream-protocol-space-invaders-classic-arcade-game-116826.ogg`) with cooldown throttling.
- **Sprites & Backgrounds:** Custom/credited pixel art for players, Green/Yellow/Red enemies, starfield background, and 4-direction boss sprites for *Emerald Vanguard* and *Crimson Blaster*.
- **GitHub Pages (with `.nojekyll`):** Static hosting for the wrapper site and Pygbag WebAssembly build.

## How It Was Built

1. **Game Engine (`main.py`):** Built with Pygame sprite groups (`Player`, `Enemy`, `Bullet`, `PowerUp`, `Heart`, `Progress_Bar`), originally just a simple game.
2. **Power-Ups:** Created a sprite group that allows a function to trigger, allowing me to quickly scale into creating power-ups.
3. **Bosses (`Boss`):** Spent an entire evening or so maping out the movements of the boss, hopefully will add even more!
4. **Web Hosting:** Used pygbag and supabase to host a website so many people can play it!

## Project Structure

```text
Space Invaders Site/
├── .nojekyll
├── LICENSE
├── index.html
├── style.css
├── script.js
├── game/
│   ├── favicon.png
│   ├── game_src.apk
│   ├── game_src.tar.gz
│   └── index.html
└── game_src/
    ├── main.py
    ├── alienshoot1.ogg
    ├── dream-protocol-space-invaders-classic-arcade-game-116826.ogg
    ├── Images/
    │   ├── player.png / player_1.png / player_flash.png
    │   ├── green.png / yellow.png / red.png
    │   ├── stars.png / back.png
    │   ├── Emerald Vanguard/
    │   └── Crimson Blaster/
    └── build/
```

## Art Credits

- [Assets for a Space Invader-like Game — OpenGameArt](https://opengameart.org/content/assets-for-a-space-invader-like-game)
- [Space Background 1 — OpenGameArt](https://opengameart.org/content/space-background-1)
