---
date: 2026-12-15
series: cloud-devops
part: 5
title: "Deploy permissions for one job only"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
  - https://docs.github.com/en/actions/reference/security/secure-use
image_alt: "A table card about a GitHub Pages docs workflow: the build job runs pip install with contents: read only; the deploy job alone has pages: write and id-token: write; a pull request builds with --strict and never deploys."
status: approved
work: psl-demo-docs
card:
  layout: table
  theme: light
  headline: "Write access for one job only"
  rows:
    - ["build", "contents: read, runs pip install"]
    - ["deploy", "pages + id-token: write"]
    - ["pull request", "build --strict, no deploy"]
  lesson: "Read by default. Write only where it deploys."
---

## linkedin

Putting pages: write at the top of a docs workflow. Then every job gets it, including the one that runs pip install.

Last month I gave process-sim-lab, my process simulation library, a docs site: mkdocs, one page per unit, deployed to GitHub Pages by a workflow.

The workflow has two jobs.

build: checkout, set up Python, pip install the package with its docs extra, mkdocs build --strict. Its token has contents: read, the default set once for the whole workflow.

deploy: needs build, runs only on main and never on a pull request, and is the only job with pages: write and id-token: write.

GitHub's Pages docs say the deploy job needs those two. The build job does not. It installs third-party packages, so it keeps a read-only token.

Two more choices. A pull request only builds, with --strict, so any mkdocs warning fails the check and nothing deploys. And every action is pinned to a commit SHA, not to a tag that can move.

The limits: the deploy job still publishes whatever the build job produced, so the build is still trusted. And I have not audited the actions themselves; pinning only stops a tag from changing under me.

The lesson: set the workflow default to contents: read, and grant write permissions only to the job that deploys.

In your deploy workflows, which job holds the write permissions, and what decided it?

Part 5 of my Cloud & DevOps notes.

#GitHubActions #DevOps #CICD #Security

## x

Putting pages: write at the top of a docs workflow: every job gets it, even the one running pip install.

Mine: workflow default contents: read. Only the deploy job gets pages: write and id-token: write. A pull request builds with --strict and never deploys.

## facebook

My simulation library now has a documentation website. A robot on GitHub builds it and publishes it every time I change the docs.

That robot works in two steps. The first step downloads other people's code to build the site, so it is only allowed to read. The second step publishes the site, and only that step is allowed to write.

If something bad hid in a downloaded package, it would not get a key that can publish. It could still change the pages it builds, so the build step is still trusted.

The lesson: give each step only the access it needs.

Part 5 of my Cloud & DevOps notes.

## telegram

Putting pages: write at the top of a docs workflow gives it to every job, including the one that runs pip install.

The process-sim-lab docs site (mkdocs, one page per unit) deploys to GitHub Pages with two jobs. build: checkout, setup-python, pip install the docs extra, mkdocs build --strict, with the workflow default contents: read. deploy: needs build, runs only on main (never on a pull request), and alone has pages: write and id-token: write, the minimum GitHub's Pages docs ask for.

A pull request only builds with --strict, so any warning fails the check and nothing deploys. Every action is pinned to a commit SHA.

Limits: deploy still publishes what build produced, and the actions themselves are not audited.

Lesson: read-only by default, write access only for the job that deploys.

Part 5 of my Cloud & DevOps notes.
