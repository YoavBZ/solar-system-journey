# Journey Through the Solar System

A cinematic WebGL tour from the cold edge of the solar system down to the Sun — fourteen stops, a generative ambient score, and nothing to install. The site needs no build step. It includes Three.js, its fonts and all artwork locally.

**[▶ Take the journey](https://yoavbz.github.io/solar-system-journey/)**

![Saturn, seen from the journey](screenshot.jpg)

## The route

Deep Space → Neptune → Uranus → Saturn → Jupiter → the Asteroid Belt → Mars → Earth & the Moon → Venus → Mercury → the Sun — then three closing scenes: a size comparison of the planets, an orbit map, and a farewell.

Each stop plays out as a slow camera move with film-style captions. Let it run as a guided tour, or take the controls yourself.

## Features

- **Fully self-hosted.** The tour starts with procedurally painted worlds. Photographic maps load two at a time for the current stop and the next, with resolution matched to the display. Jumping to another stop prioritizes its maps.
- **Generative score.** A four-voice Web Audio drone warms as you fall sunward. A filtered-noise whoosh accompanies flights, and a soft tone marks arrival. The tour can run silently if audio is unavailable. Toggle with the music button or <kbd>m</kbd>.
- **Living scenes.** Storm bands on Jupiter, Saturn's rings and spinning moons, a dense asteroid belt, city lights on Earth's night side, solar prominences, a passing comet — plus a false-color science view of the Sun.
- **A deep sky.** Thousands of layered stars, the Milky Way with its glowing core and dust lanes, colorful galaxies — one seen edge-on, two colliding — and nebulae where stars are born.
- **Field notes.** Open “Did you know?” to read one fact at a time while the tour waits. Field notes are available at every stop except Planet Sizes and Orbit Map.
- **Free-look.** Drag the sky with a mouse or finger to look around. At a stop, the camera waits while you drag. Your view stays where you point it until you travel or recenter. Works at every stop and even mid-flight. And if you spin until the planet slips off-screen, a quiet cue at the frame's edge names it and points the way — tap it (or press <kbd>Esc</kbd>) to glide back.
- **A sky worth turning for.** Moons scattered all around your head at every world, tinted galaxies and painted nebulae off in the dark, star clusters, a breathing variable star, shooting stars for patient watchers, a sungrazer comet at the Sun — all of it nameable with a hover or a tap, and the first held look of a session gets a quiet answer.
- **Made for touch too.** Drag to look, two-finger swipe to travel, tap a world for its name, and a safe-area-aware layout.
- **Accessible by design.** Keyboard controls cover travel, playback and field notes. With `prefers-reduced-motion`, the tour opens paused and uses shorter fades. On supported devices, the screen stays awake during playback until the farewell camera move ends.

## Controls

| Input | Action |
|---|---|
| <kbd>→</kbd> / <kbd>←</kbd> | Travel to the next / previous stop |
| <kbd>Space</kbd> | Pause or resume the tour. Space activates a focused button when navigating by keyboard. |
| <kbd>d</kbd> | Open the field notes (while open, <kbd>→</kbd>/<kbd>←</kbd> browse facts) |
| <kbd>f</kbd> | Cycle travel speed (1× / 2× / 4×) |
| <kbd>m</kbd> | Toggle music |
| Dots (top center) | Jump to any stop. During a flight, pause first to change destination. |
| Drag the sky | Look around from where you are — the view is yours until you travel |
| <kbd>Esc</kbd> / edge cue | Bring the world back into view after looking away |
| Mouse hover / tap | Name the world under the cursor or finger |
| Two-finger swipe | Travel between stops (touch screens) |

## Running locally

After cloning, serve the repository locally. No internet connection is needed to run the tour.

```sh
python3 -m http.server
# then visit http://localhost:8000
```

(Opening `index.html` straight from the file system mostly works too, but browsers block texture loading from `file://`, so the planets keep their painted procedural looks instead of the photographic maps.)

## Browser checks

The site runs without Python packages. To run the regression suite, install Playwright and its Chromium browser in a development environment.

```sh
python -m pip install playwright
python -m playwright install chromium
python tests/check_journey.py
```

Set `CHROMIUM` to the path of a local Chromium executable to use it instead. Tests serve the checkout through Playwright request interception. They cover shot composition at 1280×720 and 390×844, keyboard focus, paused navigation, reduced motion, missing maps, audio failures, free-look and wake locks. GitHub Actions runs the suite on pushes and pull requests.

For a device check, try the following on a phone with WebGL enabled.

- Start with music unchecked, then enable it midway. Switch apps and verify the sound fades out and returns.
- Rotate during the Earth–Moon comparison. Both bodies should fit together before the camera approaches the Moon.
- Drag and hold still before lifting, then try a two-finger swipe. The first gesture should leave the view steady and the second should travel.
- Pause in flight and choose a new destination. Check that playback stays paused and the screen can sleep.
- On a device that supports screen wake locks, let the farewell play for 30 seconds at 1× and verify normal screen sleep resumes.

## Credits

Planet and moon maps by [Solar System Scope](https://www.solarsystemscope.com/textures/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), based on NASA imagery. Space Station render by [NASA](https://commons.wikimedia.org/wiki/File:ISS_spacecraft_model_1.png) (public domain). Rendered with [three.js](https://threejs.org/) r128.
