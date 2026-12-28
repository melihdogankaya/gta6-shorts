# MD's GtaVI Shorts

Production pipeline for the MD's GtaVI YouTube channel (GTA 6 secrets and easter eggs as Shorts).

- `engine/` turns a JSON spec into a finished vertical Short: offline voiceover, original vector visuals, captions, ambient bed and the burned-in "MD's GtaVI" watermark. Setup: `bash engine/setup.sh`. Build: `bash engine/make_short.sh specs/<file>.json <out_dir>`. Spec format: `engine/SPEC.md`.
- `specs/` holds one spec per Short.
- `videos/` holds only videos the channel owner approved. Zapier uploads them to YouTube (Short) and Instagram (Reel) from their raw GitHub link. Instagram is on hold (see below): approval covers YouTube only.
- `log.md` lists what was published (YouTube and Instagram links), so the next run does not repeat a topic.

Fan project, not affiliated with Rockstar Games or Take-Two Interactive. No game footage or Rockstar artwork is used.

## Instagram Reels

**On hold (2026-12-28):** the owner is still deciding about Instagram. Until they say otherwise, do not post to Instagram and do not offer it; ask for YouTube approval only.

The same `short.mp4` (1080x1920, H.264, AAC 48 kHz, under 60 s) is posted as a Reel through Zapier's Instagram for Business "Publish Video" action.

- Needs an Instagram **Business** account linked to a Facebook Page (Zapier does not support Creator or Personal accounts), connected once in Zapier.
- Caption (English, max 2,200 characters): the YouTube title without `#shorts` on the first line, a blank line, the YouTube description, then the hashtags with `#Reels` in place of `#Shorts` (max 30 hashtags).
- If the Instagram post fails, the YouTube upload still stands; the failure is reported and the log row keeps `-` for Instagram.
