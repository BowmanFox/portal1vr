"""Bones and the first frame of a sequence of a compiled Source model (MDL v44-49), and the model's triangles posed
the way the engine draws them (a prop shows its sequence, not the reference pose the VVD stores).
posed_tris(mdl, seq=None) -> [3,3] vertex arrays per triangle, same order as mdlread.read_model's tris."""
import struct, math
import numpy as np
from mdlread import read_model, _cstr


def _quat_matrix(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                     [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                     [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def _euler_quat(a):           # Source AngleQuaternion(RadianEuler)
    sr, cr = math.sin(a[0] * .5), math.cos(a[0] * .5)
    sp, cp = math.sin(a[1] * .5), math.cos(a[1] * .5)
    sy, cy = math.sin(a[2] * .5), math.cos(a[2] * .5)
    return (sr * cp * cy - cr * sp * sy, cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy, cr * cp * cy + sr * sp * sy)


def _f16(h):
    return float(np.frombuffer(struct.pack('<H', h), dtype='<f2')[0])


def bones(b):
    nb, bi = struct.unpack_from('<ii', b, 156)
    out = []
    for i in range(nb):
        o = bi + i * 216
        name = _cstr(b, o + struct.unpack_from('<i', b, o)[0])
        parent = struct.unpack_from('<i', b, o + 4)[0]
        pos = struct.unpack_from('<3f', b, o + 32); quat = struct.unpack_from('<4f', b, o + 44)
        rot = struct.unpack_from('<3f', b, o + 60); posscale = struct.unpack_from('<3f', b, o + 72); rotscale = struct.unpack_from('<3f', b, o + 84)
        p2b = np.array(struct.unpack_from('<12f', b, o + 96)).reshape(3, 4)
        out.append(dict(name=name, parent=parent, pos=pos, quat=quat, rot=rot, posscale=posscale, rotscale=rotscale, p2b=p2b))
    return out


def _value0(b, vp, off):
    """frame 0 of an mstudioanimvalue_t run (value index 1 after the num.valid/num.total header)"""
    if off == 0: return 0.0
    return float(struct.unpack_from('<h', b, vp + off + 2)[0])


def sequences(b):
    ns, si = struct.unpack_from('<ii', b, 188)
    out = []
    for i in range(ns):
        o = si + i * 212
        out.append((_cstr(b, o + struct.unpack_from('<i', b, o + 4)[0]), o))
    return out


def frame0(b, seq=None):
    """local (pos, quat) per bone at frame 0 of the sequence (default: sequence 0)"""
    B = bones(b)
    seqs = sequences(b)
    so = seqs[0][1] if seq is None else next(o for n, o in seqs if n.lower() == seq.lower())
    animidx = struct.unpack_from('<i', b, so + 60)[0]
    a = struct.unpack_from('<h', b, so + animidx)[0]
    nla, lai = struct.unpack_from('<ii', b, 180)
    ad = lai + a * 100
    animblock, animindex = struct.unpack_from('<ii', b, ad + 52)
    sectionindex, sectionframes = struct.unpack_from('<ii', b, ad + 80)
    if sectionframes:
        animblock, animindex = struct.unpack_from('<ii', b, ad + sectionindex)
    assert animblock == 0, 'animation in an external .ani block'
    loc = [(np.array(x['pos']), np.array(x['quat'])) for x in B]
    p = ad + animindex
    while True:
        bone, flags, nxt = struct.unpack_from("<BBh", b, p)
        if bone == 255: break               # no animated bone
        x = B[bone]; d = p + 4
        delta = flags & 0x10
        q = None; pos = None
        if flags & 0x02:
            X, Y, ZW = struct.unpack_from('<HHH', b, d)
            qx = (X - 32768) / 32768.0; qy = (Y - 32768) / 32768.0; qz = ((ZW & 0x7fff) - 16384) / 16384.0
            qw = math.sqrt(max(0.0, 1 - qx * qx - qy * qy - qz * qz)) * (-1 if ZW >> 15 else 1)
            q = (qx, qy, qz, qw)
        elif flags & 0x20:
            v = struct.unpack_from('<Q', b, d)[0]
            qx = ((v & 0x1fffff) - 1048576) / 1048576.5; qy = (((v >> 21) & 0x1fffff) - 1048576) / 1048576.5
            qz = (((v >> 42) & 0x1fffff) - 1048576) / 1048576.5
            qw = math.sqrt(max(0.0, 1 - qx * qx - qy * qy - qz * qz)) * (-1 if v >> 63 else 1)
            q = (qx, qy, qz, qw)
        elif flags & 0x08:
            offs = struct.unpack_from('<3h', b, d)
            e = [_value0(b, d, offs[j]) * x['rotscale'][j] + (0 if delta else x['rot'][j]) for j in range(3)]
            q = _euler_quat(e)
        if flags & 0x01:
            pp = d + (6 if flags & 0x02 else 0) + (8 if flags & 0x20 else 0)
            pos = tuple(_f16(h) for h in struct.unpack_from('<3H', b, pp))
        elif flags & 0x04:
            pv = d + (6 if flags & 0x08 else 0)
            offs = struct.unpack_from('<3h', b, pv)
            pos = tuple(_value0(b, pv, offs[j]) * x['posscale'][j] + (0 if delta else x['pos'][j]) for j in range(3))
        if q is not None: loc[bone] = (loc[bone][0], np.array(q))
        if pos is not None: loc[bone] = (np.array(pos), loc[bone][1])
        if nxt == 0: break
        p += nxt
    return B, loc


def posed_tris(mdl_path, seq=None):
    m = read_model(mdl_path)
    b = open(mdl_path, 'rb').read()
    B, loc = frame0(b, seq)
    W = []
    for i, x in enumerate(B):
        M = np.eye(4); M[:3, :3] = _quat_matrix(loc[i][1]); M[:3, 3] = loc[i][0]
        W.append(M if x['parent'] < 0 else W[x['parent']] @ M)
    S = []
    for i, x in enumerate(B):
        P2B = np.eye(4); P2B[:3, :] = x['p2b']
        S.append(W[i] @ P2B)
    out = []; nrm = []
    for (_, P, N, _), (bi, w, nb) in zip(m['tris'], m['skin_w']):
        V = np.zeros((3, 3)); Nn = np.zeros((3, 3))
        for k in range(3):
            for j in range(max(1, nb[k])):
                M = S[bi[k][j]]; V[k] += w[k][j] * (M[:3, :3] @ P[k] + M[:3, 3]); Nn[k] += w[k][j] * (M[:3, :3] @ N[k])
        out.append(V); nrm.append(Nn)
    m['posed_normals'] = nrm
    return out, m


def posed_model(mdl_path, seq=None):
    """read_model's dict with tris replaced by the posed ones (what the engine draws)"""
    posed, m = posed_tris(mdl_path, seq)
    m['tris'] = [(t[0], P, N, t[3]) for t, P, N in zip(m['tris'], posed, m['posed_normals'])]
    return m


if __name__ == '__main__':
    import sys
    for f in sys.argv[1:]:
        seq = None
        if ':' in f[3:]: f, seq = f.rsplit(':', 1)
        posed, m = posed_tris(f, seq)
        a = np.array([P for _, P, _, _ in m['tris']]).reshape(-1, 3); c = np.array(posed).reshape(-1, 3)
        print(f.split('/')[-1], seq, 'bind bbox', a.min(0).round(1), a.max(0).round(1), '| posed bbox', c.min(0).round(1), c.max(0).round(1),
              '| max move %.1f' % np.abs(a - c).max())
