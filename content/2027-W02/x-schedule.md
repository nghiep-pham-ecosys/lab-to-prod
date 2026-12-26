# X posts to schedule by hand: 2027-W02

On x.com: compose, attach the image, add the alt text, choose Schedule. After each post goes live, reply with its blog link.

## Mon 11 Jan, 08:30

Image: `2027-01-11-sim-p8/image.png`  
Alt text: A table card about a shortcut distillation column for benzene, toluene and cumene: the minimum is 4.38 stages at total reflux; at 1.05 times the minimum reflux it needs 15.0 stages, at 1.5 times 9.5 stages, and at 3 times 6.5 stages. Lesson: the design sits between the two minimums.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-11-sim-p8/

```text
4.38 stages is the minimum for this distillation column, and it makes no product there: Fenske assumes total reflux.

The other limit, minimum reflux, needs infinite stages. In between: 15.0 stages at 1.05 x R_min, 9.5 at 1.5 x, 6.5 at 3 x.
```

## Wed 13 Jan, 08:30

Image: `2027-01-13-ai-eng-p15/image.png`  
Alt text: A table card about checking a cloned voice line by line, as audio length against expected length: good lines reach 2.39 times, lines read twice lie at 1.94 to 3.58 times, so the two overlap, and a line with 22 seconds of silence was at 6.14 times. Lesson: length finds the silence, the words heard find the repeat.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-13-ai-eng-p15/

```text
22 seconds of dead air sat in a finished video, and my quality gate passed it.

A length limit finds silence, but can miss a line the cloned voice read twice: good lines run up to 2.39x the expected length, double ones start at 1.94x. So the gate also checks the words heard.
```

## Fri 15 Jan, 08:30

Image: `2027-01-15-cloud-p10/image.png`  
Alt text: A table card, toy example: 12 processes each append one line to the same file. With os.replace and no lock, 1 of 12 lines is kept. Reading first and locking only the write keeps 1 of 12. Taking the lock, then reading and writing, keeps 12 of 12. Lesson: read inside the lock.  
First reply: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-15-cloud-p10/

```text
1 line of 12 survived when 12 processes each added a line to one file (toy example). Every write was atomic.

os.replace protects readers from half a file. It does not stop a writer from saving an old copy. Take the lock first, then read, then write: 12 of 12.
```
