# MD's GtaVI Shorts

Production pipeline for the MD's GtaVI YouTube channel (GTA 6 secrets and easter eggs as Shorts).

- `engine/` turns a JSON spec into a finished vertical Short: offline voiceover, original vector visuals, captions, ambient bed and the burned-in "MD's GtaVI" watermark. Setup: `bash engine/setup.sh`. Build: `bash engine/make_short.sh specs/<file>.json <out_dir>`. Spec format: `engine/SPEC.md`.
- `specs/` holds one spec per Short.
- `videos/` holds only videos the channel owner approved. Zapier uploads them to YouTube from their raw GitHub link.
- `log.md` lists what was published, so the next run does not repeat a topic.

Fan project, not affiliated with Rockstar Games or Take-Two Interactive. No game footage or Rockstar artwork is used.
