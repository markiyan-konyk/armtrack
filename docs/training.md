# The training plan

The question: which network, trained on which pictures, reads the joint angles best on real photos? Everybody gets a fair chance: every kind of network, on every kind of data, tuned on its own.

## First, until 8 Jan 2027
Decided with Mark on 30 Dec: one simple CNN before anything big.
- Family 1 with a ResNet-18 at 384 pixels and the usual settings, **not tuned**. The same number of steps on **M**, then **S**, then **R**. One seed each.
- So the first table can show big differences between the kinds of pictures, not small ones: say "one training each" next to it.
- `val` to choose, `test` once at the end.
- Everything below is the big comparison, for later. With the measured speed its steps 0 to 4 and 6 need about 340 hours of the card with networks as fast as a ResNet-18, up to twice that with bigger ones.

## The data (`tools/make.py`)
| Set | Pictures | For |
|---|---|---|
| `simple` | 200,000 | training |
| `realistic` | 20,000 | training. More only if it pays off (step 5) |
| `home` | 5,000 | training of `home` networks only: rooms like Mark's |
| `val` | 1,000 realistic, evenly spread cameras | **choosing**: every decision is made on this set |
| `test`, `simple_test`, `home_test` | 1,000, 1,000, 500 | looked at once, at the very end |
| real photos | from Mark | the last word. Never for training or choosing |

**Three categories**
- **S** only simple pictures
- **R** only realistic pictures
- **M** both. How much of each, and whether they are mixed or simple comes first and realistic after, is tuned like any other setting

All three are chosen on the same realistic `val`. Otherwise S would be tuned for a world that doesn't exist.

## The networks
Every family has its own row in every table. Pretrained weights where they exist (`timm`).

| | Family | What is tuned inside it |
|---|---|---|
| 1 | Heatmaps on a ResNet (SimpleBaseline, our default) | 18, 34, 50; 1 to 3 upsampling layers, 64 to 256 wide |
| 2 | Heatmaps on a modern CNN | ConvNeXt V2 (atto to tiny), EfficientNetV2, RegNet, MobileNetV4 |
| 3 | HRNet | W18, W32 |
| 4 | U-Net from zero | depth 3 to 5, 24 to 96 wide |
| 5 | Stacked hourglass (CRAVES) | 1, 2, 4 stacks, 128 or 256 wide |
| 6 | DREAM | VGG-19 or ResNet encoder, map size |
| 7 | Heatmaps on a vision transformer (ViTPose style) | DINOv2 or DINOv3 small and base, how many layers are trained |
| 8 | SimCC (RTMPose style): two lines instead of a map | encoder from 1, 2 or 7, how fine the lines are |
| 9 | Point queries: a small transformer asks for each point | 2 to 6 layers, encoder from 1, 2 or 7 |
| 10 | Angles directly, no points, no solver | any encoder; angles as sine and cosine or as 6 numbers per part |
| 11 | Points and angles together (RoboPEPP idea) | encoder, how much each loss counts |
| 12 | Correct a guess (RoboPose idea) | photo and drawing of the guess, 1 to 4 rounds, starts from the best of 1 to 9 |

One code base: encoder + neck + head, so that all of them share data, changes, loss options and scoring. Families 10 to 12 need a bit extra.

**Tuned for everyone:** input size (256, 320, 384, 448), learning rate, weight decay, warm-up, batch size, optimizer (AdamW, Muon), loss, width of the target spots, dropout, averaged weights, how strong each change is (webcam, turn, crop, colour, covered patches), how much hidden points count. For M: share of realistic pictures in a batch (10 to 90%), mixed or one after the other.
**Always:** no mirroring (left and right servos would swap), 16-bit numbers, a "how sure am I" for every point, given to the solver.

## What makes it fair
1. **Same time on the graphics card** for every family in every category, not the same number of trials. Fast networks may try more.
2. Same `val`, same solver (`solve.blind`), same score: the average error of the six joints, each error counted as 30° at most.
3. First a trial with the settings of the original paper, so that no family loses because of a silly start.
4. Three seeds for everything in a final table: average and spread. If two spreads overlap, call it a draw.
5. A crash or a bug in a family is fixed and its time is given back. Write it in the log.
6. `test` and the ten poses are opened once, after everything is chosen.

## The steps
| | Step | Time on the card |
|---|---|---|
| 0 | **Does it learn at all?** Every family learns 100 pictures by heart. Who can't, has a bug | 2 h |
| 1 | **Everybody, wide.** 12 families × 3 categories × 2 h. Optuna, many short trials, bad ones stopped early (`HyperbandPruner`) | 72 h |
| 2 | **The best four of each category, deep.** 4 × 3 × 6 h, starting from what step 1 found, longer trials | 72 h |
| 3 | **Finals.** The best two of each category, full training, 3 seeds | 18 trainings |
| 4 | **How many pictures?** The winner of each category on 2,500 / 5,000 / 10,000 / 20,000 realistic and 12,500 / 50,000 / 200,000 simple ones. At the smallest and the largest amount the size of the network is tuned again: small data may want a small network | 12 trainings + 18 h |
| 5 | **More realistic pictures?** If going from 10,000 to 20,000 lowers the error by more than 10%, draw 20,000 more and repeat, for R and for M. Stop when it gives less than 10%, or when disk or time is over | open |
| 6 | **`home`.** The overall winner again, with the `home` pictures added | 3 trainings |
| 7 | **All together.** The best three as a team (average of their maps), to see what is left to gain. And the best one that runs at 10 pictures per second | 2 h |

**How long?** With *v* training pictures per second, a full training of 4 million pictures takes 4,000,000 / *v* / 3600 hours. Measured on 30 Dec: *v* is at most 215 for a ResNet-18 at 384, so 5.2 hours, and 92 for a ResNet-50, so 12 hours. Then:
- shrink all budgets of steps 1 and 2 by the **same** factor until it fits the time Mark has. Never drop a family quietly
- order: 0, 1, then 3 for the best so far. After that there is a usable network, and everything else makes it better
- drawing and training don't run at the same time: they share the card

## What comes out
- `runs/<name>/`: settings, commit, seed, curve, scores, best weights. Optuna's database `runs/optuna.db`. Everything can carry on after a crash.
- `docs/results.md`, made by a program from `runs/`: the table family × category, the curve error against number of pictures, error against the camera angle, the light and the pose, error against speed, and what mattered most (Optuna's importance).
- On real photos: the same table again. If the order changes there, that's the most interesting result of all.

## Traps
- An error that is much smaller on `simple_test` than on `val` says nothing. Only `val` counts.
- Hundreds of trials on one `val` find settings that fit just that set. That's why `test` exists: compare both at the end and report the difference.
- Pictures with neighbouring numbers in `simple` share patterns: split by blocks of 400, not one by one.
- `clean` pictures need `webcam`: with scale 1 for realistic ones, 384 / crop size for simple ones. Move it to the graphics card and check it against the original.
