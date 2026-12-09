# Windows build and test-run pipeline (Jul 28 2009 build 3916)

The Mac pipeline in `../mac` does the same with CrossOver. These run natively on the PC, with the paths of this
machine hard-coded at the top of each script (`GAME` = the folder with hl2.exe, `INTRO` = this repo's `corehub/intro`).

1. `make.py NAME` in `gen/` (map, director, model sources).
2. `intro_stage.py [--jobs 4]` copies `materials/`, `mod/materials/` and `gen/out/materials/` into the game's
   `corehub_intro` mod and compiles every `gen/out/models-src/*.qc`; `--published` compiles `models/**/*.qc` (the r10
   transport models), `--only PREFIX` a subset.
3. `intro_compile.py <build> <director> [-Full]` runs vbsp, vvis -fast, vrad -fast and packs `mac/packlist.txt` with
   bspzip.
4. `intro_record.ps1 -Prefix NAME -Bsp <bsp>` records the 60 fps run (startmovie, automatic camera) into
   `corehub_intro/movies/NAME`. It launches only after 60 s without input and keeps the game in front only while the
   PC stays idle (the 2009 engine stops when its window is in the background).

**CPU count.** The 2009 tier0 takes the processor count from GetSystemInfo and the engine and tools overrun fixed
per-thread arrays on PCs with many logical CPUs (32 here: datacache.dll crashes while loading the map and the game
hangs). Every tool and the game therefore run under cdb (Windows SDK debugger) with `compiler-cpu-limit.cdb` /
`game-cpu-limit.cdb`, which cap the count at 4 in memory right after tier0 computes it (tier0+0x2be2, bytes at
tier0+0x32765; `compiler_signature.py` checks tier0.dll first). No game file is changed.
