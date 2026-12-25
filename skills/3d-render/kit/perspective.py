"""Where a photo was taken from, and other numbers of pictures. Needs only numpy."""
import math
import numpy as np


def solve_rectangle(corners, size, aspect, lens=None):
    """corners: front left, front right, back right, back left as shares of the picture; size (width, depth); aspect = picture width / height.
    -> dict(lens (36 mm across the long side), rot 3x3 (camera axes as columns: right, up, back), pos): the world has its origin in the middle of the rectangle, x to the right along the front, y away, z up."""
    rx, ry = (1, 1 / aspect) if aspect >= 1 else (aspect, 1)
    q = np.array([((x - .5) * rx, (y - .5) * ry) for x, y in corners])
    w, d = size[0] / 2, size[1] / 2
    P = [(-w, -d), (w, -d), (w, d), (-w, d)]
    A = []
    for (X, Y), (u, v) in zip(P, q):
        A += [[X, Y, 1, 0, 0, 0, -u * X, -u * Y, -u], [0, 0, 0, X, Y, 1, -v * X, -v * Y, -v]]
    H = np.linalg.svd(np.array(A))[2][-1].reshape(3, 3)
    h1, h2, h3 = H.T
    if lens is None:                                                  # r1 and r2 stand square and have the same length: that gives the focal length
        m = np.array([h1[0] * h2[0] + h1[1] * h2[1], h1[0] ** 2 + h1[1] ** 2 - h2[0] ** 2 - h2[1] ** 2])
        k = np.array([-h1[2] * h2[2], h2[2] ** 2 - h1[2] ** 2])
        g = np.linalg.norm(h1) * np.linalg.norm(h2)
        inv = float(m @ k / (m @ m)) if m @ m > 1e-12 * g * g else 0
        lens = 36 * math.sqrt(1 / inv) if inv > 0 else 0
        if not 8 < lens < 400:
            raise ValueError('these four corners do not tell the focal length (seen almost from straight above, or one corner is off): give lens= (35 mm equivalent; phones about 26, EXIF knows it)')
    f = lens / 36
    M = np.stack([np.array([h[0] / f, h[1] / f, -h[2]]) for h in (h1, h2, h3)], 1)      # camera looks along -z
    s = 2 / (np.linalg.norm(M[:, 0]) + np.linalg.norm(M[:, 1]))
    if M[2, 2] * s > 0:
        s = -s
    r1, r2, t = M[:, 0] * s, M[:, 1] * s, M[:, 2] * s
    U, _, V = np.linalg.svd(np.stack([r1, r2, np.cross(r1, r2)], 1))
    R = U @ np.diag([1, 1, np.linalg.det(U @ V)]) @ V                 # world -> camera
    return dict(lens=float(lens), rot=R.T, pos=-R.T @ t)


def solve_horizon(horizon, eye, lens, aspect):
    """No rectangle: horizon = where eye level lies in the picture (share of the height; where the parallel lines of floor or street meet), eye = height of the camera above the ground. Origin: on the ground below the camera, y ahead."""
    ry = 1 if aspect < 1 else 1 / aspect
    down = math.atan((horizon - .5) * ry * 36 / lens)
    c, s = math.cos(down), math.sin(down)
    return dict(lens=float(lens), rot=np.array([[1, 0, 0], [0, s, -c], [0, c, s]]), pos=np.array([0., 0., eye]))


def ray(cam, p, aspect):
    rx, ry = (1, 1 / aspect) if aspect >= 1 else (aspect, 1)
    d = cam['rot'] @ np.array([(p[0] - .5) * rx * 36 / cam['lens'], (p[1] - .5) * ry * 36 / cam['lens'], -1])
    return d / np.linalg.norm(d)


def on_ground(cam, p, aspect, z=0.):
    """Picture place -> point on the ground (or on a level z)."""
    d = ray(cam, p, aspect)
    if d[2] >= -1e-6:
        raise ValueError(f'{p} lies on or above the horizon')
    return cam['pos'] + d * (z - cam['pos'][2]) / d[2]


def seen(cam, X, aspect):
    q = cam['rot'].T @ (np.asarray(X, float) - cam['pos'])
    rx, ry = (1, 1 / aspect) if aspect >= 1 else (aspect, 1)
    k = cam['lens'] / 36 / -q[2]
    return q[0] * k / rx + .5, q[1] * k / ry + .5


def sun_direction(cam, foot, top, tip, aspect):
    """An upright thing in the photo: its foot, its top and the end of its shadow (picture places) -> (turn, up) for s.sun and P.light. Also gives its height."""
    F, T = on_ground(cam, foot, aspect), on_ground(cam, tip, aspect)
    lo, hi = 0., 1000. * abs(cam['pos'][2])
    for _ in range(80):
        m = (lo + hi) / 2
        q = cam['rot'].T @ (F + np.array([0, 0, m]) - cam['pos'])
        if q[2] < 0 and seen(cam, F + np.array([0, 0, m]), aspect)[1] < top[1]:
            lo = m
        else:
            hi = m
    d = F + np.array([0, 0, lo]) - T
    return math.degrees(math.atan2(d[0], -d[1])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), lo


def srgb(a):
    return np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)


def linear(a):
    return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)


def blur(a, r):
    """Gaussian, r pixels."""
    if r <= .05:
        return a
    n = max(1, math.ceil(r * 3))
    k = np.exp(-.5 * (np.arange(-n, n + 1) / r) ** 2)
    k /= k.sum()
    for ax in (0, 1):
        pad = [(n, n) if i == ax else (0, 0) for i in range(a.ndim)]
        b = np.pad(a, pad, mode='edge')
        a = sum(w * np.take(b, range(i, i + a.shape[ax]), ax) for i, w in enumerate(k))
    return a


def noise_of(a):
    """Grain of a picture, 0..1 (median of the finest detail in its quietest parts)."""
    g = a[..., :3].mean(2)
    d = (g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]) / math.sqrt(20)
    h, w = d.shape[0] // 24, d.shape[1] // 24
    b = np.abs(d[:h * 24, :w * 24]).reshape(h, 24, w, 24).transpose(0, 2, 1, 3).reshape(h * w, -1)
    return float(np.percentile(np.median(b, 1), 15) * 1.48)


def fit(a, w, h):
    """Resize by area/linear sampling."""
    return a if a.shape[:2] == (h, w) else window(a, w, h, .5, .5, 1.)


def window(a, w, h, x, y, z):
    """A part of picture a, 1/z of it around (x, y) (shares, y from the top), as w x h; places between pixels are interpolated, so a slow move does not tremble."""
    H, W = a.shape[:2]
    k = max(1, int(W / z / w))                                            # much smaller than the source: average first
    if k > 1:
        a = a[:H // k * k, :W // k * k].reshape(H // k, k, W // k, k, 3).mean((1, 3))
        H, W = a.shape[:2]
    u = np.clip((x + ((np.arange(w) + .5) / w - .5) / z) * W - .5, 0, W - 1.001)
    v = np.clip((y + ((np.arange(h) + .5) / h - .5) / z) * H - .5, 0, H - 1.001)
    i, j = u.astype(int), v.astype(int)
    p, q = (u - i)[None, :, None], (v - j)[:, None, None]
    i1, j1 = np.minimum(i + 1, W - 1), np.minimum(j + 1, H - 1)
    return (a[j][:, i] * (1 - p) + a[j][:, i1] * p) * (1 - q) + (a[j1][:, i] * (1 - p) + a[j1][:, i1] * p) * q


def two_moments(tracks, n, asp):
    """The pair of frames between which the points move least like a flat picture (so they tell depth): [{frame: (x, y)} ...] -> (a, b)."""
    best, pair = -1., (1, n)
    marks = [int(v) for v in np.linspace(1, n, 9)]
    most = max(sum(f in tr for tr in tracks) for f in marks)
    for i, a in enumerate(marks):
        for b in marks[i + 1:]:
            both = [(tr[a], tr[b]) for tr in tracks if a in tr and b in tr]
            if len(both) < max(16, .25 * most):
                continue
            p, q = (np.array(v) * (1, asp) for v in zip(*both))
            A = []
            for (x, y), (u, v) in zip(p, q):
                A += [[x, y, 1, 0, 0, 0, -u * x, -u * y, -u], [0, 0, 0, x, y, 1, -v * x, -v * y, -v]]
            h = np.linalg.svd(np.array(A))[2][-1].reshape(3, 3)
            r = np.c_[p, np.ones(len(p))] @ h.T
            off = np.linalg.norm(r[:, :2] / r[:, 2:] - q, axis=1)
            score = float(np.percentile(off, 60)) * min(1, len(both) / (.6 * most)) ** .5
            if score > best:
                best, pair = score, (a, b)
    return pair
