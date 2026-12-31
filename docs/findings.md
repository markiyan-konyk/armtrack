# What we know

All of it simulated, before the real network was trained.

## Patterns
**A network trained on plain backgrounds falls apart on a rug like Mark's. Training on many other patterns cures it, without ever seeing the rug.** Two small networks, the same 4,000 simulated arms, 128 × 128 pixels, 2,400 steps, tested on 300 arms neither has seen. The miss is in % of the picture's width:

| Trained on | Tested on plain | on patterns | on the rug's pattern |
|---|---|---|---|
| plain backgrounds | 2.2% | 8.4% | **13.8%**, 61% of the points lost |
| many patterns, never the rug | 2.4% | 2.5% | **2.5%**, 7% lost |

Lost: more than 10% of the picture away. One training each, tiny pictures: it shows the direction, not the final accuracy. Repeat it with the real network.

**Done again** the same evening with `tools/try_patterns.py` as it is now, smaller (2,000 arms, 900 steps), and also tested on realistic Blender pictures:

| Trained on | plain | patterns | the rug's pattern | 6 Blender pictures of the rug | 21 other Blender pictures |
|---|---|---|---|---|---|
| plain backgrounds | 3.3% | 10.4% | 15.1% | 20.1% | 8 to 10% |
| many patterns, never the rug | 3.7% | 4.0% | 4.0% | 7.6% | 7 to 9% |

- The same result twice: 13.8% → 2.5%, and 15.1% → 4.0%.
- **Pasted backgrounds aren't enough.** On the realistic pictures, with real shadows, lamps and dark parts, the better network still misses two to three times as much as on its own kind. If a jump from simple to realistic simulated pictures already costs that much, the jump to real photos won't be free either. That's the reason for the realistic pictures. (Few pictures and a short training: a hint, not a proof.)

## The geometry
`armtrack/solve.py`. 24 random front cameras, 20 poses each, camera place unknown, focal length known, 36 points of which about 23 are seen:

| Points off by (in the 384 cut-out) | Asked angles off by up to | Joints | Hand |
|---|---|---|---|
| 1 px | 30° | 0.7° | 45 → 0.8 mm |
| 2 px | 30° | 1.3° | 45 → 1.7 mm |
| 3 px | 30° | 1.9° | 45 → 2.4 mm |

No failure in 144 tries. This is the best case: errors were random and independent, and the arm was exactly the CAD. A network's errors aren't like that. The tool roll is the hardest joint of the arm itself (2.3° at 2 px), the gripper is worse (4°).

**Fewer pictures work too.** Average over the six joints, points 2 px off:

| | Error |
|---|---|
| one camera place, ten poses together, asked angles up to 20° off | 1.1° |
| a single picture, asked angles up to 20° off | 1.4° |
| five pictures of the same pose from five places, the middle answer | 0.8° |
| a single picture and **no first guess at all** (8 random starts, 0.09 s) | 1.3° typical, 1% clearly wrong |

**A base that rocks spoils the shared camera.** On soft pile the arm tilts a little with every pose. 8 cameras, 12 poses each, points 2 px off, cameras 50 to 80 cm away:

| The base rocks by | all pictures share one camera | each picture alone |
|---|---|---|
| 0° | 0.7° | 0.9° |
| 1° | 1.6° | 0.9° |
| 2° | 2.7° | 0.9° |
| 4° | 5.2° | 0.9° |

So on the rug: solve each picture alone. It costs almost nothing. Or put the arm on a board.

**Points along the middle of the arm aren't enough.** They can't show the forearm or the tool rolling. That's why the points sit on the corners of the servos.

## Other
**A single ArUco sticker** at 60 cm, 720p, 400 pictures, with a wider lens than the C270 (so expect a little better): 20 mm gives 1.2 mm in distance and 0.8° in tilt, 30 mm gives 0.6 mm and 0.4°. About 1 in 10 of the 20 mm ones is tilted by 13° or more.

**Stickers are often hidden.** One front camera sees the six tiles well enough in 5% of poses. See `truth.md`.

**The answers are right.** The points in `answers.jsonl` and Blender's own camera agree within 0.03 pixels.

**Random poses** touch something 6% of the time; `Arm.possible` throws those away.

**Best views.** 1,800 views, 60 random poses for each camera place, 60 cm away, points 2 px off, `solve.blind` as it was until 31 Dec: typical error 1.1 to 1.3° between 20 and 45° to the side and 30 to 60° up, 1.6 to 1.7° fully from the side and low, where about 10% are clearly wrong. Geometry only, no network.

**Where the time goes.** Building a room takes under 1 second, the ray tracing nearly all the rest. So several cameras per room save nothing here. Three pictures on two CPU cores:

| Light samples | Time | Difference from 64 samples, of 255 |
|---|---|---|
| 32 | 25 to 56 s | 0.9 to 1.4 |
| **8 (now used)** | 8 to 17 s | 1.4 to 2.3 |
| 4 | 5 to 11 s | 1.6 to 3.1 |
| 8, and drawn at 384 pixels | 5 to 6 s | not compared |

At 8 samples no difference could be seen by eye. Drawing at 384 pixels is another 2.4 times faster, but the webcam filters then need other sizes. Not measured on the 4060. `webcam.py` takes about 33 ms per picture. Two cores, no graphics card: about 10 to 19 s per picture with 8 samples.

**A simple picture** (`quick.py`) takes 0.5 s of one core here without a graphics card: 0.42 s drawing, 0.09 s background and the rest. A graphics card takes over the first part.

## Not known
- anything about real photos
- time per picture and per epoch on the 4060
- how much the real arm differs from the CAD
