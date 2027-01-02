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

**Step 3.3, the first real training, `first_M`,** started by itself at 02:20: ResNet-18, half simple, half realistic pictures, 80,000 steps of 32. Finished at 08:15 without a stop: 5.9 hours, 122 pictures per second, card at most 65 °C, processor 67 °C.

**Result, all simulated, `val`, 921 pictures, `solve.blind`** (`runs/first_M/score_val.json`):

| | 10 minutes, simple only | `first_M` |
|---|---|---|
| points that can be seen, middle error | 6.9 px | **1.55 px** |
| **main score** (each error at most 30°) | 11.4° | **1.93°** (95% range 1.82 to 2.05) |
| plain average | 16.8° | 2.09° |
| middle error of a joint | 7.8° | 1.17° |
| pictures clearly wrong (over 15°) | 37% | 1.2% (11) |

- Joint by joint: base 1.0°, shoulder 1.3°, elbow 1.8°, forearm 1.8°, wrist 2.4°, tool 3.3°. Gripper 4.9°. The hand is 2.4 mm off (middle).
- 88% of the pictures are under 3° on average.
- Camera in front (under 45° to the side): 1.70°, 2 of 463 wrong. From the side (over 70°): 2.48°, 8 of 218 wrong.
- It knows when it doesn't know: without the 10% of pictures it doubts most, none of the other 828 is clearly wrong (1.66°).
- The step was chosen on `val` too, but the last 10,000 steps hardly differ (1.54 to 1.55 px).

**Too good? Looked for a bug, found none:**
- no number of `val` in the training sets, none of the pictures used twice
- always answering the middle pose: 24.0°. Points of another picture: 24.3°
- arm covered by a grey patch, only the room left: 25.2° (231 pictures), and the network says itself that it is lost
- no answers copied from a twin in the training set (this doesn't show that nothing is learned by heart, see `first_S` below): the nearest of the 218,794 training poses is 4.9° away (middle), and how near it is has nothing to do with the error (correlation 0.02)

So it is real, **but it is simulation on simulation:** the same renderer drew the training and the test. Blind judges tell our pictures from photos every time. Expect worse on real photos, nobody knows how much.

**The solver was a part of the problem.** In many of the worst pictures the points were nearly right (1.3 px in `800716`) and the angles 47° wrong. It kept the try with the smallest *median* distance, which doesn't care about half of the points, so a flipped hand could win. Now it keeps the one that fits all points best, inside the joint limits, out of 16 tries instead of 8. Found on `val`: 2.07° to 1.93°, 24 wrong pictures to 11. Checked on 2,400 pictures of `home`, which this network never saw and which weren't used to find the rule: 1.97° to 1.84°, 39 wrong to 11. Trying 16 times alone didn't help (34 wrong). Solving takes twice as long. The 11.7° of yesterday was with the old rule. With the true points it gives 0.10°, 5 of 921 wrong: in those the points that can be seen don't settle the pose.

**What still goes wrong** (`runs/first_M/worst_val.jpg`): bundles of cables in front of the joints, the hand in deep shadow, views from the side where one servo hides the other.

**Real photos:** none can be measured yet. Those from 30 Dec show the old arm, which has another box, so our 36 points aren't on it.

**Next:** the same training on simple pictures only (`first_S`). Mark decided on 31 Dec: `first_R` doesn't start by itself. First we look at S and M together, and at whether more realistic pictures or a better network would pay off.

**The angle test,** Mark's idea: how good is each network from every direction? `spec.md` 11b. The same 40 poses from 104 directions, so the maps differ only by the direction. Checked: normal pictures come out the same as before the change (3 redrawn, same answers but for rounding), the arm fits at 60 cm from every direction, 8 test pictures looked at with their points. Drawn and scored by itself when `first_S` is done (`runs/after_S.sh`).

**Mark's plan for the realistic pictures:** continue from the simple-only network and add realistic pictures 5,000 at a time, instead of training from zero. `train.py` has `--start` for that, not tried yet.

**`first_S`, the same training on simple pictures only,** finished at 14:15 after 5.8 hours, card at most 69 °C. All simulated, `solve.blind`, each error at most 30° (`runs/<run>/score_<set>.json`):

| Pictures | how many | `first_S` main | clearly wrong | `first_M` main | clearly wrong |
|---|---|---|---|---|---|
| `val`, new realistic ones | 921 | 3.24° | 2.6% | **1.93°** | 1.2% |
| `home`, new, desks like Mark's | 2,400 | 3.33° | 2.3% | **1.84°** | 0.5% |
| `simple_test`, new simple ones | 1,000 | 1.89° | 0.8% | 1.99° | 1.2% |
| angle test | 4,160 | 4.03° | 3.9% | **2.11°** | 0.9% |
| `realistic`, M trained on them, S didn't | 2,400 | 2.95° | 1.6% | 1.22° | 0.0% |
| `simple`, both trained on them | 2,400 | 1.53° | 0.2% | 1.69° | 0.1% |

- **The realistic pictures pay off:** 40% less error on `val` (1.31° less, 95% range 1.20 to 1.43), with only 18,794 of them. On simple pictures M loses almost nothing.
- **Simple pictures alone go further than expected:** 3.2° on a kind of picture it never saw.
- **M knows its realistic pictures partly by heart.** It makes 1.22° on those it trained on and 1.84° to 1.93° on new ones. S never saw any of them and finds the three sets about equally hard (2.95° to 3.33°), so it isn't that they are easier. M saw each realistic picture about 68 times, each simple one about 6 times. So more realistic pictures should help. How much, this doesn't say.

**The angle test** (`pictures/dome/index.html`, step 3.3b): 104 directions, 40 poses each.
- M is better than S from all 104 directions. The difference is 1.91°, 95% range over the 40 poses 1.65 to 2.21.
- Without the 30 pictures that `val` would have thrown away (10 with something in front, 20 not readable), M:

| Where the camera stands | pictures | `first_S` | `first_M` | M clearly wrong |
|---|---|---|---|---|
| under 45° to the side, 15 to 55° up | 1,390 | 3.36° | 1.60° | 1 |
| 45 to 70° to the side | 1,197 | 4.13° | 2.11° | 1 |
| over 70° to the side | 950 | 4.53° | 2.73° | 26 |
| over 70° up | 280 | 5.57° | 2.84° | 2 |

- The side is where it goes wrong: 26 of the 28 clearly wrong ones. Worst is exactly from the side and low. Left and right are about the same.
- "Good eyes" (points 1.5 px off, no network) makes 1.2°, from the side at most 2.2°. So part of it is the view itself, the rest is the network.
- Several of the worst pictures of all have a bottle or a box right in front of the camera, one is completely black. That's the test, not the direction.
- For the real test: camera in front, up to 45° to the side, 15 to 55° up.

**Fixed:** the picture without any visible point gave no number for "how far the points are off". It is left out there now. The page was looked at in light and dark.

**Next: Mark decides.** Nothing trains until then.

**Was it the realism, or just more data?** Mark's question. `learning/compare.py` writes `runs/compare.json` and the page `runs/compare.html`. No new training, all simulated.

Not more data: both networks trained on 2.56 million pictures. M had 218,794 different ones, S 200,000, only 9% more, and M saw half as many simple ones. M passed the final result of S (2.34 px on `val`) after 14,000 of the 80,000 steps.

Loss at the end, without the 3.649 that a perfect network would still pay for the width of the target spot:

| Pictures | `first_S` | `first_M` |
|---|---|---|
| `simple`, both trained on them (2,400) | 0.081 | 0.096 |
| `simple_test`, new (1,000) | 0.111 | 0.124 |
| `realistic`, only M trained on them (2,400) | 0.231 | 0.054 |
| `val`, new (921) | 0.259 | 0.114 |
| `home`, new (2,400) | 0.283 | 0.109 |

- **The training loss of the two is nearly the same all the way** (0.099 and 0.095 at the end). So it can't tell which network is better: each one is measured on its own kind of pictures.
- **Simple pictures aren't too hard to learn.** S on new simple ones: 0.111. M on new realistic ones: 0.114. The same. What S lacks is the step from one kind to the other: 0.111 to 0.259.
- **M learned its 18,794 realistic pictures partly by heart:** 0.054 on them, 0.114 on new ones. With simple ones (200,000) the same gap is only 0.096 to 0.124.
- **Curves:** `end + size * steps^-speed` fits the pixels on `val`. Fitted to the first half only, it guesses the end within 3% (S 2.28, really 2.34; M 1.57, really 1.55). Twice as long a training: S about 2.16, M about 1.43 px. Even endless, S would stop near 1.96, worse than M today. That is about more *steps*, not more *pictures*: nothing we have says how the error falls with the number of pictures.
- The training loss doesn't follow such a curve (the fit from the first half guesses 0.19 instead of 0.10), because the learning rate falls to 0 at the end. Don't predict with it.
- **Where did the realistic pictures help?** Everywhere the same, 36 to 47% less error (`val` and 2,400 of `home`): much or little cable, dark or bright arm, every kind of lamp, floor or desk, front or side, few or many things. So it isn't one missing thing like cables or shadows, it's the look as a whole.
- **Not blur:** simple pictures are drawn at 384 pixels and enlarged. `val` pictures sent the same way: S 2.34 to 2.38 px, M 1.53 to 1.58.
- **Not shown:** how much of the gain is there only because the test comes from the same renderer. Only real photos can tell. And it's one training each.

**Proposed to Mark, not decided:** five trainings from `first_S`, 20,000 steps each: simple only (the check: is it just more training?), and with 2,500, 5,000, 10,000 and 18,794 realistic pictures. Fit a curve, guess the result with 38,000, draw 20,000 more, see if the guess was right.

**Both networks on the webcam:** `tools/live.py`, asked for by Mark. He drags a square around the arm, sees the points, the angles and the outline of the arm from both networks next to each other, about 26 pictures per second. The angles take 0.25 s more.
- **A real test without measuring:** one pose, seen from several places, must give the same angles every time. The tool prints how far they spread. It can't see an error that is always the same.
- Checked with 58 simulated pictures of `val`: the same angles as `score.py`, but for 0.4° (middle), because it takes the lens as 55° and `score.py` knows the exact one. The whole program ran on one simulated picture. **Not tried with the real camera yet:** Mark does that.
- How well the found arm fits its points says nothing about right or wrong: on `val`, `first_M`, 1.4 px (middle) in good pictures, 1.6 px in clearly wrong ones.
- **Found:** the C270 calls itself "UVC Camera (046d:0825)", so `shoot.py` would not have found it. Fixed for both.
- **Found:** the 16-bit numbers in `score.py` make the points slightly worse. Exact ones: `first_M` 1.45 instead of 1.55 px, `first_S` 2.27 instead of 2.33, but the angles hardly change (1.93° to 1.92°, 3.24° to 3.23°). `live.py` uses exact ones, `score.py` stays as it is so that the numbers above can still be compared.

**200,000 realistic pictures, step 2.4.** Mark decided it: he wants to try a network on realistic pictures only, and asked for more angles, dark rooms, harsh lamps on the arm and on the table, and new places. `render/more.py`, described in `spec.md` section 4.
- About 13% are thrown away (45 of 360 in tests), more than the 6% of the first round, mostly at night and under a desk lamp. So about 208,000 have to be drawn.
- Five Blenders at once: 0.47 s per picture, four 0.53, three 0.63 (measured on 40 for each). All of it: about 28 hours, about 28 GB.
- 70 test pictures looked at, 35 of them with their points: all points where they belong. The first limit for black and burnt pictures was too soft, it went from 0.3 to 0.25.
- The first round isn't touched: 5 old pictures redrawn, same answers, only rounding differences in the pixels.
- Fixed for the new round: cut-outs one row too high or low. The program stops if one ever comes out with the wrong size.
- A test set of its own, `more_test`, 1,000 pictures: `val` has none of the hard light.
- **The risk:** no real photo has been compared yet. If the real arm looks different, some of this has to be drawn again.
- **`more_test` is drawn** (17:32): 887 of 1,000 kept, 107 not readable, 6 covered, 0 doubles (`pictures/more_test/report.md`). Most is thrown away with the lamp behind the arm (15 of 43), under the desk lamp (25 of 121) and at night (14 of 78). 24 of it and 24 of the first 152 kept of `more` looked at with their points: all right. Three of the 48 are nearly too dark.
- **Dark pictures in the training:** `train.py --dark 0.15` lets that share of the pictures stay at 0.35 to 0.9 of the usual brightness, with up to twice the grain. Off by default, then every picture is the same as before (checked). Not used in a training yet.
- A fault that stays: the clouds in stone and concrete are sometimes so big that they look like smoke.

## Day 3, 1 Jan 2027: 200,422 realistic pictures

**Step 2.4 done at 22:11,** after 29 hours, with two pauses because the laptop slept. It went on by itself both times. `pictures/more/report.md`:
- 181,628 kept of 213,000 drawn, 30,278 not readable (14%), 1,094 covered. Together with `realistic`: **200,422**. 27 GB, 32 GB still free.
- Most is thrown away with the lamp behind the arm (37%), at night (25%) and under the desk lamp (22%). So these are a bit rarer in the set than planned.
- No doubles, no pose twice, no number of a test set, no file missing. 20,000 random files opened: none broken, none with the wrong size.
- Main light: 27% from behind the camera, 23% from opposite, 25% from each side (without the cloudy garden, which has no direction).
- Every two hours 24 pictures looked at with their points, 312 in all: all points where they belong. About one in 24 is nearly too dark.

**The two networks on the hard light** (`more_test`, 887 pictures, simulated, `solve.blind`, each error at most 30°, `runs/<run>/score_more_test.json`). Neither was trained on this round:

| | `first_S` | `first_M` |
|---|---|---|
| main score | 3.49° | **2.08°** |
| clearly wrong | 2.8% | 1.2% |
| points, middle error | 2.49 px | 1.65 px |
| harsh lamp / desk lamp / night | 4.0 / 4.4 / 3.9° | 2.4 / 2.4 / 2.3° |

So harder light costs `first_M` little: 1.93° on `val`, 2.08° here.

**Next, when Mark says so:** a network on realistic pictures only, as long as the other two (80,000 steps, about 6 hours): `python -u learning/train.py first_R --sets realistic=0.094 more=0.906`. Compare all three on `val` and `more_test`. It differs from `first_M` in two things at once, the mix and the number of pictures: to tell them apart it takes a fourth one, simple and all realistic ones mixed half and half.
