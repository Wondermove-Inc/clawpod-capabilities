# Pacing and motion

Slow, floaty video is the most common complaint. Decide the energy first and cut to it.

## 1. Pick the energy level

Write it at the top of the shot list and take the shot lengths from this table.

| Energy | Default for | Shot length | Cuts per minute | Still image on screen | Transitions |
|---|---|---|---|---|---|
| **dynamic** | promo, ad, social clip, launch teaser, event recap, Shorts/Reels | 1.0–2.5 s (hook shots 0.5–1.5 s) | 24–45 | ≤ 2.5 s | hard cuts, whip/slide 0.2–0.3 s, cut on the beat |
| **standard** | explainer, product demo, onboarding, training | 2.5–4 s | 15–24 | ≤ 4 s | cuts, 0.3–0.5 s dissolves between topics |
| **calm** | documentary, corporate message, memorial, ambient | 4–7 s | 8–15 | ≤ 4 s unless the camera moves on video footage | dissolves 0.5–1 s |

When the user did not say, use **dynamic** for promo and social and **standard** for everything else, and say which you chose. A still image never holds longer than 4 s at any energy: split it into two framings (wide then detail) or cut away.

## 2. Format guide

| Format | Length | First 2 s | Notes |
|---|---|---|---|
| Shorts / Reels / TikTok 9:16 | 15–45 s | Hook shot with motion and on-screen text in the first second | Captions always on; text in the centre 80% |
| Ad / promo 16:9 | 15, 30, 60 s | Product or problem on screen at 0 s | End card 2–3 s with CTA |
| Explainer | 60–120 s | Title over moving visual, not a black card | One idea per scene, a visual change at least every 4 s |
| Event recap / montage | 30–90 s | Strongest moment first | Cut to music beats (every beat or every 2 beats) |
| Documentary segment | 2–5 min | Establishing shot | Calm energy, still holds ≤ 4 s |

## 3. Moves on still images

Size the move to the shot length so it is visible:

| Move | dynamic (1–2.5 s) | standard (2.5–4 s) | calm (4–7 s) |
|---|---|---|---|
| Push in / pull out (scale) | 1.00 → 1.15–1.25 | 1.00 → 1.10–1.15 | 1.00 → 1.05–1.08 |
| Pan / drift | 8–15% of frame width | 5–8% | 3–5% |
| Parallax (foreground vs background) | 2× speed difference | 1.5× | 1.3× |

Vary the move from shot to shot: push, pan left, pull out, pan right, static detail. A punch-in on the beat suits dynamic edits.

Prompt words for generated video clips: dynamic: "fast dolly in", "whip pan", "handheld tracking shot", "quick push-in", "snap zoom", "subject moves toward camera", "high shutter, crisp motion". Standard: "smooth dolly", "slow orbit", "steady tracking". Calm: "locked-off", "gentle drift", "slow crane". Always name the subject's own action ("pours", "turns", "runs"), not only the camera.

## 4. Check the render

Run the check on the finished film in your workspace and open the frame sheet:

```bash
bash <skill folder>/scripts/motion_qa.sh final.mp4 qa   # prints the numbers and writes qa/frames.png
```

| Measure | dynamic | standard | calm |
|---|---|---|---|
| `cutsPerMinute` | ≥ 24 | 15–24 | 8–15 |
| `longestShotS` (stills) | ≤ 2.5 | ≤ 4 | ≤ 4 (video footage may run longer) |
| `longestFreezeS` | 0 | < 1 | < 1.5 |

`meanMotionYDIF` is a rough guide: under about 2 the picture looks static.

`cutsPerMinute` counts hard cuts (scdet at full frame rate) plus dissolves and other soft transitions (scdet on one frame per second, which sees a 0.3–1 s fade as one change); `hardCuts` and `softTransitions` give the split. Both counts are approximate (a fast pan or zoom can add one, a slow dissolve or a cut between similar pictures can be missed): compare it with the number of dissolves in the edit plan and with `frames.png` before trusting it. A freeze that runs to the end of the file (a held end card) is counted too. Open `frames.png` (one frame per second, timestamped): adjacent frames should differ visibly, text must be readable and inside the safe area, nothing cropped or black. If a number is far off its band, shorten the holds or enlarge the moves and render again if the user wants it tighter; otherwise deliver and mention it.
