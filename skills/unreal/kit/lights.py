"""Light like on a film set and in real rooms: softboxes, patterns (blinds, leaves, water), real lamps by their IES profile, neon tubes, beams, lightning, the glow of a screen. Every one works with Lumen, MegaLights and the path tracer; which of these to take says references/lighting.md."""
import random
from .base import *
from . import library, materials, shapes
_L = lambda a: a.light_component if hasattr(a, "light_component") else a
def _picture(name, n, f):
    """A grey picture from a rule f(x, y) -> 0…1 with x, y in 0…1, kept in the project."""
    name += "_2"; p = os.path.join(library.CACHE, f"light_{name}.png"); d = f"{KIT}/Tex/light_{name}"
    if asset(d): return asset(d)
    if not os.path.exists(p):
        row = lambda y: b"\0" + b"".join(bytes((max(0, min(255, round(255 * f((x + .5) / n, (y + .5) / n)))),)) * 3 for x in range(n)); c = lambda k, b: struct.pack(">I", len(b)) + k + b + struct.pack(">I", zlib.crc32(k + b))
        open(p, "wb").write(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", n, n, 8, 2, 0, 0, 0)) + c(b"IDAT", zlib.compress(b"".join(row(y) for y in range(n)))) + c(b"IEND", b""))
    return library._import(p, KIT + "/Tex", "light_" + name)
_s = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, (x - a) / (b - a))))
def _leaves(seed=3, n=130):
    r = random.Random(seed); P = [(r.random(), r.random(), r.uniform(.035, .085), r.uniform(.25, .5), r.uniform(0, math.pi), r.uniform(.15, .5)) for _ in range(n)]
    def f(x, y):
        v = 1.0
        for a, b, l, w, t, soft in P:
            dx, dy = (x - a + .5) % 1 - .5, (y - b + .5) % 1 - .5
            if abs(dx) < l * 1.5 and abs(dy) < l * 1.5: u, k = dx * math.cos(t) + dy * math.sin(t), -dx * math.sin(t) + dy * math.cos(t); v = min(v, _s(1 - soft, 1 + soft, math.hypot(u / l, k / (l * w))))
        return v
    return f
def _water(seed=5, n=90):
    r = random.Random(seed); P = [(r.random(), r.random()) for _ in range(n)]
    def f(x, y):
        x, y = x + .025 * math.sin(2 * math.pi * (y * 2 + .3)), y + .025 * math.sin(2 * math.pi * (x * 3)); d = sorted(math.hypot((x - a + .5) % 1 - .5, (y - b + .5) % 1 - .5) for a, b in P)[:2]; e = (d[1] - d[0]) * 42; return .12 + .88 * (.55 * math.exp(-e * e) + .45 * math.exp(-e * .9))      # bright where two waves meet
    return f
PATTERNS = {"blinds": (256, lambda x, y: _s(.30, .38, (x * 9) % 1) * _s(.0, .06, 1 - (x * 9) % 1)), "window": (256, lambda x, y: min(_s(.04, .07, abs(y - .5)), _s(.03, .055, abs(x - .58))) * _s(.08, .12, x) * _s(.08, .12, 1 - x) * _s(.08, .12, y) * _s(.08, .12, 1 - y)),
    "leaves": (320, _leaves()), "water": (256, _water()), "bars": (256, lambda x, y: _s(.14, .22, abs((y * 7) % 1 - .5) * 2)), "round": (128, lambda x, y: (1 - _s(.1, .5, math.hypot(x - .5, y - .5))) ** 1.2), "down": (128, lambda x, y: (1 - _s(0, 1, y)) ** .9), "strip": (128, lambda x, y: 1 - _s(.05, .5, abs(x - .5)))}
def softbox(world, name, at, to, size=(120, 120), lumen=4000, kelvin=5600, fade=None, barn=None, reach=2500):
    """A lit cloth that looks at `to`. fade: "round", "down", "strip": it falls off towards its edges, which gives metal, glass and lacquer their long gradients. barn: (degrees, cm) doors that keep the light off the walls."""
    c = world.panel(name, size, at, unreal.MathLibrary.find_look_at_rotation(V(at), V(to)), lumen, kelvin, reach); fade and put(c, source_texture=_picture(fade, *PATTERNS[fade])); barn and put(c, barn_door_angle=float(barn[0]), barn_door_length=float(barn[1])); return c
def pattern(light, kind, size=1.0, soft=.0, drift=(0, 0)):
    """Throws a pattern with a spot, a panel or the sun: blinds, window, bars, leaves, water. size: how large (2 = twice), soft: 0 sharp … 1 hardly there, drift: how it wanders, in pictures a second ((.02, .01) leaves in a breeze, (.03, .02) water). For a picture of your own give its path in the project."""
    t = kind if str(kind).startswith("/Game") else _picture(kind, *PATTERNS[kind]).get_path_name(); m = materials.instance("Gobo", f"gobo_{safe(str(kind))[-24:]}_{key(t, size, soft, drift)}", tex={"Pattern": unreal.load_asset(t)}, num={"Size": size, "Soft": soft, "DriftX": drift[0], "DriftY": drift[1]}); put(_L(light), light_function_material=m); return light
LAMPS = {      # candela over the angle from straight down, as makers of lamps publish it
    "pin": lambda a: math.exp(-(a / 7) ** 2), "down": lambda a: math.exp(-(a / 22) ** 2) + .05 * math.exp(-(a / 50) ** 2), "flood": lambda a: max(0, math.cos(math.radians(a))) ** 1.4, "batwing": lambda a: .55 + .45 * math.exp(-((a - 32) / 16) ** 2) if a < 62 else .9 * math.exp(-((a - 50) / 12) ** 2),
    "scallop": lambda a: .25 * math.exp(-(a / 10) ** 2) + math.exp(-((a - 20) / 9) ** 2) + .18 * math.exp(-((a - 38) / 6) ** 2), "shade": lambda a: .1 + math.exp(-(a / 48) ** 6) + .85 * math.exp(-((180 - a) / 36) ** 6)}
def lamp(light, kind):
    """The way a real lamp spreads its light (an IES profile): pin (a narrow spot), down, flood, batwing (office), scallop (the bow a downlight draws on a wall), shade (a table lamp: up and down, little sideways); or the path of a maker's .ies file."""
    if kind in LAMPS:
        A = [float(a) for a in range(0, 181, 2)]; C = [1000 * LAMPS[kind](a) if kind == "shade" or a <= 90 else 0 for a in A]; p = os.path.join(library.CACHE, f"lamp_{kind}_{key(C)}.ies")
        open(p, "w").write("IESNA:LM-63-2002\n[TEST] kit\n[MANUFAC] kit\nTILT=NONE\n1 1000 1 %d 1 1 2 0 0 0\n1 1 50\n%s\n0\n%s\n" % (len(A), "\n".join(" ".join(f"{a:g}" for a in A[i:i + 12]) for i in range(0, len(A), 12)), "\n".join(" ".join(f"{c:.1f}" for c in C[i:i + 12]) for i in range(0, len(C), 12))))
    else: p = os.path.expanduser(kind)
    t = library._import(p, KIT + "/Lamps", safe(os.path.splitext(os.path.basename(p))[0])); c = _L(light); put(c, ies_texture=t, use_ies_brightness=False); not isinstance(c, unreal.SpotLightComponent) and not isinstance(c, unreal.RectLightComponent) and c.set_world_rotation(R(-90, 0), False, False); return light      # a bulb has its axis ahead: turn it down
def tube(world, name, points, colour="#FF3B6B", d=1.4, lumen=300, glow=60, reach=500):
    """A neon tube or a lit line along points: the glass shines and every piece of it throws its light. lumen: for each metre."""
    world.remove(name + " 빛"); points = [tuple(p) for p in points]; f = world.form(name, shapes.pipe(points, d / 2, 12), mat=f"light {colour} {glow}"); put(f.static_mesh_component, cast_shadow=False); L = math.fsum(math.dist(a, b) for a, b in zip(points, points[1:])); n = 0; c = linear(colour)
    P = points[:-1:max(1, (len(points) - 1) // 16)] + points[-1:]      # some sixteen lamps do for a curve
    for a, b in zip(P, P[1:]):
        l = math.dist(a, b)
        q = world.add(f"{name} 빛 {n}", unreal.PointLight, [(x + y) / 2 for x, y in zip(a, b)], unreal.MathLibrary.make_rot_from_z(V(b) - V(a))).light_component; n += 1; put(q, intensity_units=unreal.LightUnits.LUMENS, intensity=lumen * l / 100, source_radius=d, source_length=l, use_temperature=False, attenuation_radius=float(reach)); q.set_light_color(c, True)
    return f
def beam(light, strength=4.0, shadow=True):
    """The light becomes a beam in the air (there must be some: fog()). 1 as it is, 4 a clear beam, 12 a lighthouse."""
    put(_L(light), volumetric_scattering_intensity=float(strength), cast_volumetric_shadow=shadow); return light
def strike(film, light, at, power=1.0, seed=1):
    """Lightning: dark until the seconds in `at`, then two or three flashes of unequal strength that die out. Call it once all shots are in."""
    r = random.Random(seed); F = [(t + d, s, f) for t in at for d, s, f in ((0, r.uniform(.5, .8), 22), (r.uniform(.07, .12), 1.0, 9), (r.uniform(.28, .4), r.uniform(.25, .5), 7))]; film.flicker(_L(light), 0, level=lambda t: power * max((s * math.exp(-(t - a) * f) for a, s, f in F if t >= a), default=0.0))
def screen(film, light, cut=1.1, seed=1):
    """The restless light of a television or a film on the face of who watches: a new brightness at every cut, small changes between."""
    r = random.Random(seed); T, t = [], 0.0
    while t < film.t + 2: T.append((t, r.uniform(.25, 1))); t += r.uniform(.4, 1.6) * cut
    film.flicker(_L(light), 0, level=lambda t: (lambda v: v * (1 + .08 * math.sin(t * 9) + .05 * math.sin(t * 23)))(next(v for a, v in reversed(T) if t >= a)))
def fire(film, light, seed=1, amount=.5):
    """A flame: quick small changes over slow large ones. Give a candle amount=.25, a torch .6."""
    film.flicker(_L(light), amount, speed=8, seed=seed)
