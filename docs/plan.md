# The plan

This is the work list. Claude ticks a step only when its proof is in `log.md`. A new session starts at the first open step.
**M** = needs Mark: put it in `waiting.md` and go on with something else.

## 1. Start
- [x] **1.1 Speed.** Tests pass. Blender says `drawn by the GPU`. Seconds per realistic picture with 1 and 2 Blenders, simple pictures per second with 6 and 12 workers, training pictures per second of a ResNet-18 at 384. *Proof: a table, and the dates when drawing and training will be done.*
- [x] **1.2 Look first.** 20 pictures of every set with the points drawn on top. *Proof: they were looked at one by one, faults listed.*

## 2. Pictures
- [ ] **2.1 Simple:** `python tools/make.py simple simple_test` in the background. Meanwhile write `learning/`. *Proof: `report.md`.*
- [ ] **2.2 Three rounds of better pictures** (the loop in `pictures.md`), **before** the 20,000: afterwards it is too late. Compare with the phone photos, or with the C270 if they are there. Light must stay different in every picture. *Proof: scores of every round in `log.md`, side by side in `private/rounds/`, `git tag round-3`, `round-4`...*
- [ ] **2.3 Realistic:** `python tools/make.py val test realistic home_test home`, overnight. *Proof: `report.md` of each. Main light from all sides, nothing above 40% in one kind of room light.*

## 3. Training, as in `training.md`
- [ ] **3.1 `learning/`** with all 12 families, tested. Step 0. While pictures are drawn.
- [ ] **3.2 Step 1:** everybody, wide. Can start with S while the realistic ones are drawn only if both fit on the card: otherwise wait.
- [ ] **3.3 A first usable network:** finals for the best so far. *Proof: `solve.blind` on `val` under 5°.*
- [ ] **3.4 Steps 2 and 3.** *Proof: `docs/results.md`.*
- [ ] **3.5 Steps 4 and 5:** how many pictures, and draw more while it pays off.
- [ ] **3.6 Steps 6 and 7:** `home`, the team, the fast one.
- [ ] **3.7 Leave one out,** with the winner: without patterns, cables, rooms, varied light, webcam filters.

## 4. The real arm
- [ ] **4.1 Photos of the arm (M),** no truth yet. *Proof: the drawn arm lies on the real one, the ten worst shown, the checks of `truth.md`.*
- [ ] **4.2 A finder** for the square around the arm in a full picture.
- [ ] **4.3 The ten poses (M).** *Proof: the table family × category on real photos. First hope: under 5°. Goal: under 3°.*
- [ ] **4.4 The demo (M).** Where the arm should be, drawn as a ghost over where it is, with the angles next to it. *Proof: a 30-second video, the README.*

## 5. The main question of the article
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
