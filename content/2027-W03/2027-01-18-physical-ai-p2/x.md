<!-- X post for 2027-01-18. Schedule on x.com for Mon 18 Jan 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card about wheel odometry in simulation, position error at the end of a drive: factor 0.93 on paper, computed on the recorded drive that chose it, 0.01 m; 0.93 driven on other drives, 0.12 to 0.15 m; 0.92 driven on three new routes, 0.02 to 0.07 m; no factor on those routes, 0.58 to 0.94 m. Lesson: test a factor on a drive that did not choose it.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-18-physical-ai-p2/
-->

0.01 m off on paper: my robot's turn factor, checked on the recorded drive that chose it. Really driven on other drives (simulation): 0.12 to 0.15 m off.

The best factor changed with the drive, from 0.909 to 0.930. So test a calibration on a drive that did not choose it.
