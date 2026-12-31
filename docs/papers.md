# Papers

Read on 29 Dec 2026, partly from summaries. Check a number in the paper before you publish it.

| Paper | Network and input | Pictures | Result |
|---|---|---|---|
| [CRAVES](https://arxiv.org/abs/1812.00725) (2019), [code](https://github.com/zuoym15/craves.ai) | 2-stack hourglass, 256 x 256, 17 points on 64 x 64 maps | 5,000 from Unreal, random light, camera and COCO backgrounds | $40 arm without sensors, 4 joints, 720p webcam: 7.1° per joint with simulation only, 4.8° after self-training on unlabelled video |
| [DREAM](https://arxiv.org/abs/1911.09231) (2020) | VGG-19 or ResNet, 640 x 480, maps at 1, 1/2 or 1/4 | about 100,000 per robot, 3 lights, random colours, things in the way | joint angles known, finds the camera. Trained only on simulation |
| [RoboPose](https://arxiv.org/abs/2104.09359) (2021) | ResNet-34 on photo and drawing, 3 rounds in training, 10 in use | 100,000 per robot, 44 GPUs | angles unknown. On the CRAVES arm 5.5° |
| [RoboPEPP](https://arxiv.org/abs/2411.17662) (2025), [code](https://github.com/raktimgg/RoboPEPP) | ViT, 224 x 224, points and angles | about 105,000 per robot | angles unknown, 3.8° on average. Leaves out the last joint |
| [Fiducial Exoskeletons](https://arxiv.org/abs/2601.08034) (2026) | none: one ArUco plate per link | none | $100 arm. 9 of 10 grasps instead of 4 after calibration from one picture |
| [Vision as Proprioception](https://arxiv.org/abs/2610.25288) (2026) | shared network that is told the robot's joints from its URDF | simulated, then online videos | humanoids, also ones it hasn't seen |
| [Infinigen Indoors](https://arxiv.org/abs/2406.11824) (2024) | | rooms made by rules in Blender | BSD licence |

**About the pictures: how many, and how realistic?** Read on 31 Dec 2026 in the papers themselves, only the passages about this.

| Paper | What they found |
|---|---|
| [DOPE](https://arxiv.org/abs/1809.10790) (2018) | Closest to our question, tested on real pictures, one object. Random unreal pictures only: 66.64 at best (300,000). Photorealistic only: 62.94 at best (600,000). 60,000 + 60,000 mixed: **77.00**. More of one kind didn't replace the other |
| [BOP 2020](https://arxiv.org/abs/2009.07378) | Real test pictures. 50,000 Blender pictures against 1 million pasted ones: 64.0 to 45.3, 68.5 to 42.4, 57.4 to 25.7 |
| [Tremblay](https://arxiv.org/abs/1804.06516) (2018) | Cars, unreal pictures only: no better after about 10,000 with pretrained weights, 50,000 without |
| [Hestness](https://arxiv.org/abs/1712.00409) (2017) | The error falls as a power of the number of pictures, by -0.07 to -0.35 in their problems: 5 to 22% less for twice as many. A better network moves the curve but doesn't make it steeper |
| [How much more data](https://arxiv.org/abs/2207.01725) (2022) | Guessing the need from a small part goes wrong, mostly too low. Better: collect in rounds and fit again |

**What this means for us:** with unknown angles, 4 to 5° is normal and 3.8° is the best above. Under 3° is ambitious. We have two advantages: we know the angles we asked for, and the camera stands still for many pictures.

CRAVES is the closest: cheap arm, no sensors, 720p webcam. Ours is different in the pictures, in using many frames to find the camera, and in using the asked angles.
