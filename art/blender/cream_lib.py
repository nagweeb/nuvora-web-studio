"""The whipped cream from my Princess Restaurant concept (scripts/cream.py there), unchanged: one rope from a star nozzle."""
import sys, math, os
import bpy
import numpy as np
from mathutils import Vector

PITCH = math.radians(6.5)
VIEW = dict(w=320, h=316, scale=2)              # pixels of the master, and how many times larger to render
BELOW = 26                                      # pixels shown below the origin
ARRIVE, LAY, LEAVE = 6, 36, 10                  # frames: the nozzle comes down, pipes, and lifts away
FRAMES = ARRIVE + LAY + LEAVE

# turn: [distance from the middle, height of the rope's middle, rope radius], in hundredths
LOOK = dict(points=8, depth=0.54, twist=1.6, ruffle=0.075, wave=0.34, squash=0.88, seed=3, curl=(-0.16, -0.02), keys=[
    (0.00, 62, 24, 27), (0.15, 68, 27, 34), (1.00, 68, 30, 37), (1.35, 50, 54, 35), (1.70, 40, 68, 33),
    (2.10, 34, 85, 30), (2.50, 20, 103, 25), (2.70, 17, 108, 23), (3.02, 13, 115, 20), (3.30, 5, 133, 12.5), (3.58, 0, 160, 2.5)])

def noise(v, seed, scale):
    r = np.random.default_rng(seed)
    return sum(a * np.sin(v / scale * f + p) for f, p, a in zip((0.73, 1.37, 2.21, 3.7), r.uniform(0, 6.28, 4), (0.5, 0.4, 0.25, 0.15)))

def rope(look, start=2.4, step=0.6):
    """The middle line of the rope, its radius, and how far round it is."""
    k = np.array(look['keys'], float)
    t = np.linspace(0, k[-1, 0], 6001)
    size = 6001 / k[-1, 0] * 0.22; kern = np.hanning(int(size) | 1); kern /= kern.sum(); half = len(kern) // 2
    reach, z, r = (np.convolve(np.pad(np.interp(t, k[:, 0], k[:, i]), half, mode='edge'), kern, 'valid') for i in (1, 2, 3))
    end = np.clip((t - (k[-1, 0] - 0.45)) / 0.45, 0, 1)
    reach = reach * (1 + 0.05 * noise(t * 10, look['seed'], 4))
    a = start + t * 2 * np.pi
    # The tip is pulled aside as the nozzle leaves.
    P = np.stack([reach * np.cos(a) + look['curl'][0] * 100 * end ** 2.2, reach * np.sin(a) + look['curl'][1] * 100 * end ** 2.2,
                  z * look['squash'] + 1.2 * noise(t * 10, look['seed'] + 1, 3)], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    even = np.arange(0, s[-1], step)
    P = np.stack([np.interp(even, s, P[:, i]) for i in range(3)], 1)
    r = np.interp(even, s, r) * np.sqrt(np.clip(even / 22, 0, 1)) + 0.05
    return P, r, even, np.interp(even, s, t)

def skin(look, P, r, s, around=360):
    """The star-shaped rope around that line."""
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    # Sideways and upward directions that follow the turn, so the ridges roll steadily over the rope.
    up = np.array([0, 0, 1.0]); N = np.cross(T, up); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    for i in range(1, len(N)):                    # no sudden turns where the tip points upward
        if N[i] @ N[i - 1] < 0.9 or abs(T[i, 2]) > 0.8:
            v = N[i - 1] - T[i] * (N[i - 1] @ T[i]); N[i] = v / (np.linalg.norm(v) + 1e-9)
    B = np.cross(N, T)
    th = np.linspace(0, 2 * np.pi, around, endpoint=False)[None]
    S = s[:, None]; seed = look['seed']
    turn = look['twist'] * np.cumsum(np.gradient(s) / np.maximum(r, 8))[:, None] * 0.32 + 0.35 * noise(S, seed + 2, 60)
    n = look['points']
    a = th + turn
    # No two ridges are the same: some are wider, some deeper, and it changes along the rope.
    a = a + 0.13 * np.sin(2 * a + 0.8 + 0.6 * noise(S, seed + 3, 70)) + 0.07 * np.sin(3 * a + 2.1 + noise(S, seed + 8, 50))
    star = np.sqrt(np.cos(n / 2 * a) ** 2 + 0.012) / 1.006
    each = 1 + 0.20 * np.sin(a * 3 + 1.3 + noise(S, seed + 4, 45)) + 0.12 * noise(S + 40 * np.sin(a), seed + 9, 30)
    high = np.clip((P[:, 2:3] - 100) / 30, 0, 1)                         # finer grooves on the peak
    shape = 1 - look['depth'] * (1 - 0.25 * high) * each * (1 - star ** 0.80)
    # It comes out a little faster than the nozzle moves, so it gathers into soft folds.
    pace = S / np.maximum(r[:, None], 24) / look['wave'] * 0.62
    gather = np.sin(pace + 0.9 * noise(S, seed + 5, 30) + 1.1 * np.sin(th + turn) + 0.7 * star)
    shape = shape + look['ruffle'] * np.clip(r[:, None] / 26, 0, 1) ** 1.5 * gather * (0.35 + 0.65 * star) * (1 + 0.5 * noise(S, seed + 6, 35))
    shape = shape + 0.016 * noise(S + 17 * np.sin(th * n / 2 + turn), seed + 7, 3.4) * star * np.clip(r[:, None] / 20, 0, 1)
    R = r[:, None] * shape
    p = P[:, None] + R[..., None] * (np.cos(th)[..., None] * N[:, None] + np.sin(th)[..., None] * B[:, None] * 0.94)
    # The first turn settles flat onto the shake.
    z = p[..., 2]; p[..., 2] = 2.5 * np.logaddexp(0, z / 2.5)
    # Down in the glass it is held by the wall; above the rim it swells a little over it.
    d = np.hypot(p[..., 0], p[..., 1]); most = 101 + 7 * np.clip((p[..., 2] - 4) / 22, 0, 1)
    held = most - 4 * np.logaddexp(0, (most - d) / 4) + 4 * np.log(2) * 0
    p[..., :2] *= (np.where(d > 60, held, d) / np.maximum(d, 1e-6))[..., None]
    return p

def grid_mesh(name, p):
    rows, cols = p.shape[:2]
    v = np.concatenate([p.reshape(-1, 3), p[0].mean(0)[None], p[-1].mean(0)[None]]) / 100
    i, j = np.meshgrid(np.arange(rows - 1), np.arange(cols), indexing='ij')
    k = (j + 1) % cols
    quads = np.stack([i * cols + j, i * cols + k, (i + 1) * cols + k, (i + 1) * cols + j], -1).reshape(-1, 4)
    a = np.arange(cols); b = (a + 1) % cols; m = rows * cols
    tris = np.concatenate([np.stack([b, a, np.full(cols, m)], 1), np.stack([(rows - 1) * cols + a, (rows - 1) * cols + b, np.full(cols, m + 1)], 1)])
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(v)); mesh.vertices.foreach_set('co', v.astype(np.float32).ravel())
    mesh.loops.add(quads.size + tris.size); mesh.loops.foreach_set('vertex_index', np.concatenate([quads.ravel(), tris.ravel()]).astype(np.int32))
    starts = np.concatenate([np.arange(len(quads)) * 4, quads.size + np.arange(len(tris)) * 3]).astype(np.int32)
    mesh.polygons.add(len(starts)); mesh.polygons.foreach_set('loop_start', starts)
    mesh.update(calc_edges=True); mesh.validate()
    ob = bpy.data.objects.new(name, mesh); bpy.context.collection.objects.link(ob)
    return ob

def cream_material():
    m = bpy.data.materials.new('cream'); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']; L = nt.links.new
    b.inputs['Roughness'].default_value = 0.78
    b.inputs['Specular IOR Level'].default_value = 0.16
    b.inputs['Subsurface Weight'].default_value = 0.9
    b.inputs['Subsurface Radius'].default_value = (1.0, 0.76, 0.50)
    b.inputs['Subsurface Scale'].default_value = 0.035
    co = nt.nodes.new('ShaderNodeTexCoord')
    def tex(kind, scale, detail=0):
        n = nt.nodes.new(kind); n.inputs['Scale'].default_value = scale
        if detail: n.inputs['Detail'].default_value = detail
        L(co.outputs['Object'], n.inputs['Vector']); return n
    # Not one flat colour: the denser parts are a touch creamier.
    patch = tex('ShaderNodeTexNoise', 7, 4); tint = nt.nodes.new('ShaderNodeValToRGB')
    tint.color_ramp.elements[0].position, tint.color_ramp.elements[1].position = 0.32, 0.68
    tint.color_ramp.elements[0].color, tint.color_ramp.elements[1].color = (0.945, 0.900, 0.835, 1), (0.955, 0.930, 0.885, 1)
    L(patch.outputs['Fac'], tint.inputs['Fac']); L(tint.outputs['Color'], b.inputs['Base Color'])
    # Small burst bubbles over a soft grain.
    fine, pits = tex('ShaderNodeTexNoise', 30, 5), tex('ShaderNodeTexVoronoi', 21)
    ramp = nt.nodes.new('ShaderNodeMapRange'); ramp.inputs['From Max'].default_value = 0.26
    add = nt.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; add.inputs[1].default_value = 0.40
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.42; bump.inputs['Distance'].default_value = 0.018
    L(pits.outputs['Distance'], ramp.inputs['Value']); L(ramp.outputs['Result'], add.inputs[0]); L(fine.outputs['Fac'], add.inputs[2])
    L(add.outputs['Value'], bump.inputs['Height']); L(bump.outputs['Normal'], b.inputs['Normal'])
    return m

def cream(P, r, s):
    ob = grid_mesh('rope', skin(LOOK, P, r, s))
    ob.data.materials.append(cream_material())
    # The rope sinks into itself where turns touch. The voxels stay put, so laid cream does too.
    mod = ob.modifiers.new('fuse', 'REMESH'); mod.mode = 'VOXEL'; mod.voxel_size = 0.006; mod.use_smooth_shade = True
    soft = ob.modifiers.new('soft', 'CORRECTIVE_SMOOTH'); soft.iterations = 5; soft.use_only_smooth = True
    for name, size, strength in (('lumps', 0.11, 0.014), ('foam', 0.034, 0.0045)):
        tex = bpy.data.textures.new(name, 'CLOUDS'); tex.noise_scale = size; tex.noise_depth = 2
        d = ob.modifiers.new(name, 'DISPLACE'); d.texture = tex; d.texture_coords = 'LOCAL'; d.strength = strength; d.mid_level = 0.5
    return ob

def nozzle():
    """A steel star tip on its dispenser head. Its origin is the middle of the opening."""
    #        height, radius, how deep the teeth are
    k = np.array([(0, 17.5, .24), (10, 19, .20), (24, 22, .06), (34, 24.5, 0), (58, 30, 0), (60, 34, 0), (71, 34, 0), (73, 28, 0), (92, 26, 0), (96, 31, 0), (460, 31, 0)], float)
    z = np.unique(np.concatenate([np.linspace(a, b, 9) for a, b in zip(k[:-1, 0], k[1:, 0])]))
    th = np.linspace(0, 2 * np.pi, 192, endpoint=False)
    R, D = np.interp(z, k[:, 0], k[:, 1])[:, None], np.interp(z, k[:, 0], k[:, 2])[:, None]
    R = R * (1 - D * (1 - np.abs(np.cos(4 * th))[None] ** 0.8))
    ob = grid_mesh('nozzle', np.stack([R * np.cos(th), R * np.sin(th), np.broadcast_to(z[:, None], R.shape)], -1))
    ob.data.polygons.foreach_set('use_smooth', np.ones(len(ob.data.polygons), bool)); ob.data.set_sharp_from_angle(angle=math.radians(40))
    m = bpy.data.materials.new('steel'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.60, 0.57, 0.53, 1); b.inputs['Metallic'].default_value = 1; b.inputs['Roughness'].default_value = 0.30
    ob.data.materials.append(m)
    return ob

ease = lambda v: float(np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1)))
PATH, THICK, ALONG, TURN = rope(LOOK)
TOP = LOOK['keys'][-1][0]
PEAK = (np.clip((TURN - (TOP - 0.45)) / 0.45, 0, 1) ** 2)[:, None]

def laid(k):
    """How much of the rope is down on frame k. It slows as the peak is drawn up."""
    u = float(np.clip((k - ARRIVE + 1) / LAY, 0, 1))
    turn = TOP * (1.10 * u - 0.10 * u ** 3) if u < 1 else TOP
    return min(float(np.interp(turn, TURN, ALONG)), ALONG[-1]), u

def line(k):
    """The rope on frame k. The nozzle draws the peak up straight; let go, it leans over into its curl."""
    since = max(0.0, k - (ARRIVE + LAY - 1))
    held = (1 - ease(since / 7))
    return PATH + PEAK * np.array([11.0, 1.0, 9.0]) * held

def opening(k):
    """Where the nozzle is: just above and ahead of the cream it is laying."""
    P = line(min(k, ARRIVE + LAY - 1)); at, u = laid(k)
    n = max(int(np.searchsorted(ALONG, at)), 2)
    n = min(n, len(P) - 1)
    T = P[n] - P[max(0, n - 12)]; T = T / (np.linalg.norm(T) + 1e-9)
    p = P[n] + T * 9 + np.array([0, 0, 9 + 0.62 * THICK[n]])
    if k < ARRIVE - 1:
        p = p + np.array([26.0, 0, 330.0]) * (1 - (k + 1) / ARRIVE) ** 1.6
    since = k - (ARRIVE + LAY - 1)
    if since > 0: p = p + np.array([-1.2 * since, 0, 3.0 * since + 3.6 * since ** 2])
    return p

def piped(k):
    """The laid rope and the short piece still between it and the nozzle."""
    P = line(k); at, u = laid(k)
    if k < ARRIVE: return None
    if u >= 1: return P, THICK, ALONG
    n = int(np.searchsorted(ALONG, at)); E = P[n - 1]; mouth = opening(k) + np.array([0, 0, 7.0])
    T = P[n - 1] - P[max(0, n - 12)]; T = T / (np.linalg.norm(T) + 1e-9)
    gap = float(np.linalg.norm(mouth - E)); v = np.linspace(0, 1, 400)[:, None]
    Q = (1 - v) ** 3 * E + 3 * (1 - v) ** 2 * v * (E + T * 0.38 * gap) + 3 * (1 - v) * v * v * (mouth - np.array([0, 0, 0.42 * gap])) + v ** 3 * mouth
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); even = np.arange(0.6, d[-1], 0.6)
    Q = np.stack([np.interp(even, d, Q[:, i]) for i in range(3)], 1)
    hole = 15.5 * (1 - 0.86 * ease((u - 0.80) / 0.20))                   # the pressure is let off at the peak
    w = np.clip(even / even[-1], 0, 1); w = w * w * (3 - 2 * w)
    return np.concatenate([P[:n], Q]), np.concatenate([THICK[:n], THICK[n - 1] * (1 - w) + hole * w]), np.concatenate([ALONG[:n], ALONG[n - 1] + even])

