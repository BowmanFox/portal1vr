"""Compile an intro VMF with the Jul 28 2009 build's own vbsp / vvis / vrad (under cdb), then pack the director and
overlay materials with bspzip (Windows port of tools/mac/handlers/compile.sh + pack.sh).
usage: intro_compile.py <build> <director> [-Full]"""
import re, shutil, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from compiler_signature import verify_tier0
GAME = Path('C:/Users/Bowman/Downloads/Portal_2_3916_Jul_28_2009/Portal_2/game'); MOD = GAME / 'corehub_intro'
INTRO = Path('C:/Users/Bowman/Downloads/portal1vr/corehub/intro'); OUT = INTRO / 'gen/out/build'
B = Path('C:/home/claude/introbuild'); B.mkdir(exist_ok=True)
CDB = r'C:\Program Files (x86)\Windows Kits\10\Debuggers\x86\cdb.exe'
CDBF = Path(__file__).resolve().parent / 'compiler-cpu-limit.cdb'
build, director = sys.argv[1:3]; fast = [] if '-Full' in sys.argv else ['-fast']
verify_tier0(GAME / 'bin/tier0.dll')
shutil.copy2(OUT / f'{build}.vmf', B / f'{build}.vmf'); shutil.copy2(OUT / f'{director}.nut', B / f'{director}.nut')
base = str(B / build); log = B / f'{build}.log'; log.write_text('')
def tool(label, exe, args):
    t = time.time()
    with open(log, 'a') as f:
        f.write(f'== {label}\n'); f.flush()
        r = subprocess.run([CDB, '-cf', str(CDBF), str(GAME / 'bin' / exe)] + args, cwd=str(GAME / 'bin'), stdout=f, stderr=subprocess.STDOUT)
    print(f'{label}: exit {r.returncode} after {time.time() - t:.0f} s', flush=True)
for p in (B / f'{build}.bsp',): p.unlink(missing_ok=True)
tool('vbsp', 'vbsp.exe', ['-game', str(MOD), base])
if not (B / f'{build}.bsp').exists(): print(log.read_text(errors='replace')[-4000:]); sys.exit(3)
tool('vvis', 'vvis.exe', fast + ['-game', str(MOD), base])
tool('vrad', 'vrad.exe', fast + ['-game', str(MOD), base])
text = log.read_text(errors='replace')
print('seconds-elapsed lines:', len(re.findall(r'seconds elapsed', text)))
for l in text.splitlines():
    if re.search(r'^Error|error:|fatal|leaked|material not found|can.t find|could not load|missing', l, re.I): print('  ', l[:200])
# pack (packlist.txt: internal path <TAB> source relative to the mod, @DIRECTOR@ = the director under test)
lst = B / f'{build}.packlist.txt'; lines = []
for row in (INTRO / 'tools/mac/packlist.txt').read_text().splitlines():
    if not row.strip() or row.startswith('#'): continue
    internal, src = row.split('\t')
    f = B / f'{director}.nut' if src == '@DIRECTOR@' else MOD / src
    if not f.exists(): print('pack source missing', f); sys.exit(4)
    lines += [internal, str(f)]
lst.write_text('\n'.join(lines) + '\n')
tmp = B / f'{build}.packed.bsp'; tmp.unlink(missing_ok=True)
r = subprocess.run([str(GAME / 'bin/bspzip.exe'), '-addlist', str(B / f'{build}.bsp'), str(lst), str(tmp)], cwd=str(GAME / 'bin'),
                   capture_output=True, text=True, env={**__import__('os').environ, 'VPROJECT': str(MOD)})
if not tmp.exists() or tmp.stat().st_size == 0: print('bspzip failed', r.stdout[-2000:], r.stderr[-2000:]); sys.exit(5)
shutil.move(tmp, B / f'{build}.bsp')
print('packed', len(lines) // 2, 'files ->', B / f'{build}.bsp', (B / f'{build}.bsp').stat().st_size, 'bytes')
