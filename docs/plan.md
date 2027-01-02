# The plan

This is the work list. Claude ticks a step only when its proof is in `log.md`. A new session starts at the first open step.
**M** = needs Mark: put it in `waiting.md` and go on with something else.

## Now: finished by 8 Jan 2027
Agreed with Mark on 30 Dec. Only this, in this order. Everything else below is **later**.

| Day | The laptop | Mark | Proof |
|---|---|---|---|
| Wed 30 Dec | simple pictures (2.1). One round of better pictures (2.2), then the realistic ones overnight (2.3) | | `report.md` of every set |
| Thu 31 Dec | write and test `learning/`. At night the first CNN, on both kinds of pictures (3.1, 3.3) | | `solve.blind` on `val` |
| 1 to 4 Jan | look at its worst pictures. Nights: the same CNN on simple only, on realistic only | puts the arm together, builds a camera holder | the table S / R / M |
| 5 Jan | real photos, fix the worst (4.1). `home` if a night is free | 10 photos of the arm | the drawn arm lies on the real one |
| 6 and 7 Jan | score once (4.3), pictures for the video (4.4) | ten poses, measured twice, and the video | the table on real photos |
| 8 Jan | README, results, text for the portfolio | reads it | he likes it |

- **The arm isn't ready by 5 Jan?** Publish with simulated results, say so, and do the real test later.
- **Disk:** simple 10 GB, realistic 5 GB, weights under 2 GB, Python 8 GB.
- **Heat:** power-saver mode. The training stops by itself when it gets too hot, and can be paused.
- **Biggest risks:** the pictures aren't real enough (one round only), the arm is late, one training per kind can't tell small differences from luck.

## 1. Start
- [x] **1.1 Speed.** Tests pass. Blender says `drawn by the GPU`. Seconds per realistic picture with 1 and 2 Blenders, simple pictures per second with 6 and 12 workers, training pictures per second of a ResNet-18 at 384. *Proof: a table, and the dates when drawing and training will be done.*
- [x] **1.2 Look first.** 20 pictures of every set with the points drawn on top. *Proof: they were looked at one by one, faults listed.*

## 2. Pictures
- [x] **2.1 Simple:** `python tools/make.py simple simple_test` in the background. Meanwhile write `learning/`. *Proof: `report.md`.*
- [ ] **2.2 Better pictures: one round now, two more later** (the loop in `pictures.md`), **before** the 20,000: afterwards it is too late. Compare with the phone photos, or with the C270 if they are there. Light must stay different in every picture. *Proof: scores of every round in `log.md`, side by side in `private/rounds/`, `git tag round-3`, `round-4`...*
- [x] **2.3 Realistic:** `python tools/make.py val test realistic home_test home`, overnight. *Proof: `report.md` of each. Main light from all sides, nothing above 40% in one kind of room light.*
- [x] **2.4 200,000 realistic pictures** (Mark, 31 Dec): 18,794 from `realistic` and 181,628 from `more`, done 1 Jan 22:11, with harder light, new places and more angles. Runs by itself: `runs/draw.sh`, log `runs/draw.out`. Pause: `touch runs/STOP_DRAWING`. Carry on: `rm runs/STOP_DRAWING; nohup setsid ~/armtrack/runs/draw.sh > /dev/null 2>&1 &`. Any time before the end, what is there can be trained on. No training until Mark decides: he wants to try realistic pictures only. *Proof: `report.md` of `more` and `more_test`.*

## 3. Training, as in `training.md`
- [x] **3.1 `learning/`** with family 1 (heatmaps on a ResNet), tested: it learns 100 pictures by heart. The other 11 families later.
- [ ] **3.2 (later) Step 1:** everybody, wide. Can start with S while the realistic ones are drawn only if both fit on the card: otherwise wait.
- [ ] **3.3 A first usable network:** ResNet-18, 384 pixels, on M (done: 1.93°). Then the same on S (done: 3.24°). **Then stop and decide with Mark:** is R worth a training, are more realistic pictures worth drawing, does a better network gain more from them? Don't start R before that. **Mark's plan for it:** continue from `first_S` with 5,000 realistic pictures, then 10,000, 15,000, all 18,794 (`--start runs/first_S --limit realistic=5000`): no new drawing needed. Each one from `first_S` and equally long, so that only the number of pictures differs.
- [x] **3.3b The angle test:** both networks from 104 directions, on a page with 3D domes (`python learning/dome.py runs/first_S runs/first_M`). *Proof: `pictures/dome/index.html`.* *Proof: `solve.blind` on `val` under 5°.*
- [ ] **3.4 (later) Steps 2 and 3.** *Proof: `docs/results.md`.*
- [ ] **3.5 (later) Steps 4 and 5:** how many pictures, and draw more while it pays off.
- [ ] **3.6 (later) Steps 6 and 7:** `home`, the team, the fast one.
- [ ] **3.7 (later) Leave one out,** with the winner: without patterns, cables, rooms, varied light, webcam filters.

## 4. The real arm
- [ ] **4.1 Photos of the arm (M),** no truth yet. *Proof: the drawn arm lies on the real one, the ten worst shown, the checks of `truth.md`.*
- [ ] **4.2 (later, until then by hand) A finder** for the square around the arm in a full picture.
- [ ] **4.3 The ten poses (M).** *Proof: the table family × category on real photos. First hope: under 5°. Goal: under 3°.*
- [ ] **4.4 The demo (M).** Where the arm should be, drawn as a ghost over where it is, with the angles next to it. *Proof: a 30-second video, the README.*

## 5. Later: the main question of the article
**Does each round of Claude improving the pictures lower the error on real photos?**
- [ ] **5.1** 5,000 pictures from each version of the renderer: round 1 (`rounds/1.zip`, unpack it outside the repo), round 2 (the first commit), and every tag after it. Same poses and cameras where the code allows, same network, same steps, 3 seeds.
- [ ] **5.2** Table on `test` and on real photos (**M**), with Claude's time, tokens and drawing time for each round.
- [ ] **5.3** Search for earlier work again, with the date. Read arXiv 1809.10790, 2608.09691, 2611.34671, 2612.34577 and say in `papers.md` how we differ. Then a draft that follows section 13 of `spec.md`.

## 6. Later
- [ ] **6.1 Live correction,** in simulation first, then on the arm (**M**).
- [ ] **6.2 A tool:** give it the 3D model of an arm and a webcam.

## Drawing fast
Only if 1.1 says it takes too long. What isn't free must be tested: train twice on 5,000 pictures, with and without.
- Draw realistic pictures at 384 instead of the webcam's size, webcam filters scaled along: 2.4 times faster on the CPU.
- One light at a time (Cycles light groups): one drawing gives many correct mixes of lamp and window.
- Keep Blender's compiled kernels and the denoiser on the graphics card.
- Don't draw and throw away: 200,000 simple ones need about 10 GB, 27,500 realistic ones about 5.

## Training fast
- Pretrained networks, 16-bit numbers, `channels_last`, `torch.compile`.
- Decoding, `webcam.py`, turning and cropping on the graphics card. Several loading processes, small files in memory. The card must be busy more than 90% of the time (`nvidia-smi`).
- One-cycle learning rate, averaged weights, stop when it doesn't get better.
- **Draw what it gets wrong:** when more pictures are drawn, half of them at the poses, lights, places and camera angles with the biggest error.

## Credits
The laptop draws and trains for free. Credits go into thinking, looking at pictures and writing code. Don't watch long jobs: start them, do other work, look again when they are done.
If a real photo of the arm arrives, do 4.1 with the best network there is: it tells more than a week of simulation.

## What could stop it
- **The pictures aren't real enough.** Look at the worst real photos and fix the pictures, not the network.
- **The rug.** Its pattern looks like the arm, and it is soft. See `pictures.md` and the rocking base in `findings.md`.
- **The arm doesn't hold a pose.** It doesn't have to: it can be switched off and propped up.
- **The arm on the floor isn't the arm in the model,** for example only one elbow servo. Then `robot/` must be exported again **before 2.1**.
