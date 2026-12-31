# Spec: what exactly is used

For the article, the README and anyone who wants to repeat this. It describes the code as it is. If the code changes, change this file in the same commit and note it in `log.md`.

**Where a number comes from:**
**CAD** the 3D design · **sheet** the maker's data · **sim** measured in simulation · **real** measured on the real thing · **chosen** a decision or a guess, nobody measured it

Nothing is marked **real** yet. That is the honest state on 29 Dec 2026.

## 1. In one paragraph
A Blender scene shows a robot arm in a random pose, in a random room, seen by a simulated webcam in front of it. A network learns to find 36 fixed points of the arm in such pictures. A solver turns the points into six joint angles, the gripper and the camera's place, using the arm's 3D model. The network never sees a real photo while it learns. The question is how well it reads the angles on real photos.

## 2. The arm
| | Value | From |
|---|---|---|
| Design | "Six-axis MG90S robot arm", the small light version, two elbow servos | CAD |
| Joints | base, shoulder, elbow, forearm roll, wrist, tool roll, plus the gripper | CAD |
| Limits | ±90, 0 to 180, −100 to 0, ±90, −90 to 70, ±90, gripper 0 to 60 degrees | CAD |
| Shoulder above the table | 80 mm | CAD |
| Shoulder–elbow, elbow–wrist, wrist–fingertip | 45, 41, 58 mm | CAD |
| Weight, all / moving | 581 g / 169 g | CAD volume × density, not weighed |
| Servos | 9 MG90S, black, no position feedback | sheet |
| Print | matte grey PLA, all parts | Mark |
| Points to find | 36: 8 on the base, 24 on corners of six servos, 4 on the fingertips | chosen |

Points sit on corners because points along the middle of the arm can't show a roll.

**Poses:** every joint evenly random between its limits. A pose is drawn again if two parts touch, if it goes below the table, or if the wrist is under −75° while the forearm is rolled more than 45°. About 6% of the random poses touch something (sim).

## 3. The camera
The camera is on the **front half of a sphere around the shoulder**. Front is where the arm reaches, back is where the electronics are. It never stands behind.

| | Rule | From |
|---|---|---|
| 40% of the cameras: around | −90° to 90°, evenly | chosen |
| up | 0° to 85°, even over the surface of the sphere | chosen |
| 60% of the cameras, the good zone | 70° to either side, 15° to 60° up. With the others, 80% lie in it | chosen after the view test in `findings.md` |
| Distance | 0.35 to 1.0 m, evenly on a log scale | chosen |
| Aim | at a random spot near the shoulder: normal, 12% of the distance along each axis | chosen |
| Tilt | normal, 4° | chosen |
| Lens | 55° diagonal, normal ±1.5° | sheet (Logitech C270), spread chosen |
| Picture | 1280 × 720 | sheet |
| Lens distortion | none in the simulation. Real photos are corrected with a chessboard | chosen |

It is drawn again unless **the whole arm is in the picture**, at least 12 pixels from every edge.

Checked with 20,000 cameras (sim): 0 behind the shoulder, whole arm in the picture in all of them. Half of them aim more than 6° past the shoulder, 5% more than 13°. The middle of the arm lies between 28% and 72% of the picture's width in nine out of ten. Half the arms are between 328 and 519 pixels big.

**The cut-out:** a square around the arm, 1.1 to 1.7 times its size, moved by up to 8%, with the whole arm inside. The outline is taken from a selection of corners, so now and then a sliver is missing: in 23 of the 200,000 simple pictures a point lies outside, by 5 pixels at most (sim). The network gets this square, not the full picture. For real photos the square has to be found first: by hand at the start, by a detector later. Say which one was used.

## 4. The places
| Place | Share in `general` | What it is |
|---|---|---|
| `desk` | 50% | a table in a room |
| `floor` | 42% | the floor of a room, with a rug in 60% |
| `outside` | 8% | a table in one of 8 surrounding photos that come with Blender |
| `home_floor`, `home_desk` | 0% | after Mark's photos. In the sets `home` and `home_test` only |

**Surfaces**
- Tables: white 20%, black 17%, oak 15%, walnut 10%, pine 10%, one colour 8%, patterned 20%. A desk mat in 35%.
- Floors: boards 45%, patterned 30%, carpet 15%, tiles 10%.
- Rugs and mats: patterned in 70%, else one colour.
- Walls: near-white 60%, else a random colour. Wallpaper with a pattern in 15%.

**Patterns** (`render/patterns.py`), nine kinds, equally likely: stripes, checks, lattice, zigzag, shapes, oriental, mosaic, print, and `lookalike` (grey bars as wide as the arm, black blocks as big as a servo, white discs like its horns). 45% of the colour sets are greys and creams, like the arm. A tenth pattern, `diamonds`, is modelled after Mark's rug and is **only** in `home`.

**Light:** every room has its own.
| Mood | Share | What is on |
|---|---|---|
| room | 27% | window, a ceiling lamp in 55% |
| ceiling | 13% | only the ceiling lamp |
| lamp | 15% | one lamp, the rest nearly dark |
| lamps | 13% | two or three lamps |
| dim | 8% | weak daylight |
| both | 12% | weak daylight and one or two lamps |
| sun | 12% | a hard, bright beam through the window |

Lamps stand in any direction around the arm, 8° to 85° high, evenly over the sphere, 0.45 to 1.7 m away, 2 to 50 cm big (hard to soft shadows). 40% are warm (2700 to 3500 K), the others 3500 to 6800 K, 8% coloured. Windows: left 30%, right 30%, behind the arm 20%, behind the camera 20%. How bright the shadows are changes 30 times. Every picture's `main` light is written down with its direction. Checked with 250 rooms (sim): main light from the front 30%, left 21%, back 26%, right 23%; half of them between 23° and 53° high.

**Things:** up to 19 tried on a desk, 11 on a floor, 15 on Mark's desk. Those that would touch the arm or don't fit on the table are left out: mug, books, box, bottle, phone, cube, tape, tool, mouse, wires, paper, pen, pen holder, lamp, a power supply with coloured wires. Furniture on the floor: drawers, bed, office chair, slippers, legs, 0 to 4. Screens on 55% of desks, a laptop on 25%, a keyboard on 35%. Never on the arm.

**The arm's look:** grey between 15% and 60% brightness, sometimes a little blue, faint layer lines, silver bolts, white horns. Servos black or smoky brown or green, a little uneven. Labels on the servos in 67%: 60% of those purple with a dark bar, as on the servos of Mark's old arm. Simple pictures: grey 10% to 50%, black servos, no labels.

**Cables:** nine servo cables of three wires (brown, red, orange), two extensions, USB and power, which run on until they leave the picture. `mess` from 0 (tied) to 1 (jungle), middle about 0.4.

### The second round (`render/more.py`, sets `more` and `more_test`)
Drawn from 31 Dec 2026 on. The first round stays as it is above. Nothing here is modelled after Mark's home. 35% of the cameras in the good zone instead of 60%, `more_test` 0%.

- **Places, parts of 20:** `workshop` 3, `new_desk` 3, `new_floor` 3 (the desk and the floor of the first round with the new light), `kitchen` 2, `lab` 2, `living` 2, `garage` 2, `garden` 2, `studio` 1.
- **New surfaces and things:** stone, concrete, metal, worn wood, cutting mats, wall tiles, pegboard. Spools, plants, jars, plates, headphones, toolboxes, loose servos with cables, and grey printed parts that look like pieces of the arm. Sofas, curtains, shelves, hedges, fences.
- **Light** (all but `garden`): the seven moods above 42%, and seven new ones 58%:

| New mood | Share | What is on |
|---|---|---|
| harsh | 14% | a lamp of 1 to 4 cm, 0.3 to 1 m away, straight at the arm |
| desk_lamp | 13% | a real desk lamp beside or behind the arm, shining on the table |
| night | 8% | one weak glow of a screen or a small light |
| blinds | 7% | sun through slats: stripes of shadow |
| strip | 5% | a long thin light, half of them coloured |
| behind | 5% | the lamp behind the arm, seen from the camera |
| colours | 5% | two or three lamps of different colours |

- `garden`: sun in 65%, 5° to 72° high from any side, else clouds.
- In `night` and `dim` the webcam doesn't reach its usual brightness: 0.35 to 0.9 of it. **Only in the finished pictures:** `clean/` files don't show how dark a room was. It is written down as `level`. In training, `--dark` keeps a share of the pictures dark by chance (off by default).
- Also thrown away: more than `LOST = 0.25` of the points in pure black or burnt white.

All shares and ranges in this section are **chosen**. What really came out is counted by `tools/report.py`: publish those counts, not this list.

## 5. Drawing
Blender Cycles (ray tracing), 8 samples, denoised (Open Image Denoise, on the graphics card), 5 bounces, only the cut-out, at the webcam's own pixel size. Picture number *i* uses the seed (2026, *i*), so it can be drawn again. The sets and their numbers are in `tools/make.py`: `val`, `test` and the training sets never share a number. `clean/` keeps every picture without the webcam. In training, `webcam.py` makes a new version of it each time. These versions don't know how dark the room was, so they miss the extra grain of dark rooms. `about.jsonl` keeps the versions, the settings and the commit.

## 6. The filters: what the webcam does to the picture
In this order (`render/webcam.py`):

| | Step | Range | From |
|---|---|---|---|
| 1 | Brightness set by itself: average to 17%, times | normal, factor about 0.78 to 1.28 | chosen |
| 2 | White balance: red up, blue down / green | normal ±6% / ±2% | chosen |
| 2b | It corrects the colour of the light by itself: this share of the way to grey | 30% to 95% | chosen: Mark's photos are nearly neutral under a warm lamp |
| 3 | Soft lens: Gaussian blur | 0.45 to 1.0 px | chosen |
| 4 | Motion blur, in 12% of the pictures | 1.2 to 3 px, any direction | chosen |
| 5 | Grain, stronger in bright spots and in dark rooms | 0.2% to 1.1%, times 0.6 to 2 by how dark the room is | chosen |
| 6 | Bright parts wash out | above 80% | chosen |
| 7 | Tone curve (gamma) | 1.9 to 2.5 | chosen |
| 8 | Contrast, around 45% | 1.0 to 1.5 | chosen after 35 webcam photos of Mark: contrast, burnt whites and blacks now look alike |
| 9 | Colours paler or stronger | 0.5 to 1.05 | chosen after the same photos, some of them are paler still |
| 9b | Blotches of colour, most in the dark | 0.15% to 1.2%, times 0.6 to 2 by how dark the room is, 1.2 to 3 px wide | chosen |
| 10 | Sharpening | 0 to 1.8 | chosen |
| 11 | JPEG | quality 55 to 92 | chosen |

**None of these is measured on the C270 yet.** `tools/shoot.py` measures the grain. The others: step 2.2 in `plan.md`.

## 7. What is thrown away
```
CLEAR = 4.5
COVERED = 0.25
```
- **Not readable:** `clear` is how much the brightness changes around the points, divided by the grain. Below `CLEAR` the picture is thrown away. The limit was set by eye, first on 15 pictures made worse step by step, then again on 55 new ones when the webcam got more contrast: a person should be able to say what points where.
- **Covered:** more than a quarter of the points is behind something that isn't the arm.

`thrown.jsonl` lists them. Say in the article how many. Real photos are **never** thrown away for being hard: report all of them.

## 8. The answers
For every picture: joint angles, camera place and turn, focal length, cut-out, the 36 points in pixels, which of them can be seen, and every choice about the room. A point counts as seen if nothing lies between it and the camera: no part of the arm, no cable, no thing. The points agree with Blender's own camera within 0.03 pixels (sim). 938 of the 25,797 realistic files are one row higher or lower than their cut-out, because Blender rounds its border: they are resized for training, so points can be off by up to one pixel there.

## 9. Simple pictures
`render/quick.py`. The same arm, poses, cameras, cut-outs and cables, drawn by MuJoCo. A point behind a wire or a plug doesn't count as seen, calculated from the wires' shapes: it agrees with the drawn picture for 99.7% of 3,813 points (sim).
- one to three lamps in any direction, 8° to 90° high, warm to cold. The arm throws shadows on itself, **not on the floor**
- floor and wall as flat pictures: plain in 15%, else one of the nine patterns, brightness falling off from a random spot. Never the `diamonds` pattern
- no things, no furniture, no reflections
- files of 384 × 384, clean. The webcam filters come on top in training, scaled to that size

## 9b. The networks
Twelve families, three kinds of data, all tuned with the same time: `training.md`. That is for later. First one of them, not tuned.

**First network** (`learning/`): ResNet-18 (`resnet18.a1_in1k`, pretrained on ImageNet), three upsampling layers of 256, 36 maps of 96 × 96 for a picture of 384 × 384. Loss: cross entropy between each map and a round spot 1.5 cells wide, hidden points count 0.3. The place is the top of a parabola through the logarithm of the map. How wide the map spreads tells the solver how much to trust a point: points that may be more than 16 pixels off are left out, but the best 12 always count. AdamW, learning rate 0.001, one cycle, 80,000 steps of 32 pictures (2.56 million), averaged weights, the best step on `val` is kept.

Every training picture gets a new webcam version at the webcam's own pixel size (`learning/webcam_gpu.py`, the same steps as section 6). Clean files don't know how dark the room was, so grain and blotches are multiplied by 0.6 to 2 by chance. Then: turned (normal, 10°), zoomed (0.82 to 1.16), shifted (normal, 4%), colours changed, up to three covered patches. No mirroring.

**The main score** is the average error of the six joints with `solve.blind`, each error counted as 30° at most. The plain average stands next to it.

## 10. The solver
Levenberg–Marquardt over camera and joints, points weighted by how sure the network is, far-off points count less. `solve.blind` knows nothing but the picture. It tries 16 random starts and keeps the pose that fits all points best and that the joints can reach (3° over the limit is allowed). Until 31 Dec 2026 it tried 8 and kept the smallest median distance: numbers from before that say so. `solve.angles` and `solve.everything` also use the angles the arm was asked for, as a gentle pull. **Always say which one a number comes from.** Results so far (sim) are in `findings.md`.

## 11. The test
`truth.md` has the details. Fixed before any result is known:
- ten poses, chosen before measuring, five photos each. On the desk, camera and arm standing still. If there is time, again on the rug, as a table of its own
- angles measured by hand from phone photos, twice, before looking at the network's answer
- **main number:** average error over the six joints, one picture at a time, `solve.blind`
- also: each joint, the median, the worst, how often it fails (more than 15° off), both rounds of the ruler
- for `general` and for `home`, always both
- the ten poses are used **once**. If they are used again after changing something, say so

## 11b. The angle test
`render/dome.py`, `learning/dome.py`. Simulated, never trained on, not used to choose a step of a training. 40 random poses, each on its own desk like Mark's (`home_desk`), every one seen from the same 104 directions: the front half of a sphere, 10° steps, 5° to 85° up, 90° to each side, 60 cm from the shoulder. 4,160 pictures, numbers from 2,000,000. Between two directions only the direction changes. In the middle of their range and always the same: grey of the arm (0.30), mess of the cables (0.40), every setting of the webcam. Two or three lamps, their places by chance. **Nothing is thrown away,** unlike in `val`, so the two can't be compared directly.

"Good eyes" is the solver alone, given the visible points 1.5 px off (middle, at 384): roughly what the view itself allows.

## 12. Assumptions, and what happens if they are wrong
| | Assumption | If wrong | How to find out |
|---|---|---|---|
| 1 | the printed arm is exactly the CAD (Mark: printed from it, all nine servos, no sticker pads) | every angle is off, always the same way | measure three lengths with a caliper |
| 2 | joints turn around their exact axis, no play | up to 1 or 2° | wiggle each joint, look at the photos |
| 3 | the parts don't bend | small, it's a light arm | `left` of the solver grows with reach |
| 4 | the lens has 55° and no distortion | all points shift a little | chessboard |
| 5 | the arm is alone and whole in the picture | the network guesses | – |
| 6 | the base stands still. On a soft rug it rocks | 1° of rocking doubles the error if pictures share one camera, none if each is solved alone (sim) | solve each picture alone, or put it on a board |
| 7 | the simulated webcam is like the C270 | the network fails on real photos | the judge and the numbers in `pictures.md` |
| 8 | hand measurements are good to about 1° | the result can't be better than the ruler | measure twice |
| 9 | real cables look like ours | points get lost | photos of the finished arm |

## 13. What may be written
- "Simulated" or "real" with every number, how many pictures or poses, and which solver.
- Ten poses are 60 angles: the average is good to about 10%, a single joint to about 25%. No claim finer than that.
- Small tests on tiny pictures (`try_patterns.py`) show a direction, not the accuracy of the final network.
- Everything that was tried goes in, also what failed. `log.md` is the source.
- **Say who did what:** the pictures, the code and the judging of the pictures were done by Claude, the arm, the measuring and the decisions by Mark. A judge that belongs to the maker isn't independent: that's why the last word has the test on real photos.
- `home_floor` and `home_desk` were modelled after seven phone photos of the room where it is tested. `general` was not. Mark's room was known to the maker while `general` was built: say that too.
- "First" and "new" only after a fresh search for earlier work, with its date.
- Before publishing: check the licences of the tools, the surrounding photos and the pretrained weights, and list them.
