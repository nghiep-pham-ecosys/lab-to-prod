<!-- X post for 2026-12-25. Schedule on x.com for Fri 25 Dec 08:30 (UTC+07:00).
     Attach: image.png   Alt text: A table card about the audio of a narrated video: loudnorm reported a true peak of -2.0 dBTP for the mix; after the AAC encode it measures +0.9 dBTP, over the gate limit of -1; in a toy test, turning off AAC noise substitution moves the peak of left minus right from -31.4 to -66.2 dB; re-rendered and measured on the encoded file, the video is at -14.3 LUFS and -1.5 dBTP.
     First reply after it is live: https://nghiep-pham-ecosys.github.io/lab-to-prod/notes/2026-12-25-ai-eng-p12/
-->

1 dB of headroom was not enough. loudnorm reported -2.0 dBTP for my narration; the AAC file measured +0.9 (gate limit -1).

One cause: ffmpeg's AAC noise substitution, on by default, adds noise between L and R of a mono voice. Fix: -aac_pns 0, then measure the encoded file.
