<!-- X post for 2027-01-20. Schedule on x.com for Wed 20 Jan 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card, toy example with 3 scenes of one cached voice line each: with a new field in the hash, 3 of 3 are made again although nobody uses the field. With the seed in its old place, 0 of 3 are made again when nobody uses it, and 1 of 3 when one scene does. Lesson: pin old cache keys in a test.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-20-ai-eng-p16/
-->

9,912 cached line names, 0 changed, after I added a per-scene voice seed to my TTS step (checked on the first commit).

The trap: a new field in the hash, even as null, renames every old file. Put the new value where the old one stood, and pin old keys in a test.
