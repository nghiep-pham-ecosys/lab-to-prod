---
date: 2026-12-10
series: cloud-devops
part: 4
title: "Tested against a fake, then the live record"
channels: [linkedin, facebook, telegram, x_manual]
short_publish_at: null
sources:
  - https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/documents-api
  - https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api
image_alt: "A table card: the LinkedIn PDF document publisher passed 3 tests with a fake HTTP client; live, 2 of 2 document posts were published and 0 of 2 first comments were accepted, an item the pull request had listed as unverified."
status: approved
work: l2p-linkedin-document
card:
  layout: table
  theme: yellow
  headline: "A fake client cannot see this"
  rows:
    - ["Tests", "3, with a fake HTTP client"]
    - ["Live PDF posts", "2 of 2 published"]
    - ["First comments", "0 of 2 accepted"]
  lesson: "List what is unverified, then check it live."
---

## linkedin

Calling an API integration done when only a fake HTTP client has tested it. My LinkedIn PDF publisher passed 3 tests that way. Live, it got 0 of 2 first comments through.

My pipeline posts to LinkedIn from a GitHub workflow. Image posts use the older v2 ugcPosts flow. For one week's experiment I wanted multi-page PDF posts, so I added a second path on LinkedIn's versioned rest API.

First, POST /rest/documents?action=initializeUpload, with my person URN as the owner.
Then PUT the PDF bytes to the upload URL it returns.
Last, POST /rest/posts with the document URN in content.media.id.

Both rest calls need a LinkedIn-Version header (YYYYMM) and X-Restli-Protocol-Version 2.0.0. LinkedIn caps a document at 100 MB and 300 pages, so the publisher refuses a PDF over 100 MB before it makes any call.

The pull request said what the fake left open: person-authored document posts, the version value and the first comment on a rest/posts post, all unverified live.

Then the publish record answered. On 30 November and 1 December, both document posts went out. On both, the first comment with the blog link was refused. On the image posts before and after them, it went through.

I do not know the cause yet. The publisher records the refusal and moves on, since the post is live.

The lesson: when a path ships tested only against a fake, write down what is unverified, then read the first live results against that list.

When an integration ships tested only against mocks, how do you track what needs a live check?

Part 4 of my Cloud & DevOps notes.

#LinkedInAPI #DevOps #Automation #LearningInPublic

## x

Calling an API integration done when only a fake HTTP client has tested it.

My LinkedIn PDF publisher: 3 tests passed. Live: 2 of 2 document posts published, 0 of 2 first comments accepted.

The PR had listed that comment as unverified. Read the first live run against that list.

## facebook

My posts go to LinkedIn through a small program. For one week I wanted to post PDFs that readers can page through, so I added a new route: upload the file, then make a post that points to it.

I tested it against a fake server only, and wrote down what that could not prove.

Then it ran for real. Both PDF posts appeared, but the automatic first comment with my blog link was refused on both. That was on my list of untested items. Image posts get it. I do not know why yet.

The lesson: write down what you have not tested, and check it first when the real run comes.

Part 4 of my Cloud & DevOps notes.

## telegram

Calling an API integration done when only a fake HTTP client has tested it.

My LinkedIn PDF publisher uses the versioned rest API: POST /rest/documents?action=initializeUpload (owner = person URN), PUT the bytes to the returned upload URL, then POST /rest/posts with the document URN in content.media.id. Both rest calls need LinkedIn-Version and X-Restli-Protocol-Version 2.0.0. Limit: 100 MB and 300 pages.

It merged with 3 tests on a fake HTTP client, and the PR listed what stayed unverified, including the first comment. The live record: on 30 Nov and 1 Dec both document posts were published, and both first comments with the blog link were refused. Image posts before and after got theirs. Cause unknown so far.

Lesson: list what is unverified when you ship, then check those items first.

Part 4 of my Cloud & DevOps notes.
