# Hyena models for the 2009 Corehub prototype

This package replaces the earlier Bowman character with the user's hyena avatar.
The folder names, profile names (`bowman_coop`, `bowman_singleplayer`), launcher
names and the material path (`models/bowman_corehub`) are kept as they were, so
the installer and the VR runtime still find the files where they expect them.

- **Single-player:** the hyena in its own colours. This is the same
  `player.mdl` as co-op. Only the profile's VMTs point at the
  original-colour textures.
- **Co-op blue and co-op orange:** the hyena's light-grey coat
  (RGB 210,210,210) stays as it is. The darker grey-blue markings
  (138,143,155) are recoloured to the two colours the Bowman package used:
  - blue: 100,140,172
  - orange: 172,124,84

  The orange is fairly brown because it is the old package's colour. For the
  blue skin, the iris hue is rotated +165° so the eyes read blue. The orange
  skin keeps the hyena's own orange iris.
- **Single-player portal gun:** `v_portalgun` with hyena paws.

This package contains the character assets only. The Corehub VR runtime is
installed separately; see `../RUNTIME.md`. Its `-corehubvr` launchers use these
profiles.

## Install and launch

`Bowman_Corehub_Models.zip` and `package-manifest.json` contain the compiled
assets and their checksums.

Run `Install.ps1 -GameRoot "C:\path\to\Portal_2_3916_Jul_28_2009\Portal_2\game"`.
The game root is the folder that contains `hl2.exe`. The installer:

- verifies the package hashes
- backs up any package files it overwrites
- writes only `bowman_coop/`, `bowman_singleplayer/` and the two launchers

The stock `portal2/models/player.*` files are not touched. Both launchers start
`hl2.exe`.

- **Launch Bowman Co-op.cmd** starts `mp_coop_start` with two player slots.
  Every map opened in that profile uses these models. This works by keeping the
  profiles separate; the game DLL does not switch models automatically for
  multiplayer.
- **Launch Bowman Single-player.cmd** opens the native menu. Choose New Game or
  Load Game.

## Model

- **Format:** native version-49 `player.mdl`/`.vvd`/`.dx90.vtx`/`.phy`, built
  with the prototype's own `bin/studiomdl.exe`.
- **Skeleton:** the same 97 bones as the Bowman build. Names, parents and order
  are identical, and the 66 prototype animation bones are included. Attachment
  and sequence names are also unchanged (attachment positions were refitted).
- **Animations:** the model uses the installation's own
  `models/player_animations.mdl`. No Valve animation binaries are redistributed.
- **Fitting:** the bones are moved to the hyena's joints. The
  `bowman_proportions` delta layer changes bone translations only, as before.
- **Mesh:** full resolution, with no decimation or subdivision: 38,573 vertices,
  59,052 polygons, 68,483 triangles, in five `$body` parts.
- **Weights:** limited to 3 bones per vertex. The limit changed 11,556 vertices,
  removing a mean of 0.7% and at most 18% of a vertex's weight.
- **Skin roles:**

  | Skin | Role |
  |---|---|
  | 0 | blue |
  | 1 | orange |
  | 2 | silhouette |
  | 3 | blue first-person |
  | 4 | orange first-person |

  The first-person skins hide every `*_head` material: head fur, eyes, brows,
  eyeliner, teeth and jewellery. A face counts as head when its average weight
  on the head bones is at least 0.5. When the head is hidden, the neck ruff and
  mane edge are still visible.
- **Eyes:** there are no QC eyeballs, eye flexes or gaze controls. The hyena's
  eyes are textured geometry on `bip_head`. The `eyes`, `lefteye` and
  `righteye` attachments and `$eyeposition` were measured on the hyena's eyes.
- **Shape keys:** the source avatar's 111 shape keys were all at 0, so none were
  baked. No flexes or VTA files are exported.
- **Jiggle bones:** the same twelve Source jiggle bones, with lengths re-measured
  on the hyena:
  - four tail segments
  - four per ear (`Ear.X`, `.002`, `.001`, `.003`)

  The tip of each ear is shared between `.001` and `.003`.
- **Physics:** `player.phy` has 17 convex hulls built from the hyena mesh. The
  `spring_*` bones have no hull, as in the Bowman build, so the compiler ignores
  their joint constraints.
- **Single-player `v_portalgun`:** the same 45 bones and 12 sequences, with the
  hyena forearm and paw in place of Bowman's.

## Source

`source/` holds the exact inputs used for this package:

- `player.qc`
- `hyena_part_00..04.smd`
- `hyena_physics.smd`
- `proportion_basis.smd` and `proportion_target.smd`
- `portalgun/` (`v_portalgun.qc`, `hyena_view.smd`, proportion SMDs)
- `Hyena_Corehub_Models.blend`

The blend has scenes for co-op blue, co-op orange, single-player, the portal-gun
hands and the opening (bare) hands. Its textures are packed into the file.
`v_portalgun.qc` also needs the stock portal-gun animation SMDs
(`v_portalgun_anims/`), which are not in this repository.

`source/Bowman_Corehub_Models.blend` is the previous Bowman source. It is kept
for reference only and is not used by this package.

The build scripts are not in this repository yet. They are the conversion from
the hyena `.blend`, texture recolour, `vtex`, compile, audit and render checks.
Python 3 and the x86 Windows SDK debugger (`cdb.exe`) were used.
`studiomdl`/`vtex` hit an old CPU-count limit, which is adjusted inside their
own process after a signature check. No game binary is patched on disk.

`package.py --compiled-models PATH --materials PATH --skin-audit PATH` rebuilds
the ZIP. It takes:

- the compiled `player.*` and `weapons/v_portalgun.*`
- the custom material directory
- `validation/coop-skin-audit.json`

It includes only the materials and textures that the models reference. It also
writes the single-player VMTs with the original-colour textures.

## Validation

`validation/`:

| File | Contents |
|---|---|
| `compiled-coop-audit.json`, `singleplayer-weapon-audit.json` | the compiled models: bones, sequences, materials, skins |
| `coop-rig-audit.json` | the hyena-to-Corehub bone mapping, bind checks, and the old-vs-new skeleton comparison |
| `coop-skin-audit.json` | skin families and recolour |
| `texture-audit.json` | texture build and VTF round-trip |
| `jiggle-audit.json` | compiled jiggle records |
| `hyena-export-audit.json` | source file hashes, mesh and weight statistics |
| `install-result.json` | test install into the build 3916 game folder |

The Bowman-era audits are kept in `validation/previous/`. The images in
`previews/` are Blender renders. `compiled-skeleton-test-pose.png` is the
exported mesh skinned in a test pose on the compiled bone table.

## Not verified

- The models have **not been seen in the running game**. That includes hlmv,
  single-player, two-player co-op and the VR runtime.
- How the stock prototype animations look on the hyena's proportions is
  untested. The feet and paws may not meet the floor or the gun exactly.
- **VR runtime bare hands:** the runtime's `models/weapons/v_hands` in
  `../runtime-assets` is still the Bowman hand and uses the material `fur`. This
  package no longer ships `fur.vmt`, so those hands will show a missing
  material. Before this change, `fur.vmt` was shipped only in the single-player
  profile. A hyena `v_hands` with the same 43 bones and 3 sequences, using
  `hyena_body`/`hyena_pads`, was compiled alongside this package but is not
  installed by it.
