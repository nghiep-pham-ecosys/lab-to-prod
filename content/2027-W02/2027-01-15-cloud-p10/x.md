<!-- X post for 2027-01-15. Schedule on x.com for Fri 15 Jan 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card, toy example: 12 processes each append one line to the same file. With os.replace and no lock, 1 of 12 lines is kept. Reading first and locking only the write keeps 1 of 12. Taking the lock, then reading and writing, keeps 12 of 12. Lesson: read inside the lock.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2027-01-15-cloud-p10/
-->

1 line of 12 survived when 12 processes each added a line to one file (toy example). Every write was atomic.

os.replace protects readers from half a file. It does not stop a writer from saving an old copy. Take the lock first, then read, then write: 12 of 12.
