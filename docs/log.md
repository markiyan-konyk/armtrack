# Log

## Day 0, 29 Dec 2026: the starting folder
Made by Claude in a chat, before this repo existed.

- **Arm:** exported from the CAD "Six-axis MG90S robot arm", the version with two elbow servos. In the evening the CAD had a newer version: only the file format had changed, all sizes are the same.
- **Points:** 36 corners, mostly of the servos, because points along the middle of the arm can't show it rolling.
- **Solver:** finds the camera and the angles from the points. Best case under 1° (`findings.md`).
- **Stickers dropped** as the truth: one camera sees them in too few poses, and they are a hassle. Mark measures ten poses by hand instead.

**First round of pictures: 3 of 10.** Good cables, poor backgrounds: plain blocks in toy colours, rainbow screens, bare walls.

**Second round, after seven phone photos of Mark's room.** What was wrong, and what changed:

| Wrong | Now |
|---|---|
| no strong patterns, but the arm will stand on a patterned rug | nine kinds of patterns on rugs, mats, tables, floors, walls. His rug and desk as places of their own, only for `home` |
| rugs were smooth boards | curled threads with their own brightness and ragged edges. Fine contrast 0.14, his rug has 0.20 (phone photo, about the same scale). The first two tries looked like pebbles |
| wood was a blur of streaks | boards with their own shade and rings |
| Mark couldn't read some pictures: too grainy, too dark | grain cut to about a third, `clear` measured, unreadable pictures thrown away |
| things floated beside the table, a box hid the arm while the answers called its points visible | things stay on the table, a line-of-sight check with everything in the scene, cables too |
| the cut-out sometimes cut off a bit of the base | the whole arm is always inside |
| no record of what was drawn | versions, settings and thrown-away pictures are written down, `tools/report.py` counts what is in them |
| toy colours, bare rooms | half of the things black, white or grey, furniture, laptops, pen holders, lamps, crumbs |

Verdict now: **4 of 10** (`pictures.md`), held down by the webcam look, which nobody has measured. In a batch of 28, one picture was thrown away as not readable.

**Do patterns disturb a network?** Yes, badly, and training on other patterns cures it: 13.8% → 2.5% typical miss on the rug. But on realistic pictures both miss a lot more, so pasting patterns behind the arm doesn't replace the realistic rooms (`findings.md`).

**Lost and rebuilt:** the workspace was replaced in the middle of the evening. The code was written again from the conversation, so pictures with the same number differ from the ones of the afternoon. The large pattern test was measured before that. The rebuilt tool gave the same picture in a smaller run (`findings.md`).

**Not done:** the real network, any real photo of the arm, anything on the real arm with this folder.

## Day 1, 30 Dec 2026: faster, before the start
Also by Claude in the chat.

- 8 light samples instead of 32: about 3 times faster, no difference to be seen (`findings.md`).
- Every picture is also kept clean, so training gets a new webcam version each time.
- 60% of the cameras stand in the zone where joints are easiest to read, 40% anywhere in front.
- The number of pictures isn't fixed any more: it is doubled until that stops helping.
- **Light, after Mark's complaint.** On the rug 11 of 13 pictures had a warm lamp (2700 to 3400 K) from nearly the same height, and the direction wasn't written down. Now seven moods, lamps in any direction, hard to soft, warm to cold, sun, ceiling, a coloured LED now and then. Every picture knows its main light.
- **Simple pictures** drawn new: only the cut-out, at twice the size and made smaller, one to three lamps, patterned floors, all processor cores, 384 pixels, clean. Points checked on top of the arm.
- `tools/make.py` draws all sets and carries on after a crash. Tried with a few pictures per set.
- `training.md`: twelve families of networks, three kinds of data, fair tuning. A plan, nothing trained.
- `rounds/1.zip` is the renderer of 29 Dec, afternoon (3 of 10), for the main question of the article.
- **Set up on the laptop:** private repo, `.venv` (6.2 GB), 12 of 12 tests pass. At first pytest crashed: the shell loads ROS, whose pytest plugins need `lark`. `pytest.ini` now skips them.
- **The repo is public now.** Checked first: no real photos, passwords or home address in the files or the history, no hidden data in the two pictures in `docs/`.

**Step 1.1, speed on the laptop.** RTX 4060 laptop, 22 threads. The laptop was in power-saver mode; everything here was measured with `powerprofilesctl launch -p performance`, which lasts only as long as the command.

| | Measured | On how much |
|---|---|---|
| Realistic picture, 1 Blender | 1.7 s | 24 pictures, drawn by the GPU |
| Realistic picture, 2 Blenders | **1.2 s** | 48 pictures. The card is only about 20% busy: the processor is the limit |
| Simple pictures, 6 / 12 / 20 workers | 46 / **55** / 36 per second | 1,200 each |
| ResNet-18, 384 pixels, heatmaps | 215 training pictures per second | upper limit: random pictures already on the card, no loading, no webcam filters |
| the same at 256 pixels | 479 | |
| ResNet-50 / ConvNeXt tiny, 384 | 92 / 78 | |

So: `simple` takes about 1 hour, all 27,500 realistic ones about 9.5 hours. Training is the long part. `training.md` guessed 250 per second; with 215 one full training of a ResNet-18 takes 5.2 hours, of a ResNet-50 12 hours.

**Step 1.2, looked at 20 pictures of every set with the points on top.** For the test sets, pictures with the same settings and other numbers (700000 and up), so that `test` stays unseen. The points sit where they should. None was thrown away. Faults:

- **Simple, fixed:** the arm was cut off in 19 of 1,200 pictures, by up to 5.3% of the width, because only the 36 points were kept inside. Now the whole outline is, as in the realistic ones: 0 of 1,200.
- **Simple, fixed:** points behind cables were called visible. About 7% of the points that the arm itself doesn't hide. Now calculated, and compared with the drawn depth: 99.7% the same on 3,813 points (sim).
- **Simple, left:** servos are flat black, bright parts are plain white.
- **Realistic:** edges of patterns have stairs like big pixels. Rugs are flat, without loops. Plugs hang in the air, cables are stiff. Few things around the arm. That is for step 2.2.
- **Real photos are there:** 16 webcam photos (11 desk, 5 rug) in `private/photos`, but 640 x 480, not 1280 x 720. Against them ours are too sharp, and the real rug has thick loops that throw little shadows.

**The grilling.** Mark's answers are in `questions.md`, the short plan until 8 Jan at the top of `plan.md`. The twelve networks and the tuning are for later: about 340 hours were too much.

**Heat.** In performance mode, drawing simple pictures kept the processor at 97 to 101 °C. In power-saver mode it is 74 °C, the graphics card 57 °C, and it draws just as fast: 55 per second. So everything runs in power-saver mode now. The speeds of realistic pictures and training above were measured in performance mode.

**19 webcam photos of the old arm** (another model, same plastic and servos, by hand, 640 x 480). They show: servos aren't black but see-through dark with purple labels, the grey is lighter and a bit blue, strong grain. The blur comes from the hand: Mark's camera will stand still.

**Step 2.2, round 3 of the pictures.** Measured against Mark's 35 webcam photos: ours had too little contrast (42 against 56 to 65), hardly any burnt whites or deep blacks. A blind judge added: brown tint everywhere, navy servos with blank labels, empty scenes, clean colours. What changed:

- servos black or smoky, with crooked labels, 60% of them purple with a dark bar as on Mark's
- the webcam corrects the colour of the lamp by itself, has more contrast, paler colours, blotches of colour in the dark, stronger sharpening
- rug loops are little hills, the lines of Mark's rug thinner and further apart, after his phone photo
- the edges of printed patterns no longer show big pixels
- more things around the arm, a power supply with coloured wires, cables that run out of the picture, dust in heaps, calmer wood, a darker desk
- too dark pictures got through because of the contrast: `CLEAR` from 3.5 to 4.5
- **the denoiser runs on the graphics card:** 2.3 s instead of 5.2 s per picture while the simple ones were being drawn, the same picture within 0.5 of 255

Judged twice, blind: the lowest score stays 1 (`pictures.md`). To the eye it is a big step, for a judge it isn't enough.

**Step 2.1 done: 200,000 simple pictures** and 1,000 for the test, in 76 minutes, 9.5 GB, none missing, no doubles (`pictures/simple/report.md`). 85% patterned, one, two or three lamps a third each, main light a quarter from each side seen from the camera. Never fewer than 12 points seen, 24 in the middle. In 23 pictures a point lies up to 5 pixels outside the cut-out.

**Step 2.3 started at 21:30,** `val`, `test`, `realistic`, `home_test`, `home`, with three Blenders in power-saver mode: about 1.1 s per picture while a short training test ran on the same card, processor 67 °C, card 65 °C. All of it: about 8 hours. It carries on after a crash with `BLENDERS=3 python tools/make.py val test realistic home_test home`.

**Step 3.1, `learning/` works.** Written by a second Claude while the pictures were made, read and tested again by the first. ResNet-18 with heatmaps, details in `spec.md` 9b. All numbers simulated, solver `solve.blind`:

| Check | Result | On how many |
|---|---|---|
| webcam on the graphics card against `webcam.py`, same settings | brightness at most 0.3 of 255 off, fine grain 0.998 of the original | 22 pictures |
| the true points into the solver | 0.009° | 24 realistic |
| **step 0:** 100 pictures by heart | middle error 0.76 px on the simple ones, 0.83 px on the realistic ones | the same 100 pictures |
| **the zero point:** 10 minutes of training, only simple pictures | 6.9 px, **11.7°** (plain average 18.0°, middle 8.0°, 39% clearly wrong) | `val`, 921 pictures, `runs/rehearsal/score_val.json` |

- The network knows when it doesn't know: points it thinks are 4 to 8 px off are really 4.5 px off, those at 8 to 16 px really 8.3 (middle, 300 simple pictures).
- Pause, hard kill and carrying on were tried. It stops by itself when the card is above 83 °C or the processor above 95 °C for a minute.
- **Speed:** 90 pictures per second while two Blenders drew, 115 at best next to the simple drawing. Never measured with a free card. So the first training is 2.56 million pictures, not 4: 6 to 8 hours.
- **What failed on the way:** the first version ran at 62 per second (slow JPEG). The heat watch died silently once, because `nvidia-smi` hung: it asks the driver directly now and warns if readings stop. An expired Hugging Face login blocked the public weights: they are fetched without a login.
- **Not shown:** that an interrupted training ends with exactly the same weights as one without a break.

**`val` is drawn:** 921 pictures, 79 of 1,000 thrown away (73 not readable, 6 covered), about 1 s each. Main light 30, 25, 20 and 25% from the four sides, no kind of light above 27%.

## Day 2, 31 Dec 2026: the first network

**Step 2.3 done: all realistic pictures are drawn,** at 02:20 instead of 05:30, because it went at about 0.6 s per picture. Counted by `report.py` (`pictures/<set>/report.md`):

| Set | Kept | Thrown away: not readable | covered |
|---|---|---|---|
| `val` | 921 | 73 | 6 |
| `test` | 928 | 64 | 8 |
| `realistic` | 18,794 | 1,157 | 49 |
| `home_test` | 466 | 33 | 1 |
| `home` | 4,688 | 300 | 12 |

- No doubles. No number of `val` or `test` in `realistic`. Main light in every set: 29 to 32% from behind the camera, 19 to 21% from the front, about 25% from each side. No kind of room light above 28%.
- 12 random pictures of `realistic` and 8 of `home` looked at with the points on top: all points where they belong. `test` and `home_test` were only counted, not looked at.
- **Still too dark sometimes:** in one of the 12 (`01247`) the arm is nearly black on one side and got through. One of the 8 (`103123`) is burnt white. Look at `CLEAR` again before the next round.
- **Found, left:** 938 of 25,797 cut-outs (3.6%) are one row of pixels too high or too low, because Blender rounds the border of the cut-out. The points are at most 1 pixel off there. The training stretches these pictures back to the right size. To be fixed in `realistic.py` before the next round, not now: then every picture can still be made again from its number.

**Step 3.3, the first real training, `first_M`,** started by itself at 02:20: ResNet-18, half simple, half realistic pictures, 80,000 steps of 32.
