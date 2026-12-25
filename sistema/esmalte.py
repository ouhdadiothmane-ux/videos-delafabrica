import cairocffi as cairo
import math, random, sys, subprocess
import render as B
from render import W, H, FPS, hexc, ease, clamp, rrect, gold, sparkle, card, centered, SERIF, SANS, ease_out_back

PINK = "#E2557F"
FLOOR_Y = 1460

def mixc(c1, c2, k):
    a, b = hexc(c1), hexc(c2)
    return tuple(x + (y - x) * k for x, y in zip(a, b))

def lighten(h, k):
    r, g, b, a = hexc(h)
    return (r + (1 - r) * k, g + (1 - g) * k, b + (1 - b) * k, 1)

def darken(h, k):
    r, g, b, a = hexc(h)
    return (r * (1 - k), g * (1 - k), b * (1 - k), 1)

# ---------- 3D studio ----------
studio = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
c = cairo.Context(studio)
g = cairo.LinearGradient(0, 0, 0, FLOOR_Y)
g.add_color_stop_rgba(0, *hexc("#F7D3DE"))
g.add_color_stop_rgba(1, *hexc("#FBE6EC"))
c.rectangle(0, 0, W, FLOOR_Y)
c.set_source(g)
c.fill()
g = cairo.LinearGradient(0, FLOOR_Y, 0, H)
g.add_color_stop_rgba(0, *hexc("#F4C4D2"))
g.add_color_stop_rgba(1, *hexc("#D88DA5"))
c.rectangle(0, FLOOR_Y, W, H - FLOOR_Y)
c.set_source(g)
c.fill()
# soft spotlight
rg = cairo.RadialGradient(W / 2, FLOOR_Y - 200, 50, W / 2, FLOOR_Y - 200, 900)
rg.add_color_stop_rgba(0, 1, 1, 1, 0.55)
rg.add_color_stop_rgba(1, 1, 1, 1, 0)
c.set_source(rg)
c.paint()
# horizon glow line
c.rectangle(0, FLOOR_Y - 2, W, 4)
c.set_source_rgba(1, 1, 1, 0.5)
c.fill()

def stage(ctx, t, D, zoom=0.05):
    ctx.set_source_surface(studio)
    ctx.paint()
    for x, y, s, ph, sp in B.SPARKS[:12]:
        yy = (y - t * sp) % FLOOR_Y
        sparkle(ctx, x, yy, s * 0.8, 0.25 + 0.25 * math.sin(t * 2 + ph))
    k = 1 + zoom * ease(t / D)
    ctx.translate(W / 2, FLOOR_Y)
    ctx.scale(k, k)
    ctx.translate(-W / 2, -FLOOR_Y)

def shadow(ctx, cx, y, w, a=0.35):
    ctx.save()
    ctx.translate(cx, y)
    ctx.scale(1, 0.18)
    rg = cairo.RadialGradient(0, 0, 5, 0, 0, w)
    rg.add_color_stop_rgba(0, 0.35, 0.08, 0.2, a)
    rg.add_color_stop_rgba(1, 0.35, 0.08, 0.2, 0)
    ctx.set_source(rg)
    ctx.arc(0, 0, w, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()

def ellipse(ctx, cx, cy, rx, ry):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(rx, ry)
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()

def cyl_grad(x0, x1, base, hi=0.6):
    g = cairo.LinearGradient(x0, 0, x1, 0)
    g.add_color_stop_rgba(0, *darken(base, 0.45))
    g.add_color_stop_rgba(0.22, *hexc(base))
    g.add_color_stop_rgba(0.32, *lighten(base, hi))
    g.add_color_stop_rgba(0.42, *hexc(base))
    g.add_color_stop_rgba(0.85, *darken(base, 0.3))
    g.add_color_stop_rgba(1, *darken(base, 0.55))
    return g

def cylinder(ctx, cx, top, w, h, base, hi=0.6, top_col=None):
    ry = w * 0.16
    ctx.move_to(cx - w / 2, top)
    ctx.line_to(cx - w / 2, top + h)
    ctx.save()
    ctx.translate(cx, top + h)
    ctx.scale(w / 2, ry)
    ctx.arc_negative(-1 * 0 + 0, 0, 1, math.pi, 0)
    ctx.restore()
    ctx.line_to(cx + w / 2, top)
    ctx.close_path()
    ctx.set_source(cyl_grad(cx - w / 2, cx + w / 2, base, hi))
    ctx.fill()
    ellipse(ctx, cx, top, w / 2, ry)
    ctx.set_source_rgba(*(top_col or lighten(base, 0.35)))
    ctx.fill()

def sphere(ctx, x, y, r, base):
    rg = cairo.RadialGradient(x - r * 0.35, y - r * 0.4, r * 0.05, x, y, r)
    rg.add_color_stop_rgba(0, 1, 1, 1, 1)
    rg.add_color_stop_rgba(0.25, *lighten(base, 0.3))
    rg.add_color_stop_rgba(0.8, *hexc(base))
    rg.add_color_stop_rgba(1, *darken(base, 0.5))
    ctx.arc(x, y, r, 0, 2 * math.pi)
    ctx.set_source(rg)
    ctx.fill()

def bottle(ctx, cx, base_y, col=PINK, level=0.85, cap_drop=0.0, cap_rot=0.0, ball=None, tilt=0.0, scale=1.0, layer=0.0, glitter=False, t=0):
    ctx.save()
    ctx.translate(cx, base_y)
    ctx.rotate(tilt)
    ctx.scale(scale, scale)
    bw, bh = 300, 320
    shadow(ctx, 0, 0, 220)
    x0, y0 = -bw / 2, -bh
    # liquid
    if level > 0:
        ctx.save()
        rrect(ctx, x0 + 14, y0 + 14, bw - 28, bh - 28, 50)
        ctx.clip()
        ly = y0 + 14 + (bh - 28) * (1 - level)
        g = cairo.LinearGradient(x0, 0, x0 + bw, 0)
        g.add_color_stop_rgba(0, *darken(col, 0.4))
        g.add_color_stop_rgba(0.35, *hexc(col))
        g.add_color_stop_rgba(0.55, *lighten(col, 0.25))
        g.add_color_stop_rgba(1, *darken(col, 0.35))
        ctx.rectangle(x0, ly, bw, bh)
        ctx.set_source(g)
        ctx.fill()
        if layer > 0:
            ctx.rectangle(x0, -60 - 50 * layer, bw, 80)
            ctx.set_source_rgba(*darken(col, 0.45)[:3], 0.8 * layer)
            ctx.fill()
            ctx.rectangle(x0, ly, bw, (-60 - 50 * layer) - ly)
            ctx.set_source_rgba(1, 1, 1, 0.35 * layer)
            ctx.fill()
        if glitter:
            rnd = random.Random(3)
            for k in range(30):
                gx, gy = rnd.uniform(x0 + 30, x0 + bw - 30), rnd.uniform(ly + 10, -30)
                sparkle(ctx, gx, gy, 6 + 4 * math.sin(t * 6 + k), 0.7)
        ctx.restore()
    if ball is not None:
        bx, by = ball
        sphere(ctx, bx, by, 24, "#C9C9D2")
    # glass
    rrect(ctx, x0, y0, bw, bh, 60)
    gg = cairo.LinearGradient(x0, 0, x0 + bw, 0)
    gg.add_color_stop_rgba(0, 1, 1, 1, 0.45)
    gg.add_color_stop_rgba(0.15, 1, 1, 1, 0.08)
    gg.add_color_stop_rgba(0.85, 1, 1, 1, 0.05)
    gg.add_color_stop_rgba(1, 1, 1, 1, 0.4)
    ctx.set_source(gg)
    ctx.fill_preserve()
    ctx.set_line_width(6)
    ctx.set_source_rgba(1, 1, 1, 0.75)
    ctx.stroke()
    rrect(ctx, x0 + 34, y0 + 40, 26, bh - 90, 13)
    ctx.set_source_rgba(1, 1, 1, 0.6)
    ctx.fill()
    rrect(ctx, x0 + bw - 58, y0 + 60, 12, bh - 140, 6)
    ctx.set_source_rgba(1, 1, 1, 0.35)
    ctx.fill()
    # neck
    cylinder(ctx, 0, y0 - 40, 120, 48, "#F4F0F2", 0.5)
    # cap (with brush)
    cap_top = y0 - 260 - cap_drop
    if cap_drop > 0:
        ctx.set_source_rgba(0.25, 0.2, 0.22, 1)
        rrect(ctx, -6, cap_top + 230, 12, 160, 6)
        ctx.fill()
        ctx.move_to(-22, cap_top + 380)
        ctx.curve_to(-22, cap_top + 430, 22, cap_top + 430, 22, cap_top + 380)
        ctx.close_path()
        ctx.set_source_rgba(*hexc(col))
        ctx.fill()
    cylinder(ctx, 0, cap_top, 130, 240, "#2B2226", 0.35)
    ctx.save()
    ctx.translate(0, cap_top)
    ctx.set_source_rgba(1, 1, 1, 0.12)
    for k in range(6):
        off = ((k * 22 + cap_rot * 60) % 130) - 65
        ctx.rectangle(off, 20, 4, 210)
    ctx.fill()
    ctx.restore()
    cylinder(ctx, 0, cap_top + 200, 140, 40, "#D4A84F", 0.7)
    ctx.restore()

# ---------- quiz ----------
def quiz(ctx, t, D, q, opts, correct, expl):
    stage(ctx, t, D, 0.02)
    ctx.identity_matrix()
    card(ctx, "PREGUNTA", q, 190, t / 0.4, size=56)
    reveal = 5.8
    for i, o in enumerate(opts):
        k = ease_out_back(clamp((t - 0.3 - i * 0.18) / 0.4))
        if k <= 0:
            continue
        y = 700 + i * 170
        x0, w, h = 150, 780, 130
        ctx.save()
        ctx.translate(W / 2, y + h / 2)
        ctx.scale(0.8 + 0.2 * k, 0.8 + 0.2 * k)
        ctx.translate(-W / 2, -(y + h / 2))
        done = t > reveal
        good = i == correct
        base = "#FFFFFF"
        if done:
            base = "#4CC38A" if good else "#E8D8DD"
        rrect(ctx, x0 + 6, y + 14, w, h, 65)
        ctx.set_source_rgba(0.4, 0.1, 0.25, 0.2)
        ctx.fill()
        rrect(ctx, x0, y, w, h, 65)
        g = cairo.LinearGradient(0, y, 0, y + h)
        g.add_color_stop_rgba(0, *lighten(base, 0.3) if base != "#FFFFFF" else (1, 1, 1, 1))
        g.add_color_stop_rgba(1, *darken(base, 0.12))
        ctx.set_source(g)
        ctx.fill()
        rrect(ctx, x0 + 30, y + 12, w - 60, 24, 12)
        ctx.set_source_rgba(1, 1, 1, 0.45)
        ctx.fill()
        sphere(ctx, x0 + 70, y + h / 2, 42, "#D65C8A" if not (done and good) else "#2E9E6A")
        ctx.select_font_face(SANS, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(44)
        ctx.set_source_rgb(1, 1, 1)
        L = "ABC"[i]
        ctx.move_to(x0 + 70 - ctx.text_extents(L)[4] / 2, y + h / 2 + 16)
        ctx.show_text(L)
        ctx.set_font_size(46)
        ctx.set_source_rgba(*(hexc("#FFFFFF") if done and good else hexc("#46202D", 0.45 if done else 1)))
        ctx.move_to(x0 + 140, y + h / 2 + 16)
        ctx.show_text(o)
        if done and good:
            ctx.set_line_width(14)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.set_source_rgb(1, 1, 1)
            ctx.move_to(x0 + w - 110, y + h / 2)
            ctx.line_to(x0 + w - 85, y + h / 2 + 25)
            ctx.line_to(x0 + w - 45, y + h / 2 - 25)
            ctx.stroke()
        ctx.restore()
    # countdown
    if 0.8 < t < reveal:
        rem = reveal - t
        n = int(math.ceil(rem))
        cx, cy = W / 2, 1330
        sphere(ctx, cx, cy, 90, "#D65C8A")
        ctx.set_line_width(14)
        ctx.set_source_rgba(1, 1, 1, 0.9)
        ctx.arc(cx, cy, 110, -math.pi / 2, -math.pi / 2 + 2 * math.pi * rem / (reveal - 0.8))
        ctx.stroke()
        ctx.select_font_face(SANS, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(100)
        s = str(max(1, n))
        ctx.set_source_rgb(1, 1, 1)
        ctx.move_to(cx - ctx.text_extents(s)[4] / 2, cy + 36)
        ctx.show_text(s)
    if t > reveal:
        card(ctx, "RESPUESTA", expl, 1230, (t - reveal) / 0.4, size=46)
        for i in range(6):
            sparkle(ctx, 200 + i * 140, 690 + 170 * correct - 20 + 30 * math.sin(i), 20, clamp((t - reveal) / 0.3) * (0.6 + 0.4 * math.sin(t * 8 + i)))

# ---------- scenes ----------
def s_hook(ctx, t, D):
    stage(ctx, t, D, 0.06)
    bob = 10 * math.sin(t * 2)
    by = 1180 + 150 * clamp((t - 0.8) / 0.6) if t < 1.4 else 1330 - abs(math.sin((t - 1.4) * 6)) * 80 * math.exp(-(t - 1.4) * 2)
    bottle(ctx, W / 2, FLOOR_Y + bob * 0, level=0.85, ball=(30, by - FLOOR_Y + 0), t=t)
    ctx.identity_matrix()
    card(ctx, "", "¿Para qué sirve la BOLITA que hay dentro de tu esmalte?", 210, t / 0.5, size=60, highlight="BOLITA")

COTTON = [(random.Random(k).uniform(-150, 150), 0.2 + k * 0.33) for k in range(10)]

def beaker(ctx, cx, base_y, w, h, level, col_a):
    shadow(ctx, cx, base_y, w * 0.8)
    top = base_y - h
    ctx.save()
    rrect(ctx, cx - w / 2, top, w, h, 30)
    ctx.clip()
    ly = base_y - h * level
    ctx.rectangle(cx - w / 2, ly, w, h)
    g = cairo.LinearGradient(cx - w / 2, 0, cx + w / 2, 0)
    g.add_color_stop_rgba(0, 0.95, 0.8, 0.85, col_a)
    g.add_color_stop_rgba(0.4, 1, 0.97, 0.98, col_a)
    g.add_color_stop_rgba(1, 0.9, 0.75, 0.8, col_a)
    ctx.set_source(g)
    ctx.fill()
    ellipse(ctx, cx, ly, w / 2, 26)
    ctx.set_source_rgba(1, 1, 1, 0.55)
    ctx.fill()
    ctx.restore()
    rrect(ctx, cx - w / 2, top, w, h, 30)
    gg = cairo.LinearGradient(cx - w / 2, 0, cx + w / 2, 0)
    gg.add_color_stop_rgba(0, 1, 1, 1, 0.5)
    gg.add_color_stop_rgba(0.2, 1, 1, 1, 0.08)
    gg.add_color_stop_rgba(1, 1, 1, 1, 0.4)
    ctx.set_source(gg)
    ctx.fill_preserve()
    ctx.set_line_width(6)
    ctx.set_source_rgba(1, 1, 1, 0.85)
    ctx.stroke()
    ellipse(ctx, cx, top, w / 2, 30)
    ctx.set_line_width(6)
    ctx.stroke()
    ctx.set_line_width(4)
    ctx.set_source_rgba(1, 1, 1, 0.6)
    for k in range(4):
        y = base_y - 80 - k * 90
        ctx.move_to(cx + w / 2 - 70, y)
        ctx.line_to(cx + w / 2 - 25, y)
        ctx.stroke()
    rrect(ctx, cx - w / 2 + 30, top + 50, 22, h - 100, 11)
    ctx.set_source_rgba(1, 1, 1, 0.55)
    ctx.fill()

def s_cotton(ctx, t, D):
    stage(ctx, t, D)
    cx = W / 2
    lvl = 0.35 + 0.35 * ease(t / D)
    for dx, t0 in COTTON:
        tt = t - t0
        if tt < 0:
            continue
        y = 640 + 1100 * tt * tt
        surf = FLOOR_Y - 520 * lvl
        sc = 1.0 if y < surf else max(0, 1 - (y - surf) / 120)
        if sc <= 0:
            continue
        y = min(y, surf + 20)
        for j, (ox, oy, r) in enumerate(((0, 0, 40), (-34, 12, 30), (34, 12, 30), (-14, -24, 28), (18, -22, 26))):
            sphere(ctx, cx + dx + ox * sc, y + oy * sc, r * sc, "#FFFFFF" if j % 2 else "#F6EEF2")
    beaker(ctx, cx, FLOOR_Y, 520, 520, lvl, 0.75)
    ctx.identity_matrix()
    card(ctx, "PASO 1", "La base es nitrocelulosa: una resina que sale del algodón o de la madera", 210, t / 0.5, size=50)

def flask(ctx, x, y, tilt, col):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(tilt)
    ctx.move_to(-30, -150)
    ctx.line_to(30, -150)
    ctx.line_to(30, -60)
    ctx.line_to(110, 90)
    ctx.curve_to(120, 120, 100, 130, 80, 130)
    ctx.line_to(-80, 130)
    ctx.curve_to(-100, 130, -120, 120, -110, 90)
    ctx.line_to(-30, -60)
    ctx.close_path()
    ctx.set_source_rgba(1, 1, 1, 0.35)
    ctx.fill_preserve()
    ctx.set_line_width(6)
    ctx.set_source_rgba(1, 1, 1, 0.85)
    ctx.stroke()
    ctx.move_to(-75, 60)
    ctx.line_to(75, 60)
    ctx.line_to(105, 100)
    ctx.curve_to(110, 120, 100, 124, 80, 124)
    ctx.line_to(-80, 124)
    ctx.curve_to(-100, 124, -110, 120, -105, 100)
    ctx.close_path()
    ctx.set_source_rgba(*hexc(col, 0.8))
    ctx.fill()
    ctx.restore()

def tank(ctx, cx, base_y, w, h, col, fill, swirl_t=None):
    shadow(ctx, cx, base_y, w * 0.75)
    cylinder(ctx, cx, base_y - h, w, h, "#B9B9C4", 0.75, top_col=hexc("#5A5A64"))
    ellipse(ctx, cx, base_y - h, w / 2 - 18, w * 0.16 - 8)
    ctx.set_source_rgba(*col)
    ctx.fill()
    if swirl_t is not None:
        ctx.save()
        ellipse(ctx, cx, base_y - h, w / 2 - 18, w * 0.16 - 8)
        ctx.clip()
        ctx.set_line_width(10)
        for k in range(4):
            ctx.set_source_rgba(1, 1, 1, 0.3)
            ctx.save()
            ctx.translate(cx, base_y - h)
            ctx.scale(1, 0.32)
            ctx.arc(0, 0, 40 + k * 45, swirl_t * 4 + k, swirl_t * 4 + k + 2)
            ctx.restore()
            ctx.stroke()
        ctx.restore()

def s_solvents(ctx, t, D):
    stage(ctx, t, D)
    cx = W / 2
    for i, (fx, col, s) in enumerate(((270, "#CFE8FF", 1), (810, "#FFF3C4", -1))):
        k = clamp((t - 0.4 - i * 0.5) / 2.2)
        tilt = s * 1.2 * math.sin(math.pi * k)
        flask(ctx, fx, 860, tilt, col)
        if 0.2 < k < 0.8:
            sx = fx + s * 120
            g = cairo.LinearGradient(sx - 10, 0, sx + 10, 0)
            g.add_color_stop_rgba(0, *hexc(col, 0.4))
            g.add_color_stop_rgba(0.5, 1, 1, 1, 0.9)
            g.add_color_stop_rgba(1, *hexc(col, 0.4))
            ctx.set_source(g)
            ctx.move_to(sx - 8, 900)
            ctx.curve_to(sx - 8, 1050, cx + s * 60, 1050, cx + s * 60 - 8, 1180)
            ctx.line_to(cx + s * 60 + 8, 1180)
            ctx.curve_to(cx + s * 60 + 8, 1050, sx + 8, 1050, sx + 8, 900)
            ctx.close_path()
            ctx.fill()
    tank(ctx, cx, FLOOR_Y, 560, 300, (0.98, 0.92, 0.95, 1), 1, swirl_t=t)
    for k in range(4):
        ph = (t * 0.5 + k / 4) % 1
        ctx.set_source_rgba(1, 1, 1, 0.4 * (1 - ph))
        ctx.arc(cx - 150 + k * 100 + 25 * math.sin(t + k), 1150 - ph * 300, 30 + ph * 30, 0, 2 * math.pi)
        ctx.fill()
    ctx.identity_matrix()
    card(ctx, "PASO 2", "Se disuelve en líquidos que se evaporan, y se añade un aceite para que no se agriete", 210, t / 0.5, size=48)

def s_pigment(ctx, t, D):
    stage(ctx, t, D)
    cx = W / 2
    k = ease((t - 0.5) / 3.0)
    col = mixc("#F7E9EE", PINK, k)
    tank(ctx, cx, FLOOR_Y, 640, 260, col, 1, swirl_t=t)
    # pigment ribbon pouring into center
    if 0.3 < t < 3.2:
        for j in range(14):
            yy = 700 + j * 40 + (t * 300) % 40
            ctx.arc(cx + 12 * math.sin(yy / 40 + t * 3), yy, 18, 0, 2 * math.pi)
            ctx.set_source_rgba(*hexc(PINK, 0.95))
            ctx.fill()
    ctx.save()
    ellipse(ctx, cx, FLOOR_Y - 260, 300, 94)
    ctx.clip()
    for a in range(6):
        ang = t * 3 + a * math.pi / 3
        ctx.set_line_width(26)
        ctx.set_source_rgba(*darken(PINK, 0.15)[:3], 0.6 * (1 - k * 0.6))
        ctx.save()
        ctx.translate(cx, FLOOR_Y - 260)
        ctx.scale(1, 0.31)
        ctx.arc(0, 0, 60 + 200 * k * (a + 1) / 6, ang, ang + 1.4)
        ctx.restore()
        ctx.stroke()
    ctx.restore()
    ctx.identity_matrix()
    card(ctx, "PASO 3", "Se añaden los pigmentos y se mezcla hasta conseguir el tono exacto", 210, t / 0.5, size=50)

GLIT = [(random.Random(k).uniform(-260, 260), random.Random(k + 50).uniform(0, 2.6), random.Random(k + 9).choice(["#FFF4C2", "#FFFFFF", "#F6C76B"])) for k in range(70)]

def s_glitter(ctx, t, D):
    stage(ctx, t, D)
    cx = W / 2
    tank(ctx, cx, FLOOR_Y, 640, 260, hexc(PINK), 1, swirl_t=t)
    for dx, t0, col in GLIT:
        tt = t - t0
        if tt < 0:
            continue
        y = 640 + 900 * tt * tt
        surf = FLOOR_Y - 260
        if y > surf:
            ang = (tt * 3 + dx) % 6.28
            rr = abs(dx) * 0.9
            gx, gy = cx + math.cos(ang) * rr, surf + math.sin(ang) * rr * 0.3
            sparkle(ctx, gx, gy, 12, 0.5 + 0.5 * math.sin(t * 9 + dx))
        else:
            sparkle(ctx, cx + dx * 0.8, y, 14, 0.95, col)
    ctx.identity_matrix()
    card(ctx, "PASO 4", "Para el brillo se añade purpurina o mica, el mismo mineral de las sombras", 210, t / 0.5, size=50)

def s_fill(ctx, t, D):
    stage(ctx, t, D, 0.03)
    # conveyor belt
    by = FLOOR_Y + 40
    rrect(ctx, 0, by - 20, W, 60, 20)
    ctx.set_source(B.steel(ctx, 0, W))
    ctx.fill()
    ctx.set_source_rgba(0.3, 0.3, 0.35, 0.5)
    for k in range(20):
        x = (k * 70 - t * 140) % (W + 70) - 35
        ctx.rectangle(x, by - 18, 6, 56)
    ctx.fill()
    nozzle_x = W / 2
    cylinder(ctx, nozzle_x, 520, 120, 300, "#B9B9C4", 0.7)
    for i in range(5):
        x = (i * 330 - t * 140 + 200) % (W + 660) - 330
        d = abs(x - nozzle_x)
        lvl = 0.85 if x < nozzle_x - 40 else (0.85 * clamp(1 - d / 120) if d < 120 else 0.0)
        if x < nozzle_x - 120:
            lvl = 0.85
        bottle(ctx, x, by - 20, level=lvl, scale=0.62, cap_drop=0, t=t) if False else None
        # bottle without cap on belt
        ctx.save()
        ctx.translate(x, by - 20)
        ctx.scale(0.62, 0.62)
        bw, bh = 300, 320
        shadow(ctx, 0, 0, 200)
        if lvl > 0:
            ctx.save()
            rrect(ctx, -bw / 2 + 14, -bh + 14, bw - 28, bh - 28, 50)
            ctx.clip()
            ctx.rectangle(-bw / 2, -bh + 14 + (bh - 28) * (1 - lvl), bw, bh)
            ctx.set_source(cyl_grad(-bw / 2, bw / 2, PINK, 0.3))
            ctx.fill()
            ctx.restore()
        rrect(ctx, -bw / 2, -bh, bw, bh, 60)
        ctx.set_source_rgba(1, 1, 1, 0.2)
        ctx.fill_preserve()
        ctx.set_line_width(7)
        ctx.set_source_rgba(1, 1, 1, 0.85)
        ctx.stroke()
        cylinder(ctx, 0, -bh - 40, 120, 48, "#F4F0F2", 0.5)
        ctx.restore()
        if d < 90:
            ctx.set_source(cyl_grad(nozzle_x - 10, nozzle_x + 10, PINK, 0.4))
            ctx.rectangle(nozzle_x - 10, 820, 20, by - 20 - 0.62 * 340 - 820)
            ctx.fill()
    ctx.identity_matrix()
    card(ctx, "PASO 5", "Una máquina llena los frascos uno a uno con la medida exacta", 210, t / 0.5, size=50)

def s_ball(ctx, t, D):
    stage(ctx, t, D, 0.08)
    cx = W / 2
    drop = clamp(t / 1.0)
    if t < 1.0:
        by = -700 + 620 * drop * drop
    else:
        tb = t - 1.0
        by = -80 - abs(math.sin(tb * 7)) * 90 * math.exp(-tb * 3)
    tilt, layer = 0.0, 1.0
    if t > 2.0:
        sh = t - 2.0
        tilt = 0.25 * math.sin(sh * 14) * math.exp(-sh * 0.6)
        layer = clamp(1 - sh / 1.8)
        by = -80 - 140 * abs(math.sin(sh * 7))
    if t < 1.0 and by < -380:
        sphere(ctx, cx, FLOOR_Y + by, 24 * 1.1, "#C9C9D2")
        bottle(ctx, cx, FLOOR_Y, level=0.85, layer=layer, t=t, cap_drop=0)
    else:
        bottle(ctx, cx, FLOOR_Y, level=0.85, ball=(20 * math.sin(t * 3), by), tilt=tilt, layer=layer, t=t)
    ctx.identity_matrix()
    card(ctx, "PASO 6", "Se añade una bolita de metal: al agitar el frasco, mezcla el color que se va al fondo", 210, t / 0.5, size=48)

def s_cap(ctx, t, D):
    stage(ctx, t, D, 0.05)
    k = ease((t - 0.3) / 1.6)
    drop = 420 * (1 - k)
    rot = t * 3 if t < 2.6 else 2.6 * 3
    bottle(ctx, W / 2, FLOOR_Y, level=0.85, cap_drop=drop, cap_rot=rot, t=t)
    if t > 2.2:
        for i, (dx, dy) in enumerate(((-240, 900), (250, 950), (-200, 1300), (230, 1350))):
            sparkle(ctx, W / 2 + dx, dy, 34, clamp((t - 2.2) / 0.5) * (0.6 + 0.4 * math.sin(t * 6 + i)))
    ctx.identity_matrix()
    card(ctx, "PASO 7", "Se coloca el tapón con su pincel y se cierra bien para que no se seque", 210, t / 0.5, size=50)

def s_nail(ctx, t, D):
    stage(ctx, t, D, 0.03)
    cx, top = W / 2, 760
    # finger 3D
    rrect(ctx, cx - 170, top, 340, 1000, 170)
    g = cairo.LinearGradient(cx - 170, 0, cx + 170, 0)
    g.add_color_stop_rgba(0, *hexc("#C98F76"))
    g.add_color_stop_rgba(0.35, *hexc("#F6D2BE"))
    g.add_color_stop_rgba(0.5, *hexc("#FBE0D0"))
    g.add_color_stop_rgba(1, *hexc("#B97E66"))
    ctx.set_source(g)
    ctx.fill()
    # nail bed
    nx, ny, nw, nh = cx - 110, top + 60, 220, 300
    rrect(ctx, nx, ny, nw, nh, 100)
    ctx.set_source_rgba(*hexc("#F3C2C6"))
    ctx.fill()
    p = ease((t - 0.4) / 2.4)
    ctx.save()
    rrect(ctx, nx, ny, nw, nh, 100)
    ctx.clip()
    ctx.rectangle(nx, ny + nh * (1 - p), nw, nh * p + 2)
    ctx.set_source(cyl_grad(nx, nx + nw, PINK, 0.5))
    ctx.fill()
    ctx.restore()
    if p >= 1:
        rrect(ctx, nx + 40, ny + 30, 34, nh - 80, 17)
        ctx.set_source_rgba(1, 1, 1, 0.55 * clamp((t - 2.9) / 0.4))
        ctx.fill()
        for i in range(4):
            sparkle(ctx, cx - 180 + i * 120, top + 30 + 60 * (i % 2), 30, clamp((t - 3.0) / 0.4) * (0.6 + 0.4 * math.sin(t * 7 + i)))
    if t < 3.0:
        bx = cx + 10 * math.sin(t * 9)
        byy = ny + nh * (1 - p) - 20
        ctx.save()
        ctx.translate(bx, byy)
        ctx.rotate(0.15)
        ctx.move_to(-26, 0)
        ctx.curve_to(-26, 50, 26, 50, 26, 0)
        ctx.close_path()
        ctx.set_source_rgba(*hexc(PINK))
        ctx.fill()
        rrect(ctx, -8, -260, 16, 260, 8)
        ctx.set_source_rgba(0.2, 0.17, 0.19, 1)
        ctx.fill()
        cylinder(ctx, 0, -560, 130, 300, "#2B2226", 0.35)
        ctx.restore()
    ctx.identity_matrix()
    card(ctx, "PASO 8", "¡Y a tus uñas! Al secar, los líquidos se evaporan y queda el color", 210, t / 0.5, size=50)

def s_end(ctx, t, D):
    stage(ctx, t, D, 0.04)
    bottle(ctx, W / 2, FLOOR_Y + 60, level=0.85, glitter=True, t=t, scale=0.9)
    ctx.identity_matrix()
    a = clamp((t - 0.3) / 0.6)
    ctx.save()
    ctx.push_group()
    centered(ctx, "¿Acertaste las 3?", 300, 70, hexc("#9E2F5C"), SERIF, cairo.FONT_SLANT_ITALIC)
    centered(ctx, "Cuéntamelo en comentarios", 380, 44, hexc("#46202D"))
    centered(ctx, "¿Qué producto quieres", 500, 60, hexc("#9E2F5C"), SERIF, cairo.FONT_SLANT_ITALIC)
    centered(ctx, "ver mañana?", 575, 60, hexc("#9E2F5C"), SERIF, cairo.FONT_SLANT_ITALIC)
    centered(ctx, "A S Í   S E   H A C E", 1800, 40, (1, 1, 1, 0.95))
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(a)
    ctx.restore()

def q1(ctx, t, D):
    quiz(ctx, t, D, "¿De qué está hecha la base del esmalte?", ["Plástico", "Algodón o madera", "Cera de abeja"], 1,
         "La nitrocelulosa se fabrica con la celulosa del algodón o de la madera")

def q2(ctx, t, D):
    quiz(ctx, t, D, "¿Por qué se seca el esmalte en tus uñas?", ["Por el aire frío", "Se evaporan los líquidos", "Por la luz del sol"], 1,
         "Los disolventes se evaporan y solo queda la capa de color")

def q3(ctx, t, D):
    quiz(ctx, t, D, "¿Y para qué sirve la bolita de metal?", ["Es decoración", "Para mezclar el color", "Para que pese más"], 1,
         "Al agitar el frasco, la bolita mezcla el pigmento que se queda en el fondo")

SCENES = [(s_hook, 3.8), (q1, 8.0), (s_cotton, 4.2), (s_solvents, 4.2), (q2, 8.0), (s_pigment, 4.0), (s_glitter, 4.0),
          (s_fill, 4.0), (q3, 8.0), (s_ball, 4.2), (s_cap, 3.8), (s_nail, 4.0), (s_end, 4.4)]
XF = 0.4
starts, tc = [], 0.0
for i, (_, d) in enumerate(SCENES):
    starts.append(tc)
    tc += d - (XF if i < len(SCENES) - 1 else 0)
TOTAL = tc

def render_frame(t, surf, tmp):
    ctx = cairo.Context(surf)
    active = [i for i, (f, d) in enumerate(SCENES) if starts[i] <= t < starts[i] + d] or [len(SCENES) - 1]
    i = active[0]
    SCENES[i][0](ctx, t - starts[i], SCENES[i][1])
    if len(active) > 1:
        j = active[1]
        SCENES[j][0](cairo.Context(tmp), t - starts[j], SCENES[j][1])
        ctx.identity_matrix()
        ctx.set_source_surface(tmp)
        ctx.paint_with_alpha(ease((t - starts[j]) / XF))

if __name__ == "__main__":
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    tmp = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    if sys.argv[1] == "stills":
        for t in map(float, sys.argv[2:]):
            render_frame(t, surf, tmp)
            surf.write_to_png(f"es_{t}.png")
    else:
        n = int(round(TOTAL * FPS))
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", sys.argv[2]], stdin=subprocess.PIPE)
        for k in range(n):
            render_frame(k / FPS, surf, tmp)
            p.stdin.write(bytes(surf.get_data()))
        p.stdin.close()
        sys.exit(p.wait())
