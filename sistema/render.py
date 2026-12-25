import cairocffi as cairo
import math, random, sys, subprocess

W, H, FPS = 1080, 1920, 30
SANS = "DejaVu Sans"
SERIF = "DejaVu Serif"

# ---------- helpers ----------
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))

def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)

def ease_out_back(x):
    x = clamp(x)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def hexc(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)

def rrect(ctx, x, y, w, h, r):
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()

def gold(ctx, x0, y0, x1, y1):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    g.add_color_stop_rgba(0, *hexc("#F7E2A8"))
    g.add_color_stop_rgba(0.45, *hexc("#D4A84F"))
    g.add_color_stop_rgba(1, *hexc("#9E7426"))
    return g

def red_grad(x0, x1):
    g = cairo.LinearGradient(x0, 0, x1, 0)
    g.add_color_stop_rgba(0, *hexc("#9E1238"))
    g.add_color_stop_rgba(0.35, *hexc("#E0245E"))
    g.add_color_stop_rgba(0.55, *hexc("#F04A7A"))
    g.add_color_stop_rgba(1, *hexc("#8A0F30"))
    return g

# ---------- background (drawn once) ----------
bg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
c = cairo.Context(bg)
g = cairo.RadialGradient(W / 2, H * 0.42, 50, W / 2, H * 0.42, H * 0.8)
g.add_color_stop_rgba(0, *hexc("#FCE8EE"))
g.add_color_stop_rgba(0.55, *hexc("#F3BFCD"))
g.add_color_stop_rgba(1, *hexc("#D98AA2"))
c.set_source(g)
c.paint()

random.seed(4)
SPARKS = [(random.uniform(60, W - 60), random.uniform(0, H), random.uniform(10, 24), random.uniform(0, 6.28), random.uniform(18, 40)) for _ in range(22)]

def background(ctx, t):
    ctx.set_source_surface(bg)
    ctx.paint()
    for x, y, s, ph, sp in SPARKS:
        yy = (y - t * sp) % H
        a = 0.35 + 0.35 * math.sin(t * 2.2 + ph)
        sparkle(ctx, x, yy, s * (0.8 + 0.2 * math.sin(t * 3 + ph)), a)

def sparkle(ctx, x, y, s, a=1.0, col="#FFF8E1"):
    ctx.save()
    ctx.translate(x, y)
    ctx.set_source_rgba(*hexc(col, a))
    ctx.move_to(0, -s)
    ctx.curve_to(s * 0.15, -s * 0.15, s * 0.15, -s * 0.15, s, 0)
    ctx.curve_to(s * 0.15, s * 0.15, s * 0.15, s * 0.15, 0, s)
    ctx.curve_to(-s * 0.15, s * 0.15, -s * 0.15, s * 0.15, -s, 0)
    ctx.curve_to(-s * 0.15, -s * 0.15, -s * 0.15, -s * 0.15, 0, -s)
    ctx.fill()
    ctx.restore()

# ---------- text ----------
def wrap(ctx, text, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if ctx.text_extents(t)[4] <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines

def card(ctx, label, text, y, appear, size=56, highlight=None):
    if appear <= 0:
        return
    k = ease_out_back(appear)
    a = clamp(appear * 2)
    ctx.save()
    ctx.select_font_face(SANS, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    lines = wrap(ctx, text, 860)
    lh = size * 1.3
    pad = 46
    top = 66 if label else 0
    bw = max(ctx.text_extents(l)[4] for l in lines) + pad * 2
    bh = len(lines) * lh + pad * 2 + top - 8
    cx, cy = W / 2, y + bh / 2
    ctx.translate(cx, cy)
    ctx.scale(0.85 + 0.15 * k, 0.85 + 0.15 * k)
    ctx.translate(-cx, -cy)
    x0 = (W - bw) / 2
    ctx.push_group()
    rrect(ctx, x0 + 6, y + 14, bw, bh, 40)
    ctx.set_source_rgba(0.35, 0.08, 0.2, 0.22)
    ctx.fill()
    rrect(ctx, x0, y, bw, bh, 40)
    ctx.set_source_rgba(1, 0.96, 0.97, 0.95)
    ctx.fill_preserve()
    ctx.set_line_width(5)
    ctx.set_source(gold(ctx, x0, y, x0 + bw, y + bh))
    ctx.stroke()
    ty = y + pad
    if label:
        ctx.set_font_size(36)
        lw = ctx.text_extents(label)[4]
        rrect(ctx, (W - lw) / 2 - 24, ty - 6, lw + 48, 54, 27)
        ctx.set_source_rgba(*hexc("#D65C8A"))
        ctx.fill()
        ctx.set_source_rgb(1, 1, 1)
        ctx.move_to((W - lw) / 2, ty + 34)
        ctx.show_text(label)
        ty += top
        ctx.set_font_size(size)
    for l in lines:
        lw = ctx.text_extents(l)[4]
        if highlight and highlight in l:
            ctx.set_source_rgba(*hexc("#C2336E"))
        else:
            ctx.set_source_rgba(*hexc("#46202D"))
        ctx.move_to((W - lw) / 2, ty + size * 0.95)
        ctx.show_text(l)
        ty += lh
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(a)
    ctx.restore()

def centered(ctx, text, y, size, rgba, face=SANS, slant=cairo.FONT_SLANT_NORMAL):
    ctx.select_font_face(face, slant, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    w = ctx.text_extents(text)[4]
    ctx.set_source_rgba(*rgba)
    ctx.move_to((W - w) / 2, y)
    ctx.show_text(text)

# ---------- objects ----------
def bullet(ctx, cx, top, w, h, gloss=0.0):
    """Red lipstick bullet: slanted tip at top, body down to top+h."""
    x0, x1 = cx - w / 2, cx + w / 2
    ctx.move_to(x0, top + h)
    ctx.line_to(x0, top + w * 0.55)
    ctx.curve_to(x0, top + w * 0.25, cx - w * 0.1, top, x1 - w * 0.12, top)
    ctx.curve_to(x1, top, x1, top + w * 0.1, x1, top + w * 0.2)
    ctx.line_to(x1, top + h)
    ctx.close_path()
    ctx.set_source(red_grad(x0, x1))
    ctx.fill()
    # gloss highlight
    ctx.set_source_rgba(1, 1, 1, 0.18 + 0.45 * gloss)
    rrect(ctx, x0 + w * 0.18, top + w * 0.45, w * 0.12, h - w * 0.6, w * 0.06)
    ctx.fill()

def lipstick(ctx, cx, base, extend, scale=1.0, gloss=0.0):
    tw, th = 200 * scale, 330 * scale
    sw = 160 * scale
    bw = 130 * scale
    # bullet (behind sleeve)
    bh = 260 * scale
    top = base - th - 60 * scale - 200 * scale * extend
    bullet(ctx, cx, top, bw, bh + 200 * scale * extend - 40 * scale, gloss)
    # inner sleeve
    sy = base - th - 70 * scale
    rrect(ctx, cx - sw / 2, sy, sw, 90 * scale, 8 * scale)
    ctx.set_source(gold(ctx, cx - sw / 2, sy, cx + sw / 2, sy + 90 * scale))
    ctx.fill()
    # outer tube
    rrect(ctx, cx - tw / 2, base - th, tw, th, 18 * scale)
    ctx.set_source(gold(ctx, cx - tw / 2, base - th, cx + tw / 2, base))
    ctx.fill()
    ctx.set_source_rgba(1, 0.97, 0.85, 0.55)
    rrect(ctx, cx - tw / 2 + 24 * scale, base - th + 20 * scale, 22 * scale, th - 40 * scale, 11 * scale)
    ctx.fill()
    ctx.set_source_rgba(0.5, 0.33, 0.1, 0.5)
    ctx.rectangle(cx - tw / 2, base - th + 70 * scale, tw, 5 * scale)
    ctx.fill()

def flame(ctx, x, y, s, t, a=1.0):
    f = 1 + 0.08 * math.sin(t * 31) + 0.05 * math.sin(t * 17)
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s * f)
    for col, k in (("#FF7A1A", 1.0), ("#FFC23D", 0.68), ("#FFF4C2", 0.38)):
        ctx.move_to(0, -120 * k)
        ctx.curve_to(40 * k, -60 * k, 55 * k, -10 * k, 45 * k, 20 * k)
        ctx.curve_to(35 * k, 55 * k, -35 * k, 55 * k, -45 * k, 20 * k)
        ctx.curve_to(-55 * k, -10 * k, -40 * k, -60 * k, 0, -120 * k)
        ctx.set_source_rgba(*hexc(col, 0.92 * a))
        ctx.fill()
    ctx.restore()
    gl = cairo.RadialGradient(x, y - 30 * s, 5, x, y - 30 * s, 220 * s)
    gl.add_color_stop_rgba(0, 1, 0.75, 0.3, 0.35 * a)
    gl.add_color_stop_rgba(1, 1, 0.75, 0.3, 0)
    ctx.set_source(gl)
    ctx.paint()

def steel(ctx, x0, x1):
    g = cairo.LinearGradient(x0, 0, x1, 0)
    g.add_color_stop_rgba(0, *hexc("#8C8C96"))
    g.add_color_stop_rgba(0.4, *hexc("#F2F2F6"))
    g.add_color_stop_rgba(1, *hexc("#6E6E78"))
    return g

# ---------- scenes ----------
def s_hook(ctx, t, D):
    background(ctx, t)
    lipstick(ctx, W / 2, 1560, 1.0, 1.25)
    if t > 0.5:
        flame(ctx, W / 2 + 10, 860, 1.25 * ease((t - 0.5) / 0.4), t)
    card(ctx, "", "Tu pintalabios pasa por el FUEGO antes de llegar a ti", 210, t / 0.5, size=62, highlight="FUEGO")

def s_rollers(ctx, t, D):
    background(ctx, t)
    cy, r = 1120, 150
    xs = (W / 2 - r - 4, W / 2 + r + 4)
    # paste falling in from top
    ctx.set_source_rgba(*hexc("#D41F55"))
    blob_y = 760 + 60 * math.sin(t * 2)
    ctx.arc(W / 2, blob_y, 70, 0, 2 * math.pi)
    ctx.fill()
    ctx.rectangle(W / 2 - 40, blob_y, 80, cy - blob_y)
    ctx.fill()
    for i, x in enumerate(xs):
        ctx.arc(x, cy, r, 0, 2 * math.pi)
        ctx.set_source(steel(ctx, x - r, x + r))
        ctx.fill()
        ang = t * 3.2 * (1 if i == 0 else -1)
        ctx.set_line_width(6)
        ctx.set_source_rgba(0.35, 0.35, 0.42, 0.55)
        for k in range(8):
            a = ang + k * math.pi / 4
            ctx.move_to(x + math.cos(a) * r * 0.35, cy + math.sin(a) * r * 0.35)
            ctx.line_to(x + math.cos(a) * r * 0.92, cy + math.sin(a) * r * 0.92)
            ctx.stroke()
        ctx.arc(x, cy, 30, 0, 2 * math.pi)
        ctx.set_source(gold(ctx, x - 30, cy - 30, x + 30, cy + 30))
        ctx.fill()
    # smooth ribbon coming out below
    L = 120 + 380 * ease(t / D)
    g = cairo.LinearGradient(W / 2 - 50, 0, W / 2 + 50, 0)
    g.add_color_stop_rgba(0, *hexc("#B0143F"))
    g.add_color_stop_rgba(0.5, *hexc("#F2557F"))
    g.add_color_stop_rgba(1, *hexc("#B0143F"))
    ctx.set_source(g)
    ctx.move_to(W / 2 - 45, cy + 20)
    ctx.curve_to(W / 2 - 50, cy + L * 0.5, W / 2 - 20 + 30 * math.sin(t * 3), cy + L * 0.8, W / 2 - 30, cy + L)
    ctx.line_to(W / 2 + 30, cy + L)
    ctx.curve_to(W / 2 + 20 + 30 * math.sin(t * 3), cy + L * 0.8, W / 2 + 50, cy + L * 0.5, W / 2 + 45, cy + 20)
    ctx.close_path()
    ctx.fill()
    card(ctx, "PASO 2", "El color se muele entre rodillos hasta quedar finísimo", 210, t / 0.5)

def s_molds(ctx, t, D):
    background(ctx, t)
    n, mw, gap = 4, 150, 40
    total = n * mw + (n - 1) * gap
    x0 = (W - total) / 2
    my, mh = 1260, 360
    prog = clamp((t - 0.4) / (D - 0.9)) * n
    cur = min(int(prog), n - 1)
    # pot pours over current mold
    px = x0 + cur * (mw + gap) + mw / 2 + (prog - cur - 0.5) * 30
    py = 820
    pouring = prog < n
    # stream
    if pouring and t > 0.3:
        ctx.set_source(red_grad(px - 18, px + 18))
        ctx.rectangle(px - 16 + 4 * math.sin(t * 20), py + 40, 32, my + mh - 60 - (py + 40))
        ctx.fill()
    # pot
    ctx.save()
    ctx.translate(px - 120, py - 40)
    ctx.rotate(0.55)
    rrect(ctx, -170, -110, 260, 190, 30)
    g = cairo.LinearGradient(-170, 0, 90, 0)
    g.add_color_stop_rgba(0, *hexc("#B5652E"))
    g.add_color_stop_rgba(0.5, *hexc("#F0A56A"))
    g.add_color_stop_rgba(1, *hexc("#8A4320"))
    ctx.set_source(g)
    ctx.fill()
    ctx.set_source_rgba(*hexc("#D41F55"))
    rrect(ctx, -160, -110, 240, 34, 14)
    ctx.fill()
    ctx.restore()
    # molds
    for i in range(n):
        x = x0 + i * (mw + gap)
        rrect(ctx, x, my, mw, mh, 22)
        ctx.set_source(gold(ctx, x, my, x + mw, my + mh))
        ctx.fill()
        cav_x, cav_y, cav_w, cav_h = x + 35, my + 30, mw - 70, mh - 60
        rrect(ctx, cav_x, cav_y, cav_w, cav_h, 30)
        ctx.set_source_rgba(0.42, 0.28, 0.1, 1)
        ctx.fill()
        fill = clamp(prog - i)
        if fill > 0:
            ctx.save()
            rrect(ctx, cav_x, cav_y, cav_w, cav_h, 30)
            ctx.clip()
            ctx.set_source(red_grad(cav_x, cav_x + cav_w))
            ctx.rectangle(cav_x, cav_y + cav_h * (1 - fill), cav_w, cav_h * fill + 2)
            ctx.fill()
            ctx.restore()
            if fill >= 1:
                sparkle(ctx, x + mw - 30, my + 40, 22, clamp((prog - i - 1) * 2))
    card(ctx, "PASO 3", "Se funde todo con calor y se vierte en moldes", 210, t / 0.5)

def s_flame(ctx, t, D):
    background(ctx, t)
    cx, top, bw, bh = W / 2, 760, 230, 760
    sweep = clamp((t - 0.5) / 1.6)
    fx = cx - 320 + 640 * ease(sweep)
    gloss = ease((sweep - 0.3) / 0.7)
    bullet(ctx, cx, top, bw, bh, gloss)
    if 0 < sweep < 1:
        flame(ctx, fx, 1000, 1.0, t)
    if gloss > 0.5:
        k = clamp((t - 2.2) / 0.6)
        for i, (dx, dy, s) in enumerate(((-150, 820, 40), (160, 900, 32), (-90, 1300, 28), (140, 1420, 44))):
            sparkle(ctx, cx + dx, dy, s * (0.6 + 0.4 * math.sin(t * 6 + i)), k)
    card(ctx, "PASO 5", "Un toque rápido de fuego le da ese brillo perfecto", 210, t / 0.5)

def s_end(ctx, t, D):
    background(ctx, t)
    ext = ease((t - 0.2) / 1.4)
    lipstick(ctx, W / 2, 1620, ext, 1.05, gloss=1.0)
    for i, (dx, dy) in enumerate(((-230, 1000), (230, 1080), (-180, 1400), (210, 1460))):
        sparkle(ctx, W / 2 + dx, dy, 30 + 10 * math.sin(t * 5 + i), clamp((t - 1.2) / 0.5))
    a = clamp((t - 0.3) / 0.6)
    ctx.save()
    ctx.push_group()
    centered(ctx, "¿Qué producto", 430, 80, hexc("#9E2F5C"), SERIF, cairo.FONT_SLANT_ITALIC)
    centered(ctx, "quieres ver mañana?", 530, 80, hexc("#9E2F5C"), SERIF, cairo.FONT_SLANT_ITALIC)
    centered(ctx, "Déjalo en comentarios", 630, 44, hexc("#46202D"))
    centered(ctx, "A S Í   S E   H A C E", 1760, 40, (1, 1, 1, 0.95))
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(a)
    ctx.restore()

def tube(ctx, cx, base, scale=1.0):
    tw, th, sw = 200 * scale, 330 * scale, 160 * scale
    sy = base - th - 70 * scale
    rrect(ctx, cx - sw / 2, sy, sw, 90 * scale, 8 * scale)
    ctx.set_source(gold(ctx, cx - sw / 2, sy, cx + sw / 2, sy + 90 * scale))
    ctx.fill()
    rrect(ctx, cx - tw / 2, base - th, tw, th, 18 * scale)
    ctx.set_source(gold(ctx, cx - tw / 2, base - th, cx + tw / 2, base))
    ctx.fill()
    ctx.set_source_rgba(1, 0.97, 0.85, 0.55)
    rrect(ctx, cx - tw / 2 + 24 * scale, base - th + 20 * scale, 22 * scale, th - 40 * scale, 11 * scale)
    ctx.fill()

def pot(ctx, cx, cy, level, color):
    w, h = 520, 380
    # body
    ctx.move_to(cx - w / 2, cy)
    ctx.curve_to(cx - w / 2, cy + h, cx + w / 2, cy + h, cx + w / 2, cy)
    ctx.close_path()
    g = cairo.LinearGradient(cx - w / 2, 0, cx + w / 2, 0)
    g.add_color_stop_rgba(0, *hexc("#9A5224"))
    g.add_color_stop_rgba(0.45, *hexc("#F2A86C"))
    g.add_color_stop_rgba(1, *hexc("#7E3C18"))
    ctx.set_source(g)
    ctx.fill()
    # rim / liquid surface
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(1, 0.22)
    ctx.arc(0, 0, w / 2, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(*hexc("#5E2A10"))
    ctx.fill()
    ctx.save()
    ctx.translate(cx, cy + 4)
    ctx.scale(1, 0.2)
    ctx.arc(0, 0, (w / 2 - 22) * (0.6 + 0.4 * level), 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(*color)
    ctx.fill()

def mix(c1, c2, k):
    return tuple(a + (b - a) * k for a, b in zip(c1, c2))

random.seed(7)
DROPS = [(random.choice("wor"), random.uniform(-170, 170), random.uniform(0.3, 3.4)) for _ in range(42)]

def s_ingredients(ctx, t, D):
    background(ctx, t)
    cx, cy = W / 2, 1300
    red_k = ease((t - 1.2) / 2.5)
    col = mix(hexc("#F3E3C2"), hexc("#D41F55"), red_k)
    for kind, dx, t0 in DROPS:
        y = 700 + (t - t0) * 700
        if t < t0 or y > cy:
            continue
        x = cx + dx
        if kind == "w":
            ctx.arc(x, y, 32, 0, 2 * math.pi)
            ctx.set_source_rgba(*hexc("#FFF4DC"))
            ctx.fill()
            ctx.arc(x - 6, y - 6, 7, 0, 2 * math.pi)
            ctx.set_source_rgba(1, 1, 1, 0.7)
            ctx.fill()
        elif kind == "o":
            ctx.move_to(x, y - 34)
            ctx.curve_to(x + 22, y - 4, x + 18, y + 18, x, y + 18)
            ctx.curve_to(x - 18, y + 18, x - 22, y - 4, x, y - 34)
            ctx.set_source_rgba(*hexc("#F2C14E"))
            ctx.fill()
        else:
            for k in range(7):
                ctx.arc(x + 20 * math.sin(k * 2.1), y + 14 * math.cos(k * 1.7), 10, 0, 2 * math.pi)
                ctx.set_source_rgba(*hexc("#C8174A", 0.9))
                ctx.fill()
    pot(ctx, cx, cy, ease(t / D), col)
    # steam
    for k in range(3):
        ph = (t * 0.6 + k / 3) % 1
        ctx.set_source_rgba(1, 1, 1, 0.35 * (1 - ph))
        ctx.arc(cx - 120 + k * 120 + 20 * math.sin(t * 2 + k), cy - 60 - ph * 260, 36 + ph * 30, 0, 2 * math.pi)
        ctx.fill()
    card(ctx, "PASO 1", "Se mezclan ceras, aceites y pigmentos de color", 210, t / 0.5)

def s_demold(ctx, t, D):
    background(ctx, t)
    n, mw, gap = 4, 150, 40
    total = n * mw + (n - 1) * gap
    x0 = (W - total) / 2
    my, mh = 1260, 360
    for i in range(n):
        x = x0 + i * (mw + gap)
        rrect(ctx, x, my, mw, mh, 22)
        ctx.set_source(gold(ctx, x, my, x + mw, my + mh))
        ctx.fill()
        rrect(ctx, x + 35, my + 30, mw - 70, mh - 60, 30)
        ctx.set_source_rgba(0.42, 0.28, 0.1, 1)
        ctx.fill()
    for i in range(n):
        x = x0 + i * (mw + gap)
        rise = ease((t - 0.8 - i * 0.25) / 1.3)
        top = my + 30 - rise * 420
        ctx.save()
        ctx.rectangle(0, 0, W, my + mh - 30)
        ctx.clip()
        bullet(ctx, x + mw / 2, top, mw - 70, mh - 60, 0.2)
        ctx.restore()
        # cold frost sparkles
        if t < 1.2:
            sparkle(ctx, x + mw / 2 + 30 * math.sin(t * 9 + i), my + 60 + 40 * i % 120, 18, 0.9 * (1 - t / 1.2), "#DFF3FF")
    card(ctx, "PASO 4", "Se enfría y se saca del molde con su forma perfecta", 210, t / 0.5)

def s_tube(ctx, t, D):
    background(ctx, t)
    cx, base, sc = W / 2, 1620, 1.25
    down = ease((t - 0.4) / 1.6)
    top = 640 + down * 350
    bw = 130 * sc
    ctx.save()
    ctx.rectangle(0, 0, W, base - 330 * sc - 70 * sc + 10)
    ctx.clip()
    bullet(ctx, cx, top, bw, 900, 1.0)
    ctx.restore()
    tube(ctx, cx, base, sc)
    if down >= 1:
        k = clamp((t - 2.1) / 0.5)
        for i, (dx, dy) in enumerate(((-210, 900), (220, 980), (-170, 1250), (200, 1330))):
            sparkle(ctx, cx + dx, dy, 34 + 10 * math.sin(t * 6 + i), k)
    card(ctx, "PASO 6", "Se coloca en su tubo dorado... ¡y listo para ti!", 210, t / 0.5)

SCENES = [(s_hook, 3.6), (s_ingredients, 4.8), (s_rollers, 4.6), (s_molds, 5.0), (s_demold, 4.2), (s_flame, 4.2), (s_tube, 4.0), (s_end, 4.4)]
XF = 0.4
starts, tcur = [], 0.0
for i, (_, d) in enumerate(SCENES):
    starts.append(tcur)
    tcur += d - (XF if i < len(SCENES) - 1 else 0)
TOTAL = tcur

def render_frame(t, surf, tmp):
    ctx = cairo.Context(surf)
    active = [i for i, (f, d) in enumerate(SCENES) if starts[i] <= t < starts[i] + d]
    if not active:
        active = [len(SCENES) - 1]
    i = active[0]
    f, d = SCENES[i]
    f(ctx, t - starts[i], d)
    if len(active) > 1:
        j = active[1]
        tctx = cairo.Context(tmp)
        SCENES[j][0](tctx, t - starts[j], SCENES[j][1])
        ctx.set_source_surface(tmp)
        ctx.paint_with_alpha(ease((t - starts[j]) / XF))

if __name__ == "__main__":
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    tmp = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    if sys.argv[1] == "stills":
        for t in map(float, sys.argv[2:]):
            render_frame(t, surf, tmp)
            surf.write_to_png(f"still_{t}.png")
    else:
        out = sys.argv[2]
        n = int(round(TOTAL * FPS))
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-shortest",
                              "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", out],
                             stdin=subprocess.PIPE)
        for k in range(n):
            render_frame(k / FPS, surf, tmp)
            p.stdin.write(bytes(surf.get_data()))
        p.stdin.close()
        sys.exit(p.wait())
