"""Składa gotowe tła z renderów sceny 3D (scena.py): niebo, chmury, gwiazdy, mgła z odległości, poświata świateł, padający śnieg, ograniczenie jasności.
Użycie: python zloz.py KATALOG_RENDEROW [wzorzec] [poziom|pion|*] [--podglad]
Wynik: MOTYWY_WYNIK (domyślnie ../static/themes)/<id>/{panel,tablet,tv,tv-s,mini,telefon}.webp"""
import sys, os, glob, fnmatch
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom

TU = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("MOTYWY_WYNIK") or os.path.join(TU, "../static/themes")
A = [a for a in sys.argv[1:] if a[:2] != "--"]
REND = A[0]; WZ = A[1] if len(A) > 1 else "*"; UK = A[2] if len(A) > 2 else "*"; PODG = "--podglad" in sys.argv
hx = lambda h: np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255
toL = lambda c: np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4).astype(np.float32)
toS = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055).astype(np.float32)
LUM = np.array([.2126, .7152, .0722], np.float32)
mix = lambda a, b, t: a * (1 - t) + b * t


def sm(a, b, v):
    """łagodne przejście 0..1; a > b = malejące"""
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# kolory nieba: 0 = góra kadru, 1 = linia horyzontu
SKY = {"swit": ((0, "#1b2a62"), (.38, "#4c4b98"), (.66, "#a06cab"), (.85, "#e58f9c"), (1, "#ffc09a")),
       "rano": ((0, "#2a66b8"), (.45, "#5f97d8"), (.78, "#a9c6ea"), (1, "#ffdcc0")),
       "dzien": ((0, "#1559b2"), (.5, "#3f8ad8"), (1, "#a9d2f2")),
       "wieczor": ((0, "#2a1e6c"), (.35, "#64309a"), (.62, "#b8408e"), (.83, "#f0646a"), (1, "#ffa45a")),
       "noc": ((0, "#070b28"), (.45, "#111c52"), (.8, "#22307a"), (1, "#40519c"))}
TON = {"zima": ("#6fa4f0", .08), "wiosna": ("#86c8f0", .06), "lato": ("#2f8cff", .06), "jesien": ("#9a5ad0", .15), "boze_narodzenie": ("#5a4ad8", .12), "wielkanoc": ("#dca0e6", .12)}
CHM = {"swit": ("#ffb49c", "#5e5094"), "rano": ("#fff2e6", "#8fa9da"), "dzien": ("#ffffff", "#9ec4ea"), "wieczor": ("#ff9a6a", "#6c3488"), "noc": ("#4d5aa4", "#141c50")}
SLONCE = {"swit": ("#ff9f7a", .50, .3), "rano": ("#ffe2bc", .34, .3), "dzien": ("#ffffff", .16, 0), "wieczor": ("#ffa04c", .60, .4), "noc": ("#8fa6ff", .16, .10)}
EKSP = {"swit": 1.35, "rano": .92, "dzien": .78, "wieczor": 1.2, "noc": 1.3}
MGLA = {"swit": .0021, "rano": .0016, "dzien": .0011, "wieczor": .0018, "noc": .0015}
POWIETRZE = {"swit": "#b088bc", "rano": "#a4c0ea", "dzien": "#9ccaf4", "wieczor": "#b4609c", "noc": "#3a4a94"}      # kolor dali
PRZYZIEMNA = {"swit": .26, "rano": .14, "dzien": .03, "wieczor": .12, "noc": .08}
LIMIT = {"dzien": .235, "rano": .225}
ZIARNO = {"zima": 3, "wiosna": 14, "lato": 25, "jesien": 36, "boze_narodzenie": 47, "wielkanoc": 58}


def fbm(h, w, seed, sx, sy, octs=6):
    r = np.random.default_rng(seed); o = np.zeros((h, w), np.float32); a = 1; t = 0
    for k in range(octs):
        gy, gx = int(sy * 2 ** k) + 4, int(sx * 2 ** k) + 4
        n = zoom(r.random((gy, gx)).astype(np.float32), ((h + 2) / gy, (w + 2) / gx), order=3)[:h, :w]
        o[:n.shape[0], :n.shape[1]] += n * a; t += a; a *= .5
    return o / t


def niebo(u, s, p, h, w, hz, V, X, Y):
    noc = p == "noc"; ksiezyc = None; t = np.clip(Y / hz, 0, 1); st = SKY[p]
    sky = np.stack([np.interp(t[:, 0], [q[0] for q in st], [hx(q[1])[k] for q in st]) for k in range(3)], -1)[:, None].repeat(w, 1).astype(np.float32)
    tc, ta = TON[s]; sky = mix(sky, hx(tc) * (.45 if noc else 1), ta)
    sx, sy = {"poziom": (.86, .16 if noc else .57), "pion": (.52, .14 if noc else .58)}[u]
    gl = lambda r, e=1.: np.exp(-(((X - sx) * w) ** 2 + ((Y - sy) * h * e) ** 2) / (r * V) ** 2)
    kol, szer, waski = SLONCE[p]
    lato = s == "lato" and p in ("dzien", "rano")
    if lato: kol, szer, waski, sy = "#dcefff", .16, 0, .20      # latem słońce jest w kadrze; tarczę dokłada zloz() po ograniczeniu jasności
    sky = 1 - (1 - sky) * (1 - np.clip(hx(kol) * (szer * gl(.34, 1.5) + waski * gl(.10))[..., None], 0, 1))
    if lato:
        mx, my = {"poziom": (.885, .20), "pion": (.74, .20)}[u]; rr = np.sqrt(((X - mx) * w) ** 2 + ((Y - my) * h) ** 2) / (.0165 * V)
        ksiezyc = np.clip(np.clip((1 - rr) * 6, 0, 1) + .42 * np.exp(-(np.maximum(rr - .9, 0) / 1.5) ** .9) + .13 * np.exp(-(rr / 9) ** 1.5), 0, 1)
    if noc and s != "boze_narodzenie":       # księżyc: tarcza z fakturą i miękkie halo (na święta świeci gwiazda na choince)
        mx, my = {"poziom": (.885, .20), "pion": (.74, .20)}[u]; R = .0165 * V * 1.0; dx, dy = (X - mx) * w / R, (Y - my) * h / R; rr = np.sqrt(dx * dx + dy * dy); tarcza = np.clip((1 - rr) * R / 1.6, 0, 1)
        cien = np.clip((np.sqrt((dx + .55) ** 2 + (dy + .18) ** 2) - .98) * 2.2, 0, 1); fakt = .82 + .30 * (fbm(h, w, 77, w / R * .9, h / R * .9, 3) - .5)
        halo = .34 * np.exp(-(rr / 5.5) ** 1.2) + .16 * np.exp(-(rr / 15) ** 1.4); sky = 1 - (1 - sky) * (1 - np.clip(halo[..., None] * hx("#9fb4ff"), 0, 1))
        ksiezyc = tarcza * (.07 + .93 * cien) * fakt
    if noc:                                  # gwiazdy: wiele słabych, kilka jasnych z miękką poświatą
        r = np.random.default_rng(5); m = np.zeros((h, w), np.float32); n = 1500 if u == "poziom" else 1300
        b = (r.random(n) ** 7 * 2.4 + .10).astype(np.float32); np.maximum.at(m, ((r.random(n) ** 1.15 * h * hz).astype(int), r.integers(0, w, n)), b)
        q = h / 1200; m = gaussian_filter(m, .62 * q) * 4.2 * q * q + gaussian_filter(m * (m > .9), 2.4 * q) * 10 * q * q
        sky = sky + (m * (1 - .7 * t) * .8)[..., None] * np.array([.86, .91, 1.], np.float32)
    n = fbm(h, w, ZIARNO[s], 2.4 if u == "poziom" else 1.1, 7 if u == "poziom" else 8, 7)
    g = sm(.50, .74, n) * sm(.0, .14, Y) * (1 - sm(hz - .22, hz + .02, Y))
    und = np.clip((np.roll(n, -int(h * .014), 0) - n) * 8 + .5, 0, 1)[..., None]
    if p == "dzien": und = 1 - und * .7
    return toL(np.clip(mix(sky, mix(hx(CHM[p][1]), hx(CHM[p][0]), und), (g * (.40 if noc else .60))[..., None]), 0, 1.4)), ksiezyc


def snieg(h, w, u, V, gesto):
    """trzy plany głębi: dalekie drobne, bliskie duże i nieostre"""
    r = np.random.default_rng(9); fl = np.zeros((h, w), np.float32)
    for n, rad, bl, si in ((1000, .00040, .00030, .50), (260, .00085, .00080, .42), (60, .0021, .0021, .27), (16, .0052, .0044, .15)):
        n = int(n * gesto * (1 if u == "poziom" else .7)); m = np.zeros((h, w), np.float32)
        np.maximum.at(m, (r.integers(0, h, n), r.integers(0, w, n)), r.uniform(.35, 1, n).astype(np.float32))
        k = max(rad * V, .55); m = gaussian_filter(m, k) * (2 * np.pi * k * k); fl = np.maximum(fl, gaussian_filter(np.minimum(m * 1.6, 1), bl * V * .6) * si)
    return fl


def zloz(u, s, p):
    a = np.load(f"{REND}/{u}_{s}_{p}.npz")["rgba"].astype(np.float32); d = np.load(f"{REND}/{u}_{s}_odl.npz")["d"].astype(np.float32) * 1000
    h, w = a.shape[:2]; al = a[..., 3:].clip(0, 1); c = np.nan_to_num(a[..., :3]); hz = .60 if u == "poziom" else .62
    Y = np.linspace(0, 1, h, dtype=np.float32)[:, None]; X = np.linspace(0, 1, w, dtype=np.float32)[None]; V = h * 1.6 if u == "poziom" else h * .8
    noc = p == "noc"; zima = s in ("zima", "boze_narodzenie"); skyL, ksiezyc = niebo(u, s, p, h, w, hz, V, X, Y)
    # powietrze: im dalej, tym bardziej w kolorze horyzontu; okna i lampki przebijają się przez mgłę
    hor = toL(mix(hx(POWIETRZE[p]), hx(TON[s][0]) * (.5 if noc else 1), TON[s][1])); swiatla = np.maximum(c @ LUM - .75, 0)[..., None]
    f = (1 - np.exp(-np.maximum(d - 38, 0) * MGLA[p] * (1.5 if s == "jesien" else 1)))[..., None] + np.exp(-((Y - hz - .03) / .05) ** 2)[..., None] * sm(60, 130, d)[..., None] * PRZYZIEMNA[p]
    pas = fbm(h, w, 88, 3.2 if u == "poziom" else 1.5, 26, 5); wst = sum(a * np.exp(-((d - m) / q) ** 2) for a, m, q in ((.55, 118, 22), (.42, 172, 22), (.34, 232, 30)))      # mgły leżące w dolinach między pasmami
    f = f + (wst * sm(.36, .68, pas) * {"swit": .75, "rano": .55, "dzien": .26, "wieczor": .55, "noc": .42}[p])[..., None]
    f = np.clip(f, 0, .90) * np.exp(-swiatla * 3)
    ost = np.stack([gaussian_filter(c[..., k], .0011 * V) for k in range(3)], -1); c = mix(c, ost, sm(25, 16, d)[..., None] * (al > .99))      # najbliższa trawa lekko nieostra, jak w obiektywie
    cc = c * EKSP[p]
    if zima and noc: cc = mix(cc, (cc @ LUM)[..., None] * np.array([.72, .92, 1.50], np.float32), .45)
    im = mix(cc / np.maximum(al, .02) * (al > .003), hor * .9, f) * al + skyL * (1 - al)
    if p in ("swit", "rano", "wieczor"):     # światło słońca rozlewa się na drzewa i mgłę
        sx, sy = {"poziom": (.86, .55), "pion": (.52, .57)}[u]; g = np.exp(-(((X - sx) * w) ** 2 + ((Y - sy) * h * 1.5) ** 2) / (.26 * V) ** 2)[..., None]; im = im + toL(hx(SLONCE[p][0])) * g * {"swit": .085, "rano": .05, "wieczor": .07}[p]
    # poświata wokół świateł (jak w obiektywie)
    if p in ("noc", "wieczor", "swit") or s == "boze_narodzenie":
        hot = np.minimum(np.maximum(c - 1.1, 0), 6) * al; q = {"noc": 1., "wieczor": .8, "swit": .8, "rano": .35, "dzien": .22}[p]
        for r, k in ((.0016, .16), (.006, .22), (.020, .26), (.055, .16)): im = im + np.stack([gaussian_filter(hot[..., j], r * V) for j in range(3)], -1) * k * q
    # jasność: mały biały tekst na szkle ma mieć min. 4,5 : 1, duże nagłówki wprost na obrazie min. 3 : 1
    L = (im @ LUM)[..., None]; cap = LIMIT.get(p, .20); kn = .35 * cap; n = np.where(L > kn, kn + (cap - kn) * (1 - np.exp(-(L - kn) / (cap - kn) * .72)), L)
    # jasne, mało nasycone miejsca (chmury, śnieg) dostają chłodny odcień zamiast szarości
    szare = np.clip(1 - (im.max(-1, keepdims=True) - im.min(-1, keepdims=True)) / np.maximum(im.max(-1, keepdims=True), 1e-5) * 1.6, 0, 1) * np.clip(L / .25, 0, 1)
    im = im * mix(1, np.array({"dzien": (.66, .98, 1.75), "rano": (.80, .96, 1.55), "swit": (1.0, .93, 1.3), "wieczor": (1.08, .90, 1.3)}.get(p, (1, 1, 1)), np.float32), szare)
    L = (im @ LUM)[..., None]; n = np.where(L > kn, kn + (cap - kn) * (1 - np.exp(-(L - kn) / (cap - kn) * .72)), L)
    im2 = np.maximum(n + (im * n / np.maximum(L, 1e-6) - n) * {"dzien": 1.20, "rano": 1.22}.get(p, 1.10), 0); over = im2.max(-1, keepdims=True)
    im2 = np.where(over > .75, mix(n, im2, np.clip((.75 - n) / np.maximum(over - n, 1e-5), 0, 1)), im2)
    # barwienie: cienie w stronę fioletu i granatu, światła cieplejsze (ten sam charakter co „Zmierzch”)
    cie = np.exp(-n / .018); im2 = im2 * mix(1, np.array([.98, .92, 1.22], np.float32), cie * .8) + np.array([.0022, .0012, .0062], np.float32) * cie * (1 if p in ("noc", "swit", "wieczor") else .5)
    if p in ("swit", "wieczor", "rano"): im2 = im2 * mix(1, np.array([1.07, .985, .93], np.float32), np.clip(n / cap, 0, 1) ** 2 * .7)
    hot = (np.maximum(c - 1.4, 0).max(-1) * al[..., 0]).clip(0, 1); hot = np.maximum(hot, gaussian_filter(hot, .0008 * V))[..., None]
    im = mix(im2, np.array([.86, 1., .42] if s == "lato" and noc else [1., .74, .36], np.float32) * .86, hot * .85)
    if ksiezyc is not None: im = mix(im, np.array([.84, .83, .78] if noc else [1., .84, .50], np.float32), (ksiezyc * (1 - al[..., 0]))[..., None])
    if zima: im = mix(im, np.array([.62, .68, .80], np.float32), (snieg(h, w, u, V, 1.25 if s == "zima" else 1.) * .60)[..., None])
    b = toS(np.clip(im, 0, 1)) * (1 - .13 * np.clip(((X - .5) ** 2 + (Y - .5) ** 2) * 1.6, 0, 1))[..., None]
    return np.clip(b + np.random.default_rng(1).normal(0, .0036, (h, w))[..., None], 0, 1)      # ziarno zamiast pasków


def zapisz(b, u, tid):
    im = Image.fromarray((b * 255 + .5).astype(np.uint8)); W, H = im.size
    if PODG: im.save(f"{REND}/podglad_{u}_{tid}.png"); return
    d = os.path.join(OUT, tid); os.makedirs(d, exist_ok=True)
    if u == "pion": im.save(f"{d}/telefon.webp", quality=84, method=6); return
    tv = im.crop((0, int(H * .04), W, int(H * .94)))
    for n, i, r, q in (("panel", im, (1920, 1200), 85), ("tablet", im, (1280, 800), 84), ("mini", im, (640, 400), 80), ("tv", tv, (1920, 1080), 85), ("tv-s", tv, (1280, 720), 84)):
        (i if i.size == r else i.resize(r, Image.LANCZOS)).save(f"{d}/{n}.webp", quality=q, method=6)


for f in sorted(glob.glob(f"{REND}/*.npz")):
    u, tid = os.path.basename(f)[:-4].split("_", 1); s, p = tid.rsplit("_", 1)
    if p == "odl" or (UK != "*" and u != UK) or not fnmatch.fnmatch(tid, WZ): continue
    zapisz(zloz(u, s, p), u, tid); print(u, tid, flush=True)
