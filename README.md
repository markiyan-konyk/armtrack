# armtrack

Joint angles of a cheap robot arm from one webcam. No encoders, no markers, trained only on simulated pictures.

![Simulated webcam pictures](docs/look.jpg)

**Status:** the simulation, the renderers and the geometry work. The first network reads the six joints with an average error of 1.9° on 921 simulated pictures it never saw (`solve.blind`, each error counted as 30° at most). Nothing has been tested on real photos of the arm yet.

## Start

```
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt uv
python -m pytest -q
python render/quick.py quick 100        # simple pictures
uv run --no-project --python 3.13 --with bpy --with mujoco --with opencv-python-headless --with numpy render/realistic.py pictures 10
python tools/report.py pictures
python tools/make.py status              # the big sets of the plan
python learning/train.py first_M --sets simple=0.5 realistic=0.5     # pause it with: python learning/train.py pause
python learning/score.py runs/first_M val
python tools/live.py                     # both networks on the webcam, side by side
```

## Inside

| | |
|---|---|
| `robot/` | the arm: MuJoCo model, 36 points to find, sticker places |
| `armtrack/` | arm, camera, geometry solver, link to the real arm |
| `render/` | realistic pictures (Blender) and quick ones (MuJoCo) |
| `learning/` | data, networks, training, scoring |
| `tools/` | take photos with the webcam, draw all sets, count what is in the pictures, test how much patterns disturb |
| `firmware/` | for the Arduino Nano |
| `docs/` | [the goal](docs/brief.md), [the plan](docs/plan.md), [the training plan](docs/training.md), [**the spec**](docs/spec.md), [pictures](docs/pictures.md), [the ten-pose test](docs/truth.md), [what we know](docs/findings.md), [the log](docs/log.md), [the real arm](docs/arm.md), [experiments](docs/experiments.md), [papers](docs/papers.md), [Mark's answers](docs/questions.md), [waiting for Mark](docs/waiting.md) |

Working with Claude Code: [PROMPTS.md](PROMPTS.md)
