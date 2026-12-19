<!-- X post for 2026-12-30. Schedule on x.com for Wed 30 Dec 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card about a hook that checks an AI coding agent's brief before it starts: it blocks a missing Test line or a just recipe or npm script the repo lacks; it only warns on a command no README or CI holds; a replay of 95 stored prompts found 24 agent briefs, and 20 would block, 16 of them only for the new Checked line.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-30-ai-eng-p13/
-->

20 of my 24 old AI-agent briefs would be blocked by my new guard. 16 only for a line I had just added to the template.

The rule I kept: block what a file on disk can prove (no Test line, a missing just recipe or npm script). Warn on the rest.
