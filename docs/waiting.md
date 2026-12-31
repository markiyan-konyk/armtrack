# Waiting for Mark

Only things that need his hands. Short, with the exact command. Claude adds here and goes on with other work.
First: `cd ~/armtrack && source .venv/bin/activate`. In `shoot.py`, space takes a photo and Q stops. **The camera must stand still:** 1280 x 720, average of 12 pictures.

- [ ] **Now, and by 4 Jan:** put the arm together, all nine servos, no sticker pads. Build something that holds the webcam still.
- [ ] **By 5 Jan, 10 photos of the finished arm** on the clean desk, switched off, a new pose each time: `python tools/shoot.py private/photos/arm`
- [ ] **A chessboard in front of the C270,** 15 photos at different angles, for the lens: `python tools/shoot.py private/photos/chessboard`
- [ ] **Three lengths with a caliper** on the finished arm: Claude writes here which ones.
- [ ] **6 and 7 Jan, the ten poses,** measured twice: `truth.md`. Claude gives the poses.
- [ ] **When the arm is together, before anything is measured:** both networks on the webcam: `python tools/live.py`. Leave the arm in one pose, put the camera in five places, space at each. N for a new pose. Three to five poses. Q prints how far the angles spread.
- [ ] **When it suits:** 5 photos of the empty desk and 5 of the rug from the holder, by day and with a lamp: `python tools/shoot.py private/photos/empty`
