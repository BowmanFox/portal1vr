"""The game's own models (Dec 2026): every object the 2009 film shows that exists as a model in the game is placed as
that model file, not as a rebuilt copy.

The model generators still build stock-derived copies of these models (lib/stock.py: the stock mesh moved, turned and
scaled into each custom model's frame, so the measured placements stay valid). This pass, applied after every scene,
recovers that frame from the copy (a similarity fit between the stock triangles and the copy's triangles, which keep the
stock order) and puts the real game model in its place:
  * an unnamed prop -> the same entity with the game model, origin / angles / modelscale of the fitted frame
    (prop_static when the scale is 1, prop_dynamic_override otherwise: prop_static has no modelscale in this engine);
  * a named prop (moved, shown and hidden by the director) -> stays as an invisible carrier (rendermode 10), the game
    model is its child (parentname), so every SetOrigin / angles of the director carries it along.
The game models use lit materials and the intro's cells are unlit (their brushes are UnlitGeneric), so every game model takes
its lighting from one sealed lit room (gm_probe_lit, set as every game model's lightingorigin).
"""
import os, math
import numpy as np
from lib import vmfedit as E
from lib.mesh import angle_matrix
from lib.stock import _find, STOCK_ROOTS

GEN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(GEN, 'out', 'models-src')
CUBE = 'models/props/metal_box.mdl'
TURRET = 'models/props/turret_01.mdl'
BED, COVER = 'models/props/bed_body_reference.mdl', 'models/props/bed_cover_reference.mdl'

# custom model -> [(game model, options)]: the game models fill the copy's triangles in this order
SWAPS = {
    'p9_opening_cube_metric_v3': [(CUBE, {})], 'p9_joined_cube_v2': [(CUBE, {})], 'r11_pc_cube': [(CUBE, {})],
    'r11_tw_cube': [(CUBE, dict(color='90 90 90'))], 'r11_sc_cube': [(CUBE, dict(color='140 140 140'))],
    'r11_fl_cube': [(CUBE, {})], 'r11_ic_cube': [(CUBE, {})], 'r11_ic_cube_s': [(CUBE, dict(color='90 90 90'))],
    'p9_opening_bed_body_metric_v4': [(BED, {})], 'r11_cp_pod': [(BED, {}), (COVER, {})],
    'r11_tu_turret': [(TURRET, {})], 'r11_tu_turret_w': [(TURRET, dict(extra='r11_tu_twires'))],
    'r11_tu_turret_inv': [(TURRET, dict(color='158 158 160'))], 'r11_tw_turret': [(TURRET, {})],
    'r11_ic_turret': [(TURRET, {})], 'r11_ic_turret_top': [(TURRET, {})],
    # the open turrets are own models (shell panels spread): the game turret in the same eye frame (+Z up, eye toward -X,
    # origin = the eye), opened by its own animation
    'r11_tu_turret_open': [(TURRET, dict(frame=1.0, anim='idlealert'))],
    'r11_ic_turret_open': [(TURRET, dict(frame=1.0, anim='idlealert'))],
    'r11_fl_sphere': [('models/props_backstage/vacum_hover.mdl', {})],
    'r11_op_door': [('models/props/portaldoor.mdl', {})], 'r11_sc_a_cake': [('models/props/cake/cake.mdl', {})],
    'p9_bottle_front_v2': [('models/props/water_bottle/water_bottle.mdl', {})],
    'p9_bottle_back_v2': [('models/props/water_bottle/water_bottle.mdl', {})],
    'r11_ic_can': [('models/props/food_can/food_can.mdl', dict(color='115 115 115'))],
    'r11_ic_dcan': [('models/props/food_can/food_can.mdl', dict(color='90 90 90'))],
}
LIGHT = '214 226 230 130'           # as the base map's lights
ROOM = np.array([0.0, -12000.0, 0.0])  # the lighting room for moving game models (empty space: the map ends at y -6982)
ROOM_H = 256.0


def _smd_tris(name):
    out, cur = [], None
    lines = open(os.path.join(SRC, name + '.smd')).read().split('\n')
    i = lines.index('triangles') + 1
    while lines[i] != 'end':
        out.append(np.mean([[float(x) for x in lines[i + k].split()[1:4]] for k in (1, 2, 3)], axis=0)); i += 4
    return np.array(out)


def _stock_centroids(model, posed=False, seq=None):
    """triangle centroids of a game model: the reference pose the copies were built from (VVD), or posed=True the pose
    the engine draws (the sequence's first frame: turret, beds, door and hover sphere are turned 90 degrees in it)"""
    if posed:
        from mdlpose import posed_tris
        return np.array([np.mean(P, axis=0) for P in posed_tris(_find(STOCK_ROOTS, model), seq)[0]])
    from mdlread import read_model
    m = read_model(_find(STOCK_ROOTS, model))
    return np.array([np.mean(P, axis=0) for _, P, _, _ in m['tris']])


def _fit(a, b):
    """similarity b ~ s R a + t (Umeyama)"""
    ma, mb = a.mean(0), b.mean(0); A, B = a - ma, b - mb
    U, S, Vt = np.linalg.svd(B.T @ A / len(a))
    D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt; s = np.trace(np.diag(S) @ D) / (A ** 2).sum(axis=1).mean()
    t = mb - s * R @ ma
    err = np.abs(s * a @ R.T + t - b).max()
    return R, s, t, err


def matrix_angles(M):
    """rotation matrix -> Source angles (pitch, yaw, roll), the inverse of angle_matrix"""
    fwd, left, up = M[:, 0], M[:, 1], M[:, 2]
    pitch = np.degrees(np.arcsin(-np.clip(fwd[2], -1, 1)))
    if abs(fwd[2]) < 0.99999:
        yaw = np.degrees(np.arctan2(fwd[1], fwd[0])); roll = np.degrees(np.arctan2(left[2], up[2]))
    else:
        yaw = np.degrees(np.arctan2(-left[0], left[1])); roll = 0.0
    out = (float(pitch), float(yaw), float(roll))
    assert np.allclose(angle_matrix(*out), M, atol=1e-6), out
    return out


def frames():
    """custom model -> [(game model, R, s, t, options)] in the custom model's coordinates"""
    out = {}
    for name, parts in SWAPS.items():
        if not os.path.exists(os.path.join(SRC, name + '.smd')): continue
        tris = _smd_tris(name); k = 0; got = []
        cov = None
        for model, opt in parts:
            if opt.get('frame'):                         # the eye frame of the reference pose, carried over to the drawn pose
                from lib.stock import TURRET_EYE
                from lib.mesh import rot_z
                k_ = opt['frame']; Rb = rot_z(-90)
                Rg, sg, tg, eg = _fit(_stock_centroids(model, posed=True), _stock_centroids(model))     # drawn -> reference
                assert eg < 8.0, eg                      # idle legs differ a little from the reference pose
                got.append((model, Rb @ Rg, k_ * sg, k_ * Rb @ (tg - np.asarray(TURRET_EYE)), opt)); continue
            st = _stock_centroids(model, posed=True); n = len(st)
            if model == COVER and cov is not None:      # the cover sits in the body's frame
                got.append((model,) + cov + (opt,)); k += n; continue
            if len(tris) < k + n:                        # an own model, not a stock copy (the old ascent cube): the game
                assert model == CUBE, (name, model)      # cube centred on its box, same size, unturned
                lo, hi = tris.min(0), tris.max(0)
                got.append((model, np.eye(3), float(np.max(hi - lo)) / 34.0, (lo + hi) / 2, opt)); continue
            R, s, t, err = _fit(st, tris[k:k + n])
            assert err < 0.1 * s * np.ptp(st, axis=0).max() + 0.5, (name, model, err)    # a bed's per-axis scale, the turret's idle legs
            got.append((model, R, s, t, opt)); cov = (R, s, t); k += n
        out[name] = got
    return out


def light_room(v):
    """a sealed room lit like the film's cells (key light above front-left, soft fill): every moving game model takes
    its lighting from here (lightingorigin), since the places it spawns at are dark parking spots"""
    h, w = ROOM_H, 16.0
    for ax in range(3):
        for sgn in (-1, 1):
            lo = ROOM - h; hi = ROOM + h
            if sgn < 0: hi = hi.copy(); hi[ax] = ROOM[ax] - h + w
            else: lo = lo.copy(); lo[ax] = ROOM[ax] + h - w
            E.add_box(v, lo, hi, 'corehub_intro/gm_lightroom')
    # walls: the game's tile texture with a neutral grey reflectivity for vrad's bounce (brown metal tinted the models
    # brown in r11f, the tile's own colour green in r11g)
    mat = os.path.join(GEN, 'out', 'materials', 'corehub_intro', 'gm_lightroom.vmt')
    os.makedirs(os.path.dirname(mat), exist_ok=True)
    open(mat, 'w').write('"LightmappedGeneric"\n{\n\t"$basetexture" "tile/white_ceiling_tile001a"\n\t"$reflectivity" "[0.6 0.6 0.6]"\n}\n')
    v.create_ent(classname='info_target', targetname='gm_probe_lit', origin=E.fmt(ROOM))
    # the film's cells are bright and soft: a key above front-left and fills from the other sides (r11e's key alone, 260 at
    # 250 units, left the cube and bed far darker than the film; r11h's 420 key still read mid-grey where the film is white)
    for off, lt in (((-70.0, 50.0, 100.0), '240 242 245 1050'), ((90.0, -80.0, 20.0), '220 226 232 420'),
                    ((-40.0, -110.0, -60.0), '220 226 232 350'), ((60.0, 100.0, -40.0), '220 226 232 350')):
        v.create_ent(classname='light', origin=E.fmt(ROOM + np.array(off)), _light=lt, _constant_attn='0', _linear_attn='0',
                     _quadratic_attn='1')


def apply(v, d):
    F = frames()
    light_room(v)
    n_conv = n_child = 0
    for e in list(v.entities):
        mdl = e['model', '']
        if not mdl.startswith('models/corehub_intro/'): continue
        name = mdl[len('models/corehub_intro/'):-4]
        if name not in F: continue
        A = angle_matrix(*E.vec(e['angles', '0 0 0'])); P = np.array(E.vec(e['origin']))
        tname = e['targetname', '']
        for j, (model, R, s, t, opt) in enumerate(F[name]):
            M = A @ R; org = P + A @ t; ang = matrix_angles(M)
            probe = 'gm_probe_%d' % (n_conv + n_child)
            if tname or j > 0 or abs(s - 1.0) > 0.02 or e['classname'] != 'prop_static' or opt.get('extra') or opt.get('anim'):
                # this 2009 build applies modelscale twice (r11f in the game: the 4.6 lab spheres, the 3.4 can and the 1.44
                # pod all came out larger by their own scale again): the keyvalue is the square root of the wanted scale
                kv = dict(lightingorigin='gm_probe_lit', modelscale='%.4f' % math.sqrt(s))
                if opt.get('color'): kv['rendercolor'] = opt['color']
                if opt.get('anim'): kv['DefaultAnim'] = opt['anim']
                if tname: kv['parentname'] = tname
                c = E.add_prop(v, model, org, ang, **kv)
                n_child += 1
                if opt.get('extra'):
                    E.add_prop(v, 'models/corehub_intro/%s.mdl' % opt['extra'], P, E.vec(e['angles', '0 0 0']),
                               **({'parentname': tname} if tname else {}))
            else:
                e['model'] = model; e['origin'] = E.fmt(org); e['angles'] = E.fmt(ang)
                e['lightingorigin'] = 'gm_probe_lit'
                c = e
            # every game model is lit in the lighting room (the cells they stand in are unlit)
        if e['model', ''].startswith('models/corehub_intro/'):      # the copy: an invisible carrier, or gone
            if tname: e['rendermode'] = '10'; e['renderamt'] = '0'
            else: v.remove_ent(e)
        n_conv += 1
    for e in list(v.entities):                           # the r10 base's three lab spheres: replaced by r11_fl_sphere, they
        if e['targetname', ''].startswith('r10_lab_tur_'): v.remove_ent(e)     # came back in front of the 104.5 s camera
    print('stockprops: %d placements now game models (%d child props), %d custom models swapped' % (n_conv, n_child, len(F)))
