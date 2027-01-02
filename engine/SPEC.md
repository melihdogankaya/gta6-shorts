# Short spec format

One JSON file per Short (`specs/<date>-<slug>.json`). Each scene = one narration line (spoken in order).

```json
{
  "slug": "2026-12-18-kraken",
  "theme": "ocean",                 // ocean | city | sunset | night  (scene can override with "theme")
  "voice": "am_michael",            // kokoro voice (am_michael, am_adam, af_heart ...)
  "speed": 1.08,                    // optional voice speed (default 1.08)
  "highlight": ["kraken", "gloriana"],  // caption words painted orange (numbers are automatic)
  "scenes": [
    {"text": "Narration line.", "type": "hook", "title": "GTA 6", "subtitle": "THE KRAKEN", "pill": "NOT ON THE MAP", "motif": "kraken"}
  ]
}
```

Scene `type` (layout in the upper half; captions always sit low):
- `hook`: title (teal), subtitle, optional pill
- `pill`: one pill (`pill`, `color`: pink|teal|orange)
- `bigtext`: `big`, optional `small`, `color`, `size`
- `counter`: number animates `from` -> `to`, `unit`, `prefix`, `format`, `label`
- `reveal`: `items` stacked one by one; item = "text" or {"text","color","strike":true}
- `checklist`: `items` = [["text", true|false], ...] (max 5)
- `map`: abstract map card (never the real game map): `region`, `place`, `direction` (west, east, north, south, southeast...), `marker`, `land` (east|west)
- `cta`: `big` (e.g. "PART 2"), `button`
- `plain`: motif + captions only

Optional per scene: `motif` (string or list) from skeleton, diver, shipwreck, tentacles, kraken, stars, car, money, phone, trophy, crab, crab_drop (crab falls from rafters), station (swamp research station with antennas), terminal (computer typing a password), cat (black cat with glowing eyes), cat_vanish (cat disappears in smoke), cat_small, graves (small pet graves on a hill), candles (altar, last candle lights up), magazine (page scanned by a phone), book, radio (boombox with sound rings), waveform (music bars + distorted hidden voice), signs (broken road signs in a marsh), lighthouse (offshore lighthouse that flickers in and out), ruins (sunken pillars, steps, stone ring, dive tanks), door (sealed stone entrance with rubble and a glowing ?), board (conspiracy cork board with pinned notes and red string), house (suburban house with palms, DREAM HOUSE sign, glowing garage), ufo_photo (faded instant photo of a palm-tree house with a UFO overhead), clones (identical pedestrians, one flickering), tower (lattice radio tower, control room TV flashes on), powerlines (pylons with energy on the wires + 12 substations lighting letters), clock (retro clock spinning fast), reactor (night power station, block marked 2, glowing door), portal (swirling portal with a retro neon skyline inside), club (low-poly retro nightclub with neon CLUB sign and palms), loot (palm-print shirt + chopper motorbike), ape (shaggy swamp cryptid in the reeds), flyer (notice board with a HAVE YOU SEEN SKUNK APE? flyer), effigy (three carved stick-figure tree effigies lighting up), heli (helicopter spotlight over the swamp, tranquilizer darts), shack (swamp shack with a yellow lamp, cryptid slipping inside, spores), frog (frog snapping a fly, second fly heading to a light), qr (forearm with a decorative code tattoo beaming to a bank card), choice (crosshairs on the cryptid and a generic hunter), celltower (red-and-white cell mast on a hill, fenced hut with padlocked door, warning speaker), call (phone ringing: INCOMING CALL / UNKNOWN), spyscreen (computer with a DATA CHECKS TO DO list ticking off two names + pink sticky note), ledger (spreadsheet filling in with a TOTAL TO DATE row), keypad (closed green garage + side keypad typing 6156, light turns green), crawler (garage door rolls up on a white boxy off-roader), cabinet (filing cabinet drawer opens, note 7522 rises, glowing ? padlock), hoa_notice (clipboard HOA violation notice with FINAL NOTICE stamp), lakehood (ring of houses around a moonlit lake, one red window), paintwall (wall being rolled approved white, red WHITE WASH scrawl), mower (overgrown yard, lawnmower, red glow under a garage door), pool (backyard pool, float ring, SWIMMING ONLY sign), container (padlocked shipping container, bolt cutters, dB meter), notices (wall of FINAL NOTICE flyers and crossed-out photo frames), spray (pepper spray cloud, knife glint), dirtbike (dirt bike rolling out of a garage), tipline (phone ringing: KELLY COUNTY TIP LINE), motel (roadside motel, flickering MOTEL sign, MISSING posters board), lockers (red-lit room, lockers opening on victim photos, fourth shut), locker4 (fourth locker opens on a framed photo of two silhouettes, circled red), pinkcar (junkyard, pink car trunk pops open, PRTYGRL plate), body23 (split panel: sinking car 2 / trailer floorboard 3), mine (mine mouth, swinging lantern, rocks sliding off a boarded pit), ferris (abandoned vine-covered Ferris wheel, lowest cabin glows, red fence), tank (hangar bay door rolls up on a generic tank), memorial (curved plaque wall, old man slumped with a bottle), blueprint (projector throws a shelter blueprint, tape recorder), bunkerdoor (island with a round graffiti bunker door + keypad typing 010317), alienphoto (framed photo: suited man shakes hands with a grey alien on a peak), redphone (red desk phone rings, radio reads 5 2 9 7), safe (wheels reorder 5297 into 2975, door opens), obsess (old pistol + photo flips to OBSESS), hatch (forest hatch, tree keypad, OBSESS -> 085355), tvchair (lone chair facing a TV with a spiral);
`say` (what the voice reads instead of `text`, e.g. "6 1 5 6" for a code; captions still show `text`); `motif_alpha`; `dark: true` (darkens the background from this scene on); `theme`.

Rules: all art is original vector drawing. Never Rockstar footage, screenshots, logos, Lucia/Jason likeness or the GTA VI logo style.
Aim for 35-55 s of narration (about 90-130 words). Watermark "MD's GtaVI" is burned in automatically (top-left).

To add a motif or layout, write a function in `render.py` and register it in `MOTIFS` / `LAYOUTS`.
