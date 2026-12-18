<!-- X post for 2026-12-28. Schedule on x.com for Mon 28 Dec 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card about two dependency patches in the lab-to-prod repo: CI was green for both; the blog patch built 42 pages with 84 of 84 output files identical; the video renderer patch closed 6 alerts and a published Short rendered again matched with SSIM 0.99997 over 1,320 frames; 3 alerts stay open because svgo does not accept their fix yet.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-28-cloud-p7/
-->

84 of 84 build files identical, before and after. That, not green CI, is how I checked a dependency patch on my blog.

A second patch, in my video renderer, closed 6 alerts. A published Short rendered again: SSIM 0.99997 over 1,320 frames. Close, not identical.
