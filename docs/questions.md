# Mark's answers (29 Dec 2026)

| | Question | Answer |
|---|---|---|
| 1 | One or two elbow servos? | Two for now. They may be burnt, and there is one spare |
| 2 | Which webcam? | Logitech C270, the only one |
| 3 | Is the arm ready? | Printing now. Whether it holds a pose is unknown, and that is the point: compare the pose it holds with the one it was asked for |
| 4 | What is success? | Under 3° per joint. 1° would be ideal. The hand's place matters less |
| 5 | Live correction? | Later. Single photos first |
| 6 | What does Mark write? | As little as possible. Get it working |
| 7 | Portfolio or article? | Portfolio, then a tool, then maybe an article |
| 8 | Where is it tested? | At home, most likely on the floor, on the patterned rug. But not trained only for that |
| 9 | What is the truth? | Ten poses that he measures by hand. No stickers |
| 10 | Which arm? | The small light one from "Six-axis MG90S robot arm" |
| 11 | Where is the camera? | On the front half of a sphere around the shoulder, never behind. Many angles and directions of looking, the whole arm always in the picture |
| 12 | What worries him most? | Patterned backgrounds, and simulated pictures so grainy that he can't read them himself |
| 13 | How far should Claude Code go? | Work by itself until it's finished. He has credits and wants to use them on this |
| 14 | How many pictures? | 200,000 simple first, then 20,000 realistic, then all training. More realistic ones while it pays off |
| 15 | Which networks? | All kinds, tuned with Optuna in size, width and settings, separately for simple, realistic and mixed, so that it is fair. Then the best one of all |
| 16 | What else did he see? | The light on the rug was always the same. It must differ in every picture |
| 17 | Until when? | Finished, documented and in the portfolio by 8 Jan 2027 |

## The grilling, 30 Dec 2026
| | Question | Answer |
|---|---|---|
| 18 | Is the printed arm the one in the pictures? | Yes. All parts are printed in matte grey from this CAD, he is putting it together. All nine servos will be on it, alive or not. No sticker pads |
| 19 | Does a dead servo stop anything? | No. The test poses are set by hand, switched off |
| 20 | How much may the laptop work? | At night and when he is out. By day he needs it. He is worried about wearing it out: always power-saver mode, watch the temperature, everything can be paused |
| 21 | In which order? | All simple pictures, all realistic ones, one simple CNN. Then look at the result and decide. The big comparison of `training.md` is for later |
| 22 | What is done? | A network that reads the real arm, an honest error on ten poses, a table simple / realistic / mixed, a 30-second video, a clear README. A bad error is published too |
| 23 | Does the camera move? | No. He builds a holder. It can stand anywhere, but it stands still during a test. The blur in his photos of 30 Dec came from holding it by hand |
| 24 | Where is the test? | He spoke of his desk, cleaned up and with the cables tied tighter. So the desk first, the rug too if there is time |

## Assumed until he says otherwise
- It must work from 90 degrees left to 90 degrees right, from table height to nearly above, 35 cm to 1 m away.
- The gripper is reported apart from the six joints.
- 80 GB are free: the project with its caches stays under 60 GB, and 15 GB of the disk always stay free.
- The repo is public since 30 Dec 2026 (Mark decided). So nothing personal in any file, picture or commit message: no email, address, dates when he is home or away, or photos of his home.
