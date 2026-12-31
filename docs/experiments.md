# Experiments

How things are scored, and what an article would ask. The training itself is in `training.md`.

Same pictures, same solver, same test for all. Three seeds for anything that ends up in a table: write the average and the spread. Every run gets a folder in `runs/` with its settings, the commit and its scores as a file. Tables are made from those files by a program, never typed.

## The score
1. **Points:** typical distance in pixels of the 384 cut-out, and the share within 5 px.
2. **Angles:** average error per joint after `solve.blind`. The one that counts.
3. **Hand:** millimetres.
4. Speed on the 4060, and how often it fails (more than 15° off).

Scored on: simulated pictures it hasn't seen, places left out of training, the rug, the checks without measuring in `truth.md`, and once per release the ten measured poses. Also as a map over the camera's place: that shows where to put the webcam. Always for `general` and for `home`.

## Networks and tuning
Moved to `training.md`.

## The questions for an article
1. Do pictures tuned by a language model beat plain domain randomisation on real photos, with the same number of pictures?
2. How does the real error fall with each round of tuning?
3. What matters more: rooms, patterns, light, cables or the webcam look? Leave each one out.
4. How much does a network made for one home gain over a general one?
5. Is it as good as stickers when they are seen, and does it go on when they are hidden?

Check first that nobody has done number 1 already.
