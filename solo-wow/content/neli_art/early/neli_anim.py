# Neli's animations: keyframed on her rig (neli_rig.py), on top of the kid model's own stand / walk / run.
# Arms can reach for a target (two-bone IK, solved every frame in the chest's frame), the lantern hangs under
# gravity from her hand, the eyes look around, the lids blink, and the jaw moves for talking.
import os, sys, math, subprocess
exec(open('/home/claude/neli/neli_rig.py').read())

ARM = {'r': (23, 32, 43), 'l': (22, 31, 42)}
def smooth(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def track(keys, t, default):
    """keys: [(time, value)], value a number or tuple; eased between keys, held outside"""
    if not keys: return default
    if t <= keys[0][0]: return keys[0][1]
    if t >= keys[-1][0]: return keys[-1][1]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = smooth((t - t0) / max(1e-6, t1 - t0))
            if isinstance(a, (int, float)): return a + (b - a) * u
            return tuple(x + (y - x) * u for x, y in zip(a, b))
    return keys[-1][1]
def blink_at(t, times, closed=0.07):
    for b in times:
        d = t - b
        if -0.06 <= d < 0: return (d + 0.06) / 0.06
        if 0 <= d < closed: return 1.0
        if closed <= d < closed + 0.08: return 1 - (d - closed) / 0.08
    return 0.0

def rot_q(R): return R.to_quaternion()
def solve_arm(G, local, side, target, pole, w):
    s_, e_, wr_ = ARM[side]; par = KIDB[s_]['parent']
    Rp = G[par].to_3x3().normalized()
    S = G[par] @ KIDB[s_]['pivot']
    a0 = Rp @ (KIDB[e_]['pivot'] - KIDB[s_]['pivot']); b0 = Rp @ (KIDB[wr_]['pivot'] - KIDB[e_]['pivot'])
    La, Lb = a0.length, b0.length
    P = Vector(target); d_ = P - S; dl = max(1e-4, min(d_.length, (La + Lb) * 0.999)); u = d_.normalized()
    ca = (La * La + dl * dl - Lb * Lb) / (2 * La * dl); al = math.acos(max(-1.0, min(1.0, ca)))
    pv = Vector(pole); pv = (pv - u * pv.dot(u)).normalized()
    E = S + La * (math.cos(al) * u + math.sin(al) * pv); Pw = S + u * dl
    q1 = a0.rotation_difference(E - S)
    q2 = (q1 @ b0).rotation_difference(Pw - E)
    qp = Rp.to_quaternion()
    l1 = qp.inverted() @ q1 @ qp
    l2 = (q1 @ qp).inverted() @ q2 @ (q1 @ qp)
    for b, ql in ((s_, l1), (e_, l2)):
        t, q, s = local.get(b, (Vector(), Quaternion(), Vector((1, 1, 1))))
        local[b] = (t, q.slerp(ql, w), s)

def frame_pose(clip, t):
    base = clip.get('base'); ai = anim_index(*base) if base else None
    local = base_pose(ai, t * 1000 * clip.get('speed', 1.0)) if ai is not None else {}
    for b, keys in clip.get('rot', {}).items():
        r = track(keys, t, (0, 0, 0))
        tt, q, s = local.get(b, (Vector(), Quaternion(), Vector((1, 1, 1))))
        local[b] = (tt, euler_q(r) @ q, s)
    for b, keys in clip.get('move', {}).items():
        d = track(keys, t, (0, 0, 0))
        tt, q, s = local.get(b, (Vector(), Quaternion(), Vector((1, 1, 1))))
        local[b] = (tt + Vector(d), q, s)
    look = track(clip.get('look', []), t, (0.0, 0.0))
    esc = track(clip.get('eyescale', []), t, 1.0)
    for nm in ('eye_l', 'eye_r'):
        tt, q, s = eye_local(*look); local[NEW[nm]] = (tt, q, Vector((esc, esc, esc)))
    bl = max(blink_at(t, clip.get('blinks', [])), track(clip.get('closed', []), t, 0.0))
    local[NEW['blink']] = blink_local(bl)
    G = pose_matrices(local)
    if clip.get('ik'):
        for side, keys in clip['ik'].items():
            v = track(keys, t, None)
            if v is None: continue
            fb, px_, py_, pz_, w, plx, ply, plz = v
            tgt = G[fb] @ Vector((px_, py_, pz_)) if fb >= 0 else Vector((px_, py_, pz_))
            solve_arm(G, local, side, tgt, (plx, ply, plz), w)
        for b, keys in clip.get('rot_after', {}).items():          # wrist / hand / fingers on top of the IK arm
            r = track(keys, t, (0, 0, 0))
            tt, q, s = local.get(b, (Vector(), Quaternion(), Vector((1, 1, 1))))
            local[b] = (tt, euler_q(r) @ q, s)
        G = pose_matrices(local)
    if 'lantern' in NEW and clip.get('hang'):
        sw = track(clip.get('sway', []), t, (0.0, 0.0))
        Rh = G[HAND_R].to_3x3().normalized().to_quaternion()
        want = euler_q((sw[0], sw[1], 0))
        local[NEW['lantern']] = (Vector(), Rh.inverted() @ want, Vector((1, 1, 1)))
        G = pose_matrices(local)
    apply_pose(G, bl)
    return G

def render_clip(clip, out_mp4, fps=24, res=(540, 720), cam=None, samples=10, frames=None, still_times=None):
    setup_scene(res=res, cam=cam or clip.get('cam', ((2.2, -1.5, 0.75), 0.75, 1.3)), samples=samples)
    d = '/tmp/frames_' + clip['name']; os.makedirs(d, exist_ok=True)
    for fn in os.listdir(d): os.remove(os.path.join(d, fn))
    if still_times is not None:
        paths = []
        for i, t in enumerate(still_times):
            frame_pose(clip, t); p = '%s/s_%03d.png' % (d, i); render(p); paths.append(p)
        return paths
    n = frames or int(round(clip['dur'] * fps))
    for i in range(n):
        frame_pose(clip, i / fps); render('%s/f_%04d.png' % (d, i))
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-i', d + '/f_%04d.png', '-c:v', 'libx264',
                    '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out_mp4], check=True)
    return out_mp4

# ---------- cameras ----------
CAM_FULL = ((2.4, -1.6, 0.62), 0.60, 1.40)          # three-quarter, whole body
CAM_UPPER = ((2.4, -1.4, 0.88), 0.86, 0.62)         # three-quarter, waist up
CAM_FACE = ((2.4, -1.2, 0.98), 0.97, 0.42)          # head and shoulders
