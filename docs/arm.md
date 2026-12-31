# The real arm

The small version of the CAD design "Six-axis MG90S robot arm", with **two** elbow servos. 144 mm reach from the shoulder, 169 g moving. If the print changes, ask Claude in the chat to export `robot/` again.

`firmware/arm/arm.ino` comes from [RoboArmAdventures](https://github.com/markiyan-konyk/RoboArmAdventures/tree/mujoco-base) with the joint limits of this arm. It compiles and runs on a simulated Nano, not yet on the real one. `armtrack/real.py` talks to it:

```python
from armtrack.real import RealArm
with RealArm("/dev/ttyUSB0") as arm:   # hold the arm: it snaps to its last pose
    arm.go([0, 1.6, -1.6, 0, -0.5, 0, 0.3])
```

| Joint | Range | Channel on the PCA9685 |
|---|---|---|
| base | -90 to 90 | 15 |
| shoulder, left and right | 0 to 180 | 14, 13 |
| elbow, left and right | -100 to 0 | 12, 11 |
| forearm | -90 to 90 | 10 |
| wrist | -90 to 70 | 2 |
| tool | -90 to 90 | 1 |
| gripper | 0 to 60 | 0 |

- **Calibrate** with `build/calibrate` from RoboArmAdventures. It needn't be perfect: that's what the camera is for. But every joint must turn the right way, and the two servos of a pair must not fight.
- **Ask `Arm.possible(q, tiles=True)` before every pose.** The firmware only knows the limits of single joints. With tiles on, the elbow stops at -95. With the wrist below -75, the forearm must stay within 45.
- **Heat:** the servos stay on while `RealArm` is open. Hold a pose for a few seconds, not minutes. Buzzing means a pair is fighting or something is stuck: switch off.
- **Power:** 5 to 6 V on the screw terminal, never more.
