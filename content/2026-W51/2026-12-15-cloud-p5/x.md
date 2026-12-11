<!-- X post for 2026-12-15. Schedule on x.com for Tue 15 Dec 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card about a GitHub Pages docs workflow: the build job runs pip install with contents: read only; the deploy job alone has pages: write and id-token: write; a pull request builds with --strict and never deploys.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-15-cloud-p5/
-->

Putting pages: write at the top of a docs workflow: every job gets it, even the one running pip install.

Mine: workflow default contents: read. Only the deploy job gets pages: write and id-token: write. A pull request builds with --strict and never deploys.
