"""Scena 3D motywów (Blender jako moduł Pythona: pip install bpy). Całość jest modelowana i oświetlana tym skryptem, bez cudzych obrazów i modeli.
Użycie: python scena.py <sezon> <pora,pora|*> <poziom,pion> <katalog> [próbki] [skala%]
Wynik: <katalog>/<uklad>_<sezon>_<pora>.npz = światło liniowe, przezroczystość nieba i odległość; niebo, mgłę, śnieg i kolory dokłada zloz.py"""
import sys, os, math
import numpy as np
import bpy, mathutils

SEZON, PORY, UKL, OUT = sys.argv[1:5]; SPP = int(sys.argv[5]) if len(sys.argv) > 5 else 96; SK = int(sys.argv[6]) if len(sys.argv) > 6 else 100
PORY = ["swit", "rano", "dzien", "wieczor", "noc"] if PORY == "*" else PORY.split(","); os.makedirs(OUT, exist_ok=True)
ZIMA = SEZON in ("zima", "boze_narodzenie"); BN = SEZON == "boze_narodzenie"; WN = SEZON == "wielkanoc"
rng = np.random.default_rng(12)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; COL = sc.collection
s_ = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
def lin(h): c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255; return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


# ------------------------------------------------------------ materiały
def mat(name, col=None, attr=False, rough=.8, emit=0, trans=0, bump=0, bscale=6., metal=0, spec=.3, sss=0):
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Specular IOR Level"].default_value = spec
    src = None
    if attr: a = N.new("ShaderNodeAttribute"); a.attribute_name = "Col"; src = a.outputs["Color"]; L.new(src, b.inputs["Base Color"])
    elif col is not None: b.inputs["Base Color"].default_value = (*col, 1)
    if sss: b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.35, .5, .8); b.inputs["Subsurface Scale"].default_value = .25
    if emit: b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit; m.cycles.emission_sampling = "NONE"
    if bump:
        t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = bscale; t.inputs["Detail"].default_value = 7; g = N.new("ShaderNodeNewGeometry"); L.new(g.outputs["Position"], t.inputs["Vector"])
        q = N.new("ShaderNodeBump"); q.inputs["Strength"].default_value = bump; q.inputs["Distance"].default_value = .25; L.new(t.outputs["Fac"], q.inputs["Height"]); L.new(q.outputs["Normal"], b.inputs["Normal"])
    if trans:
        t = N.new("ShaderNodeBsdfTranslucent"); x = N.new("ShaderNodeMixShader"); x.inputs[0].default_value = trans; L.new(src, t.inputs["Color"]); L.new(b.outputs[0], x.inputs[1]); L.new(t.outputs[0], x.inputs[2]); L.new(x.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def mesh(name, v, f, m, col=None, smooth=False, link=True):
    me = bpy.data.meshes.new(name); v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); k = f.shape[1]
    me.vertices.add(len(v)); me.vertices.foreach_set("co", v.ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(0, f.size, k, dtype=np.int32)); me.update(calc_edges=True)
    if smooth: me.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    if col is not None: a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.c_[col, np.ones(len(v))].astype(np.float32).ravel())
    me.materials.append(m); o = bpy.data.objects.new(name, me)
    if link: COL.objects.link(o)
    return o


def inst(o, loc, s=1., rz=0., tilt=0.):
    n = bpy.data.objects.new(o.name, o.data); n.location = loc; n.scale = (s, s, s) if np.isscalar(s) else s; n.rotation_euler = (tilt, 0, rz); COL.objects.link(n); return n


# ------------------------------------------------------------ teren
def n1(x, seed, f=.02):
    r = np.random.default_rng(seed); return sum(np.sin(x * f * k * r.uniform(.7, 1.3) + r.uniform(0, 6.28)) / k ** 1.15 for k in range(1, 7)) / 1.6


def H(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    h = 1.5 * (1 - s_(4, 32, y)) - 1.6 * s_(16, 36, y) * (1 - s_(86, 104, y)) + 1.2 * s_(88, 104, y)
    h += 9 * s_(17, 62, np.abs(x + 1.5)) * s_(-16, 26, y) * (1 - .45 * s_(60, 100, y))
    h += .35 * n1(x + y * .6, 1, .13) + .16 * n1(x * .8 - y, 2, .34) * (1 - s_(30, 60, y))
    for yc, w, a, sd in ((140, 22, 10, 3), (190, 26, 20, 4), (255, 34, 36, 5), (345, 46, 62, 6)): h += a * (.62 + .38 * n1(x, sd, .017)) * np.exp(-((y - yc) / w) ** 2)
    return h


gx = np.concatenate([np.linspace(-260, -45, 90, endpoint=False), np.linspace(-45, 45, 300, endpoint=False), np.linspace(45, 260, 91)]); gy = np.concatenate([np.linspace(-40, 40, 280, endpoint=False), np.linspace(40, 400, 300)])
GX, GY = np.meshgrid(gx, gy); V = np.c_[GX.ravel(), GY.ravel(), H(GX, GY).ravel()]; nx, ny = len(gx), len(gy); i = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)).ravel()
F = np.c_[i, i + 1, i + nx + 1, i + nx]; nn = (n1(V[:, 0] + V[:, 1] * .4, 21, .11) * .5 + .5)[:, None].clip(0, 1)
GR = {"wiosna": ("#6fae3f", "#4a8f3a"), "wielkanoc": ("#7cbc48", "#54993f"), "lato": ("#5f9a34", "#3c7a30"), "jesien": ("#8a9a48", "#6f8a44")}
if ZIMA: col = np.tile([.86, .89, .95], (len(V), 1)); M_T = mat("snieg", attr=True, rough=.62, bump=.22, bscale=.9, spec=.25)
else: a, b = map(lin, GR[SEZON]); col = a * nn + b * (1 - nn); M_T = mat("laka", attr=True, rough=.95, bump=.5, bscale=5., spec=.08)
mesh("teren", V, F, M_T, col, True)
wm = mat("woda", lin("#7f9cc0") if ZIMA else lin("#123848"), rough=.16 if ZIMA else .05, bump=.05 if ZIMA else .10, bscale=.5 if ZIMA else 1.3, spec=.6)
mesh("jezioro", [(-200, 10, -.35), (200, 10, -.35), (200, 120, -.35), (-200, 120, -.35)], [(0, 1, 2, 3)], wm)


# ------------------------------------------------------------ świerk
def swierk(seed, snieg, det=1.):
    """wysokość 1; okółki gałęzi z bocznych gałązek (wstążki), śnieg leży osobną warstwą na wierzchu"""
    r = np.random.default_rng(seed); v, f, c = [], [], []; nw = int((34 if snieg else 48) * det)
    zi, sn = lin("#1f3f2c"), np.array([.88, .91, .97])
    def ribbon(p0, p1, up, w, col, taper=.25):
        d = p1 - p0; side = np.cross(d, up); side /= np.linalg.norm(side) + 1e-9; k = len(v); m = (p0 + p1) / 2 + up * np.linalg.norm(d) * .06
        v.extend([p0 - side * w * .5, p0 + side * w * .5, m - side * w * .62, m + side * w * .62, p1 - side * w * taper, p1 + side * w * taper]); f.extend([(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4)]); c.extend([col] * 6)
    for w in range(nw):
        t = (w + r.uniform(-.3, .3)) / nw; t = min(max(t, .01), .985); z = .06 + .93 * t; R = .205 * (1 - t) ** .82 * r.uniform(.86, 1.08) + .008; nb = max(4, int((13 - 6 * t) * det ** .5))
        for b in range(nb):
            az = 2 * math.pi * (b + r.uniform(-.32, .32)) / nb + w * 2.4; L = R * r.uniform(.78, 1.12); dr = np.array([math.cos(az), math.sin(az), 0]); up = np.array([0, 0, 1.])
            P = lambda u: np.array([0, 0, z]) + dr * L * u + up * (L * (.20 * u - .52 * u * u) * (1.15 - .9 * t))
            ns = max(3, int(11 * det * (L / .2) ** .5)); g = r.uniform(.75, 1.25)
            ribbon(P(0), P(1), up, .006, lin("#3a2a20"))
            for j in range(ns):
                u = .16 + .84 * (j + .5) / ns; l2 = L * (.42 * (1 - u) + .16) * r.uniform(.8, 1.15); p = P(u); tan = P(min(1, u + .05)) - P(u - .05); tan /= np.linalg.norm(tan)
                for sd in (-1, 1):
                    q = np.cross(up, tan) * sd; dd = tan * .72 + q * .75 + up * r.uniform(-.28, .02); dd /= np.linalg.norm(dd); e = p + dd * l2; cc = zi * g * r.uniform(.7, 1.35) * (.75 + .5 * u)
                    ribbon(p, e, up, .0125, cc); ribbon(p - up * .003, e - up * .010, np.array([q[0], q[1], .4]), .010, cc * .75)
                    if snieg and r.random() < snieg: ribbon(p + up * .0045 + dd * l2 * .05, p + dd * l2 * r.uniform(.72, .98) + up * .0045, up, .0150 * r.uniform(.8, 1.25), sn * r.uniform(.93, 1.02), .45)
            ribbon(P(.8), P(1.06), up, .010, zi * g * 1.1)
            if snieg and r.random() < snieg: ribbon(P(.35) + up * .006, P(.98) + up * .006, up, .017, sn, .5)
    v, f, c = np.array(v), np.array(f), np.array(c)
    a = np.linspace(0, 2 * math.pi, 8)[:-1]; k = len(v); v = np.r_[v, np.c_[np.cos(a) * .013, np.sin(a) * .013, a * 0], [[0, 0, 1.]] * 7]; f = np.r_[f, [(k + q, k + (q + 1) % 7, k + 7 + (q + 1) % 7, k + 7 + q) for q in range(7)]]; c = np.r_[c, [lin("#3a2a20")] * 14]
    return mesh(f"swierk{seed}", v, f, M_V, c, link=False)


M_V = mat("igly", attr=True, rough=.75, trans=.18, spec=.15)
sn_ = .82 if ZIMA else 0
BLISKO = [swierk(k, sn_, 1.25) for k in (1, 2, 3)]; DALEKO = [swierk(k, sn_ * .8, .5) for k in (11, 12, 13, 14)]


# ------------------------------------------------------------ drzewo liściaste
def lisciaste(seed, liscie, depth=7, gest=16):
    r = np.random.default_rng(seed); v, f, c = [], [], []; tips = []; bark = lin("#4a3830")
    def cyl(p, q, r0, r1):
        d = q - p; d = d / np.linalg.norm(d); a = np.cross(d, [.3, .5, .81]); a /= np.linalg.norm(a); b = np.cross(d, a); k = len(v); an = np.linspace(0, 2 * math.pi, 7)[:-1]
        for pt, R in ((p, r0), (q, r1)): v.extend(pt + (a * math.cos(t) + b * math.sin(t)) * R for t in an)
        f.extend((k + i, k + (i + 1) % 6, k + 6 + (i + 1) % 6, k + 6 + i) for i in range(6)); c.extend([bark * (1.6 if ZIMA else 1)] * 12)
    def br(p, d, L, R, n):
        m = p + d * L * .5 + r.normal(0, .035, 3) * L; q = m + (d + r.normal(0, .10, 3)) * L * .5; cyl(p, m, R, R * .86); cyl(m, q, R * .86, R * .70)
        if n <= 2: tips.append(q)
        if n == 0: return
        d2 = (q - p) / np.linalg.norm(q - p); az = r.uniform(0, 6.28)
        for i in range(3 if n > 1 else 2):
            a = az + i * 2.1 + r.uniform(-.4, .4); sp = r.uniform(.42, .78); x = np.cross(d2, [0, .2, 1.]); x /= np.linalg.norm(x) + 1e-6; y = np.cross(d2, x)
            nd = d2 * math.cos(sp) + (x * math.cos(a) + y * math.sin(a)) * math.sin(sp); nd[2] += .10; nd /= np.linalg.norm(nd); br(q, nd, L * r.uniform(.68, .84), R * .66, n - 1)
    br(np.zeros(3), np.array([0, 0, 1.]), .25, .022, depth); v, f, c = np.array(v), np.array(f), np.array(c); o = [mesh(f"pien{seed}", v, f, M_K, c, True, link=False)]
    if liscie:
        T = np.array(tips); T = T[r.integers(len(T), size=len(T) * gest)] + r.normal(0, .022, (len(T) * gest, 3)); n = len(T); a = r.normal(size=(n, 3)); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(a, r.normal(size=(n, 3))); b /= np.linalg.norm(b, axis=1)[:, None]
        s = r.uniform(.0055, .0105, (n, 1)); vv = np.stack([T - a * s, T + b * s * .62, T + a * s, T - b * s * .62], 1).reshape(-1, 3); ff = np.arange(4 * n).reshape(-1, 4); pal = np.array([lin(h) for h in liscie]); cc = np.repeat(pal[r.integers(len(pal), size=n)] * r.uniform(.75, 1.2, (n, 1)), 4, 0)
        o.append(mesh(f"liscie{seed}", vv, ff, M_L, cc, link=False))
    return o


M_K = mat("kora", attr=True, rough=.9); M_L = mat("listki", attr=True, rough=.6, trans=.42, spec=.2)
LI = {"wiosna": ["#f7b3cf", "#f28fb8", "#fbd3e2", "#ee79a8"], "wielkanoc": ["#fbc6dc", "#f6a2c6", "#fde3ee", "#f28fbc"], "lato": ["#4f8f2c", "#3d7a26", "#6aa83a", "#2f6a24"], "jesien": ["#f58a24", "#ee6422", "#f9b434", "#d8402c", "#f79a2a"]}.get(SEZON)
DRZ = [lisciaste(k, LI) for k in (31, 32, 33)]
def drzewo(k, x, y, h, rz=0): [inst(o, (x, y, float(H(x, y)) - .05), h, rz) for o in DRZ[k % 3]]
def swk(lst, k, x, y, h, rz=None): return inst(lst[k % len(lst)], (x, y, float(H(x, y)) - .06), h, rng.uniform(0, 6.28) if rz is None else rz)


# ------------------------------------------------------------ domek
def pudlo(n, x0, x1, y0, y1, z0, z1, m, bev=0):
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]; o = mesh(n, v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], m)
    if bev: b = o.modifiers.new("b", "BEVEL"); b.width = bev; b.segments = 4; o.data.polygons.foreach_set("use_smooth", np.ones(6, bool))
    return o


M_SC = mat("sciana", lin("#8a4a34"), rough=.8); M_BI = mat("biale", (.8, .8, .82), rough=.6); M_DA = mat("dach", (.88, .91, .97) if ZIMA else lin("#6a3230"), rough=.7, bump=.1, bscale=2.); M_OK = mat("okno", lin("#ffb85a"), emit=1., rough=.12, spec=.7); M_OK.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.03, .045, .07, 1); M_DR = mat("drzwi", lin("#3c2420"), rough=.6); M_CE = mat("cegla", lin("#7a4438"), rough=.9)
def domek():
    out = [pudlo("sc", -3.1, 3.1, -2.2, 2.2, -.6, 2.6, M_SC)]
    for z in np.arange(-.1, 2.6, .27): out.append(pudlo("bal", -3.16, 3.16, -2.26, 2.26, z, z + .22, M_SC, .08))
    out.append(mesh("szczyt", [(-3.1, -2.2, 2.6), (-3.1, 2.2, 2.6), (-3.1, 0, 5.0), (3.1, -2.2, 2.6), (3.1, 2.2, 2.6), (3.1, 0, 5.0)], [(0, 1, 2), (3, 5, 4)], M_SC))
    g = .34 if ZIMA else .14; e = .55
    for sg in (-1, 1):
        n = np.array([0, sg * 2.4, 2.2]) / math.hypot(2.4, 2.2); a, b = np.array([0, 0, 5.03]), np.array([0, sg * (2.2 + e), 5.03 - (2.2 + e) * 2.4 / 2.2]); v = [(x, *(p + n * k)[1:]) for k in (0, g) for p in (a, b) for x in (-3.1 - e, 3.1 + e)]
        o = mesh("dach", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], M_DA); m = o.modifiers.new("b", "BEVEL"); m.width = g * .42; m.segments = 5; o.data.polygons.foreach_set("use_smooth", np.ones(6, bool)); out.append(o)
    out.append(pudlo("kom", 1.3, 2.0, .3, 1.0, 3.6, 6.1, M_CE)); 
    if ZIMA: out.append(pudlo("komsn", 1.22, 2.08, .22, 1.08, 6.08, 6.32, M_DA, .1))
    def okno(cx, cz, w, h, y=-2.27, bok=False):
        def P(n, a0, a1, z0, z1, d0, d1, m): out.append(pudlo(n, a0, a1, y - d1, y - d0, z0, z1, m) if not bok else pudlo(n, -3.17 - d1, -3.17 - d0, a0, a1, z0, z1, m))
        P("rama", cx - w / 2 - .11, cx + w / 2 + .11, cz - h / 2 - .11, cz + h / 2 + .11, 0, .06, M_BI); P("szyba", cx - w / 2, cx + w / 2, cz - h / 2, cz + h / 2, .061, .07, M_OK)
        P("sz1", cx - .03, cx + .03, cz - h / 2, cz + h / 2, .07, .10, M_BI); P("sz2", cx - w / 2, cx + w / 2, cz - .03, cz + .03, .07, .10, M_BI)
    okno(-1.75, 1.35, .95, 1.1); okno(1.85, 1.35, .95, 1.1); okno(-1.0, 1.35, .8, 1.0, bok=True); okno(1.0, 1.35, .8, 1.0, bok=True); okno(0, 3.35, .7, .8, bok=True)
    out.append(pudlo("dr", -.35, .55, -2.36, -2.2, -.2, 1.75, M_DR)); out.append(pudlo("ganek", -.7, .9, -3.2, -2.2, -.6, -.12, M_DA if ZIMA else M_CE, .06))
    return out


czesci = domek(); HX, HY = 16.6, 8.0; HZ = float(H(HX, HY)) + .35
grp = bpy.data.collections.new("domek")
for o in czesci: COL.objects.unlink(o); grp.objects.link(o)
def dom(x, y, z, s, rz): e = bpy.data.objects.new("dom", None); e.instance_type = "COLLECTION"; e.instance_collection = grp; e.location = (x, y, z); e.scale = (s, s, s); e.rotation_euler = (0, 0, rz); COL.objects.link(e)
dom(HX, HY, HZ, 1.0, .42)
WIES = [(-14, 100, .3), (-6.5, 104, -.3), (3, 101, .5), (-24, 105, .1), (29, 103, -.4), (12, 107, .2)]
for x, y, a in WIES: dom(x, y, float(H(x, y)) + .3, 1.05, a)

# ------------------------------------------------------------ rozmieszczenie drzew
TX, TY, TH = 10.4, 1.5, 9.6
n = 0
for _ in range(9000):                      # dalekie lasy na wzgórzach
    y = rng.uniform(108, 330); x = rng.uniform(-1, 1) * (40 + y * .62); d = n1(x * 1.3 + y * .8, 41, .06) + .6 * n1(x - y * 1.7, 42, .10)
    if d < .10 or any(abs(x - a) < 5 and y < b + 7 for a, b, _ in WIES): continue
    swk(DALEKO, n, x, y, rng.uniform(5.5, 10.5)); n += 1
    if n > 1900: break
for _ in range(400):                       # boki jeziora
    y = rng.uniform(16, 92); x = rng.choice([-1, 1]) * rng.uniform(17 + max(0, 26 - y) * .1, 58); 
    if float(H(x, y)) < .25 or (abs(x - HX) < 8 and y < 17): continue
    if not ZIMA and rng.random() < .35: drzewo(n, x, y, rng.uniform(7, 10), rng.uniform(0, 6)); n += 1; continue
    swk(DALEKO if y > 45 else BLISKO, n, x, y, rng.uniform(6.5, 12)); n += 1
    if n > 2130: break
if ZIMA:
    for k, (x, y, h) in enumerate(((-13.6, 2.5, 9.4), (-18.2, 6, 11.5), (-9.6, 9.5, 5.2), (-21, -2, 8), (22.6, 9, 11), (24, 2, 8.5), (20.6, 16, 12), (6.2, 13, 4.2), (12.2, 17, 9))): swk(BLISKO, k, x, y, h)
    drzewo(0, 26.5, 14, 11, 1.)
else:
    for k, (x, y, h) in enumerate(((-14.2, 2.5, 9.0), (-20.5, 8, 11), (22.8, 9, 10.5), (12.6, 18, 8.0))): drzewo(k, x, y, h, k * 1.9)
    for k, (x, y, h) in enumerate(((-10.4, 8.5, 5.5), (-18.4, 1, 7.5), (20.6, 16, 11), (25.5, 4, 9))): swk(BLISKO, k, x, y, h)
CH = swk(BLISKO, 0, TX, TY, TH, .6) if ZIMA else drzewo(1, TX, TY, 9.2, .4)
TZ = float(H(TX, TY)) - .06
lampki = []
if BN:
    M_LA = mat("lampka", lin("#ffc268"), emit=1.); M_CZ = mat("bombka", lin("#b3122a"), rough=.16, spec=.8, metal=.35); M_ZL = mat("zlota", lin("#d79a35"), rough=.2, metal=.9)
    def kula(nm, m, seg=16): bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=1); o = bpy.context.object; o.name = nm; o.data.materials.append(m); o.data.polygons.foreach_set("use_smooth", np.ones(len(o.data.polygons), bool)); o.location = (0, -500, 0); return o
    K1, K2, K3 = kula("la", M_LA, 8), kula("cz", M_CZ), kula("zl", M_ZL)
    def ustroj(x, y, z0, h, obr, bombki):
        N_ = int(obr * 30)
        for i in range(N_):                # sznur lampek po spirali, gęstość rośnie z obwodem
            t = 1 - (1 - i / N_) ** .62; t = min(t, .97); a = 2 * math.pi * obr * t ** .9; R = h * (.205 * (1 - t) ** .82 + .004) * rng.uniform(.88, .98); lampki.append((x + R * math.cos(a), y + R * math.sin(a), z0 + h * (.055 + .93 * t) - R * .20 + rng.uniform(-.05, .05)))
        for i in range(bombki):
            t = rng.uniform(.03, .85); a = rng.uniform(0, 6.28); R = h * .205 * (1 - t) ** .82 * .96; inst((K2, K2, K3)[i % 3], (x + R * math.cos(a), y + R * math.sin(a), z0 + h * (.05 + .93 * t) - R * .3), .125)
    ustroj(TX, TY, TZ, TH, 11, 90); ustroj(-13.6, 2.5, float(H(-13.6, 2.5)), 9.4, 9, 0)
    for p in lampki: inst(K1, p, .040)
    M_GW = mat("gwiazda", lin("#ffe0a0"), emit=1.); a = np.arange(10) * math.pi / 5 + math.pi / 2; rr = np.where(np.arange(10) % 2 == 0, .46, .19); vv = [(r * math.cos(t), 0, r * math.sin(t)) for r, t in zip(rr, a)] + [(0, -.11, 0), (0, .11, 0)]
    g = mesh("gw", vv, [(i, (i + 1) % 10, 10) for i in range(10)] + [((i + 1) % 10, i, 11) for i in range(10)], M_GW); g.location = (TX, TY, TZ + TH + .32); g.rotation_euler = (0, 0, .3)

# ------------------------------------------------------------ łąka, kwiaty, liście, pisanki
if not ZIMA:
    def kepka(seed, cols, hh, nb=26, sp=.16):
        r = np.random.default_rng(seed); v, f, c = [], [], []
        for _ in range(nb):
            b = r.normal(0, sp, 2); h = hh * r.uniform(.55, 1.15); a = r.uniform(0, 6.28); w = .012; dx, dy = math.cos(a) * w, math.sin(a) * w; l = r.normal(0, .3, 2) * h; k = len(v); q = lin(cols[r.integers(len(cols))]) * r.uniform(.7, 1.3)
            v += [(b[0] - dx, b[1] - dy, -.03), (b[0] + dx, b[1] + dy, -.03), (b[0] + l[0] * .4 + dx * .7, b[1] + l[1] * .4 + dy * .7, h * .6), (b[0] + l[0] * .4 - dx * .7, b[1] + l[1] * .4 - dy * .7, h * .6), (b[0] + l[0], b[1] + l[1], h), (b[0] + l[0] + .002, b[1] + l[1], h)]
            f += [(k, k + 1, k + 2, k + 3), (k + 3, k + 2, k + 5, k + 4)]; c += [q * .55] * 2 + [q] * 4
        return mesh(f"kepka{seed}", v, f, M_L, np.array(c), link=False)
    gc = {"wiosna": ["#7cc142", "#5da63a", "#93cf55"], "wielkanoc": ["#86c94a", "#63ad40", "#9bd65c"], "lato": ["#6fae38", "#4f9030", "#a4b84a"], "jesien": ["#8fa848", "#a8b04c", "#74923e"]}[SEZON]; KE = [kepka(50 + k, gc, .24 if SEZON != "lato" else .34) for k in range(5)]
    for k in range(17000):
        y = -31 + 48 * rng.random() ** 1.5; x = rng.uniform(-1, 1) * (13 + (y + 31) * .62) + rng.uniform(0, 5)
        inst(KE[k % 5], (x, y, float(H(x, y))), rng.uniform(.7, 1.35), rng.uniform(0, 6.28))
    def kwiat(seed, col, h, r_, n=6):
        v = [(-.006, 0, 0), (.006, 0, 0), (.006, 0, h), (-.006, 0, h)]; f = [(0, 1, 2, 3)]; c = [lin("#4c8f34")] * 4; q = lin(col)
        for i in range(n): a = i * 6.283 / n; k = len(v); d = np.array([math.cos(a), math.sin(a), 0]); s = np.array([-d[1], d[0], 0]); o = np.array([0, 0, h]); v += [o, o + d * r_ * .55 + s * r_ * .42 + [0, 0, r_ * .35], o + d * r_ + [0, 0, r_ * .45], o + d * r_ * .55 - s * r_ * .42 + [0, 0, r_ * .35]]; f += [(k, k + 1, k + 2, k + 3)]; c += [q * .8, q, q * 1.05, q]
        return mesh(f"kw{seed}", v, f, M_L, np.array(c), link=False)
    KW = {"wiosna": [("#ffffff", .22, .05), ("#ffd838", .26, .05), ("#e88ac0", .28, .055), ("#a888e8", .24, .05)], "wielkanoc": [("#ffdf40", .34, .075), ("#ffffff", .24, .05), ("#f3a0cc", .32, .065), ("#b79af0", .28, .055)], "lato": [("#e0301e", .42, .075), ("#e0301e", .40, .07), ("#4a68e0", .40, .055), ("#ffffff", .38, .06)], "jesien": []}[SEZON]
    kw = [kwiat(k, *a) for k, a in enumerate(KW)]
    for k in range(7000 if kw else 0):
        y = -30 + 42 * rng.random() ** 1.5; x = rng.uniform(-1, 1) * (13 + (y + 31) * .62) + rng.uniform(0, 5)
        if n1(x * 3 + y, 61, .3) + rng.normal(0, .5) > .0: inst(kw[k % len(kw)], (x, y, float(H(x, y))), rng.uniform(1.2, 2.1), rng.uniform(0, 6))
    if SEZON == "jesien":
        n = 42000; y = -31 + 50 * rng.random(n) ** 1.4; x = rng.uniform(-1, 1, n) * (13 + (y + 31) * .62) + 2; k = rng.random(n) < .4; x[k] = TX + rng.normal(0, 3.4, k.sum()); y[k] = TY + rng.normal(0, 3.2, k.sum()); P = np.c_[x, y, H(x, y) + rng.uniform(.02, .2, n)]
        a = rng.normal(size=(n, 3)) * [1, 1, .35]; a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(a, np.array([0, 0, 1.]) + rng.normal(0, .3, (n, 3))); b /= np.linalg.norm(b, axis=1)[:, None]; s = rng.uniform(.05, .10, (n, 1)); pal = np.array([lin(h) for h in LI])
        mesh("opadle", np.stack([P - a * s, P + b * s * .6, P + a * s, P - b * s * .6], 1).reshape(-1, 3), np.arange(4 * n).reshape(-1, 4), M_L, np.repeat(pal[rng.integers(len(pal), size=n)], 4, 0))
if WN:
    def pisanka(k, x, y, s, c1, c2, rz, tilt):
        th = np.linspace(0, math.pi, 40); ph = np.linspace(0, 2 * math.pi, 65)[:-1]; v, c = [], []; a, b, w = lin(c1), lin(c2), np.array([.93, .91, .88])
        for t in th:
            for p in ph:
                rr = math.sin(t) * (1 - .14 * math.cos(t)); v.append((rr * math.cos(p) * s, rr * math.sin(p) * s, math.cos(t) * s * 1.32)); u = t / math.pi; z = .035 * math.sin(p * 10)
                q = a
                if abs(u - .5 - z) < .028 or abs(u - .30) < .012 or abs(u - .70) < .012: q = w
                elif .33 < u < .67: q = b
                if k % 2 and abs(u - .5) < .05 and (p * 12 / 6.283 % 1 - .5) ** 2 * .27 + (u - .5) ** 2 < .0012: q = w
                c.append(q)
        f = [(i * 64 + j, (i + 1) * 64 + j, (i + 1) * 64 + (j + 1) % 64, i * 64 + (j + 1) % 64) for i in range(39) for j in range(64)]
        o = mesh(f"pis{k}", v, f, M_P, np.array(c), True); o.location = (x, y, float(H(x, y)) + s * 1.0); o.rotation_euler = (tilt, 0, rz)
    M_P = mat("pisanka", attr=True, rough=.28, spec=.5)
    for k, (x, y, s, a, b) in enumerate(((7.2, -13.6, .58, "#e8709c", "#f7b6cf"), (8.15, -12.2, .54, "#6f8fe0", "#b9c8f6"), (9.05, -13.4, .58, "#f0c04a", "#fbe6a0"), (9.75, -11.8, .52, "#58b89a", "#b4e4d2"), (-8.4, -13.2, .58, "#a47adf", "#d9c6f6"), (-7.0, -13.9, .52, "#f08a6a", "#fbcdb8"))): pisanka(k, x, y, s, a, b, k * 1.3, (-.2, .22, -.12, .28, .2, -.25)[k])
if SEZON == "lato":
    M_SW = mat("swietlik", lin("#e8ff7a"), emit=1.); bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=1); q = bpy.context.object; q.data.materials.append(M_SW); q.location = (0, -500, 0); SWI = [inst(q, (rng.uniform(-14, 20), rng.uniform(-14, 16), rng.uniform(1.8, 5.0)), .035) for _ in range(90)]


# ------------------------------------------------------------ kamery i światło
def kamera(poz, cel, fov, pion=False): c = bpy.data.cameras.new("k"); o = bpy.data.objects.new("k", c); COL.objects.link(o); o.location = poz; o.rotation_euler = (mathutils.Vector(cel) - mathutils.Vector(poz)).to_track_quat("-Z", "Y").to_euler(); c.sensor_fit = "VERTICAL" if pion else "HORIZONTAL"; c.angle = math.radians(fov); c.clip_end = 900; return o
KAM = {"poziom": (kamera((0, -34, 6.2), (0, 40, 10.4), 53), 1920, 1200), "pion": (kamera((6.6, -37, 6.0), (15.9, 20, 11.2), 41, True), 1080, 2340)}
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = SPP; cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.max_bounces = 5; cy.transparent_max_bounces = 4; cy.sample_clamp_indirect = 3; cy.use_light_tree = True
sc.render.film_transparent = True; sc.render.resolution_percentage = SK; sc.view_settings.view_transform = "Standard"; sc.render.image_settings.file_format = "OPEN_EXR_MULTILAYER" if False else "OPEN_EXR"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.color_depth = "32"
sc.render.threads_mode = "FIXED"; sc.render.threads = 11; sc.render.use_persistent_data = True
W = bpy.data.worlds.new("w"); sc.world = W; W.use_nodes = True; N, L_ = W.node_tree.nodes, W.node_tree.links; bg = N["Background"]; tc = N.new("ShaderNodeTexCoord"); sx = N.new("ShaderNodeSeparateXYZ"); ramp = N.new("ShaderNodeValToRGB"); L_.new(tc.outputs["Generated"], sx.inputs[0]); L_.new(sx.outputs["Z"], ramp.inputs[0]); L_.new(ramp.outputs[0], bg.inputs[0])
sl = bpy.data.lights.new("s", "SUN"); so = bpy.data.objects.new("s", sl); COL.objects.link(so)
#            niebo: horyzont, środek, zenit, siła     słońce: azymut (0 = na wprost, + w prawo), wysokość, kolor, siła, miękkość      okna  lampki
SW = {"swit": ("#f0a08c", "#8f6fb4", "#2c3a80", .75, 60, 7, "#ffa488", 2.2, 5, 4.5, 30), "rano": ("#ffe0c4", "#9fbfe8", "#3f78c8", .95, 62, 16, "#ffd9a8", 3.2, 2, 1.2, 14), "dzien": ("#d6ebfa", "#86b8ec", "#2f78cc", 1.05, 105, 40, "#fff2dc", 3.6, 1.5, .5, 9),
      "wieczor": ("#ff9a6a", "#c06aa8", "#5a48a8", .85, 58, 9, "#ff9455", 3.4, 4, 5., 32), "noc": ("#34427f", "#1a2660", "#0a1138", .52, 118, 27, "#a9bdff", 1.0, 2.5, 6., 34)}
def punkt(loc, col, e, r=.5): l = bpy.data.lights.new("p", "POINT"); l.color = lin(col); l.energy = e; l.shadow_soft_size = r; o = bpy.data.objects.new("p", l); o.location = loc; COL.objects.link(o); return l
R_ = mathutils.Matrix.Rotation(.42, 3, "Z"); PL = [(punkt(tuple(mathutils.Vector((HX, HY, HZ)) + R_ @ mathutils.Vector(q)), "#ffae52", 1, .4), e) for q, e in (((-1.75, -3.3, 1.3), 30), ((1.85, -3.3, 1.3), 30), ((-4.2, -1., 1.3), 24), ((-4.2, 1., 1.3), 24))]
if BN:
    for a in range(5): PL.append((punkt((TX + 2.5 * math.cos(a * 1.257), TY + 2.5 * math.sin(a * 1.257), TZ + 1.0), "#ffb45a", 1, .8), 20))
    for z in (3, 5.5, 8): PL.append((punkt((TX - .9, TY - 1.6, TZ + z), "#ffb45a", 1, .8), 12))
    for a in range(4): PL.append((punkt((-13.6 + 2.4 * math.cos(a * 1.57 - .8), 2.5 + 2.4 * math.sin(a * 1.57 - .8), 2.2), "#ffb45a", 1, .8), 14))
E = lambda m, v: setattr(m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"], "default_value", v)
for pora in PORY:
    hz, md, ze, si, az, el, sc_, se, sof, ok, la = SW[pora]
    e = ramp.color_ramp.elements
    while len(e) < 3: e.new(.5)
    for q, p_, c_ in zip(e, (0., .22, .85), (hz, md, ze)): q.position = p_; q.color = (*lin(c_), 1)
    bg.inputs[1].default_value = si; a_, e_ = math.radians(az), math.radians(el); d = mathutils.Vector((math.sin(a_) * math.cos(e_), math.cos(a_) * math.cos(e_), math.sin(e_))); so.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); sl.color = lin(sc_); sl.energy = se; sl.angle = math.radians(sof)
    E(M_OK, ok if BN or pora not in ("dzien", "rano") else .02); pk = {"swit": .7, "rano": .1, "dzien": .03, "wieczor": .8, "noc": 1.}[pora]
    for l, w in PL: l.energy = w * pk
    if BN: E(M_LA, la); E(M_GW, la * .45)
    if SEZON == "lato":
        for o in SWI: o.hide_render = pora != "noc"
        E(M_SW, 26)
    for u in UKL.split(","):
        cam, w, h = KAM[u]; sc.camera = cam; p = f"{OUT}/{u}_{SEZON}_{pora}"
        if os.environ.get("DALEJ") and os.path.exists(p + ".npz"): continue      # dokończenie przerwanej pracy
        sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = p + ".exr"; bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(p + ".exr"); W_, H_ = im.size; a = np.empty(W_ * H_ * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); os.remove(p + ".exr"); np.savez_compressed(p + ".npz", rgba=a.reshape(H_, W_, 4)[::-1].astype(np.float16)); print("GOTOWE", p, flush=True)
# odległość (raz na kamerę): wszystko świeci wartością odległości od kamery
m = bpy.data.materials.new("odl"); m.use_nodes = True; N, L_ = m.node_tree.nodes, m.node_tree.links; N.remove(N["Principled BSDF"]); e = N.new("ShaderNodeEmission"); c = N.new("ShaderNodeCameraData"); k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = .001
L_.new(c.outputs["View Distance"], k.inputs[0]); L_.new(k.outputs[0], e.inputs["Color"]); L_.new(e.outputs[0], N["Material Output"].inputs["Surface"]); bpy.context.view_layer.material_override = m
cy.samples = 8; cy.use_denoising = False; cy.max_bounces = 0; bg.inputs[1].default_value = 0; sl.energy = 0
for l, w in PL: l.energy = 0
for u in UKL.split(","):
    cam, w, h = KAM[u]; sc.camera = cam; sc.render.resolution_x, sc.render.resolution_y = w, h; p = f"{OUT}/{u}_{SEZON}_odl"; sc.render.filepath = p + ".exr"; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(p + ".exr"); W_, H_ = im.size; a = np.empty(W_ * H_ * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(H_, W_, 4)[::-1]; os.remove(p + ".exr"); np.savez_compressed(p + ".npz", d=(a[..., 0] / np.maximum(a[..., 3], .02)).astype(np.float16)); print("GOTOWE", p, flush=True)
