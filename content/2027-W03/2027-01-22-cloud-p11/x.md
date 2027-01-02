<!-- X post for 2027-01-22. Schedule on x.com for Fri 22 Jan 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A code card with three shell lines that all run the same merge: gh pr merge 1, which the old guard blocked; gh >/dev/null pr merge 1, highlighted, which got past it; and gh pr 2>&1 merge 1, which got past it too. Lesson: let the real shell check your parser.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-22-cloud-p11/
-->

Reading the first words of a shell line is not enough: "gh >/dev/null pr merge 1" got past my merge guard.

In review, 9,000 random lines ran in real shells with stub programs. The old guards missed about 2,760 merges, the new ones 5. Let the real shell check your parser.
