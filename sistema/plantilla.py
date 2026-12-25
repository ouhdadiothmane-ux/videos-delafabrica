import cairocffi as cairo
import math, sys, subprocess
from PIL import Image, ImageFilter, ImageEnhance
import esmalte as E
from render import W, H, FPS, hexc, ease, clamp, rrect, gold, sparkle, card, SANS

import json, os
GUION = json.load(open(os.environ.get("GUION", "guion.json"), encoding="utf-8"))
SRC = os.path.abspath(GUION["src"]) + "/"
XF = 0.4


def surf_from_pil(im):
    im = im.convert("RGBA").resize((W, H), Image.LANCZOS)
    r, g, b, a = im.split()
    data = bytearray(Image.merge("RGBA", (b, g, r, a)).tobytes())
    return cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, W, H), data


IMGS, BLUR, _keep = {}, {}, []
for n in ("q1", "q2", "fin"):
    im = Image.open(SRC + f"i_{n}.jpg")
    s, d = surf_from_pil(im)
    IMGS[n] = s
    _keep.append(d)
    bl = ImageEnhance.Brightness(im.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(10))).enhance(0.75)
    s, d = surf_from_pil(bl)
    BLUR[n] = s
    _keep.append(d)


class Clip:
    def __init__(self, name, start, dur):
        self.args = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur + 1), "-i", SRC + f"v_{name}.mp4",
                     "-vf", f"fps={FPS},scale={W}:{H}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "bgra", "-"]
        self.p = None
        self.idx = -1
        self.buf = None
        self.surf = None

    def get(self, t):
        if self.p is None:
            self.p = subprocess.Popen(self.args, stdout=subprocess.PIPE)
        want = int(t * FPS)
        while self.idx < want:
            b = self.p.stdout.read(W * H * 4)
            if len(b) < W * H * 4:
                break
            self.buf = bytearray(b)
            self.surf = cairo.ImageSurface.create_for_data(self.buf, cairo.FORMAT_ARGB32, W, H)
            self.idx += 1
        return self.surf


def paint_zoom(ctx, s, k, dx=0.0, dy=0.0):
    ctx.save()
    ctx.translate(W / 2 + dx, H / 2 + dy)
    ctx.scale(k, k)
    ctx.translate(-W / 2, -H / 2)
    ctx.set_source_surface(s)
    ctx.paint()
    ctx.restore()


def scrim(ctx, y0, y1, a=0.45):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(0.5, 0.1, 0, 0.05, a)
    g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.rectangle(0, y0, W, y1 - y0)
    ctx.set_source(g)
    ctx.fill()


CARD_Y = 1120


def video_scene(name, start, dur, label, text, size=48, y=CARD_Y, hl=None):
    clip = Clip(name, start, dur)

    def draw(ctx, t, D):
        paint_zoom(ctx, clip.get(t), 1.0 + 0.04 * t / D)
        scrim(ctx, y - 120, y + 520)
        card(ctx, label, text, y, (t - 0.25) / 0.5, size=size, highlight=hl)
    return draw, dur


def image_scene(name, dur, label, text, size=48, y=CARD_Y, pan=(0, 0)):
    def draw(ctx, t, D):
        k = ease(t / D)
        paint_zoom(ctx, IMGS[name], 1.02 + 0.10 * k, pan[0] * k, pan[1] * k)
        scrim(ctx, y - 120, y + 520)
        card(ctx, label, text, y, (t - 0.25) / 0.5, size=size)
    return draw, dur


def quiz_scene(bg, dur, q, opts, correct, expl):
    def stage(ctx, t, D, zoom=0.0):
        paint_zoom(ctx, BLUR[bg], 1.05 + 0.03 * t / D)

    def draw(ctx, t, D):
        E.stage = stage
        E.quiz(ctx, t, D, q, opts, correct, expl)
    return draw, dur


END_CLIP = None
def end_scene(dur, clip_name=None, start=2.0):
    clip = Clip(clip_name or GUION["final_clip"], start, dur)
    def draw(ctx, t, D):
        paint_zoom(ctx, clip.get(t), 1.06 - 0.04 * ease(t / D))
        for i, (x, y) in enumerate(((260, 820), (820, 760), (230, 1180), (860, 1250), (540, 650))):
            sparkle(ctx, x, y, 30, clamp((t - 0.6) / 0.5) * (0.5 + 0.5 * math.sin(t * 5 + i)))
        card(ctx, "", GUION["titulo_final"], 200, (t - 0.2) / 0.5, size=62)
        scrim(ctx, 1150, 1650, 0.5)
        card(ctx, "TU TURNO", "¿Qué producto quieres que te enseñemos mañana? Escríbelo en comentarios", 1240, (t - 1.2) / 0.5, size=44)
    return draw, dur


def _scene(d):
    if d["tipo"] == "video":
        kw = {k: d[k] for k in ("size", "y", "hl") if k in d}
        return video_scene(d["clip"], d.get("inicio", 0.0), d.get("dur", 7.8), d.get("etiqueta", ""), d["texto"], **kw)
    if d["tipo"] == "quiz":
        return quiz_scene(d["fondo"], 9.2, d["pregunta"], d["opciones"], d["correcta"], d["explicacion"])
    return end_scene(6.0)

SCENES = [_scene(d) for d in GUION["escenas"]
]

starts = []
tc = 0.0
for f, d in SCENES:
    starts.append(tc)
    tc += d - XF
TOTAL = tc + XF


def render_frame(t, surf):
    ctx = cairo.Context(surf)
    act = [i for i, (f, d) in enumerate(SCENES) if starts[i] <= t < starts[i] + d] or [len(SCENES) - 1]
    for j, i in enumerate(act):
        f, d = SCENES[i]
        lt = t - starts[i]
        if j == 0:
            ctx.identity_matrix()
            f(ctx, lt, d)
        else:
            ctx.identity_matrix()
            ctx.push_group()
            f(ctx, lt, d)
            ctx.pop_group_to_source()
            ctx.identity_matrix()
            ctx.paint_with_alpha(clamp(lt / XF))
    # progress bar
    ctx.identity_matrix()
    ctx.rectangle(0, 0, W * t / TOTAL, 10)
    ctx.set_source(gold(ctx, 0, 0, W, 10))
    ctx.fill()
    surf.flush()


if __name__ == "__main__":
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    if sys.argv[1] == "stills":
        for tt in map(float, sys.argv[2:]):
            # stills need clips read from their start: emulate by stepping
            pass
        times = sorted(map(float, sys.argv[2:]))
        k = 0
        n = int(round(TOTAL * FPS))
        for fi in range(n):
            t = fi / FPS
            if k < len(times) and t >= times[k]:
                render_frame(t, surf)
                surf.write_to_png(f"/home/claude/fragancia/still_{times[k]:05.1f}.png")
                k += 1
            elif k >= len(times):
                break
            else:
                # advance clip readers cheaply
                for i, (f, d) in enumerate(SCENES):
                    pass
    else:
        n = int(round(TOTAL * FPS))
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", sys.argv[2]], stdin=subprocess.PIPE)
        for k in range(n):
            render_frame(k / FPS, surf)
            p.stdin.write(bytes(surf.get_data()))
        p.stdin.close()
        p.wait()
        print("TOTAL", TOTAL)
