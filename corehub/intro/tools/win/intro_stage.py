"""Stage an intro build into the Jul 28 2009 game's corehub_intro mod (Windows port of tools/mac/handlers/stage.sh).
Copies generated + mod-src materials, then compiles every generated model QC with the build's own studiomdl under cdb.
usage: intro_stage.py [--jobs N]"""
import shutil, subprocess, sys, time, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from compiler_signature import verify_tier0
GAME = Path('C:/Users/Bowman/Downloads/Portal_2_3916_Jul_28_2009/Portal_2/game'); MOD = GAME / 'corehub_intro'
INTRO = Path('C:/Users/Bowman/Downloads/portal1vr/corehub/intro')
CDB = r'C:\Program Files (x86)\Windows Kits\10\Debuggers\x86\cdb.exe'
CDBF = Path(__file__).resolve().parent / 'compiler-cpu-limit.cdb'
LOGS = Path('C:/home/claude/introbuild/modellogs'); LOGS.mkdir(parents=True, exist_ok=True)
jobs = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 4
verify_tier0(GAME / 'bin/tier0.dll')
n = 0
for src in (INTRO / 'materials', INTRO / 'mod/materials', INTRO / 'gen/out/materials'):
    for f in src.rglob('*'):
        if f.is_file():
            d = MOD / 'materials' / f.relative_to(src); d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(f, d); n += 1
print('materials copied:', n, flush=True)
qcs = sorted((INTRO / 'gen/out/models-src').glob((sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else '') + '*.qc'))
if '--published' in sys.argv: qcs = sorted((INTRO / 'models').rglob('*.qc'))      # the r10 transport models etc.
def one(qc):
    log = LOGS / (qc.stem + '.log'); t = time.time()
    with open(log, 'w') as f:
        subprocess.run([CDB, '-cf', str(CDBF), str(GAME / 'bin/studiomdl.exe'), '-nop4', '-nox360', '-game', str(MOD), qc.name],
                       cwd=str(qc.parent), stdout=f, stderr=subprocess.STDOUT)
    text = log.read_text(errors='replace')
    m = re.search(r'^\$modelname\s+"?([^"\s]+)', qc.read_text(errors='replace'), re.M | re.I)
    mdl = MOD / 'models' / m.group(1).replace('\\', '/') if m else None
    ok = 'Completed' in text and 'ERROR' not in text and mdl is not None and mdl.exists() and mdl.stat().st_mtime >= t - 1
    return qc.name, ok, text
bad = []
with ThreadPoolExecutor(jobs) as ex:
    for i, (name, ok, text) in enumerate(ex.map(one, qcs), 1):
        if not ok: bad.append(name); print('FAILED', name, '\n   ', '\n    '.join(text.splitlines()[-6:]), flush=True)
        if i % 25 == 0: print(i, '/', len(qcs), flush=True)
print('models compiled', len(qcs) - len(bad), 'failed', len(bad), bad)
print('mdl files in mod:', len(list((MOD / 'models/corehub_intro').glob('*.mdl'))))
