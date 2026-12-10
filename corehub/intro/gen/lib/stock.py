"""Stock Corehub models as own models: the game's mesh and textures, the intro's unlit shading.

The 2009 film shows the game's own props (the weighted storage cube props/metal_box, the relaxation bed
props/bed_body_reference + bed_cover_reference, ...). Placed as they are, they render BLACK in the intro's unlit
cells (VertexLitGeneric, no lights in the map). stock_mesh() reads the compiled stock model (VVD/VTX, through
tools/offline/mdlread.py) and returns a Mesh with the same triangles and UVs; every triangle gets an UnlitGeneric
material on the stock texture, with flat shading baked as a ramp of $color factors from the angle to `light`
(like Mesh.shade). The result is scaled / turned / moved like any other generated mesh and saved with save().
"""
import os
import sys
import numpy as np
from .gen import mat, F4
from .mesh import Mesh, V

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'offline'))
STOCK_ROOTS = ['/home/claude/data/stock/portal2', '/home/claude/data/stock/portal2_tempcontent', '/home/claude/data/stock/portal']
TEX_ROOTS = STOCK_ROOTS + ['/home/claude/data/texpack/portal2', '/home/claude/data/texpack/portal2_tempcontent', '/home/claude/data/texpack/portal']


def _find(roots, rel):
    for r in roots:
        p = os.path.join(r, rel)
        if os.path.exists(p): return p
        d, f = os.path.split(p)          # the packs mix cases (Bed01.vtf / bed01.vmt)
        if os.path.isdir(d):
            for g in os.listdir(d):
                if g.lower() == f.lower(): return os.path.join(d, g)
    return None


def _vmt_flags(texpath):
    """translucent / additive / alpha flags of the stock material (a glass cover stays see-through)"""
    p = _find(TEX_ROOTS, 'materials/' + texpath + '.vmt')
    out = {}
    if not p: return out
    s = open(p, encoding='latin-1').read().lower()
    import re
    for key in ('$translucent', '$additive', '$nocull', '$alphatest'):
        m = re.search(r'^\s*"?\%s"?\s+"?(\d)' % key, s, re.M)
        if m and m.group(1) == '1': out[key] = True
    return out


def stock_mesh(model, prefix, tone=1.0, light=(0.35, -0.25, 0.9), factors=F4, skin=0, ambient=0.0, tones=None):
    """model: 'models/props/metal_box.mdl'. prefix: material name prefix (unique per use). tone: $color multiplier
    (number or rgb) applied on top of the stock texture; tones: {stock texture name: tone} overrides per texture.
    Returns a Mesh in the stock model's own coordinates (Source model space: +X forward, +Z up)."""
    from mdlread import read_model
    p = _find(STOCK_ROOTS, model)
    if not p: raise FileNotFoundError(model)
    m = read_model(p)
    fam = m['skins'][skin] if 0 <= skin < len(m['skins']) else m['skins'][0]
    L = V(light); L = L / np.linalg.norm(L)
    names = {}
    out = Mesh()
    for ref, P, N, UV in m['tris']:
        tex = fam[ref] if ref < len(fam) else m['textures'][ref]
        if ref not in names:
            path = None
            for cd in m['cdmaterials']:
                c = (cd.replace('\\', '/').strip('/') + '/' + tex).strip('/')
                if _find(TEX_ROOTS, 'materials/' + c + '.vmt') or _find(TEX_ROOTS, 'materials/' + c + '.vtf'): path = c; break
            if path is None: raise FileNotFoundError('material of %s: %s' % (model, tex))
            flags = _vmt_flags(path)
            t = (tones or {}).get(tex.lower(), tone)
            t = (t,) * 3 if isinstance(t, (int, float)) else tuple(t)
            short = '%s_%s' % (prefix, os.path.basename(tex).lower())
            lv = 1 if (flags.get('$translucent') or flags.get('$additive')) else len(factors)
            for k in range(lv):
                f = 1.0 if lv == 1 else factors[k]
                mat('%s%d' % (short, k), tuple(c * f for c in t), base=path, translucent=flags.get('$translucent', False),
                    additive=flags.get('$additive', False), nocull=flags.get('$nocull', False))
            names[ref] = (short, lv)
        short, lv = names[ref]
        P = np.asarray(P, dtype=np.float64); N = np.asarray(N, dtype=np.float64); UV = np.asarray(UV, dtype=np.float64)
        nrm = np.cross(P[1] - P[0], P[2] - P[0]); ln = np.linalg.norm(nrm)
        nrm = nrm / ln if ln > 1e-12 else np.array([0, 0, 1.0])
        if nrm @ N.sum(axis=0) < 0:
            P = P[::-1]; N = N[::-1]; UV = UV[::-1]; nrm = -nrm
        if lv == 1: k = 0
        else:
            d = ambient + (1 - ambient) * (float(nrm @ L) * 0.5 + 0.5)
            k = min(lv - 1, int(d * lv))
        out.tri('%s%d' % (short, k), P[0], P[1], P[2], n=list(N), uv=[(u, 1.0 - v) for u, v in UV])   # studiomdl stores 1 - v
    return out


CUBE_MODEL = 'models/props/metal_box.mdl'       # portal2's (first on the search path): edge 36.2, centred on the origin
CUBE_EDGE = 36.2


def stock_cube(edge, prefix, light=(0.35, -0.45, 0.82), tone=1.0, factors=F4, skin=0):
    """the game's weighted storage cube scaled to `edge`, centred on the origin"""
    m = stock_mesh(CUBE_MODEL, prefix, tone=tone, light=light, factors=factors, skin=skin)
    return m.transform(scale=edge / CUBE_EDGE)


BED_BODY = 'models/props/bed_body_reference.mdl'     # Portal's relaxation bed: head (cyan lights) at +X,
BED_COVER = 'models/props/bed_cover_reference.mdl'   # body X -58.8..64.3, Y +-27.1, Z 0..62; glass cover Z 34.6..65.7
BED_SIZE = (123.1, 54.2, 62.0)


def stock_bed(prefix, scale=(1.0, 1.0, 1.0), light=(0.3, -0.3, 0.9), tone=1.0, cover=True, cover_tone=1.0):
    """the game's relaxation bed (+ its glass cover), head at +X, base on Z = 0; scale per axis"""
    m = stock_mesh(BED_BODY, prefix + '_b', tone=tone, light=light)
    if cover: m.add(stock_mesh(BED_COVER, prefix + '_c', tone=cover_tone, light=light))
    s = np.array(scale if not isinstance(scale, (int, float)) else (scale,) * 3, dtype=float)
    for t in m.tris: t.p = [q * s for q in t.p]
    return m


def stock_as(model, prefix, scale=1.0, R=None, offset=(0.0, 0.0, 0.0), pivot=(0.0, 0.0, 0.0), tone=1.0, light=(0.35, -0.25, 0.9),
             factors=F4, skin=0, tones=None):
    """a stock model placed like a custom one: p' = R @ ((p - pivot) * scale) + offset. light is given in the custom
    model's frame (it is turned back into the stock frame for the baked shading)."""
    R = np.eye(3) if R is None else np.asarray(R, dtype=float)
    m = stock_mesh(model, prefix, tone=tone, light=tuple(R.T @ np.asarray(light, dtype=float)), factors=factors, skin=skin, tones=tones)
    piv = np.asarray(pivot, dtype=float)
    for t in m.tris: t.p = [q - piv for q in t.p]
    return m.transform(R=R, offset=offset, scale=scale)


def stock_points(model):
    """all vertex positions of a stock model (model space), for fitting"""
    from mdlread import read_model
    m = read_model(_find(STOCK_ROOTS, model))
    return np.array([p for _, P, _, _ in m['tris'] for p in P], dtype=float)


TURRET = 'models/props/turret_01.mdl'     # stock turret: feet on z 0, height 68.1, red eye at (-0.6, -11.9, 37.8) looking -Y
TURRET_EYE = np.array([-0.6, -11.9, 37.8])


def stock_turret(prefix, k=1.0, light=(0.4, -0.3, 0.85), tone=1.0, factors=(0.5, 0.68, 0.84, 1.0)):   # the film's turrets are softly lit
    """the game's turret in the intro's turret frame: +Z up, eye toward -X, origin = the eye, size k"""
    from .mesh import rot_z
    R = rot_z(-90)
    assert np.allclose(R @ np.array([0, -1.0, 0]), [-1.0, 0, 0])
    return stock_as(TURRET, prefix, scale=k, R=R, pivot=TURRET_EYE, light=light, tone=tone, factors=factors)
