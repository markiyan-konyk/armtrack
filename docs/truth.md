# The truth: ten poses, measured by hand

The arm has no encoders and the servo calibration can't be trusted. So Mark measures the real angles himself.

## How
1. **Put a stiff board or a big book under the arm,** on top of the rug. On soft pile the arm rocks when it moves.
2. **Pose the arm** switched off, by hand. Prop it up from behind if it sags. That way no servo gets hot and nobody has to hurry.
3. **Take five webcam photos** of the same pose from five places in front. Ten poses then give 50 test pictures.
4. **Measure from photos,** so that nothing gets touched: with the phone, from 1.5 m or more and zoomed in, looking straight along the joint's axis. Then draw a line along each part and read the angle between them.
   - shoulder, elbow, wrist: from the side, straight at the plane the arm bends in
   - base: from above
   - forearm and tool roll: from the front, along the part that turns
5. **Take the first webcam photo again at the end.** If it differs from the first one, the arm has moved: do that pose again.
6. **Write the angles down before looking at the network's answer,** in `private/truth/angles.csv`. Never give them to the solver: use `solve.blind`, which starts from random poses. Claude Code doesn't open that file: only the scoring program reads it.
7. **Measure everything twice,** on another day. The difference between the two is the error of the ruler.

Choose the poses before measuring: five without rolls, five with. Every joint gets at least five clearly different angles.

## The scores
- **One picture alone** with `solve.blind`: the hardest and fairest number, 50 times. This is the main number.
- **Five pictures of one pose:** the middle of the five answers, 10 times.
- Later, with the angles we asked for: how it is really used.

## What ten poses can prove
- Ten poses with six joints are 60 angles. The average over all of them is good to about 10%, for a single joint only to about 25%.
- The ruler's error adds to the network's. If the two rounds of measuring differ by 1.5°, "under 3°" can be shown, but "1°" can't.
- So write "3.1° on ten hand-measured poses, two rounds of measuring differ by 0.9°", never just "3.1°".

## Checks in between, without measuring
Use these to choose between networks, so that the ten poses stay unseen:

- **Same pose, other place.** Leave the arm still and move the camera. All pictures must give the same angles. The spread is an honest lower limit of the error, for free.
- **What is left over.** The solver returns the distance in pixels that it can't explain.
- **Draw it on top.** The outline of the solved arm over the photo. Look at the worst ten.

## Stickers
Not needed. They stay as the reason for this project and as something to compare with later. Simulated, random poses, front cameras 40 to 70 cm away, 18 mm markers:

| | Upper arm seen | Forearm seen | Hand seen | All three |
|---|---|---|---|---|
| six tiles, one camera | 53% | 25% | 25% | **5%** |
| six tiles, two cameras | 89% | 52% | 48% | 25% |
| + 3 on the hand, 3 on the forearm, one camera | 53% | 80% | 86% | 45% |
| + 2 on the upper arm (14 in all), one camera | 78% | 81% | 86% | 64% |
| the same 14, two cameras | 99% | 99% | 99% | **96%** |

An article would need this comparison on the real arm too.
