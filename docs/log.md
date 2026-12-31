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
