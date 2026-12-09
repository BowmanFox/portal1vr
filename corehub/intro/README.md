# Corehub intro rebuild: status (film-scale rebuild, round 4, Dec 8 2026)

Published build: **corehub_r10r11a + director_r10r11a** (round 4, Dec 8 2026), in `map/`. Compiled on the PC with the
Jul 28 2009 build's own tools (`tools/win`, vvis/vrad -fast) and recorded in the game as test run **r11m_a** (60 fps,
automatic camera): all scenes 0.545 / 0.558 / 0.735 against r10m_gb's 0.51 / 0.50 / 0.69. **No ride scene is at 9/10
yet**; the opening and the capsule are 7, the rest 5-6.5, and the iris dropped from 9 to about 8 in this run.

## What changed: the film measured, every ride scene rebuilt at the film's scale

- **The film's camera is fov 60 everywhere** (vanishing points of tiles and panels: f = 457-468 px at 640 wide). The r10
  series used fov 90 for 32.5-118 s, which is why its ride scenes never lined up.
- **The reference is 1280x720 at 29.97 fps, rendered 16:10, and every video frame blends two moments 1/60 s apart.**
  The two moments are separated (tools/offline/fieldsplit.py) and used for measuring; the scorers compare the game's
  60 fps frames blended the same way.
- **True scale.** The tube collars' light band has radius 61.06 and the four rails sit 34 from the tube axis; the camera
  moves 1500-6000 units per second, so the rooms are thousands of units across.
- **Measured rides** (tools/offline): COLMAP structure-from-motion per shot (`run_sfm.py`); orientation from the room
  lines plus a feature gyro with one turn angle per moment in bends (`orient.py`, `gyro.py`, `ride.py`); speeds from the
  collars passing the camera; bends by bundle adjustment with the orientations held (`bendba.py`); the path as a curve
  (`ride_export.py` -> `gen/data/*_ride.json`); rail overlays on the film to check it (`railfit.py`).
- **Every scene from 32.6 s on is rebuilt in its own sealed cell** north of the old map (y > 3000) with the film's camera
  at 60 samples per second (`Director.override_camera`, fov 60). The opening keeps its room with 17 rebuilt models; the
  iris/ascent is unchanged. The old middle hall's detail brushes are removed (the 2009 vbsp ran out of brush sides).
- **Generators** (`gen/`): one module per scene (`scenes/*.py`) and per model group (`models/*.py`), shared libraries
  (`lib/ride.py`, `lib/tube.py`, `lib/director.py`, `lib/vmfedit.py`, `lib/mesh.py`); `make.py NAME` builds the map,
  the director and the offline preview. `gen/AGENT_GUIDE.md` explains the method.

## Scores (1-10, strict, against the 2009 video; ending blink and black not scored)

Objective columns: score.py means over 0.25 s samples (ssim = the similarity.py metric; edge = outline agreement; tone =
brightness layout; 1 = identical). "Before" is the r10-era test run r10m_ea (0.5 s samples); r10m_gb is the last game
run; r11a is the round-4 build in the offline preview (all scenes and models built together, `score.py r11a 5 132.25
0.25`). Preview and game numbers are close but not identical.

| # | Scene | Time (s) | Before ssim/edge/tone | r10m_gb ssim/edge/tone | r11a preview ssim/edge/tone | Score | Main remaining differences |
|---|---|---|---|---|---|---|---|
| 1 | Opening room | 5-21.7 | 0.45 / 0.54 / 0.53 | 0.63 / 0.64 / 0.76 | 0.66 / 0.66 / 0.81 | 7 | side bands by the ceiling at 5-9 s, ceiling texture seams at 9.75-10.5 s, the slab's texture and the foreground debris at 11-16 s, the tilted pod and the front bottle at 17-21.7 s |
| 2 | Iris and ascent | 21.7-32.6 | 0.68 / 0.67 / 0.78 | 0.74 / 0.72 / 0.81 | 0.74 / 0.72 / 0.81 | 9 | petal shading, small debris |
| 3 | Rust room | 32.7-38.9 | 0.35 / 0.51 / 0.61 | 0.47 / 0.49 / 0.77 | 0.52 / 0.48 / 0.80 | 5 | the light veil around near collars, near rings, junction rails, shot B devices; separating the film's two moments here needs new measurements |
| 4 | Pod | 39.3-48 | 0.41 / 0.41 / 0.67 | 0.47 / 0.37 / 0.69 | 0.44 / 0.40 / 0.70 | 5 | room backgrounds (tanks, scaffolds, textures), the cross tube at 46.8-48.3 |
| 5 | Cube | 48-54 | 0.42 / 0.34 / 0.63 | 0.47 / 0.32 / 0.67 | 0.46 / 0.38 / 0.70 | 5 | pale collar structures, the whip at 50 s, structures outside the rings |
| 6 | Tower | 54.9-64 | 0.33 / 0.53 / 0.60 | 0.48 / 0.59 / 0.74 | 0.54 / 0.63 / 0.76 | 6 | off-centre collar pass at 56.4 s, curved hoses under the platform, the collar at 58.4 s, turret pills, discs and beams inside the glass tower, the sinking views |
| 7 | Turret and "16" | 64-74 | 0.44 / 0.37 / 0.61 | 0.56 / 0.49 / 0.77 | 0.56 / 0.60 / 0.78 | 5 | the camera pitch past the tower flange at 64-65 s (needs a new camera solve), near rails at 65.5 s, the arm's slant and the held object at 72 s |
| 8 | Scanners | 74-83.1 | 0.37 / 0.47 / 0.61 | 0.43 / 0.54 / 0.64 | 0.53 / 0.52 / 0.73 | 6 | the glass panels and beam frame at 74.75-75 s, the white scanner arm and cube at 75.25-75.75 s, the plates' dark outlines and the longer scanner arms at 76-80 s, the turn to the iris at 80.75-81.25 s |
| 9 | Sludge and gallery | 84.6-95.7 | 0.32 / 0.46 / 0.54 | 0.40 / 0.51 / 0.57 | 0.43 / 0.50 / 0.66 | 6 | the shaft's copper girders, the bend's camera path at 85.75-86.5 s (needs a new camera solve), the gallery's dark glass band, the translucent collars of the early rust room |
| 10 | Factory | 96.6-99.8 | 0.19 / 0.34 / 0.37 | 0.28 / 0.63 / 0.68 | 0.30 / 0.56 / 0.70 | 6.5 | the dense grey machinery and ceiling detail, the pit machinery, the orange-lit housing at the top right |
| 11 | Lab | 100-109.6 | 0.35 / 0.40 / 0.34 | 0.41 / 0.40 / 0.46 | 0.48 / 0.49 / 0.52 | 5 | lab 1 is about 6.5; lab 2 (107-109.5 s) about 3-4: its two camera models disagree and need a new reconstruction |
| 12 | Incinerator | 109.9-118.4 | 0.36 / 0.43 / 0.54 | 0.49 / 0.43 / 0.69 | 0.54 / 0.49 / 0.74 | 6 | the scan fans and beam shapes at 111.9-112.9 s, the falling turret at 111.4 s, the lit head and exit iris at 117 s, the end tube's ring density |
| 13 | Capsule | 119.3-132.3 | 0.45 / 0.32 / 0.56 | 0.52 / 0.33 / 0.65 | 0.62 / 0.44 / 0.75 | 7 | the first tube at 119.5-121 s (too dark, no lit shaft beyond the end ring), the late turn at 123 s; the hold and the fade are about 9 |

All scenes together: before 0.41 / 0.46 / 0.58; r11a preview 0.57 / 0.56 / 0.75 (510 samples); r10m_ga2 0.51 / 0.50 / 0.68; r10m_gb 0.51 / 0.50 / 0.69 (round 2 changed
the tower, turret, lab and rust scenes: tower edge +0.05, turret ssim +0.05 and tone +0.04, lab ssim +0.02 and tone
+0.03; no scene got worse).

Found in r10m_gb: screen fades (SetScreenBlack, env_fade) are drawn in gamma space by the game, so the preview now
applies them the same way (the opening's fade at 5.5 s: game 84, film 86, old preview 106, new preview 84). World
translucency matches between game and preview.

## Game run r11m_a (Dec 8 2026, the PC)

Per scene, game (preview) ssim / edge / tone: opening 0.65/0.64/0.81 (0.66/0.66/0.81), iris 0.69/0.68/0.78 (0.74/0.72/0.81),
rust 0.48/0.54/0.78, pod 0.43/0.43/0.70, cube 0.40/0.40/0.67 (0.46/0.38/0.70), tower 0.54/0.63/0.76, turret
0.55/0.63/0.77, scanners 0.51/0.53/0.72, sludge 0.41/0.52/0.65, factory 0.26/0.55/0.69 (0.30/0.56/0.70), lab
0.46/0.47/0.51, incinerator 0.51/0.48/0.71 (0.54/0.49/0.74), capsule 0.62/0.44/0.76.

Where the game differs from the preview: a one-frame grey object over the iris at 30.5 s and a slightly different ring
at 31.75 s (the iris scene's drop), a black frame at the cut at 50.25 s, black frames at the factory-to-lab cut
(99.75-99.9 s), and at 36.25 s and 89 s the near collars look closer than in the preview. Fixed for the compile: the
capsule card (`r11_cp_rim2`) used 35 materials (the 2009 studiomdl allows 32; its 32 strips are now one atlas) and one
lab ceiling brush reached y 16400, past the engine's 16384 limit (it now ends at 16200, inside the cell).

## Round 4 (Dec 8 2026)

Every scene except the iris was reworked against the film with new measurements on this PC (radial profiles, kymographs,
circle and line fits of film frames; the measuring scripts stay in each worker's scratch folder). What limits the
remaining scenes is mostly camera data: the COLMAP reconstructions and HD frame sets used for the r10 camera solves are
not on this machine, so the camera paths could not be re-solved where the film's camera clearly differs (turret 64-65 s,
sludge bend 85.75-86.5 s, lab 2, the capsule's first tube). Generated models in `gen/out` are shared by every scene, so a
preview or score is only valid right after building that tag. Preview runs and scratch output (`tools/offline/run_*`,
`tools/offline/out`) and `gen/out/build` are not committed (`.gitignore`); `gen/base` holds the r10dm base map and director
that `make.py` starts from.

## Test runs on the Mac

Requests are files in `revision9/requests/` (see `tools/mac/watcher.sh`): `stage <build> <director>` copies a generated
build and compiles its models, `cycle <build> <director> <movie prefix>` compiles the map, packs the director, records
the 60 fps run and assembles `r10/videos/<prefix>_side.mp4` (original | rebuild). Film frames never go to GitHub.
