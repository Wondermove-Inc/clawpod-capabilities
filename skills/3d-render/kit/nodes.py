"""Small helpers for shader and compositor nodes. Blender 4.5 and 5.x."""
import bpy


def lin(c):
    """'#RRGGBB', (r, g, b) 0-1 in screen values, or a linear 4-tuple -> linear RGBA."""
    if isinstance(c, str):
        h = c.lstrip('#')
        h = ''.join(x * 2 for x in h) if len(h) == 3 else h
        c = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    if len(c) == 4:
        return tuple(c)
    return tuple((x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for x in c) + (1,)


def hexa(c):
    """Linear RGB -> '#RRGGBB'."""
    return '#' + ''.join('%02X' % round(255 * min(1, max(0, v * 12.92 if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055))) for v in c[:3])


def num(v):
    """A length for reading: four figures, never 2e+04."""
    v = round(float(v), 4) + 0.
    return f'{v:.0f}' if abs(v) >= 1000 else f'{v:.4g}'


def shade(c, k):
    """The same colour k times as bright (linear)."""
    r, g, b, a = lin(c)
    return (min(r * k, 1), min(g * k, 1), min(b * k, 1), a)


class Nodes:
    """n = Nodes(tree); n('TexNoise', Scale=30, Vector=sock) -> node. A socket value is linked, any other is set."""

    def __init__(self, tree, prefix='ShaderNode'):
        self.tree, self.prefix = tree, prefix

    def __call__(self, kind, **kw):
        if kind == 'Math' and self.prefix == 'CompositorNode' and not hasattr(bpy.types, 'CompositorNodeMath'):
            kind = 'ShaderNodeMath'
        nd = self.tree.nodes.new(kind if kind.startswith(('ShaderNode', 'Compositor', 'NodeGroup')) else self.prefix + kind)
        for k, v in kw.items():
            if k.islower() and k != 'default' and hasattr(nd, k):
                setattr(nd, k, v)
            else:
                self.put(nd, k, v)
        return nd

    def put(self, nd, key, v):
        """key: input name with _ for blanks, or in0, in1 ... for a position."""
        if key.startswith('in') and key[2:].isdigit():
            sock = nd.inputs[int(key[2:])]
        else:
            sock = nd.inputs.get(key.replace('_', ' ')) or nd.inputs[key]
        if isinstance(v, bpy.types.Node):
            v = v.outputs[0]
        if isinstance(v, bpy.types.NodeSocket):
            self.tree.links.new(v, sock)
        else:
            for l in list(sock.links):                                   # a plain value replaces what drove the input before
                self.tree.links.remove(l)
            sock.default_value = lin(v) if isinstance(v, str) and sock.type == 'RGBA' else v

    def math(self, op, a, b=0., c=0., clamp=False):
        return self('Math', operation=op, in0=a, in1=b, in2=c, use_clamp=clamp).outputs[0]

    def mix(self, f, a, b, mode='MIX'):
        """Colours."""
        nd = self('Mix', data_type='RGBA', blend_type=mode)
        for i, v in ((0, f), (6, a), (7, b)):
            self.put(nd, f'in{i}', lin(v) if isinstance(v, str) else v)
        return nd.outputs[2]

    def mixf(self, f, a, b):
        nd = self('Mix', data_type='FLOAT')
        for i, v in ((0, f), (2, a), (3, b)):
            self.put(nd, f'in{i}', v)
        return nd.outputs[0]

    def ramp(self, f, stops, interp='LINEAR'):
        """stops: [(position, colour or value), ...]"""
        nd = self('ValToRGB', in0=f)
        cr = nd.color_ramp
        cr.interpolation = interp
        while len(cr.elements) < len(stops):
            cr.elements.new(.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p
            e.color = (c, c, c, 1) if isinstance(c, (int, float)) else lin(c)
        return nd.outputs[0]

    def map(self, f, a, b, c=0., d=1., smooth=True):
        """f from a..b to c..d, clamped."""
        nd = self('MapRange', interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
        for i, v in enumerate((f, a, b, c, d)):
            self.put(nd, f'in{i}', v)
        return nd.outputs[0]


def shader(mat):
    """The Principled BSDF of a material."""
    return next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')


def source(sock):
    """What drives an input now: the linked socket, or its value."""
    if sock.is_linked:
        return sock.links[0].from_socket
    v = sock.default_value
    return v if isinstance(v, (int, float)) else tuple(v)
