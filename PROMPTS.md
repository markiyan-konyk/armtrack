# From this folder to a repo that works by itself

## Once
In a terminal on Ubuntu, in this folder:

```
git init -b main && git add -A && git commit -m "Starting point"
gh repo create armtrack --private --source . --push
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt uv
python -m pytest -q
```

12 tests must pass. `git status` must not show `private/`: your photos stay on your laptop.

**Then get the laptop ready for the night:** charger in, lid open, and start Claude Code so that Linux doesn't go to sleep:

```
systemd-inhibit --what=sleep:idle claude
```

The line at the bottom should say auto mode. If not, press Shift+Tab until it does. Otherwise it stops at the first question.

**Credits:** `/usage` shows what is left, `/usage-credits` opens the page where you switch them on and set a limit for the month. Set one that you can live with.

## 0. The grilling
Before the long one, once. It draws pictures while you talk:

```
Read CLAUDE.md and everything in docs/. Do steps 1.1 and 1.2 of docs/plan.md and show me the pictures. If they are fine, start step 2.1 in the background with nohup. While it draws, grill me before building anything else. For this session only, ignore the rule about not asking. One question at a time, most important first, each with your recommendation and what changes if I choose differently. Use the measured times. Cover: the real arm and what is printed, webcam photos and room, the picture sets, the networks and how the time is split, the day uni starts and how many hours a day the laptop can work, the ten-pose test, what counts as done, credits, publishing, what you may decide alone. Don't repeat what docs/questions.md settles, but attack answers that are vague, risky or contradict each other. Stop when no answer would change the plan. Then write my answers into docs/questions.md, update plan.md, training.md, spec.md and waiting.md, and show me the final plan on one page: steps, dates, proof for each, disk space, risks. Wait for my OK, then commit and tag it round-2.
```

## 1. The long one
Paste this. It keeps going, step by step, until everything that doesn't need you is done.

```
/goal Every step of docs/plan.md in parts 1, 2, 3 and 5 that doesn't need Mark, and 4.2, is ticked, or marked as given up with the reason after three really different tries. For every ticked step docs/log.md has the numbers, how they were measured and what failed, and Claude has shown the final table of that step in the conversation. All 12 families of docs/training.md were tuned on all three kinds of data with the same time on the graphics card, or every budget was shrunk by the same written factor. docs/results.md is made by a program from runs/. `python -m pytest -q` passes and `git status` is clean and pushed. docs/spec.md says exactly what the code does. docs/waiting.md lists what Mark must do, with exact commands. How: follow CLAUDE.md. Take the first open step and work without asking. Start long jobs with nohup so that they survive this session, and do other work meanwhile. Never read private/truth, never train on or choose with real photos, never commit anything from private/. If new photos appear in private/photos, first do what they make possible (2.2 with the C270, 4.1 with the arm). Don't tick a step because it is hard or long.
```

- **Look in once a day:** read the end of `docs/log.md` and `docs/waiting.md`. Type `/goal` to see how it's going.
- **It stopped?** At a usage limit it waits and goes on by itself, as long as the terminal stays open. If the credits run out, the goal is cleared: top up, then paste it again. It starts at the first open step.
- **The laptop restarted?** `systemd-inhibit --what=sleep:idle claude --continue`. The goal comes back.
- **The conversation gets long and slow?** After a finished step: `/clear`, then paste the goal again. Everything it needs is in the files.

## 2. A harsh second opinion
Every few days, in a second terminal, so that the one who made it doesn't judge it:

```
You haven't seen this project before and you don't trust it. Read docs/spec.md, docs/findings.md and docs/log.md. Look for claims without proof, numbers that don't match the files in runs/, test pictures that got into training, places where the code differs from the spec, and results that look too good. Then compare 12 simulated pictures with the real photos in private/photos and score them as docs/pictures.md says. Write what you find to docs/review.md, worst first, and change nothing else.
```

Then in the first terminal: `Read docs/review.md and fix it, worst first.`

## 3. When the arm is printed
```
The arm stands on the rug in front of the C270. Do step 4.1 of docs/plan.md: tell me exactly what to do, one step at a time, take the photos with me, run the best networks and draw the solved arm over each photo. Show me the ten worst. Then list what differs between the real photos and ours, and fix the pictures.
```

## 4. The ten poses
```
Do step 4.3 of docs/plan.md. Give me the ten poses, a small tool to draw lines on my phone photos and read the angles, and private/truth/angles.csv to fill in. Don't show me what the networks say until I've measured everything twice. Then score all finalists once and write it up as docs/spec.md section 11 says.
```

## 5. The demo
```
Do step 4.4 of docs/plan.md.
```

---

## Which photos
The seven phone photos are already in `private/photos/phone`. Now the same with the C270, because its look is what counts: `python tools/shoot.py private/photos/floor`, then the same with `desk`.

- **Without the arm, now:** about 10 of the rug and 5 of the desk, from places where the webcam could stand: 40 to 80 cm away. By day, in the evening with the ceiling lamp, and with a lamp close by.
- **With the arm, when it's printed:** the same places, about 10 poses, moved by hand and switched off.
- A lamp near the arm helps a lot: less grain, clearer edges.
