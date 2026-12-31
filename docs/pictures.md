# Pictures

`render/realistic.py` draws them with Blender: one square around the arm, at the webcam's own pixel size, then `webcam.py` adds what a cheap webcam does. `render/quick.py` is the fast and simple version. Both write the same `answers.jsonl`, with every choice that was made. All ranges are in `spec.md`.

![The answers drawn on top](answers.jpg)

| File | What it does |
|---|---|
| `rooms.py` | places, tables, floors, walls, lights, screens, furniture, things |
| `patterns.py` | nine kinds of patterns for rugs, mats, tablecloths, tiles, wallpaper. And `diamonds`, after Mark's rug |
| `cables.py` | nine servo cables, extension plugs, USB, power. `mess` from 0 (tied) to 1 (jungle) |
| `webcam.py` | brightness, white balance, blur, motion, grain, sharpening, JPEG |
| `blend.py` | shapes, materials, lamps |

## The loop that makes them real
This is the main work, and what makes the project new.

1. Take 8 real photos and draw 8 pictures of similar scenes. Put them side by side.
2. Judge them (below). List every difference, biggest first.
3. Fix the top three in the code. Measure too: grain in flat areas, brightness, colours, sharpness of edges.
4. Write the round down in `log.md`: what was wrong, what changed, how the scores moved. That is the article's data. Also write down the rounds that didn't help.

## The judge
Start from "not good enough" and look for proof. Done by a fresh agent that hasn't seen the code and doesn't know which picture is which.

**Give 0 to 10 for each,** with the one thing that gives it away first: light, materials, arm, cables, background, webcam look, variety. 10 means: can't be told from Mark's photos. **The verdict is the lowest score, not the average.**

- Under 5: don't train on it, except to find bugs.
- 5 or 6: good enough for a first network.
- 7 or more: good enough for the network that counts.

**And with numbers,** so that nobody fools himself:
- A small classifier on DINOv2 features, real against simulated. 50% right means it can't tell them apart. It will start near 100%: watch it fall, and look at what it uses.
- Grain, sharpness, brightness and colours of the real photos must lie inside the range of the simulated ones, not at its edge.
- Variety: `tools/report.py`. No two backgrounds alike.

The last word has the score on real photos. Beautiful pictures that don't lower it are a waste.

**30 Dec, two fresh judges, blind:** 8 of Mark's webcam photos mixed with 8 simulated pictures each time. Both judges told all 16 apart. The photos show Mark's old arm, another model, so the arm itself could give it away.

| Lowest score of any picture | Light | Materials | Arm | Cables | Background | Webcam look | **Verdict** |
|---|---|---|---|---|---|---|---|
| first try of round 3 | 3 | 2 | 2 | 2 | 1 | 1 | **1** |
| after its list was worked off | 2 | 1 | 2 | 2 | 1 | 2 | **1** |

The second judge's overall scores were 4, 3, 4, 4, 2, 3. After it came calmer wood and dust, a power supply with wires, more things: not judged again. By the rule above that is still "only to find bugs". The pictures are drawn anyway, because Mark wants a first network by the deadline: real photos will say how bad it is.

**Verdict of 29 Dec, evening: 4 of 10.** Judged by the Claude that made them, against seven phone photos of Mark's room, without the arm in them. So take it as a first guess and judge again with a fresh agent.

| | | What gives it away |
|---|---|---|
| Light | 7 | the lamp and its hard shadow look right. Mark saw it: on the rug it was always the same warm lamp from the same height. Changed on 30 Dec, not judged again yet |
| Cables | 6 | they stand up like stiff wire, too even and shiny, some cut through parts |
| Arm | 6 | too perfect: no dust, no stringing, no label on the servos, layer lines hardly seen |
| Variety | 6 | many patterns, but the same twenty things over and over |
| Materials | 5 | the rug is close to his in pattern and colour, but flat, without real loops. His black table comes out too bright and too brown |
| Background | 5 | furniture is rough, most things have one plain colour, nothing has wear |
| Webcam look | 4 | made up. No photo from the C270 to compare with yet |

By the rule above, a 4 means: only to find bugs. That's why step 2.2 of the plan comes before the 20,000. **The webcam look can't rise without photos from the C270.** Until they are there, leave that line out, say so, and work on the others.

## Patterns
The hardest background is a rug like Mark's: the same greys as the arm, and lines as wide as its parts. The cure is variety: when the background is different in every picture, only the arm is worth learning. That works, at least in simulation: see `findings.md`.

`tools/try_patterns.py` measures how much a pattern disturbs: same arm, different backgrounds, how far do the points move? Repeat the idea with every new network.

## Readable
A person must be able to see which part points where. If not, the network only guesses, and learns to guess.

- `webcam.py` measures `clear`: how much the brightness changes around the points, against the grain. Below `CLEAR` a picture is thrown away.
- At most 1 m away. Further, and the arm gets too small.
- The grain is a guess until `noise.csv` from the C270 is there (`tools/shoot.py`).
- For the real photos: the arm stands still, so `shoot.py` averages 12 pictures. That took the grain from 4.0 to 1.2 in a test with a made-up camera.
- When showing pictures to Mark: at their real size, at most four at once.

## Home and general
`home_floor` and `home_desk` are modelled in Blender after Mark's photos. Nothing is copied from the photos.

- `general` networks are trained without them, and without the `diamonds` pattern. `home` networks also get the set `home` (`tools/make.py`).
- Both get the same real photos as a test. If `general` is almost as good, the method works in rooms it has never seen. If not, that is the honest answer.
- The test photos come from other days and other camera places than the photos used for modelling.
- Set brightness, grain and blur after the C270 for both.

## Wanted
Done in the second round (`render/more.py`, 31 Dec 2026, not judged against real photos yet): workshop, kitchen, lab, living room with sofa and curtains, garage, garden; spools, plants, headphones; strip lights, hard lamps, desk lamps, sun through blinds, screens at night, mixed colours. Still open:

**Places:** IKEA-like tables with rounded edges, wear, rings, scratches; bamboo, glass; mats with a stitched edge; headphones, papers, tools, printer spools, plants; a hand or arm at the edge of the picture; corners, sockets, curtains, doors, sofas; herringbone floors. Later: workshop, lab bench, kitchen, more outdoors.

**Light:** hard sun through a window, strip lights, spots, the glow of a screen at night, colours mixed in one picture.

**Arm:** dust, stringing, small gaps. Horns and joints up to 2° loose, parts bent by 1 mm: the real arm isn't the CAD.

**Cables:** zip ties, black sleeve, cables that hang in front of a servo.

**Camera:** lens distortion, some pictures with a hand or a cup in front.

## Known faults of today's pictures
- cables can cut through parts and stand up like stiff wire
- the rug is a flat board with a bumpy look: no real loops, no waves in its edge
- bright spots have no glow around them, servos are smoky but not see-through
- beds, slippers and chairs are rough shapes, most things have one plain colour
- no lens distortion: correct the real photos with a chessboard instead
- stone and concrete: the clouds in them are sometimes so big that they look like smoke
- only 8 outdoor surroundings, all from Blender. Free ones: polyhaven.com, into `rooms/`

Worth a look: Infinigen Indoors (makes whole rooms in Blender, BSD licence), Poly Haven and ambientCG (free textures and things).
