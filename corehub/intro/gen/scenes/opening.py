"""Opening room (0-21.7 s): the relaxation chamber as the r10dm base has it, with the base director's camera
(fov 60, checked against the film: the room's edges, the window frame and the floor tiles fall on the film's
within a few pixels at 12-21 s). The models it places were lost with the old PC; models/opening.py rebuilds them
under their old names, so most of this scene lives there. Here only what the map / director needs besides:

- the hanging cable (p41_intro_ceiling_wire) falls at 6.8-7.15 s; after that the film never shows it again, but the
  rigid fallen model would float across the pod (its length turns horizontal): parked out of sight after 7.2 s.
- tones the film shows and the base map's stock materials do not (sampled on the film, flat unlit materials):
  the glazing frame and bars of the chamber are light (film 186-220, frame_steel / rail_light rendered 50-63), its
  frosted stripes faint (alpha 0.45 -> 0.2); the south side (seen only from below at 5-9 s) is dark in the film:
  its bars dark, its nearly clear glass (alpha 0.08) a dark veil (0.3, alpha 0.85) over the bright outer ceiling;
  the debris heaps by the north and east glass are light grey planks (black_wall_metal_001a rendered 30-35); the
  tops of the south / west walls over the pod, seen from below at 5-9 s, are mid grey (film 96-99; 'border' and
  black_wall_metal rendered 31-34).
- the room east of the chamber (seen square-on through the glass at 16.5-21.7 s): its dust floor and rubble are
  lighter south of y 40 (north of it the film shows that glass dark at 14-16 s, seen obliquely).
- the round door under the exit signs (11-15.5 s) is the own model r11_op_door instead of the stock one (see door()).
- the ceiling housing (p41_preview_housing_mesh, 10-11.3 s) is tinted with the ceiling's exposure curve (with a floor
  at 10.7-11.3 s: the film keeps it visible while the ceiling goes black).

Added Dec 2026 (op_ round; every number measured as film / preview means over a surface's pixels, tools in
offline/out/op_tools):
- prop tints over time (Op_Tint: slab, bottles, angled beam), as the film's brightness of each prop changes with the view.
- the lights' flash 6.85-7.85 s as two dark sheets in front of the static camera, band edges measured per film frame
  (flash()); the old env_screenoverlay r10_flicker_ov is switched off (SetFlicker redefined as a no-op).
- dark sheets over the lower south glass (18.2-21.7 s) and the lower north glass (16.4-21.7 s), and over the lower east
  glass (14.2-14.85 s); the lower north and east glass get own materials with MaterialModify proxies driven by
  material_modify_controls (north_glass(), east_glass(); the east strips are merged into one func_brush for that).
- the floor brush moves into a func_brush with its own MaterialModify material: exposure per time (floor_exposure()).
- the wall-top undersides outside the chamber show the ceiling's tiles (film 5-9 s, top-left corner).
- a thin tiled brush on the west wall (west_tiles()): the film's far wall continues there at 11-13.7 s.
"""
import numpy as np
from lib import vmfedit as E
from lib.gen import mat

F = 'corehub_intro/r11_op/'


def bmat(name, color):
    """brush material (UnlitGeneric flat colour) -> path"""
    mat(name, color, folder='corehub_intro/r11_op', model=False)
    return F + name


OP_CODE = r'''
opHousingTint <- -1;
function Op_Update(t) {
    if(t>=32.5)return;
    if(t>=7.2){local w=Entities.FindByName(null,"p41_intro_ceiling_wire");if(w!=null)w.SetOrigin(Vector(-12791.4,-201.4,-3000));}
    // the ceiling housing darkens with the ceiling's exposure (same curve as P41_Update)
    local ex=P41_Lerp1([[0,0.93],[9.6,0.93],[10.0,0.72],[10.3,0.56],[10.5,0.42],[10.6,0.30],[10.75,0.20],[10.9,0.08],[11.1,0.06],[11.6,0.10],[12.4,0.75],[21.2,0.75],[21.7,0.35],[22.05,0.35],[22.35,0.93],[33,0.93]],t);
    local c=(255.0*ex/0.93).tointeger(); local fl=P41_Lerp1([[10.55,0],[10.7,90],[10.9,90],[11.0,180],[11.3,180],[11.4,0]],t).tointeger(); if(c<fl)c=fl; if(c>255)c=255; if(c<0)c=0;   // the film keeps the housing visible (22-56) while the ceiling goes black
    if(c!=opHousingTint){opHousingTint=c;local h=Entities.FindByName(null,"p41_preview_housing_mesh");if(h!=null)h.__KeyValueFromString("rendercolor",c+" "+c+" "+c);}
    foreach(name,tab in opTintTabs) Op_Tint(name,tab,t);
}
// props whose film brightness changes with the view (measured: film / preview mean over each prop's pixels, 0.25 s)
opTint <- {};
opTintTabs <- {
  p41_intro_broken_slab_reference=[[0,0.86],[11.0,0.86],[11.25,0.96],[11.5,0.98],[13.25,0.98],[13.5,0.95],[13.75,0.86],[14.0,0.79],[14.25,0.75],[14.5,0.70],[14.75,0.66],[15.0,0.61],[15.25,0.53],[15.5,0.44],[15.75,0.36],[16.0,0.26],[16.5,0.26]],
  p41_intro_bottle_front=[[0,0.42],[13.6,0.42],[16.0,0.37],[16.5,0.665],[17.0,0.72],[18.0,0.77],[19.5,0.80],[21.5,0.81]],
  p41_intro_bottle_back=[[0,0.63],[13.5,0.63],[13.75,0.70],[14.0,0.76],[14.25,0.87],[14.5,0.95],[14.75,1.0],[15.75,0.99],[16.0,0.95],[16.25,0.89],[16.5,0.85],[17.0,0.80],[17.5,0.76],[18.0,0.73],[19.0,0.68],[19.5,0.65],[20.0,0.64]],
  p41_preview_foreground_angled_beam=[[0,1.0],[14.5,0.99],[15.0,0.94],[15.25,0.89],[15.5,0.83],[15.75,0.78],[16.0,0.72],[16.25,0.68],[16.5,0.68]]
};
function Op_Tint(name,tab,t){
    local c=(255.0*P41_Lerp1(tab,t)).tointeger(); if(c>255)c=255; if(c<0)c=0;
    if((name in opTint)&&opTint[name]==c)return;
    opTint[name]<-c;
    local e=Entities.FindByName(null,name); if(e!=null)e.__KeyValueFromString("rendercolor",c+" "+c+" "+c);
}
'''

OUTCEIL = (0.45, 0.44, 0.45)      # undersides of the wall tops outside the chamber (ceiling tiles, darker)
SIDE_UP = ((0.30, 0.30, 0.30), 0.85)
AREA = ((-13600.0, -500.0, -60.0), (-12400.0, 400.0, 300.0))
FLOOR_Y1 = 40.0          # only the part seen square-on through the east glass at 16.5-21.7 s (north of it the film
                         # shows the glass dark at 14-16 s, seen obliquely)


def in_area(lo, hi):
    return all(hi[i] >= AREA[0][i] and lo[i] <= AREA[1][i] for i in range(3))


def side_normal(side):
    n = side.normal(); return np.array([n.x, n.y, n.z])


def retexture(v):
    frame = bmat('r11_op_frame', (0.80, 0.80, 0.79))
    frame_d = bmat('r11_op_frame_d', (0.22, 0.22, 0.22))         # the south side, seen from below in shadow at 5-9 s
    side = 'corehub_intro/r11_op/r11_op_sideglass'
    mat('r11_op_sideglass', (0.30, 0.30, 0.30), folder='corehub_intro/r11_op', model=False, alpha=0.85, translucent=True, nocull=True)
    side_up = 'corehub_intro/r11_op/r11_op_sideglass_up'
    mat('r11_op_sideglass_up', SIDE_UP[0], folder='corehub_intro/r11_op', model=False, alpha=SIDE_UP[1], translucent=True, nocull=True)
    frost = 'corehub_intro/r11_op/r11_op_frost'
    mat('r11_op_frost', (0.62, 0.63, 0.63), folder='corehub_intro/r11_op', model=False, alpha=0.2, translucent=True, nocull=True)
    deb = [bmat('r11_op_deb%d' % k, c) for k, c in enumerate([(0.38, 0.38, 0.37), (0.52, 0.52, 0.51), (0.63, 0.63, 0.62), (0.73, 0.73, 0.72)])]
    walltop = bmat('r11_op_walltop', (0.38, 0.38, 0.38))
    mat('r11_op_outceil', OUTCEIL, base='tile/white_ceiling_tile001a', folder='corehub_intro/r11_op', model=False)
    outceil = F + 'r11_op_outceil'
    ceil_side = next((x for e in v.entities if e['targetname', ''] == 'p41_preview_ceiling_exposure' for s in e.solids for x in s.sides
                      if 'ceiling_exposure' in x.mat.lower() and side_normal(x)[2] > 0.9), None)
    trim = bmat('r11_op_trim', (0.58, 0.58, 0.57))
    light = np.array([0.35, -0.45, 0.82]); light /= np.linalg.norm(light)
    n_frame = n_deb = n_wall = 0
    for e in [v.spawn] + list(v.entities):
        for s in e.solids:
            lo, hi = E.solid_bounds(s)
            if not in_area(lo, hi): continue
            mats = {x.mat.lower() for x in s.sides}
            if mats == {'corehub_intro/p9_room_metric_v13/rail_light'}:          # glazing bars (light in the film)
                south = hi[1] < -230
                for x in s.sides:          # their undersides are what the camera sees at 5-9 s (dark in the film)
                    x.mat = frame_d if (south or side_normal(x)[2] < -0.5) else frame
                n_frame += 1
            elif 'corehub_intro/p9_room_metric_v13/room_side_clear' in mats:     # south glass: the film is dark beyond it
                up = lo[2] > 159          # the upper pane: the outer ceiling's tiles show through it at 5-9 s
                for x in s.sides:
                    if x.mat.lower() == 'corehub_intro/p9_room_metric_v13/room_side_clear': x.mat = side_up if up else side
            elif 'corehub_intro/p9_room_metric_v13/room_frosted_engraving' in mats:   # frosted stripes: faint in the film
                for x in s.sides:
                    if x.mat.lower() == 'corehub_intro/p9_room_metric_v13/room_frosted_engraving': x.mat = frost
            elif e['targetname', ''] == 'p41_p9_exterior_glazing_seal':
                south = hi[1] < -230
                for x in s.sides:
                    if 'frame_steel' in x.mat.lower(): x.mat = frame_d if south else frame
                n_frame += 1
            elif mats == {'metal/black_wall_metal_001a'} or (mats == {'concrete/concrete_modular_floor001a'} and max(hi[i] - lo[i] for i in range(3)) < 160):
                # debris heaps by the glass: light grey planks in the film (125-135 lit, 65-75 in shadow)
                for x in s.sides:
                    d = float(side_normal(x) @ light) * 0.5 + 0.5
                    x.mat = deb[min(3, int(d * 4))]
                n_deb += 1
            elif 'metal/black_wall_metal_001a' in mats and 'tools/toolsnodraw' in mats:   # wall tops round the pod
                for x in s.sides:
                    if 'black_wall_metal' in x.mat.lower(): x.mat = trim
                n_wall += 1
            elif any(m.endswith('/border') for m in mats) and 'tools/toolsnodraw' in mats:
                for x in s.sides:
                    if not x.mat.lower().endswith('/border'): continue
                    if side_normal(x)[2] > 0.9 and ceil_side is not None:     # (normal() points into the brush)
                        # underside, seen through the upper glass from the pod at 5-9 s: the film shows the ceiling's
                        # tile grid continuing there, darker (film 90-100 with the grid lines)
                        x.mat = outceil; x.uaxis = ceil_side.uaxis.copy(); x.vaxis = ceil_side.vaxis.copy()
                    else: x.mat = walltop
                n_wall += 1
    assert n_frame == 8 + 15 and n_deb >= 60 and n_wall >= 8, (n_frame, n_deb, n_wall)
    # the room east of the chamber, seen through the glass at 16.5-21.7 s: its floor is light grey in the film (128-140
    # through the glass, i.e. about 0.55 behind it; the dust_* floor rendered 70-90), its rubble light too
    floor = bmat('r11_op_outfloor', (0.52, 0.52, 0.51))
    n_floor = 0
    for e in v.entities:
        if e['classname'] != 'func_detail': continue
        for s in e.solids:
            lo, hi = E.solid_bounds(s)
            if lo[0] < -12790 or lo[0] > -11000 or hi[1] < -1100 or lo[1] > FLOOR_Y1 or hi[2] > 60: continue
            changed = False
            for x in s.sides:
                m = x.mat.lower()
                if '/p9_exterior_v2/dust_' in m: x.mat = floor; changed = True
                elif '/rubble_u' in m:
                    dd = float(side_normal(x) @ light) * 0.5 + 0.5
                    x.mat = deb[min(3, int(dd * 4))]; changed = True
            n_floor += changed
    assert n_floor > 100, n_floor


def door(v):
    """the stock round door (drawn lying under the floor by the preview) becomes the own model r11_op_door, centred
    where the film shows it: 46 px under the exit signs at 12.5 s -> world (-13079, 1075, 2), radius 80, on the wall
    through the signs (normal yaw -53)"""
    e = E.one(v, model='models/props/portaldoor.mdl')
    e['model'] = 'models/corehub_intro/r11_op_door.mdl'
    e['origin'] = E.fmt((-13080.0, 1074.5, 4.0))
    e['angles'] = '0 -53 0'
    e['modelscale'] = '1'


# the lights' flash 6.85-7.85 s: band of film columns already lit, per film frame n (x0, x1 on the 640 frame; measured
# with the frames before (201) and after (240) as references)
FLASH_BAND = [(205, 382, 412), (206, 344, 436), (207, 292, 469), (208, 233, 506), (209, 187, 540), (210, 150, 565), (211, 140, 574),
              (212, 139, 573), (213, 142, 571), (214, 157, 558), (215, 190, 526), (216, 224, 489), (217, 248, 457), (218, 257, 447),
              (222, 257, 446), (224, 252, 449), (225, 246, 455), (226, 236, 464), (227, 225, 476), (228, 210, 493), (229, 191, 512),
              (230, 168, 534), (231, 142, 560), (232, 109, 590), (233, 73, 624), (234, 34, 660), (235, -20, 680)]


def flash(v, d):
    """two dark sheets in front of the static camera hide the not yet lit parts of the picture (models/opening.py)"""
    from models import opening as M
    f, r, u = M.flash_basis()
    c = np.array(M.FLASH_EYE) + f * M.FLASH_D
    def at(x):
        return c + r * ((x / 640.0) * 2 - 1) * M.FLASH_TH * M.FLASH_D
    for nm in ('r11_op_veil_l', 'r11_op_veil_r'):
        E.add_prop(v, 'models/corehub_intro/%s.mdl' % nm, tuple(c), name=nm)
    rows_l, rows_r = [], []
    for n, x0, x1 in FLASH_BAND:
        t = n * 1001.0 / 30000.0 + 1.0 / 120.0
        rows_l.append('[%.4f,Vector(%.3f,%.3f,%.3f)]' % ((t,) + tuple(at(x0))))
        rows_r.append('[%.4f,Vector(%.3f,%.3f,%.3f)]' % ((t,) + tuple(at(x1))))
    d.append('opFlashL <- [%s];\nopFlashR <- [%s];' % (','.join(rows_l), ','.join(rows_r)) + r'''
function Op_VeilAt(tab,t){
    if(t<=tab[0][0])return tab[0][1];
    for(local i=0;i<tab.len()-1;i++)if(t<tab[i+1][0]){local k=(t-tab[i][0])/(tab[i+1][0]-tab[i][0]);return tab[i][1]+(tab[i+1][1]-tab[i][1])*k;}
    return tab[tab.len()-1][1];
}
function Op_Flash(t){
    local on=(t>=6.85&&t<7.86);
    local l=Entities.FindByName(null,"r11_op_veil_l"), r=Entities.FindByName(null,"r11_op_veil_r");
    if(l!=null)l.SetOrigin(on?Op_VeilAt(opFlashL,t):Vector(-12825,-191,-3000));
    if(r!=null)r.SetOrigin(on?Op_VeilAt(opFlashR,t):Vector(-12825,-191,-3000));
    local s=Entities.FindByName(null,"r11_op_southveil");
    if(s!=null)s.SetOrigin((t>=18.2&&t<21.7)?Vector(-13128,-236,83):Vector(-13128,-236,-3000));
}
// the band replaces the old screen overlay (the game drew it, the preview could not): keep it off
function SetFlicker(t){}
''')
    d.hook('Op_Flash(t);', late=True)
    E.add_prop(v, 'models/corehub_intro/r11_op_southveil.mdl', M.SOUTH_VEIL_ORIGIN, name='r11_op_southveil')


# the lower north glass (11-21.7 s): the film shows the outer room through it brighter at 13.5-16 s and much darker from
# 16.4 s on (seen at the picture's left edge then). Own material with a MaterialModify proxy driven by a
# material_modify_control (as the base map's ceiling exposure), plus a dark sheet (r11_op_nveil) from 16.4 s.
NGLASS_COLOR = [[0, 0.47], [13.25, 0.47], [13.5, 0.55], [13.75, 0.62], [14.0, 0.67], [14.75, 0.67], [15.0, 0.66], [15.25, 0.64],
                [15.5, 0.62], [15.75, 0.60], [16.0, 0.545], [16.25, 0.41], [16.5, 0.30], [17.0, 0.30], [21.7, 0.47]]


def north_glass(v, d):
    from lib import gen
    from models import opening as M
    ent = None
    for e in v.entities:
        if e['classname'] != 'func_brush' or len(e.solids) != 1: continue
        lo, hi = E.solid_bounds(e.solids[0])
        if abs(lo[1] - 176) < 1.5 and abs(hi[1] - 178) < 1.5 and lo[2] < 10 and abs(hi[2] - 158) < 1.5 and hi[0] - lo[0] > 600:
            ent = e
    assert ent is not None
    ent['targetname'] = 'r11_op_nglass'
    mat('r11_op_nglass', (0.47, 0.47, 0.47), base='lights/white002', folder='corehub_intro/r11_op', model=False, alpha=0.34, translucent=True, nocull=True)
    key = 'corehub_intro/r11_op/r11_op_nglass'
    gen._mats[key] = gen._mats[key].rstrip().rstrip('}') + '"Proxies"' + chr(10) + '{' + chr(10) + '"MaterialModify"' + chr(10) + '{' + chr(10) + '}' + chr(10) + '}' + chr(10) + '}' + chr(10)
    n = 0
    for x in ent.solids[0].sides:
        if 'chamber_glass' in x.mat.lower(): x.mat = key; n += 1
    assert n >= 1
    v.create_ent(classname='material_modify_control', materialName=key, materialVar='$color', origin='-13000 0 0',
                 parentname='r11_op_nglass', targetname='r11_op_nglass_ctl')
    E.add_prop(v, 'models/corehub_intro/r11_op_nveil.mdl', M.NORTH_VEIL_ORIGIN, name='r11_op_nveil')
    d.append('opNGlassTab <- [%s];' % ','.join('[%g,%g]' % (t, c) for t, c in NGLASS_COLOR) + r'''
opNGlassC <- -1;
function Op_NGlass(t){
    if(t>=32.5)return;
    local c=(P41_Lerp1(opNGlassTab,t)*100+0.5).tointeger();
    if(c!=opNGlassC){opNGlassC=c;local f=c/100.0;EntFire("r11_op_nglass_ctl","SetMaterialVar","["+f+" "+f+" "+f+"]",0);}
    local s=Entities.FindByName(null,"r11_op_nveil");
    if(s!=null)s.SetOrigin((t>=16.4&&t<21.7)?Vector(-13128,174.5,83):Vector(-13128,174.5,-3000));
}
''')
    d.hook('Op_NGlass(t);', late=True)


def west_tiles(v):
    """seen through the north-west glass at 11-13.7 s the film's tiled far wall reaches about 210 units further west than the
    map's diagonal wall (to y 325 on the west wall's plane: film corner unprojected at 11.5 / 12.5 s); the map has the
    dark service_concrete west wall there. A thin detail brush with the far wall's tiles in front of it."""
    s = E.add_box(v, (-13790.0, 325.0, 0.0), (-13789.0, 1030.0, 274.0), 'tools/toolsnodraw', ent='detail',
                  mats={'+x': 'corehub_intro/p9_joined_v12/far_wall'})
    s.east.uaxis = E.UVAxis(0, 1, 0, 0, 0.25) if hasattr(E, 'UVAxis') else s.east.uaxis
    return s


# the chamber floor's brightness changes with the view in the film (op_ measurement: film / preview mean over the floor's
# pixels, 0.5 s steps: 93 at 11.5 s, 129 at 15 s, 101 at 20-21.5 s against a constant 115): own copy of its material
# with a MaterialModify proxy; the floor brush moves from its func_detail into a func_brush that carries the control.
FLOOR_EXPOSURE = [[0, 1.0], [11.25, 0.81], [11.75, 0.95], [12.0, 0.99], [13.0, 1.026], [13.5, 1.05], [14.0, 1.08], [14.5, 1.11],
                  [15.0, 1.12], [15.5, 1.10], [16.0, 1.035], [16.5, 0.99], [17.0, 0.957], [17.5, 0.94], [18.0, 0.94],
                  [21.69, 0.94], [21.7, 1.0]]   # (the film reaches 0.88 at 19.5-21.7 s; held at 0.94: darker checker loses outlines)
FLOOR_RGB = (0.53, 0.543, 0.546)


def floor_exposure(v, d):
    from lib import gen
    key = 'corehub_intro/r11_op/r11_op_floor'
    mat('r11_op_floor', FLOOR_RGB, base='tile/white_floor_tile002b', folder='corehub_intro/r11_op', model=False)
    gen._mats[key] = gen._mats[key].rstrip().rstrip('}') + '"Proxies"' + chr(10) + '{' + chr(10) + '"MaterialModify"' + chr(10) + '{' + chr(10) + '}' + chr(10) + '}' + chr(10) + '}' + chr(10)
    hits = [(e, s) for e in v.entities if e['classname'] == 'func_detail' for s in e.solids
            if any('p9_room_metric_v13/opening_floor' in x.mat.lower() for x in s.sides)]
    assert len(hits) == 1, len(hits)
    e, s = hits[0]
    e.solids.remove(s)
    fb = v.create_ent(classname='func_brush', targetname='r11_op_floor', Solidity='1', disableshadows='1', origin='-13000 0 0')
    fb.solids.append(s)
    for x in s.sides:
        if 'opening_floor' in x.mat.lower(): x.mat = key
    v.create_ent(classname='material_modify_control', materialName=key, materialVar='$color', origin='-13000 0 0',
                 parentname='r11_op_floor', targetname='r11_op_floor_ctl')
    d.append('opFloorTab <- [%s];' % ','.join('[%g,%g]' % (t, c) for t, c in FLOOR_EXPOSURE) + r'''
opFloorK <- -1;
function Op_Floor(t){
    if(t>=32.5)return;
    local k=(P41_Lerp1(opFloorTab,t)*200+0.5).tointeger();
    if(k!=opFloorK){opFloorK=k;local f=k/200.0;EntFire("r11_op_floor_ctl","SetMaterialVar","["+(f*%g)+" "+(f*%g)+" "+(f*%g)+"]",0);}
}
''' % FLOOR_RGB)
    d.hook('Op_Floor(t);', late=True)


# the lower east glass seen obliquely at 14.2-15.5 s is much darker in the film (70-93 against 111-117), slightly
# lighter from 16.5 s (111 against 105): its strips (one func_brush each in the base map) are merged into one func_brush
# with an own material driven like the north glass, plus a dark sheet (r11_op_eveil) at 14.2-14.85 s.
EGLASS_COLOR = [[0, 0.47], [14.1, 0.47], [14.25, 0.0], [15.25, 0.0], [15.5, 0.25], [16.0, 0.42], [16.5, 0.53], [21.69, 0.53], [21.7, 0.47]]


def east_glass(v, d):
    from lib import gen
    from models import opening as M
    key = 'corehub_intro/r11_op/r11_op_eglass'
    mat('r11_op_eglass', (0.47, 0.47, 0.47), base='lights/white002', folder='corehub_intro/r11_op', model=False, alpha=0.34, translucent=True, nocull=True)
    gen._mats[key] = gen._mats[key].rstrip().rstrip('}') + '"Proxies"' + chr(10) + '{' + chr(10) + '"MaterialModify"' + chr(10) + '{' + chr(10) + '}' + chr(10) + '}' + chr(10) + '}' + chr(10)
    strips = []
    for e in list(v.entities):
        if e['classname'] != 'func_brush' or e['targetname', ''] or not e.solids: continue
        b = [E.solid_bounds(x) for x in e.solids]
        if all(lo[0] > -12784.5 and hi[0] < -12781.5 and hi[2] < 158.5 for lo, hi in b) and                 any('chamber_glass' in x.mat.lower() for so in e.solids for x in so.sides):
            strips.append(e)
    assert len(strips) >= 20, len(strips)
    keep = strips[0]; keep['targetname'] = 'r11_op_eglass'
    for e in strips[1:]:
        keep.solids.extend(e.solids); e.solids.clear(); v.remove_ent(e)
    for so in keep.solids:
        for x in so.sides:
            if 'chamber_glass' in x.mat.lower(): x.mat = key
    v.create_ent(classname='material_modify_control', materialName=key, materialVar='$color', origin='-13000 0 0',
                 parentname='r11_op_eglass', targetname='r11_op_eglass_ctl')
    E.add_prop(v, 'models/corehub_intro/r11_op_eveil.mdl', M.EAST_VEIL_ORIGIN, name='r11_op_eveil')
    d.append('opEGlassTab <- [%s];' % ','.join('[%g,%g]' % (t, c) for t, c in EGLASS_COLOR) + r'''
opEGlassC <- -1;
function Op_EGlass(t){
    if(t>=32.5)return;
    local c=(P41_Lerp1(opEGlassTab,t)*100+0.5).tointeger();
    if(c!=opEGlassC){opEGlassC=c;local f=c/100.0;EntFire("r11_op_eglass_ctl","SetMaterialVar","["+f+" "+f+" "+f+"]",0);}
    local s=Entities.FindByName(null,"r11_op_eveil");
    if(s!=null)s.SetOrigin((t>=14.2&&t<14.85)?Vector(-12785,-30.5,83):Vector(-12785,-30.5,-3000));
}
''')
    d.hook('Op_EGlass(t);', late=True)
    return len(strips)


def apply(v, d):
    retexture(v)
    door(v)
    d.append(OP_CODE)
    d.hook('Op_Update(t);', late=True)
    flash(v, d)
    north_glass(v, d)
    west_tiles(v)
    floor_exposure(v, d)
    east_glass(v, d)
