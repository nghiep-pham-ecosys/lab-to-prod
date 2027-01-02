# X posts to schedule by hand: 2027-W03

On x.com: compose, attach the image, add the alt text, choose Schedule. After each post goes live, reply with its blog link.

## Mon 18 Jan, 08:30

Image: `2027-01-18-physical-ai-p2/image.png`  
Alt text: A table card about wheel odometry in simulation, position error at the end of a drive: factor 0.93 on paper, computed on the recorded drive that chose it, 0.01 m; 0.93 driven on other drives, 0.12 to 0.15 m; 0.92 driven on three new routes, 0.02 to 0.07 m; no factor on those routes, 0.58 to 0.94 m. Lesson: test a factor on a drive that did not choose it.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-18-physical-ai-p2/

```text
0.01 m off on paper: my robot's turn factor, checked on the recorded drive that chose it. Really driven on other drives (simulation): 0.12 to 0.15 m off.

The best factor changed with the drive, from 0.909 to 0.930. So test a calibration on a drive that did not choose it.
```

## Wed 20 Jan, 08:30

Image: `2027-01-20-ai-eng-p16/image.png`  
Alt text: A table card, toy example with 3 scenes of one cached voice line each: with a new field in the hash, 3 of 3 are made again although nobody uses the field. With the seed in its old place, 0 of 3 are made again when nobody uses it, and 1 of 3 when one scene does. Lesson: pin old cache keys in a test.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-20-ai-eng-p16/

```text
9,912 cached line names, 0 changed, after I added a per-scene voice seed to my TTS step (checked on the first commit).

The trap: a new field in the hash, even as null, renames every old file. Put the new value where the old one stood, and pin old keys in a test.
```

## Fri 22 Jan, 08:30

Image: `2027-01-22-cloud-p11/image.png`  
Alt text: A code card with three shell lines that all run the same merge: gh pr merge 1, which the old guard blocked; gh >/dev/null pr merge 1, highlighted, which got past it; and gh pr 2>&1 merge 1, which got past it too. Lesson: let the real shell check your parser.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-22-cloud-p11/

```text
Reading the first words of a shell line is not enough: "gh >/dev/null pr merge 1" got past my merge guard.

In review, 9,000 random lines ran in real shells with stub programs. The old guards missed about 2,760 merges, the new ones 5. Let the real shell check your parser.
```
