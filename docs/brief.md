# The goal

**Encoders without encoders.** A cheap 3D-printed arm doesn't know where its joints are. A webcam in front of it tells it, without stickers and without calibration by hand.

**Why not stickers?** They are a hassle, and one camera rarely sees them all. With the six sticker tiles of the CAD and one front camera, only 5% of random poses show a sticker on the upper arm, the forearm and the hand. It takes 14 stickers and a second camera to reach 96% (simulated, see `truth.md`). A network can use the whole shape of the arm instead.

## In this order
1. **It works for Mark:** his arm, his C270, his floor and desk. That is the portfolio piece.
2. **A tool:** others make their own from the 3D model of their arm.
3. **An article,** if the results are worth it. Then ask for help and computing time.

## What Mark wants
1. **Pictures first.** Simulated pictures that look like real photos from a 720p webcam. Claude is the 3D artist: it builds and tunes the rooms, and judges them as harshly as it can. This is the heart of the project.
2. **Cables.** Nine servos mean a lot of cables. They distract, so they must be there, from tidy to jungle.
3. **Real places first.** The arm will probably stand **on the floor, on a rug with a strong pattern**: grey with cream diamonds and zigzags, so the same greys as the arm, and lines about as wide as its parts. Sometimes on his black-brown desk. Then IKEA-like tables, desk mats, monitors with something on them, painted walls, wooden floors.
4. **Patterns must not disturb it.** Rugs, tablecloths, tiles, wallpaper: many different ones in the training pictures.
5. **But not only his home.** The other places stay, outdoors too. Fine-tuning only on his room would be cheating: whether it works anywhere must stay a fair, open question.
6. **Real light:** ceiling lamp, window, one or more lamps, with their shadows.
7. **Views:** only the front half of a sphere around the shoulder. All angles, all directions of looking, the whole arm always in the picture.
8. **Later, all approaches** of the papers, and Optuna, on an RTX 4060.
9. **The final test:** ten poses that he measures by hand.
10. **It will be published,** so everything must be true and can be checked: `spec.md`.

## Good enough
Under 3° per joint on real photos. 1° is the dream. The place of the hand matters less.

## Agreed
- The network finds points, geometry finds angles and camera. That way the camera can stand anywhere.
- On the rug every picture is solved alone, because the base can rock (`findings.md`).
- The angles we ask for are known, and used as a first guess only. It must also work without them (`solve.blind`): that is the honest score.

## Not now
Grasping, a stronger arm, a model for any arm, ROS.
