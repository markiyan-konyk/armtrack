# For Claude Code

Read `docs/brief.md`, `docs/plan.md`, `docs/training.md` and the end of `docs/log.md` first. Read the other docs when you get to their topic. Mark has already answered the questions in `docs/questions.md`: don't ask them again.

## The project in three lines
- A network finds 36 points of the arm in a webcam picture. `armtrack/solve.py` turns them into joint angles and the camera's place.
- It is trained only on simulated pictures. The bet: Claude writes and tunes simulated rooms so well that they pass for real 720p webcam photos.
- First something that works for Mark's arm in Mark's home. Then a tool for other people's arms. Then maybe an article.

## Work until it's finished
- `docs/plan.md` is the work list. Take the first open step, do it, prove it, tick it, commit, take the next one. Don't stop to report or to ask if you should go on.
- **Mark's hands needed?** Write it in `docs/waiting.md` with the exact command, and go on with the next step that doesn't need him.
- **Not sure?** Choose the simplest way that can be undone, write one line about it in `log.md`, go on.
- Before a long job: measure one picture or one epoch, say how long all of it takes, test it small. Then start it in the background, able to carry on after a crash, and do other work meanwhile. One job at a time on the graphics card.
- After each step: half a page in `docs/log.md` in plain words. What was built, why this way, the numbers, what failed. Mark learns the project from it, and the next session starts from it.
- Disk: this project with its caches stays under 60 GB, and 15 GB always stay free. Check with `df` before a long job. Keep only the best weights of each run.
- Tried the same thing three times without progress? Write down what you know and try another way.
- One job on the graphics card at a time, started with `nohup` and a log file: drawing and long trainings must go on when this session ends.
- Commit after every step, on `main`, with a short message. Never commit pictures, weights or anything from `private/`.

## Everything must be true
This will be published. `docs/spec.md` is the law.
- Say "simulated" or "real" with every number, on how many pictures, and which solver. No number without a file it comes from.
- If the code changes, change `spec.md` in the same commit. `tests/test_spec.py` watches some of it.
- Bad results and failed tries go into the log like good ones.
- A result that looks too good is a bug until you've shown it isn't: check for test pictures in the training set, wrong answers, and answers that leak through the cut-out.

## Pictures
- **Be harsh.** The default answer is "not good enough". See "The judge" in `docs/pictures.md`. Never praise them, never average away a bad score.
- **If Mark can't read the pose in a picture, the network can't either.** Such pictures are thrown away (`CLEAR`).
- **Light must differ in every picture:** direction, height, hardness, colour, number of lamps. Mark noticed when it didn't. `tools/report.py` shows it.
- The whole arm is in every picture, and the camera is always on the front half of a sphere around the shoulder.
- After any change to a renderer: draw 8 pictures with the points on top and look at them. Every picture can be made again from its number: keep it so.

## Don't cheat
- Real photos are never used for training, not even as a wall or a table texture. They are only looked at and measured.
- Always keep two trainings apart: `general` never sees a scene modelled on Mark's home, `home` does. Report both.
- Never choose anything using the ten measured poses, and never open `private/truth/`. They are scored once per release.
- Photos of Mark's home stay in `private/` (git-ignored). Never commit them, never put them in the README without asking.

## Style
Short code, short docs, hardly any comments, as few libraries as possible. Plain words. No emojis.

## Facts
- Metres, radians. X is the arm's front, Z up, Z = 0 the table. The shoulder is at (0, 0, 0.080). All joints 0: arm straight out to the front.
- Joints: base, shoulder, elbow, forearm, wrist, tool, gripper. Positive: left, up, up, roll, up, roll, open.
- The arm in `robot/` is the small light one, with two elbow servos, from the CAD "Six-axis MG90S robot arm". Don't edit its geometry.
- Camera axes as in OpenCV. Pictures are 1280 x 720; files hold the square around the arm. Points are in pixels of the full picture: subtract `crop`.
- The arm will most likely stand on a soft, patterned rug. So solve each picture alone, not many with one camera (`findings.md`).
- One camera: Logitech C270. The arm: matte grey PLA, black MG90S servos, silver bolts, brown-red-orange cables at the back.
- Blender needs Python 3.13, so it runs through `uv` (see README).
- The servos never report their position. A stuck servo burns in seconds: don't hold poses under load, switch off between series. Never move the real arm without Mark there.
- Machine: Ubuntu 24.04, RTX 4060 laptop, 8 GB.

## Check
`python -m pytest -q` before every commit.
