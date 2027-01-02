"""MD's GtaVI Shorts renderer: spec.json + timings.json -> silent 1080x1920 30fps mp4.

usage:
  python3 -I render.py spec.json timings.json out.mp4
  python3 -I render.py spec.json timings.json still --stills 1.5 6 12   (PNG previews)

All art is original vector drawing (no game footage, no Rockstar logos/characters).
See SPEC.md for the spec format.
"""
import json, math, random, subprocess, sys
import cairocffi as cairo

W, H, FPS = 1080, 1920, 30
spec = json.load(open(sys.argv[1]))
tim = json.load(open(sys.argv[2]))
OUT = sys.argv[3]
STILLS = [float(x) for x in sys.argv[5:]] if len(sys.argv) > 4 and sys.argv[4] == "--stills" else None
LINES, DUR, SCENES = tim["lines"], tim["duration"], spec["scenes"]
assert len(LINES) == len(SCENES), "timings and scenes differ in length"

NAVY = (0.027, 0.07, 0.13); DEEP = (0.01, 0.03, 0.06)
TEAL = (0.10, 0.83, 0.77); PINK = (1.0, 0.31, 0.60); ORANGE = (1.0, 0.70, 0.28)
BONE = (0.93, 0.88, 0.78); WHITE = (1, 1, 1); INK = (0.02, 0.05, 0.08); PANEL = (0.02, 0.09, 0.14)
COLORS = {"teal": TEAL, "pink": PINK, "orange": ORANGE, "white": WHITE}
FONT, FONT2 = "Inter Black", "Inter ExtraBold"
THEME = spec.get("theme", "ocean")
HL = {w.lower() for w in spec.get("highlight", [])}

def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def back(x):
    x = max(0.0, min(1.0, x)); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def col(name, default=WHITE):
    return COLORS.get(name, default) if isinstance(name, str) else default

def text(cr, s, x, y, size, color=WHITE, font=FONT, anchor="c", stroke=10, alpha=1.0, maxw=None):
    cr.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    cr.set_font_size(size)
    xb, yb, tw, th, xa, ya = cr.text_extents(s)
    if maxw and tw > maxw:
        return text(cr, s, x, y, size * maxw / tw, color, font, anchor, stroke, alpha)
    px = x - tw / 2 - xb if anchor == "c" else x - xb if anchor == "l" else x - tw - xb
    cr.new_path(); cr.move_to(px, y); cr.text_path(s)
    if stroke:
        cr.set_source_rgba(0, 0, 0, 0.85 * alpha); cr.set_line_width(stroke); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke_preserve()
    cr.set_source_rgba(*color, alpha); cr.fill()
    return tw

def rrect(cr, x, y, w, h, r):
    cr.new_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0); cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi); cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2); cr.close_path()

def pill_text(cr, s, cx, cy, size, bg, fg=WHITE, k=1.0, rot=0.0):
    if k <= 0: return
    cr.save(); cr.translate(cx, cy); cr.rotate(rot); cr.scale(k, k)
    cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
    tw = min(cr.text_extents(s)[2], W - 200); h = size * 1.9; w = tw + size * 1.6
    rrect(cr, -w / 2, -h / 2, w, h, h / 2); cr.set_source_rgb(*bg); cr.fill()
    text(cr, s, 0, size * 0.36, size, fg, FONT, stroke=0, maxw=W - 200)
    cr.restore()

random.seed(7)
BUBBLES = [(random.uniform(0, W), random.uniform(0, H), random.uniform(3, 11), random.uniform(40, 120)) for _ in range(60)]
DUST = [(random.uniform(0, W), random.uniform(0, H), random.uniform(1, 2.5)) for _ in range(110)]
BUILDINGS = []
x = -20
while x < W + 40:
    w = random.uniform(60, 150); BUILDINGS.append((x, w, random.uniform(250, 760), random.random())); x += w + random.uniform(4, 16)
PALMS = [(120, 1.0), (930, 1.15), (300, 0.7), (780, 0.75)]

# ---------------- themes ----------------
def bg_ocean(cr, t, dark):
    g = cairo.LinearGradient(0, 0, 0, H)
    top = tuple(a * (1 - dark) + b * dark for a, b in zip((0.04, 0.22, 0.32), (0.02, 0.05, 0.08)))
    g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(0.55, *NAVY); g.add_color_stop_rgb(1, *DEEP)
    cr.set_source(g); cr.paint()
    for i in range(6):
        sw = math.sin(t * 0.4 + i * 1.3) * 60; x = 120 + i * 170 + sw
        rg = cairo.LinearGradient(0, 0, 0, H * 0.8)
        rg.add_color_stop_rgba(0, 0.6, 0.95, 1, 0.10 * (1 - dark)); rg.add_color_stop_rgba(1, 0.6, 0.95, 1, 0)
        cr.new_path(); cr.move_to(x - 30, 0); cr.line_to(x + 40, 0); cr.line_to(x + 230 + sw, H * 0.8); cr.line_to(x + 90 + sw, H * 0.8); cr.close_path()
        cr.set_source(rg); cr.fill()
    for (x, y, r) in DUST:
        cr.new_path(); cr.arc(x + math.sin(t + y) * 6, (y - t * 12) % H, r, 0, 2 * math.pi); cr.set_source_rgba(0.7, 0.95, 1, 0.25); cr.fill()
    for i, (x, y, r, sp) in enumerate(BUBBLES):
        cr.new_path(); cr.arc(x + math.sin(t * 2 + i) * 8, (y - t * sp) % (H + 40), r, 0, 2 * math.pi)
        cr.set_source_rgba(0.8, 0.97, 1, 0.45); cr.set_line_width(2); cr.stroke()

def bg_city(cr, t, dark):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.05, 0.03, 0.12); g.add_color_stop_rgb(0.6, 0.12, 0.05, 0.20); g.add_color_stop_rgb(1, 0.03, 0.02, 0.06)
    cr.set_source(g); cr.paint()
    cr.set_line_width(2)
    for i in range(0, H, 80):  # faint grid
        cr.new_path(); cr.move_to(0, i); cr.line_to(W, i); cr.set_source_rgba(*TEAL, 0.05); cr.stroke()
    for i in range(0, W, 80):
        cr.new_path(); cr.move_to(i, 0); cr.line_to(i, H); cr.set_source_rgba(*TEAL, 0.05); cr.stroke()
    base = H - 260
    for (x, w, h, r) in BUILDINGS:
        cr.rectangle(x, base - h, w, h + 260); cr.set_source_rgb(0.04, 0.03, 0.09); cr.fill()
        cr.new_path(); cr.move_to(x, base - h); cr.line_to(x + w, base - h); cr.set_source_rgba(*(PINK if r > 0.5 else TEAL), 0.8); cr.set_line_width(3); cr.stroke()
        for wy in range(int(base - h + 30), int(base), 46):
            for wx in range(int(x + 14), int(x + w - 14), 30):
                if (wx * 7 + wy * 13) % 5 == 0 and (math.sin(t * 0.7 + wx + wy) > -0.6):
                    cr.rectangle(wx, wy, 12, 18); cr.set_source_rgba(1, 0.85, 0.5, 0.55); cr.fill()
    if dark:
        cr.set_source_rgba(0, 0, 0, 0.5 * dark); cr.paint()

def palm(cr, x, s, t):
    cr.save(); cr.translate(x, H - 200); cr.scale(s, s)
    cr.new_path(); cr.move_to(-10, 0); cr.curve_to(-30, -200, 20, -420, 40, -600); cr.line_to(56, -598); cr.curve_to(40, -420, 10, -200, 14, 0); cr.close_path()
    cr.set_source_rgb(0.06, 0.02, 0.08); cr.fill()
    for k in range(7):
        a = -math.pi / 2 + (k - 3) * 0.55 + math.sin(t * 1.2 + k) * 0.04
        cr.new_path(); cr.move_to(48, -600)
        ex, ey = 48 + math.cos(a) * 260, -600 + math.sin(a) * 260 + 120
        cr.curve_to(48 + math.cos(a) * 120, -600 + math.sin(a) * 150, ex - 20, ey - 60, ex, ey)
        cr.set_line_width(26); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
    cr.restore()

def bg_sunset(cr, t, dark):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.10, 0.06, 0.25); g.add_color_stop_rgb(0.45, 0.85, 0.25, 0.45); g.add_color_stop_rgb(0.7, 1.0, 0.62, 0.35); g.add_color_stop_rgb(1, 0.15, 0.05, 0.15)
    cr.set_source(g); cr.paint()
    cy = H * 0.66
    cr.new_path(); cr.arc(W / 2, cy, 300, math.pi, 2 * math.pi); cr.close_path(); cr.set_source_rgba(1, 0.85, 0.45, 0.9); cr.fill()
    for i in range(6):
        cr.rectangle(0, cy - 40 - i * 46, W, 10 + i * 2); cr.set_source_rgba(1, 0.45, 0.55, 0.0 + 0.5 * (i < 4)); cr.fill()
    cr.rectangle(0, cy, W, H - cy); cr.set_source_rgb(0.10, 0.04, 0.12); cr.fill()
    for (x, s) in PALMS: palm(cr, x, s, t)
    cr.set_source_rgba(0, 0, 0, 0.28 + 0.5 * dark); cr.paint()

TREES = [(random.uniform(-40, W + 40), random.uniform(0.6, 1.25)) for _ in range(14)]
FLIES = [(random.uniform(0, W), random.uniform(900, H - 200), random.uniform(0, 6.28)) for _ in range(26)]

def pine(cr, x, base, s, c):
    cr.save(); cr.translate(x, base); cr.scale(s, s); cr.new_path(); cr.move_to(-12, 0); cr.line_to(-12, -60); cr.line_to(12, -60); cr.line_to(12, 0); cr.close_path(); cr.set_source_rgb(*c); cr.fill()
    for i in range(4):
        w = 150 - i * 30; y = -60 - i * 110
        cr.new_path(); cr.move_to(-w, y); cr.line_to(0, y - 190); cr.line_to(w, y); cr.close_path(); cr.fill()
    cr.restore()

def bg_night(cr, t, dark):
    """ woods (original drawing)."""
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, 0.04, 0.03, 0.12); g.add_color_stop_rgb(0.55, 0.07, 0.08, 0.20); g.add_color_stop_rgb(1, 0.01, 0.02, 0.04)
    cr.set_source(g); cr.paint()
    for (x, y, r) in DUST[:60]:
        cr.new_path(); cr.arc(x, y * 0.5, r * 0.9, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, 0.25 + 0.25 * math.sin(t * 2 + x)); cr.fill()
    mg = cairo.RadialGradient(910, 230, 50, 910, 230, 260); mg.add_color_stop_rgba(0, 0.85, 1, 0.95, 0.35); mg.add_color_stop_rgba(1, 0.85, 1, 0.95, 0)
    cr.set_source(mg); cr.paint()
    cr.new_path(); cr.arc(910, 230, 70, 0, 2 * math.pi); cr.set_source_rgb(0.92, 0.96, 0.88); cr.fill()
    cr.new_path(); cr.arc(888, 215, 13, 0, 2 * math.pi); cr.new_sub_path(); cr.arc(932, 252, 9, 0, 2 * math.pi); cr.set_source_rgba(0.75, 0.82, 0.75, 0.6); cr.fill()
    for i in range(3):  # drifting fog
        y = 1150 + i * 140; x = (t * (20 + i * 8) + i * 300) % (W + 600) - 300
        cr.save(); cr.translate(x, y); cr.scale(3.2, 0.5); cr.new_path(); cr.arc(0, 0, 160, 0, 2 * math.pi); cr.restore()
        cr.set_source_rgba(0.6, 0.8, 0.85, 0.06); cr.fill()
    for (x, s) in TREES: pine(cr, x, H - 260 + s * 40, s, (0.02, 0.05, 0.07))
    cr.rectangle(0, H - 260, W, 260); cr.set_source_rgb(0.02, 0.04, 0.05); cr.fill()
    for (x, y, ph) in FLIES:
        on = max(0.0, math.sin(t * 2.2 + ph)); cr.new_path(); cr.arc(x + math.sin(t + ph) * 20, y + math.cos(t * 0.7 + ph) * 15, 4, 0, 2 * math.pi)
        cr.set_source_rgba(0.85, 1, 0.5, 0.7 * on); cr.fill()
    if dark: cr.set_source_rgba(0, 0, 0, 0.45 * dark); cr.paint()

THEMES = {"ocean": bg_ocean, "city": bg_city, "sunset": bg_sunset, "night": bg_night}

# ---------------- motifs (original drawings) ----------------
def bone_stroke(cr, w, a, hl=0.0):
    c = tuple(b * (1 - hl) + p * hl for b, p in zip(BONE, ORANGE))
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_source_rgba(*c, 0.18 * a); cr.set_line_width(w * 3.2); cr.stroke_preserve()
    cr.set_source_rgba(*c, a); cr.set_line_width(w); cr.stroke()

def spine_pt(u):
    p0, p1, p2, p3 = (0, 0), (260, -120), (520, 90), (860, -30)
    return ((1-u)**3*p0[0]+3*(1-u)**2*u*p1[0]+3*(1-u)*u*u*p2[0]+u**3*p3[0], (1-u)**3*p0[1]+3*(1-u)**2*u*p1[1]+3*(1-u)*u*u*p2[1]+u**3*p3[1])

def m_skeleton(cr, t, k, a=1.0, cy=1000, s=0.8):
    cr.save(); cr.translate(W / 2, cy); cr.rotate(-0.1); cr.scale(s, s); cr.translate(-310, 0)
    cr.new_path(); cr.move_to(10, -40); cr.curve_to(-80, -60, -200, -40, -300, -5); cr.line_to(-300, 8); cr.curve_to(-200, 20, -90, 40, 10, 45); cr.curve_to(40, 30, 45, -25, 10, -40); bone_stroke(cr, 7, a)
    cr.new_path(); cr.arc(-40, -12, 18, 0, 2 * math.pi); bone_stroke(cr, 5, a)
    cr.new_path(); cr.move_to(-290, 30); cr.curve_to(-180, 55, -60, 70, 20, 60); bone_stroke(cr, 6, a)
    for i in range(13):
        x = -280 + i * 21; cr.new_path(); cr.move_to(x, 10 + i * 1.6); cr.line_to(x + 6, 30 + i * 1.6); cr.line_to(x + 12, 12 + i * 1.6); bone_stroke(cr, 3, a)
    cr.new_path(); pts = [spine_pt(i / 60) for i in range(61)]; cr.move_to(*pts[0])
    for p in pts[1:]: cr.line_to(*p)
    bone_stroke(cr, 6, a)
    for i in range(11):
        u = 0.12 + i * 0.03; x, y = spine_pt(u); d = 150 * math.sin(math.pi * (i + 1) / 12)
        cr.new_path(); cr.move_to(x, y); cr.curve_to(x - 40, y + d * 0.5, x - 10, y + d, x + 30, y + d * 0.95); bone_stroke(cr, 5, a)
    for (u, sg, L) in [(0.16, 1, 200), (0.2, -1, 170), (0.5, 1, 170), (0.54, -1, 140)]:
        x, y = spine_pt(u); ang = math.radians(115 if sg > 0 else 140) + math.sin(t * 1.5 + u * 10) * 0.05
        ex, ey = x + math.cos(ang) * L * 0.4, y + math.sin(ang) * L * 0.4
        cr.new_path(); cr.move_to(x, y); cr.line_to(ex, ey); bone_stroke(cr, 6, a)
        for j in range(-2, 3):
            a2 = ang + j * 0.12; cr.new_path(); cr.move_to(ex, ey); cr.line_to(ex + math.cos(a2) * L * 0.6, ey + math.sin(a2) * L * 0.6); bone_stroke(cr, 4, a)
    cr.restore()

def m_diver(cr, t, k, a=1.0, x=760, y=560, s=1.4):
    cr.save(); cr.translate(x + math.sin(t) * 18, y + math.cos(t * 0.8) * 10); cr.scale(s, s); cr.set_source_rgba(0.30, 0.45, 0.55, a)
    cr.new_path(); cr.arc(0, 0, 16, 0, 2 * math.pi); cr.fill(); rrect(cr, -14, 14, 28, 60, 12); cr.fill(); rrect(cr, 12, 16, 12, 44, 6); cr.fill()
    cr.set_line_width(9); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(-6, 72); cr.line_to(-18, 120); cr.move_to(6, 72); cr.line_to(14, 120); cr.stroke()
    cr.move_to(-18, 120); cr.line_to(-34, 150); cr.move_to(14, 120); cr.line_to(24, 152); cr.set_line_width(14); cr.stroke()
    cr.move_to(-10, 30); cr.line_to(-40, 10); cr.set_line_width(8); cr.stroke()
    cr.new_path(); cr.arc(-44, 6, 6, 0, 2 * math.pi); cr.set_source_rgba(1, 0.95, 0.7, a); cr.fill(); cr.restore()

def m_shipwreck(cr, t, k, a=1.0):
    cr.save(); cr.translate(W / 2, H - 520); cr.rotate(-0.18)
    cr.new_path(); cr.move_to(-330, 0); cr.line_to(330, 0); cr.line_to(260, 120); cr.line_to(-280, 120); cr.close_path()
    cr.set_source_rgba(0.09, 0.16, 0.20, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, 0.6 * a); cr.set_line_width(4); cr.stroke()
    for (x, h) in ((-30, 300), (-180, 200)):
        cr.rectangle(x, -h, 16, h); cr.set_source_rgba(0.09, 0.16, 0.20, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, 0.6 * a); cr.stroke()
    cr.restore()

def m_tentacles(cr, t, k, a=1.0):
    for i in range(6):
        bx = 120 + i * 170; ph = t * 0.9 + i
        cr.new_path(); cr.move_to(bx - 30, H + 20)
        cr.curve_to(bx - 60 + math.sin(ph) * 80, H - 320, bx + 80 + math.cos(ph) * 90, H - 560, bx + math.sin(ph * 1.3) * 60, H - 700 - (i % 3) * 90)
        cr.curve_to(bx + 30 + math.sin(ph) * 50, H - 540, bx + 60, H - 300, bx + 40, H + 20); cr.close_path()
        cr.set_source_rgba(0.30, 0.04, 0.16, 0.9 * a); cr.fill_preserve(); cr.set_source_rgba(*PINK, 0.7 * a); cr.set_line_width(4); cr.stroke()

def m_kraken(cr, t, k, a=1.0):
    m_shipwreck(cr, t, k, a); m_tentacles(cr, t, k, a)

def star_path(cr, cx, cy, r):
    cr.new_path()
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45; ang = -math.pi / 2 + i * math.pi / 5
        (cr.move_to if i == 0 else cr.line_to)(cx + math.cos(ang) * rr, cy + math.sin(ang) * rr)
    cr.close_path()

def m_stars(cr, t, k, a=1.0, n=6, lit=None):
    lit = n if lit is None else lit
    for i in range(n):
        cx = W / 2 + (i - (n - 1) / 2) * 150; kk = back((k * 1.4) - i * 0.08)
        if kk <= 0: continue
        star_path(cr, cx, 1000, 58 * kk)
        if i < lit: cr.set_source_rgba(*ORANGE, a); cr.fill_preserve()
        cr.set_source_rgba(1, 1, 1, 0.9 * a); cr.set_line_width(5); cr.stroke()

def m_car(cr, t, k, a=1.0):
    cr.save(); cr.translate(W / 2 + math.sin(t * 2) * 10, 1080); cr.scale(1.5, 1.5)
    cr.new_path(); cr.move_to(-250, 40); cr.line_to(-240, -10); cr.line_to(-120, -30); cr.line_to(-60, -90); cr.line_to(90, -90); cr.line_to(160, -30); cr.line_to(250, -15); cr.line_to(255, 40); cr.close_path()
    cr.set_source_rgba(*PINK, a); cr.fill_preserve(); cr.set_source_rgba(1, 1, 1, 0.8 * a); cr.set_line_width(4); cr.stroke()
    cr.new_path(); cr.move_to(-45, -80); cr.line_to(80, -80); cr.line_to(135, -32); cr.line_to(-100, -32); cr.close_path(); cr.set_source_rgba(0.6, 0.95, 1, 0.7 * a); cr.fill()
    for wx in (-150, 150):
        cr.new_path(); cr.arc(wx, 40, 46, 0, 2 * math.pi); cr.set_source_rgba(*INK, a); cr.fill()
        cr.new_path(); cr.arc(wx, 40, 20, 0, 2 * math.pi); cr.set_source_rgba(0.8, 0.8, 0.85, a); cr.fill()
    cr.restore()
    for i in range(5):  # speed lines
        y = 1000 + i * 30; L = 120 + (i % 2) * 80; x0 = 60 + ((t * 900 + i * 170) % 300)
        cr.new_path(); cr.move_to(x0, y); cr.line_to(x0 + L, y); cr.set_source_rgba(1, 1, 1, 0.35 * a); cr.set_line_width(6); cr.stroke()

def m_money(cr, t, k, a=1.0):
    random.seed(3)
    for i in range(14):
        x = random.uniform(80, W - 80); y0 = random.uniform(-200, H); sp = random.uniform(80, 160); rot = random.uniform(-1, 1)
        y = (y0 + t * sp) % (H + 200) - 100
        cr.save(); cr.translate(x, y); cr.rotate(rot + math.sin(t + i) * 0.3)
        rrect(cr, -70, -36, 140, 72, 10); cr.set_source_rgba(0.35, 0.75, 0.45, 0.85 * a); cr.fill()
        text(cr, "$", 0, 18, 50, (0.1, 0.3, 0.15), FONT, stroke=0, alpha=a); cr.restore()

def m_phone(cr, t, k, a=1.0):
    cr.save(); cr.translate(W / 2, 1020); cr.rotate(0.06 * math.sin(t))
    rrect(cr, -170, -320, 340, 640, 50); cr.set_source_rgba(*INK, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, a); cr.set_line_width(8); cr.stroke()
    rrect(cr, -140, -280, 280, 560, 26); cr.set_source_rgba(0.1, 0.18, 0.26, a); cr.fill()
    for i in range(3):
        rrect(cr, -110, -230 + i * 130, 220, 90, 20); cr.set_source_rgba(*(PINK if i == 0 else TEAL), 0.6 * a); cr.fill()
    cr.restore()

def m_trophy(cr, t, k, a=1.0):
    cr.save(); cr.translate(W / 2, 1000); s = 0.9 + 0.1 * back(k * 3); cr.scale(s, s)
    cr.new_path(); cr.move_to(-150, -260); cr.line_to(150, -260); cr.curve_to(150, -40, 60, 20, 0, 30); cr.curve_to(-60, 20, -150, -40, -150, -260); cr.close_path()
    cr.set_source_rgba(*ORANGE, a); cr.fill()
    cr.set_line_width(26); cr.new_path(); cr.arc(-150, -170, 70, math.pi / 2, 3 * math.pi / 2); cr.stroke(); cr.new_path(); cr.arc(150, -170, 70, -math.pi / 2, math.pi / 2); cr.stroke()
    cr.rectangle(-26, 30, 52, 110); cr.fill(); rrect(cr, -130, 140, 260, 60, 14); cr.fill()
    cr.restore()

SHELL = (0.55, 0.10, 0.16); SHELL_HI = (0.85, 0.25, 0.28)

def crab(cr, t, a, cx, cy, s, snap=0.0):
    """Original giant-crab drawing (generic animal, not game art)."""
    cr.save(); cr.translate(cx, cy); cr.scale(s, s)
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    for sg in (-1, 1):  # 4 legs per side
        for i in range(4):
            wob = math.sin(t * 3 + i * 1.1 + sg) * 0.08
            bx, by = sg * (120 + i * 22), 30 + i * 18
            kx, ky = sg * (230 + i * 30), -30 + i * 40 + wob * 100
            ex, ey = sg * (300 + i * 26), 120 + i * 34
            cr.new_path(); cr.move_to(bx, by); cr.line_to(kx, ky); cr.line_to(ex, ey)
            cr.set_source_rgba(*INK, 0.7 * a); cr.set_line_width(30); cr.stroke_preserve()
            cr.set_source_rgba(*SHELL, a); cr.set_line_width(20); cr.stroke()
    for sg in (-1, 1):  # claws
        op = 0.25 + 0.2 * math.sin(t * 5 + sg) + snap
        cr.new_path(); cr.move_to(sg * 110, -20); cr.curve_to(sg * 200, -90, sg * 230, -170, sg * 250, -230)
        cr.set_source_rgba(*INK, 0.7 * a); cr.set_line_width(46); cr.stroke_preserve(); cr.set_source_rgba(*SHELL, a); cr.set_line_width(34); cr.stroke()
        cr.save(); cr.translate(sg * 255, -250); cr.rotate(sg * -0.35)
        cr.new_path(); cr.move_to(0, 40); cr.curve_to(sg * -90, 10, sg * -80, -120, sg * -10, -170); cr.curve_to(sg * 30, -110, sg * 40, -40, 0, 40); cr.close_path()
        cr.set_source_rgba(*SHELL_HI, a); cr.fill_preserve(); cr.set_source_rgba(*PINK, a); cr.set_line_width(5); cr.stroke()
        cr.rotate(sg * op)
        cr.new_path(); cr.move_to(0, 30); cr.curve_to(sg * 60, 0, sg * 70, -90, sg * 30, -140); cr.curve_to(sg * 20, -80, sg * 10, -30, 0, 30); cr.close_path()
        cr.set_source_rgba(*SHELL, a); cr.fill_preserve(); cr.set_source_rgba(*PINK, a); cr.stroke()
        cr.restore()
    cr.save(); cr.scale(1, 0.62)  # carapace
    g = cairo.RadialGradient(-40, -90, 20, 0, 0, 230); g.add_color_stop_rgba(0, *ORANGE, a); g.add_color_stop_rgba(0.45, *SHELL_HI, a); g.add_color_stop_rgba(1, *SHELL, a)
    cr.new_path(); cr.arc(0, 0, 210, 0, 2 * math.pi); cr.set_source(g); cr.fill_preserve()
    cr.set_source_rgba(*PINK, a); cr.set_line_width(7); cr.stroke(); cr.restore()
    for i in range(-3, 4):  # rim spikes
        x = i * 52; cr.new_path(); cr.move_to(x - 14, -118 + abs(i) * 6); cr.line_to(x, -150 + abs(i) * 8); cr.line_to(x + 14, -118 + abs(i) * 6); cr.close_path()
        cr.set_source_rgba(*SHELL_HI, a); cr.fill()
    for sg in (-1, 1):  # eye stalks
        cr.new_path(); cr.move_to(sg * 34, -110); cr.line_to(sg * 48, -175); cr.set_source_rgba(*SHELL, a); cr.set_line_width(12); cr.stroke()
        cr.new_path(); cr.arc(sg * 48, -182, 17, 0, 2 * math.pi); cr.set_source_rgba(*INK, a); cr.fill()
        cr.new_path(); cr.arc(sg * 53, -187, 6, 0, 2 * math.pi); cr.set_source_rgba(1, 0.95, 0.7, a); cr.fill()
    cr.restore()

def m_crab(cr, t, k, a=1.0):
    crab(cr, t, a, W / 2, 1050 + math.sin(t * 1.4) * 10, 1.05)

def m_crab_drop(cr, t, k, a=1.0):
    cr.set_line_width(22); cr.set_source_rgba(0.16, 0.10, 0.07, a)  # rafters
    for y in (130, 250):
        cr.new_path(); cr.move_to(-20, y); cr.line_to(W + 20, y - 30); cr.stroke()
    for x in (180, 540, 900):
        cr.new_path(); cr.move_to(x, 0); cr.line_to(x + 40, 300); cr.stroke()
    p = back((k - 0.18) * 3)
    y = -320 + (1060 + 320) * p
    shake = math.sin(t * 40) * 12 * max(0.0, 1 - abs(p - 1) * 8) if p > 0.9 else 0
    crab(cr, t, a, W / 2 + shake, y, 1.2, snap=0.4 * (p > 0.95))

def m_station(cr, t, k, a=1.0):
    base = 1250
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.03, 0.10, 0.10, 0.9 * a); cr.fill()  # water
    for i in range(7):
        y = base + 30 + i * 50; cr.new_path(); cr.move_to(60 + (t * 30 + i * 90) % 200, y); cr.line_to(260 + (t * 30 + i * 90) % 200, y)
        cr.set_source_rgba(*TEAL, 0.18 * a); cr.set_line_width(3); cr.stroke()
    cr.set_source_rgba(0.05, 0.12, 0.14, a)
    for x in (300, 420, 640, 760):  # stilts
        cr.rectangle(x, base - 110, 16, 140); cr.fill()
    cr.rectangle(260, base - 360, 540, 260); cr.fill_preserve(); cr.set_source_rgba(*TEAL, 0.7 * a); cr.set_line_width(5); cr.stroke()
    cr.new_path(); cr.move_to(240, base - 360); cr.line_to(530, base - 470); cr.line_to(820, base - 360); cr.close_path()
    cr.set_source_rgba(0.05, 0.12, 0.14, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, 0.7 * a); cr.stroke()
    for wx in (330, 600):
        cr.rectangle(wx, base - 300, 120, 90); cr.set_source_rgba(1, 0.8, 0.45, (0.5 + 0.3 * math.sin(t * 3 + wx)) * a); cr.fill()
    for (x, h) in ((880, 700), (990, 560)):  # tall antennas beside the house
        cr.new_path(); cr.move_to(x - 40, base - 100); cr.line_to(x, base - 100 - h); cr.line_to(x + 40, base - 100); cr.set_source_rgba(*TEAL, 0.8 * a); cr.set_line_width(5); cr.stroke()
        for j in range(1, 6):
            yy = base - 100 - h * j / 6; dx = 40 * (1 - j / 6); cr.new_path(); cr.move_to(x - dx, yy); cr.line_to(x + dx, yy); cr.stroke()
        on = 0.5 + 0.5 * math.sin(t * 4 + x)
        cr.new_path(); cr.arc(x, base - 110 - h, 12, 0, 2 * math.pi); cr.set_source_rgba(*PINK, (0.3 + 0.7 * on) * a); cr.fill()
    for i in range(16):  # reeds
        x = 20 + i * 70 + (i % 3) * 12; hh = 120 + (i * 37) % 90; sw = math.sin(t * 1.5 + i) * 10
        if 240 < x < 1040: continue
        cr.new_path(); cr.move_to(x, base + 10); cr.curve_to(x, base - hh / 2, x + sw, base - hh, x + sw * 1.5, base - hh)
        cr.set_source_rgba(0.08, 0.30, 0.22, a); cr.set_line_width(8); cr.stroke()

def m_terminal(cr, t, k, a=1.0):
    cr.save(); cr.translate(W / 2, 1060)
    rrect(cr, -330, -230, 660, 420, 30); cr.set_source_rgba(*INK, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, a); cr.set_line_width(8); cr.stroke()
    rrect(cr, -295, -195, 590, 350, 16); cr.set_source_rgba(0.03, 0.14, 0.12, a); cr.fill()
    text(cr, "PASSWORD:", -260, -110, 44, TEAL, FONT2, anchor="l", stroke=0, alpha=a)
    word = "CLEAVES"; n = min(len(word), int(max(0.0, k - 0.15) * 14))
    tw = text(cr, word[:n] if n else " ", -260, 10, 96, ORANGE, anchor="l", stroke=0, alpha=a) if n else 0
    if int(t * 2.5) % 2 == 0:
        cr.rectangle(-250 + tw, -60, 40, 80); cr.set_source_rgba(*TEAL, a); cr.fill()
    cr.rectangle(-60, 190, 120, 70); cr.set_source_rgba(*INK, a); cr.fill(); rrect(cr, -180, 255, 360, 30, 10); cr.fill()
    cr.restore()

def cat(cr, t, a, cx, cy, s, look=0.0):
    """Original black-cat silhouette with glowing eyes."""
    cr.save(); cr.translate(cx, cy); cr.scale(s, s)
    body = (0.02, 0.02, 0.04)
    cr.new_path(); cr.move_to(70, 150)  # tail
    sw = math.sin(t * 2.0) * 40
    cr.curve_to(220, 150, 230 + sw, 20, 160 + sw, -40)
    cr.set_source_rgba(*TEAL, 0.9 * a); cr.set_line_width(46); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke_preserve()
    cr.set_source_rgba(*body, a); cr.set_line_width(34); cr.stroke()
    cr.new_path(); cr.move_to(-110, 160); cr.curve_to(-140, 40, -90, -70, -40, -110); cr.line_to(50, -110); cr.curve_to(100, -60, 140, 50, 110, 160); cr.close_path()
    cr.new_sub_path(); cr.arc(0, -170, 92, 0, 2 * math.pi)  # head
    cr.move_to(-80, -215); cr.line_to(-70, -320); cr.line_to(-10, -250); cr.close_path()  # ears
    cr.move_to(80, -215); cr.line_to(70, -320); cr.line_to(10, -250); cr.close_path()
    cr.set_source_rgba(*TEAL, 0.9 * a); cr.set_line_width(10); cr.set_line_join(cairo.LINE_JOIN_ROUND); cr.stroke_preserve()
    cr.set_source_rgba(*body, a); cr.fill()
    blink = 0.12 if (t % 3.2) < 0.12 else 1.0
    for sg in (-1, 1):
        ex = sg * 38 + look * 8
        cr.save(); cr.translate(ex, -178); cr.scale(1, blink)
        g = cairo.RadialGradient(0, 0, 4, 0, 0, 60); g.add_color_stop_rgba(0, 0.75, 1, 0.4, 0.55 * a); g.add_color_stop_rgba(1, 0.75, 1, 0.4, 0)
        cr.set_source(g); cr.new_path(); cr.arc(0, 0, 60, 0, 2 * math.pi); cr.fill()
        cr.new_path(); cr.move_to(-26, 0); cr.curve_to(-10, -22, 10, -22, 26, 0); cr.curve_to(10, 22, -10, 22, -26, 0); cr.close_path()
        cr.set_source_rgba(0.75, 1, 0.35, a); cr.fill()
        cr.new_path(); cr.move_to(0, -16); cr.curve_to(6, -6, 6, 6, 0, 16); cr.curve_to(-6, 6, -6, -6, 0, -16); cr.close_path(); cr.set_source_rgba(*INK, a); cr.fill()
        cr.restore()
    cr.new_path(); cr.move_to(-10, -140); cr.line_to(10, -140); cr.line_to(0, -128); cr.close_path(); cr.set_source_rgba(*PINK, a); cr.fill()
    cr.set_line_width(3); cr.set_source_rgba(1, 1, 1, 0.5 * a)
    for sg in (-1, 1):
        for j in (-1, 0, 1):
            cr.new_path(); cr.move_to(sg * 30, -132 + j * 8); cr.line_to(sg * 110, -140 + j * 18); cr.stroke()
    cr.restore()

def smoke(cr, t, a, cx, cy, p):
    random.seed(11)
    for i in range(22):
        ang = random.uniform(0, 2 * math.pi); d = (60 + random.uniform(0, 260)) * p; r = (40 + random.uniform(0, 60)) * (0.5 + p)
        cr.new_path(); cr.arc(cx + math.cos(ang) * d, cy + math.sin(ang) * d * 0.8 - 120 * p, r, 0, 2 * math.pi)
        cr.set_source_rgba(0.55, 0.85, 0.95, 0.35 * a * (1 - p)); cr.fill()

def m_cat(cr, t, k, a=1.0):
    cat(cr, t, a, W / 2, 1060 + math.sin(t * 1.3) * 6, 1.25)

def m_cat_vanish(cr, t, k, a=1.0):
    p = ease((k - 0.45) * 2.5)
    if p < 1: cat(cr, t, a * (1 - p), W / 2, 1060, 1.25 * (1 - 0.3 * p))
    if p > 0: smoke(cr, t, a, W / 2, 1000, p)

def m_cat_small(cr, t, k, a=1.0):
    cat(cr, t, a, 540, 1190, 0.55, look=-1)

def grave(cr, x, y, s, a, kind=0):
    cr.save(); cr.translate(x, y); cr.scale(s, s); cr.rotate((kind % 3 - 1) * 0.06)
    if kind % 2 == 0:
        cr.new_path(); cr.move_to(-60, 0); cr.line_to(-60, -110); cr.arc(0, -110, 60, math.pi, 2 * math.pi); cr.line_to(60, 0); cr.close_path()
    else:
        cr.new_path(); cr.rectangle(-14, -190, 28, 190); cr.rectangle(-60, -150, 120, 26)
    cr.set_source_rgba(0.42, 0.46, 0.52, a); cr.fill_preserve(); cr.set_source_rgba(0.15, 0.18, 0.22, a); cr.set_line_width(5); cr.stroke()
    if kind % 2 == 0:  # tiny paw print
        cr.set_source_rgba(0.2, 0.24, 0.28, a)
        cr.new_path(); cr.arc(0, -70, 16, 0, 2 * math.pi); cr.fill()
        for dx, dy in ((-20, -98), (-7, -108), (7, -108), (20, -98)):
            cr.new_path(); cr.arc(dx, dy, 7, 0, 2 * math.pi); cr.fill()
    cr.restore()

def m_graves(cr, t, k, a=1.0):
    cr.new_path(); cr.move_to(0, 1330); cr.curve_to(300, 1180, 780, 1180, W, 1300); cr.line_to(W, H); cr.line_to(0, H); cr.close_path()
    cr.set_source_rgba(0.03, 0.07, 0.07, a); cr.fill()
    for i, (x, y, s) in enumerate(((180, 1300, 0.9), (360, 1250, 1.0), (720, 1250, 1.0), (900, 1290, 0.9), (270, 1400, 1.2), (820, 1400, 1.2))):
        kk = back((k - i * 0.06) * 4)
        if kk > 0: grave(cr, x, y, s * kk, a, i)

def candle(cr, x, y, a, lit, t, h=120):
    rrect(cr, x - 22, y - h, 44, h, 8); cr.set_source_rgba(0.95, 0.92, 0.85, a); cr.fill()
    cr.new_path(); cr.move_to(x, y - h); cr.line_to(x, y - h - 16); cr.set_source_rgba(*INK, a); cr.set_line_width(4); cr.stroke()
    if lit > 0:
        f = 1 + 0.08 * math.sin(t * 17 + x)
        g = cairo.RadialGradient(x, y - h - 40, 5, x, y - h - 40, 160 * lit); g.add_color_stop_rgba(0, *ORANGE, 0.5 * a * lit); g.add_color_stop_rgba(1, *ORANGE, 0)
        cr.set_source(g); cr.new_path(); cr.arc(x, y - h - 40, 160 * lit, 0, 2 * math.pi); cr.fill()
        cr.save(); cr.translate(x, y - h - 18); cr.scale(lit, lit * f)
        cr.new_path(); cr.move_to(0, 0); cr.curve_to(-22, -20, -8, -50, 0, -70); cr.curve_to(8, -50, 22, -20, 0, 0); cr.close_path()
        cr.set_source_rgba(1, 0.85, 0.4, a); cr.fill(); cr.restore()

def m_candles(cr, t, k, a=1.0):
    rrect(cr, 150, 1180, 780, 60, 12); cr.set_source_rgba(0.30, 0.32, 0.36, a); cr.fill()  # stone altar
    rrect(cr, 210, 1240, 660, 160, 10); cr.set_source_rgba(0.22, 0.24, 0.28, a); cr.fill()
    xs = (250, 380, 510, 640, 830)
    for i, x in enumerate(xs):
        lit = 1.0 if i < 4 else ease((k - 0.55) * 4)
        candle(cr, x, 1180, a, lit, t, h=110 + (i % 2) * 30)
    if k < 0.55:
        pr = 0.5 + 0.5 * math.sin(t * 6)
        cr.new_path(); cr.arc(830, 1010, 70 + 10 * pr, 0, 2 * math.pi); cr.set_source_rgba(*PINK, 0.7 * a); cr.set_line_width(6); cr.stroke()

def m_magazine(cr, t, k, a=1.0):
    cr.save(); cr.translate(W / 2, 1060); cr.rotate(-0.06)
    rrect(cr, -260, -320, 520, 640, 14); cr.set_source_rgba(0.92, 0.90, 0.84, a); cr.fill()
    rrect(cr, -260, -320, 520, 110, 14); cr.set_source_rgba(*PINK, a); cr.fill()
    text(cr, "INK", 0, -240, 70, WHITE, stroke=0, alpha=a)
    cr.save(); cr.translate(0, 20)  # stylised deer skull with antlers
    cr.new_path(); cr.move_to(-70, -60); cr.curve_to(-80, 40, -30, 120, 0, 160); cr.curve_to(30, 120, 80, 40, 70, -60); cr.curve_to(40, -100, -40, -100, -70, -60); cr.close_path()
    cr.set_source_rgba(*INK, a); cr.fill()
    for sg in (-1, 1):
        cr.new_path(); cr.move_to(sg * 40, -80); cr.curve_to(sg * 80, -150, sg * 150, -170, sg * 200, -230)
        cr.move_to(sg * 95, -140); cr.line_to(sg * 110, -220); cr.move_to(sg * 150, -175); cr.line_to(sg * 200, -170)
        cr.set_source_rgba(*INK, a); cr.set_line_width(16); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
        cr.set_line_width(9); cr.set_source_rgba(0.75, 1, 0.35, a)
        cr.new_path(); cr.move_to(sg * 30 - 14, -20); cr.line_to(sg * 30 + 14, 4); cr.move_to(sg * 30 + 14, -20); cr.line_to(sg * 30 - 14, 4); cr.stroke()
    cr.restore()
    y = -300 + 600 * ((t * 0.6) % 1)  # scan line
    g = cairo.LinearGradient(0, y - 60, 0, y); g.add_color_stop_rgba(0, *TEAL, 0); g.add_color_stop_rgba(1, *TEAL, 0.35 * a)
    cr.rectangle(-280, y - 60, 560, 60); cr.set_source(g); cr.fill()
    cr.new_path(); cr.move_to(-290, y); cr.line_to(290, y); cr.set_source_rgba(*TEAL, a); cr.set_line_width(6); cr.stroke()
    cr.set_line_width(10)
    for (cx, cy, dx, dy) in ((-300, -340, 1, 1), (300, -340, -1, 1), (-300, 340, 1, -1), (300, 340, -1, -1)):
        cr.new_path(); cr.move_to(cx, cy + dy * 70); cr.line_to(cx, cy); cr.line_to(cx + dx * 70, cy); cr.stroke()
    cr.restore()

def m_book(cr, t, k, a=1.0):
    cr.save(); cr.translate(W / 2, 1060); cr.rotate(0.05)
    rrect(cr, -230, -310, 460, 620, 16); cr.set_source_rgba(0.06, 0.06, 0.08, a); cr.fill_preserve(); cr.set_source_rgba(*PINK, a); cr.set_line_width(6); cr.stroke()
    cr.rectangle(-230, -310, 50, 620); cr.set_source_rgba(0.02, 0.02, 0.03, a); cr.fill()
    for i in range(3): candle(cr, -60 + i * 90, 220, a, 1.0, t, h=80 + i * 20)
    text(cr, "HORROR", 30, -200, 64, (0.75, 1, 0.35), stroke=0, alpha=a)
    cr.restore()

def m_radio(cr, t, k, a=1.0):
    """Generic retro boombox with pulsing speakers and sound rings (original drawing)."""
    cr.save(); cr.translate(W / 2, 1080)
    for i in range(4):  # sound rings
        p = ((t * 0.8 + i * 0.25) % 1.0)
        cr.new_path(); cr.arc(0, 0, 330 + p * 260, 0, 2 * math.pi); cr.set_source_rgba(*TEAL, 0.35 * (1 - p) * a); cr.set_line_width(6); cr.stroke()
    cr.new_path(); cr.move_to(-200, -170); cr.curve_to(-200, -300, 200, -300, 200, -170)
    cr.set_source_rgba(0.6, 0.65, 0.7, a); cr.set_line_width(22); cr.stroke()
    rrect(cr, -380, -180, 760, 380, 40); cr.set_source_rgba(0.08, 0.10, 0.16, a); cr.fill_preserve(); cr.set_source_rgba(*PINK, a); cr.set_line_width(8); cr.stroke()
    rrect(cr, -150, -140, 300, 90, 14); cr.set_source_rgba(0.03, 0.14, 0.12, a); cr.fill()
    for i in range(9):  # tuning scale
        x = -125 + i * 31; cr.new_path(); cr.move_to(x, -125); cr.line_to(x, -105 + (i % 2) * 10); cr.set_source_rgba(*TEAL, 0.6 * a); cr.set_line_width(3); cr.stroke()
    nx = -110 + 220 * (0.5 + 0.5 * math.sin(t * 0.7))
    cr.new_path(); cr.move_to(nx, -135); cr.line_to(nx, -60); cr.set_source_rgba(*ORANGE, a); cr.set_line_width(5); cr.stroke()
    for sx in (-235, 235):
        pulse = 1 + 0.06 * abs(math.sin(t * 7.3 + sx))
        cr.new_path(); cr.arc(sx, 20, 120 * pulse, 0, 2 * math.pi); cr.set_source_rgba(*INK, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, a); cr.set_line_width(6); cr.stroke()
        cr.new_path(); cr.arc(sx, 20, 70 * pulse, 0, 2 * math.pi); cr.set_source_rgba(0.15, 0.2, 0.28, a); cr.fill()
        cr.new_path(); cr.arc(sx, 20, 24, 0, 2 * math.pi); cr.set_source_rgba(*PINK, a); cr.fill()
    for i, bx in enumerate((-90, -30, 30, 90)):
        rrect(cr, bx - 22, 40, 44, 90, 10); cr.set_source_rgba(*(ORANGE if i == 1 else (0.3, 0.35, 0.42)), a); cr.fill()
    cr.restore()

def m_waveform(cr, t, k, a=1.0):
    """Music bars with a distorted hidden voice line breaking through."""
    cy = 1050; n = 34
    for i in range(n):
        x = 90 + i * (W - 180) / (n - 1)
        h = 40 + 150 * abs(math.sin(t * 5 + i * 0.7) * math.cos(t * 1.7 + i * 0.3))
        rrect(cr, x - 9, cy - h, 18, h * 2, 9); cr.set_source_rgba(*TEAL, 0.55 * a); cr.fill()
    p = ease((k - 0.25) * 3)
    if p > 0:
        cr.new_path()
        for j in range(0, 181):
            x = 70 + j * (W - 140) / 180
            gl = 0 if random.random() > 0.08 else random.uniform(-60, 60)
            y = cy + math.sin(j * 0.35 + t * 9) * 70 * p * math.sin(j * 0.05 + t) + gl * p
            (cr.move_to if j == 0 else cr.line_to)(x, y)
        cr.set_source_rgba(*PINK, 0.25 * a); cr.set_line_width(22); cr.stroke_preserve()
        cr.set_source_rgba(*PINK, a); cr.set_line_width(7); cr.stroke()
        if int(t * 8) % 5 == 0:  # glitch slice
            cr.rectangle(0, cy - 120 + (int(t * 37) % 200), W, 10); cr.set_source_rgba(*PINK, 0.35 * a); cr.fill()

def road_sign(cr, x, y, s, rot, a, kind):
    cr.save(); cr.translate(x, y); cr.scale(s, s)
    cr.rectangle(-8, -120, 16, 120); cr.set_source_rgba(0.45, 0.47, 0.5, a); cr.fill()  # stub
    cr.translate(0, -120); cr.rotate(rot)
    cr.rectangle(-8, -150, 16, 150); cr.set_source_rgba(0.45, 0.47, 0.5, a); cr.fill()  # snapped part
    cr.translate(0, -190)
    if kind == 0:
        cr.new_path(); cr.move_to(0, -80); cr.line_to(80, 0); cr.line_to(0, 80); cr.line_to(-80, 0); cr.close_path(); c = ORANGE
    else:
        rrect(cr, -110, -55, 220, 110, 10); c = (0.15, 0.55, 0.40) if kind == 1 else (0.85, 0.85, 0.85)
    cr.set_source_rgba(*c, a); cr.fill_preserve(); cr.set_source_rgba(*INK, a); cr.set_line_width(6); cr.stroke()
    cr.set_source_rgba(*INK, 0.5 * a)  # bullet dents / rust holes
    for dx, dy in ((-30, -10), (25, 15), (5, -25)):
        cr.new_path(); cr.arc(dx, dy, 7, 0, 2 * math.pi); cr.fill()
    cr.restore()

def m_signs(cr, t, k, a=1.0):
    base = 1330
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.03, 0.09, 0.08, 0.95 * a); cr.fill()
    for i in range(6):
        y = base + 30 + i * 45; x0 = (t * 25 + i * 130) % 400
        cr.new_path(); cr.move_to(x0, y); cr.line_to(x0 + 180, y); cr.set_source_rgba(*TEAL, 0.15 * a); cr.set_line_width(3); cr.stroke()
    for i, (x, s, rot, kind) in enumerate(((210, 1.0, -0.45, 0), (560, 1.15, 0.3, 1), (880, 0.9, -0.2, 2))):
        kk = back((k - i * 0.15) * 3)
        if kk > 0: road_sign(cr, x, base + 10, s * kk, rot + math.sin(t + i) * 0.02, a, kind)
    for i in range(18):  # reeds
        x = 10 + i * 62; hh = 110 + (i * 41) % 100; sw = math.sin(t * 1.4 + i) * 10
        cr.new_path(); cr.move_to(x, base + 20); cr.curve_to(x, base - hh / 2, x + sw, base - hh, x + sw * 1.5, base - hh)
        cr.set_source_rgba(0.08, 0.30, 0.22, a); cr.set_line_width(8); cr.stroke()

def m_lighthouse(cr, t, k, a=1.0):
    """Distant lighthouse on open sea that flickers in and out."""
    hz = 1200
    cr.rectangle(0, hz, W, H - hz); cr.set_source_rgba(0.02, 0.07, 0.12, a); cr.fill()
    for i in range(10):
        y = hz + 20 + i * 38; x0 = (t * (20 + i * 4) + i * 170) % (W + 200) - 200
        cr.new_path(); cr.move_to(x0, y); cr.line_to(x0 + 140 + i * 10, y); cr.set_source_rgba(0.6, 0.9, 1, 0.12 * a); cr.set_line_width(3); cr.stroke()
    vis = 0.15 + 0.85 * ease(0.5 + 1.5 * math.sin(t * 1.3))  # appears and disappears
    la = a * vis; x, y = 720, hz
    cr.new_path(); cr.move_to(x - 60, y); cr.line_to(x - 34, y - 300); cr.line_to(x + 34, y - 300); cr.line_to(x + 60, y); cr.close_path()
    cr.set_source_rgba(0.9, 0.9, 0.92, la); cr.fill()
    for j in range(3):
        yy = y - 60 - j * 90; cr.new_path(); cr.move_to(x - 56 + j * 8, yy); cr.line_to(x + 56 - j * 8, yy); cr.line_to(x + 52 - j * 8, yy - 36); cr.line_to(x - 52 + j * 8, yy - 36); cr.close_path()
        cr.set_source_rgba(*PINK, la); cr.fill()
    cr.rectangle(x - 44, y - 330, 88, 30); cr.set_source_rgba(0.2, 0.22, 0.26, la); cr.fill()
    cr.rectangle(x - 30, y - 390, 60, 60); cr.set_source_rgba(1, 0.9, 0.5, la); cr.fill()
    cr.new_path(); cr.move_to(x - 40, y - 390); cr.line_to(0 + x, y - 440); cr.line_to(x + 40, y - 390); cr.close_path(); cr.set_source_rgba(0.2, 0.22, 0.26, la); cr.fill()
    ang = t * 1.6
    for sg in (0, math.pi):
        aa = ang + sg; ex, ey = x + math.cos(aa) * 900, y - 360 + math.sin(aa) * 120
        g = cairo.LinearGradient(x, y - 360, ex, ey); g.add_color_stop_rgba(0, 1, 0.9, 0.5, 0.45 * la); g.add_color_stop_rgba(1, 1, 0.9, 0.5, 0)
        cr.new_path(); cr.move_to(x, y - 360); cr.line_to(ex, ey - 70); cr.line_to(ex, ey + 70); cr.close_path(); cr.set_source(g); cr.fill()
    cr.rectangle(x - 80, y - 4, 160, 14); cr.set_source_rgba(1, 0.9, 0.5, 0.25 * la); cr.fill()  # reflection

def m_ruins(cr, t, k, a=1.0):
    """Generic sunken stone ruins: ring, pillars, steps, dive tanks (original drawing)."""
    sea = 1340; stone = (0.32, 0.38, 0.40); dark = (0.16, 0.21, 0.24)
    cr.save(); cr.translate(W / 2, sea - 160); cr.scale(1, 0.38)
    cr.new_path(); cr.arc(0, 0, 400, 0, 2 * math.pi); cr.new_sub_path(); cr.arc_negative(0, 0, 320, 2 * math.pi, 0)
    cr.restore(); cr.set_source_rgba(*dark, a); cr.fill()
    cr.new_path(); cr.move_to(0, sea); cr.curve_to(300, sea - 40, 700, sea - 30, W, sea - 10); cr.line_to(W, H); cr.line_to(0, H); cr.close_path()
    cr.set_source_rgba(0.06, 0.12, 0.14, a); cr.fill()
    for i, (x, h, broken) in enumerate(((170, 430, False), (330, 300, True), (750, 380, False), (910, 250, True))):
        kk = ease((k - i * 0.08) * 4)
        if kk <= 0: continue
        hh = h * kk
        cr.rectangle(x - 38, sea - hh, 76, hh); cr.set_source_rgba(*stone, a); cr.fill()
        for j in range(1, 4):
            cr.new_path(); cr.move_to(x - 20 + j * 10, sea - hh + 10); cr.line_to(x - 20 + j * 10, sea - 10); cr.set_source_rgba(*dark, a); cr.set_line_width(4); cr.stroke()
        if broken:
            cr.new_path(); cr.move_to(x - 38, sea - hh); cr.line_to(x - 10, sea - hh - 30); cr.line_to(x + 12, sea - hh - 8); cr.line_to(x + 38, sea - hh - 26); cr.line_to(x + 38, sea - hh); cr.close_path(); cr.set_source_rgba(*stone, a); cr.fill()
        else:
            cr.rectangle(x - 56, sea - hh - 30, 112, 30); cr.set_source_rgba(*stone, a); cr.fill()
    for j in range(4):  # steps
        w = 360 - j * 70; cr.rectangle(W / 2 - w / 2, sea - 40 - j * 40, w, 40); cr.set_source_rgba(*(stone if j % 2 == 0 else (0.28, 0.33, 0.35)), a); cr.fill()
    for (x, y, r) in ((280, sea - 30, 0.25), (800, sea - 26, -0.35)):  # dive tanks on the seabed
        cr.save(); cr.translate(x, y); cr.rotate(r); rrect(cr, -70, -20, 140, 40, 20); cr.set_source_rgba(*ORANGE, 0.9 * a); cr.fill()
        cr.rectangle(70, -8, 22, 16); cr.set_source_rgba(0.5, 0.5, 0.55, a); cr.fill(); cr.restore()
    for i in range(9):  # seaweed
        x = 40 + i * 125; sw = math.sin(t * 1.2 + i) * 22
        if 230 < x < 850: continue
        cr.new_path(); cr.move_to(x, sea + 20); cr.curve_to(x + sw, sea - 60, x - sw, sea - 130, x + sw, sea - 200)
        cr.set_source_rgba(0.10, 0.45, 0.35, 0.8 * a); cr.set_line_width(10); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()

def m_door(cr, t, k, a=1.0):
    """Sealed stone entrance blocked by rubble, with a pulsing question mark."""
    cx, base = W / 2, 1360; stone = (0.30, 0.35, 0.38)
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.05, 0.10, 0.12, a); cr.fill()
    cr.new_path(); cr.move_to(cx - 300, base); cr.line_to(cx - 300, base - 420); cr.arc(cx, base - 420, 300, math.pi, 2 * math.pi); cr.line_to(cx + 300, base); cr.close_path()
    cr.set_source_rgba(*stone, a); cr.fill()
    for i in range(9):  # arch blocks
        ang = math.pi + i * math.pi / 8
        cr.new_path(); cr.move_to(cx + math.cos(ang) * 200, base - 420 + math.sin(ang) * 200); cr.line_to(cx + math.cos(ang) * 300, base - 420 + math.sin(ang) * 300)
        cr.set_source_rgba(0.18, 0.22, 0.25, a); cr.set_line_width(5); cr.stroke()
    cr.new_path(); cr.move_to(cx - 200, base); cr.line_to(cx - 200, base - 420); cr.arc(cx, base - 420, 200, math.pi, 2 * math.pi); cr.line_to(cx + 200, base); cr.close_path()
    cr.set_source_rgba(0.01, 0.02, 0.03, a); cr.fill()
    pr = 0.6 + 0.4 * math.sin(t * 3)
    g = cairo.RadialGradient(cx, base - 420, 10, cx, base - 420, 220); g.add_color_stop_rgba(0, *PINK, 0.35 * pr * a); g.add_color_stop_rgba(1, *PINK, 0)
    cr.set_source(g); cr.new_path(); cr.arc(cx, base - 420, 220, 0, 2 * math.pi); cr.fill()
    text(cr, "?", cx, base - 340, 240, PINK, stroke=0, alpha=(0.5 + 0.5 * pr) * a)
    random.seed(5)
    for i in range(14):  # rubble
        rx = cx - 210 + random.uniform(0, 420); ry = base - random.uniform(0, 170); r = random.uniform(30, 60)
        cr.new_path()
        for j in range(6):
            aa = j * math.pi / 3 + random.uniform(-0.3, 0.3); (cr.move_to if j == 0 else cr.line_to)(rx + math.cos(aa) * r, ry + math.sin(aa) * r * 0.8)
        cr.close_path(); cr.set_source_rgba(*(stone if i % 2 else (0.24, 0.28, 0.31)), a); cr.fill()

def note(cr, x, y, w, h, rot, a, c=(0.97, 0.93, 0.70), label=None, lc=INK, size=34):
    cr.save(); cr.translate(x, y); cr.rotate(rot)
    cr.rectangle(-w / 2 + 6, -h / 2 + 8, w, h); cr.set_source_rgba(0, 0, 0, 0.35 * a); cr.fill()
    cr.rectangle(-w / 2, -h / 2, w, h); cr.set_source_rgba(*c, a); cr.fill()
    if label: text(cr, label, 0, size * 0.36, size, lc, FONT2, stroke=0, alpha=a, maxw=w - 16)
    else:
        for j in range(3):
            cr.new_path(); cr.move_to(-w / 2 + 14, -h / 2 + 22 + j * 18); cr.line_to(w / 2 - 14 - (j % 2) * 30, -h / 2 + 22 + j * 18)
            cr.set_source_rgba(*INK, 0.45 * a); cr.set_line_width(4); cr.stroke()
    cr.restore()

def pin(cr, x, y, a):
    cr.new_path(); cr.arc(x, y, 11, 0, 2 * math.pi); cr.set_source_rgba(0.85, 0.12, 0.15, a); cr.fill()
    cr.new_path(); cr.arc(x - 3, y - 3, 4, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, 0.6 * a); cr.fill()

def mini_house(cr, x, y, s, a, c=(0.25, 0.30, 0.38)):
    cr.save(); cr.translate(x, y); cr.scale(s, s)
    cr.rectangle(-50, -40, 100, 40); cr.set_source_rgba(*c, a); cr.fill()
    cr.new_path(); cr.move_to(-62, -40); cr.line_to(0, -80); cr.line_to(62, -40); cr.close_path(); cr.fill()
    cr.rectangle(-12, -24, 24, 24); cr.set_source_rgba(1, 0.85, 0.5, a); cr.fill()
    cr.restore()

def m_board(cr, t, k, a=1.0):
    """Conspiracy cork board: pinned notes and photos linked by red string (original drawing)."""
    x0, y0, w, h = 120, 780, 840, 560
    rrect(cr, x0 - 18, y0 - 18, w + 36, h + 36, 14); cr.set_source_rgba(0.30, 0.20, 0.12, a); cr.fill()
    cr.rectangle(x0, y0, w, h); cr.set_source_rgba(0.62, 0.45, 0.28, a); cr.fill()
    random.seed(11)
    for _ in range(160):
        cr.new_path(); cr.arc(x0 + random.uniform(0, w), y0 + random.uniform(0, h), random.uniform(1.5, 3.5), 0, 2 * math.pi)
        cr.set_source_rgba(0.45, 0.31, 0.18, 0.6 * a); cr.fill()
    cx, cy = 540, 1060
    items = [(250, 870, 150, 110, -0.08, None, "photo"), (830, 870, 150, 110, 0.07, None, "photo"),
             (240, 1240, 140, 100, 0.06, "J?", None), (420, 1265, 140, 100, -0.05, "L?", None),
             (840, 1235, 150, 110, -0.06, "6", None), (690, 1265, 120, 90, 0.08, None, None),
             (380, 880, 120, 90, 0.05, None, None), (690, 880, 120, 90, -0.06, None, None)]
    p = ease((k - 0.1) * 2.2)
    for (x, y, ww, hh, r, lab, kind) in items:  # red string from the centre note
        ex, ey = cx + (x - cx) * p, cy + (y - cy) * p
        cr.new_path(); cr.move_to(cx, cy); cr.line_to(ex, ey); cr.set_source_rgba(0.85, 0.10, 0.12, a); cr.set_line_width(4); cr.stroke()
    for (x, y, ww, hh, r, lab, kind) in items:
        if kind == "photo":
            note(cr, x, y, ww, hh, r, a, c=(0.95, 0.95, 0.95), label=" ")
            cr.save(); cr.translate(x, y); cr.rotate(r); cr.rectangle(-ww / 2 + 10, -hh / 2 + 10, ww - 20, hh - 30); cr.set_source_rgba(0.18, 0.28, 0.36, a); cr.fill()
            mini_house(cr, 0, hh / 2 - 22, 0.6, a, (0.08, 0.12, 0.16)); cr.restore()
        else:
            note(cr, x, y, ww, hh, r, a, label=lab, size=60)
        pin(cr, x, y - hh / 2 + 12, a)
    note(cr, cx, cy, 330, 120, -0.03, a, c=(1, 1, 1), label="IT'S A SIMULATION", lc=(0.75, 0.05, 0.10), size=40)
    pin(cr, cx, cy - 48, a)

def m_house(cr, t, k, a=1.0):
    """Generic suburban house with palms, a sale sign and a garage glowing inside (original drawing)."""
    base = 1380
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.05, 0.12, 0.08, a); cr.fill()
    for px, s in ((120, 1.0), (960, 0.85)):
        cr.save(); cr.translate(px, base); cr.scale(s, s)
        cr.new_path(); cr.move_to(-8, 0); cr.curve_to(-20, -150, 10, -330, 24, -460); cr.line_to(36, -458); cr.curve_to(24, -330, 8, -150, 10, 0); cr.close_path()
        cr.set_source_rgba(0.06, 0.04, 0.10, a); cr.fill()
        for j in range(6):
            ang = -math.pi / 2 + (j - 2.5) * 0.6 + math.sin(t * 1.2 + j) * 0.05
            cr.new_path(); cr.move_to(30, -460); ex, ey = 30 + math.cos(ang) * 200, -460 + math.sin(ang) * 200 + 100
            cr.curve_to(30 + math.cos(ang) * 90, -460 + math.sin(ang) * 120, ex - 15, ey - 50, ex, ey)
            cr.set_line_width(20); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
        cr.restore()
    hx, hw, hh = 250, 600, 300
    cr.rectangle(hx, base - hh, hw, hh); cr.set_source_rgba(0.88, 0.84, 0.76, a); cr.fill()
    cr.new_path(); cr.move_to(hx - 40, base - hh); cr.line_to(hx + hw / 2, base - hh - 150); cr.line_to(hx + hw + 40, base - hh); cr.close_path()
    cr.set_source_rgba(0.55, 0.22, 0.20, a); cr.fill()
    for wx in (hx + 60, hx + 190):
        cr.rectangle(wx, base - 230, 90, 80); cr.set_source_rgba(1, 0.85, 0.5, 0.9 * a); cr.fill()
        cr.new_path(); cr.move_to(wx + 45, base - 230); cr.line_to(wx + 45, base - 150); cr.set_source_rgba(0.88, 0.84, 0.76, a); cr.set_line_width(6); cr.stroke()
    gx, gw, gh = hx + 330, 230, 200
    cr.rectangle(gx, base - gh, gw, gh); cr.set_source_rgba(0.04, 0.03, 0.05, a); cr.fill()
    pr = 0.6 + 0.4 * math.sin(t * 2.5)
    g = cairo.LinearGradient(0, base - gh, 0, base); g.add_color_stop_rgba(0, 0.85, 0.10, 0.15, 0.15 * a); g.add_color_stop_rgba(1, 0.85, 0.10, 0.15, 0.55 * pr * a)
    cr.rectangle(gx, base - gh, gw, gh); cr.set_source(g); cr.fill()
    op = 0.75 - 0.35 * ease(k * 2)  # garage door slides up
    cr.rectangle(gx, base - gh, gw, gh * op); cr.set_source_rgba(0.75, 0.72, 0.66, a); cr.fill()
    for j in range(1, 6):
        y = base - gh + j * gh * op / 6; cr.new_path(); cr.move_to(gx, y); cr.line_to(gx + gw, y); cr.set_source_rgba(0.55, 0.52, 0.48, a); cr.set_line_width(3); cr.stroke()
    sx, sy = 190, base + 40
    cr.rectangle(sx - 6, sy - 200, 12, 200); cr.set_source_rgba(0.9, 0.9, 0.9, a); cr.fill()
    rrect(cr, sx - 120, sy - 260, 240, 90, 10); cr.set_source_rgba(*PINK, a); cr.fill()
    text(cr, "DREAM HOUSE", sx, sy - 202, 34, WHITE, stroke=0, alpha=a, maxw=220)

def m_ufo_photo(cr, t, k, a=1.0):
    """Faded instant photo pinned to a wall: palm-tree house with a UFO overhead (original drawing)."""
    cr.save(); cr.translate(W / 2, 1090); cr.rotate(-0.05 + 0.03 * math.sin(t * 0.8))
    rrect(cr, -290, -330, 580, 660, 8); cr.set_source_rgba(0, 0, 0, 0.4 * a); cr.fill()
    rrect(cr, -280, -340, 560, 660, 8); cr.set_source_rgba(0.95, 0.93, 0.88, a); cr.fill()
    cr.rectangle(-250, -310, 500, 480)
    g = cairo.LinearGradient(0, -310, 0, 170); g.add_color_stop_rgba(0, 0.10, 0.10, 0.25, a); g.add_color_stop_rgba(1, 0.55, 0.35, 0.40, a)
    cr.set_source(g); cr.fill()
    cr.save(); cr.rectangle(-250, -310, 500, 480); cr.clip()
    uy = -190 + 10 * math.sin(t * 2); ux = 20 + 15 * math.sin(t * 0.9)
    bg_ = cairo.LinearGradient(0, uy, 0, 170); bg_.add_color_stop_rgba(0, 0.6, 1, 0.9, 0.55 * a); bg_.add_color_stop_rgba(1, 0.6, 1, 0.9, 0.05)
    cr.new_path(); cr.move_to(ux - 40, uy + 20); cr.line_to(ux + 40, uy + 20); cr.line_to(ux + 140, 170); cr.line_to(ux - 140, 170); cr.close_path(); cr.set_source(bg_); cr.fill()
    cr.save(); cr.translate(ux, uy); cr.scale(1, 0.32); cr.new_path(); cr.arc(0, 0, 120, 0, 2 * math.pi); cr.restore(); cr.set_source_rgba(0.75, 0.78, 0.82, a); cr.fill()
    cr.save(); cr.translate(ux, uy - 18); cr.scale(1, 0.7); cr.new_path(); cr.arc(0, 0, 50, math.pi, 2 * math.pi); cr.restore(); cr.set_source_rgba(*TEAL, 0.9 * a); cr.fill()
    for i in range(5):
        on = 0.5 + 0.5 * math.sin(t * 6 + i)
        cr.new_path(); cr.arc(ux - 80 + i * 40, uy + 8, 8, 0, 2 * math.pi); cr.set_source_rgba(*ORANGE, (0.4 + 0.6 * on) * a); cr.fill()
    cr.rectangle(-250, 110, 500, 60); cr.set_source_rgba(0.08, 0.14, 0.10, a); cr.fill()
    mini_house(cr, 20, 112, 1.6, a, (0.10, 0.10, 0.16))
    for px in (-180, 190):
        cr.save(); cr.translate(px, 112)
        cr.new_path(); cr.move_to(-4, 0); cr.curve_to(-10, -80, 6, -160, 12, -210); cr.line_to(20, -208); cr.curve_to(14, -160, 4, -80, 6, 0); cr.close_path()
        cr.set_source_rgba(0.05, 0.05, 0.10, a); cr.fill()
        for j in range(5):
            ang = -math.pi / 2 + (j - 2) * 0.7
            cr.new_path(); cr.move_to(16, -210); cr.line_to(16 + math.cos(ang) * 90, -210 + math.sin(ang) * 90 + 50); cr.set_line_width(12); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
        cr.restore()
    cr.restore()
    cr.rectangle(-250, -310, 500, 480); cr.set_source_rgba(1, 0.85, 0.6, 0.12 * a); cr.fill()  # faded film
    text(cr, "2021", 0, 270, 64, (0.15, 0.15, 0.25), FONT2, stroke=0, alpha=a)
    rrect(cr, -80, -360, 160, 44, 4); cr.set_source_rgba(0.95, 0.90, 0.60, 0.8 * a); cr.fill()  # tape
    cr.restore()

def m_clones(cr, t, k, a=1.0):
    """Identical pedestrians in a row; one flickers through a wall (original drawing)."""
    base = 1380
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.06, 0.06, 0.10, a); cr.fill()
    cr.rectangle(800, base - 330, 70, 330); cr.set_source_rgba(0.35, 0.38, 0.45, a); cr.fill()
    for i in range(5):
        x = 140 + i * 165 + (t * 30 % 40 if i == 4 else 0)
        al = a * (0.35 + 0.35 * (math.sin(t * 9) > 0)) if i == 4 else a
        bob = math.sin(t * 6) * 6
        cr.new_path(); cr.arc(x, base - 250 + bob, 34, 0, 2 * math.pi); cr.set_source_rgba(*TEAL, al); cr.fill()
        rrect(cr, x - 44, base - 205 + bob, 88, 130, 30); cr.fill()
        cr.rectangle(x - 34, base - 90 + bob, 26, 90 - bob); cr.fill(); cr.rectangle(x + 8, base - 90 + bob, 26, 90 - bob); cr.fill()

MOTIFS = {"skeleton": m_skeleton, "diver": m_diver, "shipwreck": m_shipwreck, "tentacles": m_tentacles, "kraken": m_kraken,
          "stars": m_stars, "car": m_car, "money": m_money, "phone": m_phone, "trophy": m_trophy,
          "crab": m_crab, "crab_drop": m_crab_drop, "station": m_station, "terminal": m_terminal,
          "cat": m_cat, "cat_vanish": m_cat_vanish, "cat_small": m_cat_small, "graves": m_graves, "candles": m_candles,
          "magazine": m_magazine, "book": m_book, "radio": m_radio, "waveform": m_waveform, "signs": m_signs,
          "lighthouse": m_lighthouse, "ruins": m_ruins, "door": m_door,
          "board": m_board, "house": m_house, "ufo_photo": m_ufo_photo, "clones": m_clones}

# ---- Vice City portal Short (2026-12-28): tower, powerlines, clock, reactor, portal, club, loot ----
def lattice(cr, x, top, base, hw_top, hw_base, a, c=TEAL, lw=5, rungs=8):
    cr.set_source_rgba(*c, a); cr.set_line_width(lw)
    cr.new_path(); cr.move_to(x - hw_base, base); cr.line_to(x - hw_top, top); cr.move_to(x + hw_base, base); cr.line_to(x + hw_top, top); cr.stroke()
    for j in range(rungs):
        y0 = base - (base - top) * j / rungs; y1 = base - (base - top) * (j + 1) / rungs
        w0 = hw_base + (hw_top - hw_base) * j / rungs; w1 = hw_base + (hw_top - hw_base) * (j + 1) / rungs
        cr.new_path(); cr.move_to(x - w0, y0); cr.line_to(x + w1, y1); cr.move_to(x + w0, y0); cr.line_to(x - w1, y1); cr.move_to(x - w1, y1); cr.line_to(x + w1, y1)
        cr.set_line_width(lw * 0.6); cr.stroke()

def m_tower(cr, t, k, a=1.0):
    """Lattice radio tower with a lit control room and an old TV flashing on (original drawing)."""
    base = 1400
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.03, 0.05, 0.08, a); cr.fill()
    lattice(cr, 540, 850, base, 70, 190, 0.9 * a, rungs=7)
    lattice(cr, 540, 650, 790, 8, 30, 0.9 * a, rungs=4)
    on = 0.5 + 0.5 * math.sin(t * 5)
    cr.new_path(); cr.arc(540, 646, 14, 0, 2 * math.pi); cr.set_source_rgba(*PINK, (0.3 + 0.7 * on) * a); cr.fill()
    rrect(cr, 400, 780, 280, 110, 10); cr.set_source_rgba(0.05, 0.09, 0.14, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, a); cr.set_line_width(5); cr.stroke()
    tv = ease((k - 0.35) * 4); flick = 0.75 + 0.25 * math.sin(t * 23)
    rrect(cr, 430, 802, 110, 70, 8); cr.set_source_rgba(0.15, 0.15, 0.18, a); cr.fill()
    rrect(cr, 440, 810, 90, 54, 6); cr.set_source_rgba(1.0 * tv + 0.1, 0.31 * tv + 0.1, 0.6 * tv + 0.12, a * (0.5 + 0.5 * flick * tv)); cr.fill()
    if tv > 0.2:  # neon palm on the TV
        cr.set_source_rgba(1, 1, 1, tv * a); cr.set_line_width(3); cr.new_path(); cr.move_to(485, 858); cr.line_to(488, 825); cr.stroke()
        for d in (-1, 1):
            cr.new_path(); cr.move_to(488, 825); cr.curve_to(488 + d * 10, 816, 488 + d * 22, 820, 488 + d * 26, 832); cr.stroke()
    lv = ease(k * 4)  # lever flips
    cr.rectangle(600, 810, 40, 60); cr.set_source_rgba(0.2, 0.25, 0.3, a); cr.fill()
    cr.new_path(); cr.move_to(620, 840); cr.line_to(620 + 22 * math.sin(-0.8 + 1.6 * lv), 840 - 26 * math.cos(-0.8 + 1.6 * lv))
    cr.set_source_rgba(*ORANGE, a); cr.set_line_width(7); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
    for i in range(3):  # signal rings
        r = ((t * 120 + i * 90) % 270) + 20
        cr.new_path(); cr.arc(540, 646, r, -math.pi * 0.85, -math.pi * 0.15); cr.set_source_rgba(*TEAL, a * 0.6 * (1 - r / 290)); cr.set_line_width(4); cr.stroke()

SUB_LETTERS = ["L", "iF", "Ei", "S", "P", "A", "Ss", "iN", "G", "ME", "B", "Y"]
def pylon(cr, x, base, s, a):
    cr.save(); cr.translate(x, base); cr.scale(s, s)
    lattice(cr, 0, -520, 0, 18, 70, a, c=(0.55, 0.65, 0.75), lw=6, rungs=6)
    cr.set_source_rgba(0.55, 0.65, 0.75, a); cr.set_line_width(7)
    for y, w in ((-440, 130), (-360, 100)):
        cr.new_path(); cr.move_to(-w, y); cr.line_to(w, y); cr.stroke()
    cr.restore()

def m_powerlines(cr, t, k, a=1.0):
    """Pylons with energy racing along the wires and 12 substations lighting up their letters."""
    pyl = [(120, 1160, 0.95), (420, 1060, 0.7), (660, 990, 0.52), (850, 940, 0.4), (1000, 905, 0.31)]
    tips = []
    for x, b, s in pyl:
        pylon(cr, x, b, s, a); tips.append([(x + dx * s, b - 440 * s) for dx in (-130, 130)] + [(x + dx * s, b - 360 * s) for dx in (-100, 100)])
    for wi in range(4):
        for i in range(len(pyl) - 1):
            (x0, y0), (x1, y1) = tips[i][wi], tips[i + 1][wi]; sag = 40 * pyl[i][2]
            cr.new_path(); cr.move_to(x0, y0); cr.curve_to(x0 + (x1 - x0) / 3, y0 + sag, x0 + 2 * (x1 - x0) / 3, y1 + sag, x1, y1)
            cr.set_source_rgba(0.6, 0.7, 0.8, 0.7 * a); cr.set_line_width(2.5); cr.stroke()
            u = (t * 0.9 + wi * 0.25 + i * 0.13) % 1.0
            px = (1-u)**3*x0 + 3*(1-u)**2*u*(x0+(x1-x0)/3) + 3*(1-u)*u*u*(x0+2*(x1-x0)/3) + u**3*x1
            py = (1-u)**3*y0 + 3*(1-u)**2*u*(y0+sag) + 3*(1-u)*u*u*(y1+sag) + u**3*y1
            g = cairo.RadialGradient(px, py, 1, px, py, 22); g.add_color_stop_rgba(0, *TEAL, a); g.add_color_stop_rgba(1, *TEAL, 0)
            cr.set_source(g); cr.new_path(); cr.arc(px, py, 22, 0, 2 * math.pi); cr.fill()
    lit = int(ease(k * 1.15) * 12 + 0.001)
    for i, L in enumerate(SUB_LETTERS):
        x = 52 + i * 83; y = 1200
        rrect(cr, x, y, 76, 92, 8); cr.set_source_rgba(0.06, 0.10, 0.16, 0.95 * a); cr.fill_preserve()
        on = i < lit
        cr.set_source_rgba(*(TEAL if on else (0.3, 0.38, 0.45)), a); cr.set_line_width(3); cr.stroke()
        if on:
            text(cr, L, x + 38, y + 60, 40, (0.45, 0.75, 1.0), stroke=0, alpha=a, maxw=66)
        text(cr, str(i + 1), x + 38, y - 12, 22, (0.7, 0.8, 0.9), FONT2, stroke=0, alpha=0.8 * a)

def m_clock(cr, t, k, a=1.0, cx=540, cy=1110, r=200):
    """Retro clock whose hands spin fast (the old clock-speed cheat)."""
    cr.new_path(); cr.arc(cx, cy, r + 26, 0, 2 * math.pi); cr.set_source_rgba(*PINK, a); cr.fill()
    cr.new_path(); cr.arc(cx, cy, r, 0, 2 * math.pi); cr.set_source_rgba(0.95, 0.93, 0.88, a); cr.fill()
    for i in range(12):
        ang = i * math.pi / 6; L = 30 if i % 3 == 0 else 16
        cr.new_path(); cr.move_to(cx + math.cos(ang) * (r - 14), cy + math.sin(ang) * (r - 14)); cr.line_to(cx + math.cos(ang) * (r - 14 - L), cy + math.sin(ang) * (r - 14 - L))
        cr.set_source_rgba(*INK, a); cr.set_line_width(8 if i % 3 == 0 else 4); cr.stroke()
    m = t * 9.0; h = m / 12
    for ang, L, lw, c in ((h, r * 0.5, 14, INK), (m, r * 0.78, 9, INK)):
        cr.new_path(); cr.move_to(cx, cy); cr.line_to(cx + math.sin(ang) * L, cy - math.cos(ang) * L); cr.set_source_rgba(*c, a); cr.set_line_width(lw); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
    for j in range(1, 6):  # motion blur trail on minute hand
        ang = m - j * 0.12
        cr.new_path(); cr.move_to(cx, cy); cr.line_to(cx + math.sin(ang) * r * 0.78, cy - math.cos(ang) * r * 0.78); cr.set_source_rgba(*INK, a * 0.25 / j); cr.set_line_width(9); cr.stroke()
    cr.new_path(); cr.arc(cx, cy, 16, 0, 2 * math.pi); cr.set_source_rgba(*ORANGE, a); cr.fill()
    for i in range(3):  # speed arcs
        rr = r + 60 + i * 30; st = -t * 4 + i
        cr.new_path(); cr.arc(cx, cy, rr, st, st + 1.2); cr.set_source_rgba(*TEAL, a * (0.6 - i * 0.15)); cr.set_line_width(6); cr.stroke()

def m_reactor(cr, t, k, a=1.0):
    """Night power station: cooling tower and a reactor block marked 2 with a glowing door."""
    base = 1400
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.03, 0.04, 0.06, a); cr.fill()
    cr.new_path(); cr.move_to(90, base); cr.curve_to(170, base - 220, 170, base - 380, 130, base - 560); cr.line_to(400, base - 560); cr.curve_to(360, base - 380, 360, base - 220, 440, base); cr.close_path()
    cr.set_source_rgba(0.16, 0.19, 0.24, a); cr.fill()
    for i in range(5):  # steam
        yy = base - 600 - ((t * 40 + i * 70) % 350); rr = 60 + ((t * 40 + i * 70) % 350) * 0.25
        cr.new_path(); cr.arc(265 + math.sin(t + i) * 30, yy, rr, 0, 2 * math.pi); cr.set_source_rgba(0.7, 0.75, 0.8, 0.10 * a); cr.fill()
    bx, bw, bh = 500, 480, 380
    cr.rectangle(bx, base - bh, bw, bh); cr.set_source_rgba(0.12, 0.14, 0.18, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, 0.6 * a); cr.set_line_width(4); cr.stroke()
    text(cr, "2", bx + 120, base - 210, 170, ORANGE, stroke=0, alpha=a)
    pr = 0.5 + 0.5 * math.sin(t * 4); op = ease(k * 2)
    dx, dw, dh = bx + 270, 150, 240
    g = cairo.RadialGradient(dx + dw / 2, base - dh / 2, 10, dx + dw / 2, base - dh / 2, 260)
    g.add_color_stop_rgba(0, *TEAL, (0.4 + 0.4 * pr) * op * a); g.add_color_stop_rgba(1, *TEAL, 0)
    cr.set_source(g); cr.rectangle(dx - 200, base - dh - 200, dw + 400, dh + 200); cr.fill()
    cr.rectangle(dx, base - dh, dw, dh); cr.set_source_rgba(0.1 + 0.8 * op, 0.3 + 0.65 * op, 0.35 + 0.6 * op, a); cr.fill()
    for i in range(6):  # hazard stripes
        cr.new_path(); cr.move_to(bx + i * 80, base - bh); cr.line_to(bx + i * 80 + 40, base - bh); cr.line_to(bx + i * 80 + 20, base - bh + 30); cr.line_to(bx + i * 80 - 20, base - bh + 30); cr.close_path()
        cr.set_source_rgba(*ORANGE, 0.8 * a); cr.fill()

def m_portal(cr, t, k, a=1.0, cx=540, cy=1075):
    """Swirling portal with a blocky retro neon skyline inside (original drawing)."""
    R = 295 * (0.4 + 0.6 * ease(k * 2.5 + 0.3))
    cr.save(); cr.translate(cx, cy); cr.scale(1, 1.15)
    cr.new_path(); cr.arc(0, 0, R, 0, 2 * math.pi); cr.save(); cr.clip()
    g = cairo.LinearGradient(0, -R, 0, R); g.add_color_stop_rgba(0, 0.35, 0.10, 0.45, a); g.add_color_stop_rgba(0.6, 1.0, 0.45, 0.55, a); g.add_color_stop_rgba(1, 0.15, 0.05, 0.2, a)
    cr.set_source(g); cr.paint()
    cr.new_path(); cr.arc(0, 40, 110, math.pi, 2 * math.pi); cr.close_path(); cr.set_source_rgba(1, 0.85, 0.45, a); cr.fill()
    for i, (x, w, h) in enumerate(((-300, 90, 180), (-210, 70, 260), (-140, 110, 150), (-30, 60, 300), (30, 90, 200), (120, 70, 240), (190, 120, 170))):
        cr.rectangle(x, 60 - h, w, h + 400); cr.set_source_rgba(0.12, 0.04, 0.16, a); cr.fill()
        cr.rectangle(x, 60 - h, w, 8); cr.set_source_rgba(*(TEAL if i % 2 else PINK), a); cr.fill()
    for j in range(0, 9):  # retro grid floor
        cr.new_path(); cr.move_to(-R, 60 + j * j * 6); cr.line_to(R, 60 + j * j * 6); cr.set_source_rgba(*TEAL, 0.6 * a); cr.set_line_width(2); cr.stroke()
    for j in range(-8, 9):
        cr.new_path(); cr.move_to(j * 20, 60); cr.line_to(j * 90, 560); cr.stroke()
    cr.restore()
    for i in range(3):  # spinning rings
        cr.save(); cr.rotate(t * (1.2 + i * 0.5) * (1 if i % 2 else -1))
        cr.new_path(); cr.arc(0, 0, R + 8 + i * 18, 0, math.pi * 1.4); cr.set_source_rgba(*(TEAL, PINK, ORANGE)[i], 0.85 * a); cr.set_line_width(10 - i * 2); cr.stroke()
        cr.restore()
    random.seed(11)
    for i in range(40):  # sparks spiraling in
        ph = random.uniform(0, 6.28); sp = random.uniform(0.3, 0.7); u = (t * sp + random.random()) % 1.0
        rr = R + 120 * (1 - u); ang = ph + u * 3
        cr.new_path(); cr.arc(math.cos(ang) * rr, math.sin(ang) * rr, 5 * (1 - u) + 2, 0, 2 * math.pi); cr.set_source_rgba(*(TEAL if i % 2 else PINK), a * u); cr.fill()
    cr.restore()

def low_palm(cr, x, base, s, a, c=(0.10, 0.55, 0.40)):
    cr.save(); cr.translate(x, base); cr.scale(s, s)
    cr.new_path(); cr.move_to(-14, 0); cr.line_to(-4, -380); cr.line_to(14, -380); cr.line_to(16, 0); cr.close_path(); cr.set_source_rgba(0.45, 0.30, 0.20, a); cr.fill()
    for j in range(6):
        ang = -math.pi / 2 + (j - 2.5) * 0.62
        ex, ey = 5 + math.cos(ang) * 190, -380 + math.sin(ang) * 190 + 90
        cr.new_path(); cr.move_to(5, -380); cr.line_to(5 + math.cos(ang - 0.25) * 90, -380 + math.sin(ang - 0.25) * 90); cr.line_to(ex, ey); cr.close_path()
        cr.set_source_rgba(*c, a); cr.fill()
    cr.restore()

def m_club(cr, t, k, a=1.0):
    """Chunky low-poly retro nightclub front with a neon sign (generic, not any real logo)."""
    base = 1400
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.08, 0.06, 0.12, a); cr.fill()
    bx, bw, bh = 220, 640, 480
    cr.rectangle(bx, base - bh, bw, bh); cr.set_source_rgba(0.85, 0.80, 0.70, a); cr.fill()
    cr.rectangle(bx - 30, base - bh - 40, bw + 60, 40); cr.set_source_rgba(0.75, 0.68, 0.58, a); cr.fill()
    fl = 1.0 if math.sin(t * 7) > -0.85 else 0.35
    rrect(cr, bx + 120, base - bh + 30, 400, 110, 20); cr.set_source_rgba(0.1, 0.05, 0.15, a); cr.fill_preserve(); cr.set_source_rgba(*PINK, a * fl); cr.set_line_width(6); cr.stroke()
    text(cr, "CLUB", 540, base - bh + 115, 84, PINK, stroke=0, alpha=a * fl)
    for i, wx in enumerate((bx + 60, bx + 250, bx + 440)):  # upstairs windows
        lit = 0.9 if i != 1 else 0.6 + 0.4 * math.sin(t * 3)
        cr.rectangle(wx, base - bh + 180, 140, 90); cr.set_source_rgba(1, 0.75, 0.4, lit * a); cr.fill()
    cr.new_path(); cr.arc(bx + 320, base - bh + 220, 18, 0, 2 * math.pi); cr.rectangle(bx + 300, base - bh + 238, 40, 32); cr.set_source_rgba(0.1, 0.05, 0.1, a); cr.fill()
    cr.rectangle(bx + 250, base - 170, 140, 170); cr.set_source_rgba(0.05, 0.03, 0.08, a); cr.fill()
    g = cairo.LinearGradient(0, base - 170, 0, base); g.add_color_stop_rgba(0, *TEAL, 0.2 * a); g.add_color_stop_rgba(1, *PINK, 0.6 * a)
    cr.rectangle(bx + 250, base - 170, 140, 170); cr.set_source(g); cr.fill()
    cr.new_path(); cr.move_to(bx, base - 200); cr.line_to(bx + bw, base - 200); cr.set_source_rgba(*TEAL, a); cr.set_line_width(8); cr.stroke()
    low_palm(cr, 120, base, 1.0, a); low_palm(cr, 960, base, 1.1, a, (0.12, 0.60, 0.50))

def m_loot(cr, t, k, a=1.0):
    """Hawaiian palm-print shirt and a chopper motorbike (generic drawings)."""
    s1 = back(k * 3); s2 = back((k - 0.3) * 3)
    if s1 > 0:
        cr.save(); cr.translate(300, 1080); cr.scale(s1, s1); cr.rotate(-0.06)
        cr.new_path(); cr.move_to(-70, -170); cr.line_to(-200, -120); cr.line_to(-250, -10); cr.line_to(-170, 20); cr.line_to(-140, -40); cr.line_to(-140, 190)
        cr.line_to(140, 190); cr.line_to(140, -40); cr.line_to(170, 20); cr.line_to(250, -10); cr.line_to(200, -120); cr.line_to(70, -170); cr.line_to(0, -110); cr.close_path()
        cr.set_source_rgba(0.35, 0.72, 0.92, a); cr.fill_preserve(); cr.save(); cr.clip()
        random.seed(4)
        for i in range(14):
            x, y = random.uniform(-230, 230), random.uniform(-160, 190); r = random.uniform(0, 6.28)
            cr.save(); cr.translate(x, y); cr.rotate(r)
            for d in (-1, 1):
                cr.new_path(); cr.move_to(0, 0); cr.curve_to(d * 15, -20, d * 40, -20, d * 55, 5); cr.curve_to(d * 35, -5, d * 15, -2, 0, 0); cr.set_source_rgba(0.05, 0.45, 0.42, a); cr.fill()
            cr.restore()
            if i % 3 == 0:
                cr.new_path(); cr.arc(x + 20, y + 20, 11, 0, 2 * math.pi); cr.set_source_rgba(*PINK, a); cr.fill()
        cr.restore()
        cr.set_source_rgba(1, 1, 1, 0.8 * a); cr.set_line_width(5); cr.stroke()
        cr.new_path(); cr.move_to(0, -110); cr.line_to(0, 190); cr.set_source_rgba(1, 1, 1, 0.7 * a); cr.set_line_width(4); cr.stroke()
        for y in (-40, 40, 120):
            cr.new_path(); cr.arc(14, y, 6, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, a); cr.fill()
        cr.restore()
    if s2 > 0:
        cr.save(); cr.translate(780, 1140); cr.scale(s2 * 0.95, s2 * 0.95)
        for wx, rr in ((-150, 70), (170, 80)):
            cr.new_path(); cr.arc(wx, 60, rr, 0, 2 * math.pi); cr.set_source_rgba(*INK, a); cr.fill()
            cr.new_path(); cr.arc(wx, 60, rr - 18, 0, 2 * math.pi); cr.set_source_rgba(0.75, 0.78, 0.82, a); cr.set_line_width(6); cr.stroke()
        cr.set_source_rgba(0.75, 0.78, 0.82, a); cr.set_line_width(10); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.new_path(); cr.move_to(170, 60); cr.line_to(80, -150); cr.line_to(50, -175); cr.stroke()
        cr.new_path(); cr.move_to(-150, 60); cr.line_to(-40, 30); cr.line_to(90, 0); cr.stroke()
        cr.new_path(); cr.move_to(-20, -70); cr.curve_to(10, -120, 80, -115, 95, -70); cr.line_to(-20, -55); cr.close_path(); cr.set_source_rgba(0.08, 0.08, 0.1, a); cr.fill()
        star_path(cr, 40, -85, 18); cr.set_source_rgba(1, 1, 1, a); cr.fill()
        cr.new_path(); cr.move_to(-130, -40); cr.curve_to(-90, -70, -50, -60, -30, -45); cr.line_to(-60, -20); cr.line_to(-130, -25); cr.close_path(); cr.set_source_rgba(0.35, 0.2, 0.12, a); cr.fill()
        cr.rectangle(-60, -30, 90, 60); cr.set_source_rgba(0.5, 0.52, 0.56, a); cr.fill()
        cr.new_path(); cr.move_to(-40, 30); cr.line_to(-200, 20); cr.set_source_rgba(0.75, 0.78, 0.82, a); cr.set_line_width(12); cr.stroke()
        cr.restore()

MOTIFS.update({"tower": m_tower, "powerlines": m_powerlines, "clock": m_clock, "reactor": m_reactor, "portal": m_portal, "club": m_club, "loot": m_loot})

# ---- swamp cryptid set (original drawings) ----
FUR = (0.20, 0.13, 0.09); FUR_HI = (0.36, 0.24, 0.15)

def ape(cr, t, a, cx, cy, s, step=True, eyes=True):
    """Generic hunched swamp cryptid silhouette (feet at cy), shaggy outline, glowing eyes."""
    cr.save(); cr.translate(cx, cy); cr.scale(s, s)
    sw = math.sin(t * 3) * 10 if step else 0
    cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.set_line_join(cairo.LINE_JOIN_ROUND)
    for lw, c, al in ((34, TEAL, 0.35), (22, FUR, 1.0)):
        cr.set_line_width(lw); cr.set_source_rgba(*c, al * a)
        cr.new_path(); cr.move_to(-40, -260); cr.line_to(-70 + sw, -120); cr.line_to(-80 - sw, 0); cr.stroke()   # legs
        cr.new_path(); cr.move_to(40, -260); cr.line_to(70 - sw, -120); cr.line_to(80 + sw, 0); cr.stroke()
    random.seed(7)
    pts = []
    for i in range(46):  # shaggy torso+head outline
        ang = math.pi / 2 + i / 46 * 2 * math.pi
        rx, ry = 150, 230
        r = 1 + (0.10 if i % 2 else -0.02) + random.uniform(-0.03, 0.03)
        pts.append((math.cos(ang) * rx * r, -420 + math.sin(ang) * ry * r))
    cr.new_path(); cr.move_to(*pts[0])
    for p in pts[1:]: cr.line_to(*p)
    cr.close_path()
    cr.new_sub_path(); cr.arc(0, -650, 88, 0, 2 * math.pi)
    cr.set_source_rgba(*TEAL, 0.45 * a); cr.set_line_width(14); cr.stroke_preserve()
    cr.set_source_rgba(*FUR, a); cr.fill()
    for sg in (-1, 1):  # long arms
        ph = math.sin(t * 3 + (0 if sg > 0 else math.pi)) * 0.12
        cr.save(); cr.translate(sg * 140, -560); cr.rotate(sg * (0.12 + ph))
        cr.new_path(); cr.move_to(-30, 0); cr.curve_to(-50, 150, -40, 300, -20, 380); cr.line_to(30, 380); cr.curve_to(40, 300, 45, 150, 30, 0); cr.close_path()
        cr.set_source_rgba(*FUR_HI, a); cr.fill()
        cr.restore()
    for i in range(18):  # fur strokes
        x = random.uniform(-110, 110); y = random.uniform(-600, -230)
        cr.new_path(); cr.move_to(x, y); cr.line_to(x + random.uniform(-12, 12), y + 40); cr.set_source_rgba(*FUR_HI, 0.8 * a); cr.set_line_width(5); cr.stroke()
    cr.new_path(); cr.save(); cr.translate(0, -630); cr.scale(1, 0.85); cr.arc(0, 0, 62, 0, 2 * math.pi); cr.restore(); cr.set_source_rgba(0.42, 0.30, 0.22, a); cr.fill()  # face
    cr.new_path(); cr.move_to(-30, -598); cr.curve_to(-10, -588, 10, -588, 30, -598); cr.set_source_rgba(0.08, 0.05, 0.03, a); cr.set_line_width(6); cr.stroke()  # mouth
    cr.new_path(); cr.move_to(-70, -680); cr.curve_to(-30, -700, 30, -700, 70, -680); cr.set_source_rgba(0.08, 0.05, 0.03, a); cr.set_line_width(22); cr.stroke()  # brow
    if eyes:
        blink = 0.12 if (t % 3.6) < 0.12 else 1.0
        for sg in (-1, 1):
            cr.save(); cr.translate(sg * 34, -655); cr.scale(1, blink)
            g = cairo.RadialGradient(0, 0, 2, 0, 0, 46); g.add_color_stop_rgba(0, 1, 0.55, 0.2, 0.7 * a); g.add_color_stop_rgba(1, 1, 0.55, 0.2, 0)
            cr.set_source(g); cr.new_path(); cr.arc(0, 0, 46, 0, 2 * math.pi); cr.fill()
            cr.new_path(); cr.arc(0, 0, 11, 0, 2 * math.pi); cr.set_source_rgba(1, 0.8, 0.35, a); cr.fill()
            cr.restore()
    cr.restore()

def reeds(cr, t, a, base, skip=None):
    for i in range(18):
        x = 10 + i * 62 + (i % 3) * 10; hh = 110 + (i * 37) % 100; sw = math.sin(t * 1.5 + i) * 10
        if skip and skip[0] < x < skip[1]: continue
        cr.new_path(); cr.move_to(x, base + 10); cr.curve_to(x, base - hh / 2, x + sw, base - hh, x + sw * 1.5, base - hh)
        cr.set_source_rgba(0.08, 0.30, 0.22, a); cr.set_line_width(8); cr.stroke()

def swamp_water(cr, t, a, base):
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.03, 0.10, 0.09, 0.92 * a); cr.fill()
    for i in range(7):
        y = base + 25 + i * 45; x0 = (t * 30 + i * 140) % 300
        cr.new_path(); cr.move_to(x0 + i * 60, y); cr.line_to(x0 + i * 60 + 200, y); cr.set_source_rgba(*TEAL, 0.16 * a); cr.set_line_width(3); cr.stroke()

def m_ape(cr, t, k, a=1.0):
    swamp_water(cr, t, a, 1380)
    ape(cr, t, a, W / 2 + math.sin(t * 0.6) * 30, 1400, 0.82)
    reeds(cr, t, a, 1385, skip=(380, 700))

def m_flyer(cr, t, k, a=1.0):
    """Cork notice board with a hand-made cryptid flyer and tear-off tabs."""
    cr.save(); cr.translate(W / 2, 1060)
    rrect(cr, -420, -330, 840, 640, 24); cr.set_source_rgba(0.55, 0.38, 0.22, a); cr.fill_preserve(); cr.set_source_rgba(0.32, 0.20, 0.10, a); cr.set_line_width(22); cr.stroke()
    note(cr, -300, -250, 160, 120, -0.12, a, (0.55, 0.85, 0.95)); note(cr, 230, 170, 150, 110, 0.10, a, (1, 0.75, 0.85))
    pin(cr, -230, -240, a); pin(cr, 300, 180, a)
    kk = back(k * 3)
    cr.save(); cr.rotate(-0.04 + 0.01 * math.sin(t * 2)); cr.scale(max(0.01, kk), max(0.01, kk))
    cr.rectangle(-240, -290, 480, 590); cr.set_source_rgba(0.97, 0.95, 0.86, a); cr.fill()
    text(cr, "HAVE YOU SEEN", 0, -215, 54, INK, stroke=0, alpha=a)
    text(cr, "SKUNK APE?", 0, -150, 72, (0.75, 0.15, 0.20), stroke=0, alpha=a)
    cr.save(); cr.rectangle(-200, -120, 400, 300); cr.clip()
    cr.rectangle(-200, -120, 400, 300); cr.set_source_rgba(0.15, 0.22, 0.18, a); cr.fill()
    ape(cr, t, a, 0, 200, 0.40, step=False)
    cr.restore()
    for i in range(7):  # tear-off phone tabs
        x = -210 + i * 60
        cr.rectangle(x, 205, 54, 85); cr.set_source_rgba(0.93, 0.90, 0.80, a); cr.fill()
        cr.save(); cr.translate(x + 33, 280); cr.rotate(-math.pi / 2); text(cr, "CALL", 0, 0, 22, INK, stroke=0, alpha=a, anchor="l"); cr.restore()
    cr.set_dash([8, 8]); cr.new_path(); cr.move_to(-215, 205); cr.line_to(215, 205); cr.set_source_rgba(*INK, 0.5 * a); cr.set_line_width(3); cr.stroke(); cr.set_dash([])
    pin(cr, 0, -270, a)
    cr.restore(); cr.restore()

def effigy(cr, t, a, x, base, s, lit):
    cr.save(); cr.translate(x, base); cr.scale(s, s)
    cr.new_path(); cr.move_to(-30, 0); cr.line_to(-20, -420); cr.line_to(20, -420); cr.line_to(32, 0); cr.close_path(); cr.set_source_rgba(0.10, 0.07, 0.05, a); cr.fill()
    for (y, l, d) in ((-380, 140, -1), (-300, 120, 1), (-200, 100, -1)):
        cr.new_path(); cr.move_to(0, y); cr.line_to(d * l, y - 70); cr.set_source_rgba(0.10, 0.07, 0.05, a); cr.set_line_width(14); cr.stroke()
    if lit > 0:
        g = cairo.RadialGradient(0, -240, 10, 0, -240, 220); g.add_color_stop_rgba(0, *ORANGE, 0.5 * lit * a); g.add_color_stop_rgba(1, *ORANGE, 0)
        cr.set_source(g); cr.new_path(); cr.arc(0, -240, 220, 0, 2 * math.pi); cr.fill()
    c = tuple(0.55 * (1 - lit) + o * lit for o in ORANGE)
    cr.set_source_rgba(*c, a); cr.set_line_width(9); cr.set_line_cap(cairo.LINE_CAP_ROUND)
    # carved stick figure tied to the trunk
    cr.new_path(); cr.arc(0, -330, 26, 0, 2 * math.pi); cr.stroke()
    cr.new_path(); cr.move_to(0, -304); cr.line_to(0, -200); cr.move_to(-60, -280); cr.line_to(60, -280); cr.move_to(0, -200); cr.line_to(-45, -130); cr.move_to(0, -200); cr.line_to(45, -130); cr.stroke()
    cr.new_path(); cr.move_to(-45, -270); cr.line_to(45, -210); cr.move_to(45, -270); cr.line_to(-45, -210); cr.set_source_rgba(0.75, 0.70, 0.55, a); cr.set_line_width(4); cr.stroke()  # twine
    cr.restore()

def m_effigy(cr, t, k, a=1.0):
    base = 1390
    swamp_water(cr, t, a, base)
    for i, x in enumerate((220, 540, 860)):
        lit = ease((k - 0.12 - i * 0.22) * 5)
        effigy(cr, t, a, x, base, 1.0 if i == 1 else 0.85, lit)
    reeds(cr, t, a * 0.9, base + 5, skip=(120, 960))

def m_heli(cr, t, k, a=1.0):
    """Helicopter with a sweeping spotlight over the swamp; dart streaks; cryptid in the beam."""
    base = 1400
    swamp_water(cr, t, a, base)
    hx, hy = 400 + math.sin(t * 0.8) * 30, 900 + math.sin(t * 1.6) * 10
    sweep = 560 + math.sin(t * 1.1) * 220
    cr.new_path(); cr.move_to(hx + 40, hy + 60); cr.line_to(sweep - 170, base); cr.line_to(sweep + 170, base); cr.close_path()
    g = cairo.LinearGradient(hx, hy, sweep, base); g.add_color_stop_rgba(0, 1, 0.95, 0.75, 0.45 * a); g.add_color_stop_rgba(1, 1, 0.95, 0.75, 0.08 * a)
    cr.set_source(g); cr.fill()
    cr.save(); cr.translate(sweep, base); cr.scale(1, 0.18); cr.new_path(); cr.arc(0, 0, 170, 0, 2 * math.pi); cr.restore(); cr.set_source_rgba(1, 0.95, 0.75, 0.3 * a); cr.fill()
    ape(cr, t, a * 0.95, 760, base + 5, 0.42)
    reeds(cr, t, a, base + 5, skip=(640, 880))
    cr.save(); cr.translate(hx, hy)
    cr.new_path(); cr.move_to(-150, 0); cr.curve_to(-150, -80, -60, -100, 20, -100); cr.curve_to(110, -100, 150, -40, 150, 20); cr.curve_to(150, 70, 80, 80, 0, 80); cr.curve_to(-90, 80, -150, 60, -150, 0); cr.close_path()
    cr.set_source_rgba(0.10, 0.14, 0.18, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, 0.8 * a); cr.set_line_width(5); cr.stroke()
    cr.new_path(); cr.move_to(40, -80); cr.curve_to(110, -80, 135, -30, 135, 10); cr.line_to(40, 10); cr.close_path(); cr.set_source_rgba(0.45, 0.75, 0.85, 0.7 * a); cr.fill()
    cr.new_path(); cr.move_to(-140, -10); cr.line_to(-380, -40); cr.line_to(-380, -10); cr.line_to(-140, 30); cr.close_path(); cr.set_source_rgba(0.10, 0.14, 0.18, a); cr.fill()
    cr.save(); cr.translate(-385, -30); cr.rotate(t * 25); cr.new_path(); cr.move_to(-45, 0); cr.line_to(45, 0); cr.move_to(0, -45); cr.line_to(0, 45); cr.set_source_rgba(0.8, 0.85, 0.9, 0.7 * a); cr.set_line_width(6); cr.stroke(); cr.restore()
    cr.rectangle(-10, -130, 20, 30); cr.set_source_rgba(0.10, 0.14, 0.18, a); cr.fill()
    bl = 260 * abs(math.cos(t * 30))
    cr.new_path(); cr.move_to(-bl, -130); cr.line_to(bl, -130); cr.set_source_rgba(0.85, 0.9, 0.95, 0.8 * a); cr.set_line_width(8); cr.stroke()
    cr.new_path(); cr.move_to(-90, 100); cr.line_to(90, 100); cr.move_to(-60, 80); cr.line_to(-60, 100); cr.move_to(60, 80); cr.line_to(60, 100); cr.set_source_rgba(0.6, 0.65, 0.7, a); cr.set_line_width(6); cr.stroke()
    cr.new_path(); cr.arc(40, 70, 18, 0, 2 * math.pi); cr.set_source_rgba(1, 0.95, 0.75, a); cr.fill()
    cr.restore()
    for i in range(3):  # tranquilizer darts
        u = (t * 0.9 + i / 3) % 1.0
        x0, y0, x1, y1 = hx + 40, hy + 70, 760, base - 230
        px, py = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        cr.new_path(); cr.move_to(px - (x1 - x0) * 0.06, py - (y1 - y0) * 0.06); cr.line_to(px, py); cr.set_source_rgba(*PINK, a * (1 - u * 0.5)); cr.set_line_width(6); cr.stroke()

def m_shack(cr, t, k, a=1.0):
    """Swamp shack on stilts, yellow lamp over the door, a shaggy shadow slipping inside."""
    base = 1390
    swamp_water(cr, t, a, base)
    sx, sw_, top = 230, 620, base - 470
    cr.set_source_rgba(0.12, 0.09, 0.07, a)
    for x in (sx + 30, sx + 220, sx + 400, sx + sw_ - 40): cr.rectangle(x, base - 120, 18, 160); cr.fill()
    cr.rectangle(sx, top, sw_, 360); cr.set_source_rgba(0.22, 0.17, 0.12, a); cr.fill()
    for i in range(9):
        cr.new_path(); cr.move_to(sx, top + 20 + i * 40); cr.line_to(sx + sw_, top + 20 + i * 40 + (i % 2) * 4); cr.set_source_rgba(0.12, 0.09, 0.07, a); cr.set_line_width(4); cr.stroke()
    cr.new_path(); cr.move_to(sx - 50, top + 10); cr.line_to(sx + sw_ / 2, top - 150); cr.line_to(sx + sw_ + 50, top + 10); cr.close_path(); cr.set_source_rgba(0.30, 0.28, 0.26, a); cr.fill()
    dx = sx + 240
    cr.rectangle(dx, top + 120, 150, 240); cr.set_source_rgba(0.02, 0.02, 0.02, a); cr.fill()
    cr.save(); cr.rectangle(dx, top + 120, 150, 240); cr.clip()
    p = ease(k * 1.4); ape(cr, t, a, dx + 75 + 180 * (1 - p), top + 380, 0.34, eyes=p < 0.95)
    cr.restore()
    lamp = 0.75 + 0.25 * math.sin(t * 9) * (math.sin(t * 2.3) > 0.4)
    g = cairo.RadialGradient(dx + 75, top + 80, 5, dx + 75, top + 80, 300); g.add_color_stop_rgba(0, 1, 0.85, 0.3, 0.55 * lamp * a); g.add_color_stop_rgba(1, 1, 0.85, 0.3, 0)
    cr.set_source(g); cr.new_path(); cr.arc(dx + 75, top + 80, 300, 0, 2 * math.pi); cr.fill()
    cr.new_path(); cr.arc(dx + 75, top + 80, 22, 0, 2 * math.pi); cr.set_source_rgba(1, 0.88, 0.35, lamp * a); cr.fill()
    cr.rectangle(sx + 440, top + 150, 100, 80); cr.set_source_rgba(1, 0.75, 0.35, 0.35 * a); cr.fill()
    random.seed(3)
    for i in range(30):  # drifting spores
        x = sx + random.uniform(0, sw_); y0 = top + random.uniform(100, 400); u = (t * 0.25 + random.random()) % 1.0
        cr.new_path(); cr.arc(x + math.sin(t + i) * 20, y0 - u * 300, 5, 0, 2 * math.pi); cr.set_source_rgba(0.75, 1, 0.5, 0.6 * a * (1 - u)); cr.fill()
    reeds(cr, t, a, base + 5, skip=(200, 880))

def m_frog(cr, t, k, a=1.0):
    """Frog on a lily pad snapping a fly; a second fly buzzes off toward a far light."""
    base = 1360
    swamp_water(cr, t, a, base - 40)
    cr.save(); cr.translate(820, 760); g = cairo.RadialGradient(0, 0, 5, 0, 0, 200); g.add_color_stop_rgba(0, 1, 0.95, 0.75, 0.6 * a); g.add_color_stop_rgba(1, 1, 0.95, 0.75, 0)
    cr.set_source(g); cr.new_path(); cr.arc(0, 0, 200, 0, 2 * math.pi); cr.fill(); cr.restore()
    cr.save(); cr.translate(420, base); cr.scale(1, 0.3); cr.new_path(); cr.arc(0, 0, 260, 0.3, 2 * math.pi - 0.1); cr.line_to(0, 0); cr.close_path(); cr.restore(); cr.set_source_rgba(0.15, 0.50, 0.30, a); cr.fill()
    cr.save(); cr.translate(420, base - 40)
    green, dark = (0.35, 0.78, 0.35), (0.18, 0.48, 0.22)
    cr.new_path(); cr.save(); cr.scale(1.3, 0.8); cr.arc(0, -80, 150, 0, 2 * math.pi); cr.restore(); cr.set_source_rgba(*green, a); cr.fill()
    for sg in (-1, 1):
        cr.new_path(); cr.save(); cr.translate(sg * 170, -10); cr.scale(1.4, 0.6); cr.arc(0, 0, 60, 0, 2 * math.pi); cr.restore(); cr.set_source_rgba(*dark, a); cr.fill()
        cr.new_path(); cr.arc(sg * 75, -205, 52, 0, 2 * math.pi); cr.set_source_rgba(*green, a); cr.fill()
        cr.new_path(); cr.arc(sg * 75, -210, 30, 0, 2 * math.pi); cr.set_source_rgba(1, 0.95, 0.6, a); cr.fill()
        cr.new_path(); cr.save(); cr.translate(sg * 75, -210); cr.scale(0.5, 1); cr.arc(0, 0, 20, 0, 2 * math.pi); cr.restore(); cr.set_source_rgba(*INK, a); cr.fill()
    cr.new_path(); cr.arc(0, -120, 90, 0.2, math.pi - 0.2); cr.set_source_rgba(*INK, a); cr.set_line_width(6); cr.stroke()
    ph = (t * 0.8) % 1.0; snap = max(0.0, math.sin(ph * math.pi * 2)) if ph < 0.5 else 0.0
    fx, fy = 180 + 60 * math.sin(t * 3), -330 + 30 * math.cos(t * 4)
    if snap > 0.05:
        cr.new_path(); cr.move_to(0, -90); cr.line_to(fx * snap, -90 + (fy + 90) * snap); cr.set_source_rgba(*PINK, a); cr.set_line_width(16); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
    if snap < 0.9:
        cr.new_path(); cr.arc(fx, fy, 10, 0, 2 * math.pi); cr.set_source_rgba(*INK, a); cr.fill()
        for sg in (-1, 1):
            cr.new_path(); cr.save(); cr.translate(fx + sg * 10, fy - 10); cr.rotate(sg * (0.6 + 0.4 * math.sin(t * 60))); cr.scale(1, 0.5); cr.arc(0, 0, 14, 0, 2 * math.pi); cr.restore(); cr.set_source_rgba(0.8, 0.95, 1, 0.7 * a); cr.fill()
    cr.restore()
    u = (t * 0.35) % 1.0  # the fly heading for the chopper light
    px, py = 560 + 260 * u + 25 * math.sin(t * 7), 1100 - 340 * u + 20 * math.cos(t * 9)
    cr.set_dash([6, 10]); cr.new_path(); cr.move_to(560, 1100); cr.curve_to(620, 1000, 700, 950, px, py); cr.set_source_rgba(*TEAL, 0.5 * a); cr.set_line_width(3); cr.stroke(); cr.set_dash([])
    cr.new_path(); cr.arc(px, py, 14, 0, 2 * math.pi); cr.set_source_rgba(*INK, a); cr.fill()
    for sg in (-1, 1):
        cr.new_path(); cr.save(); cr.translate(px + sg * 12, py - 12); cr.rotate(sg * (0.6 + 0.4 * math.sin(t * 50))); cr.scale(1, 0.5); cr.arc(0, 0, 18, 0, 2 * math.pi); cr.restore(); cr.set_source_rgba(0.8, 0.95, 1, 0.8 * a); cr.fill()

def m_qr(cr, t, k, a=1.0):
    """Forearm with a square code-style tattoo (decorative, not a real code) beaming to a bank card."""
    cr.save(); cr.translate(0, 0)
    cr.new_path(); cr.move_to(-40, 1180); cr.curve_to(200, 1120, 420, 1110, 640, 1140); cr.curve_to(700, 1150, 720, 1240, 660, 1260); cr.curve_to(420, 1290, 200, 1300, -40, 1330); cr.close_path()
    cr.set_source_rgba(0.62, 0.45, 0.33, a); cr.fill()
    for i in range(14):
        x = 20 + i * 45; cr.new_path(); cr.move_to(x, 1165 + (i % 3) * 8); cr.line_to(x + 8, 1150 + (i % 3) * 8); cr.set_source_rgba(0.35, 0.22, 0.14, 0.7 * a); cr.set_line_width(4); cr.stroke()
    q = 15; ox, oy = 250, 1145
    random.seed(21)
    reveal = ease(k * 2.2)
    for r in range(9):
        for c_ in range(9):
            corner = (r < 3 and c_ < 3) or (r < 3 and c_ > 5) or (r > 5 and c_ < 3)
            if corner:
                on = not (r % 6 == 1 and c_ % 6 == 1) if True else True
                rr, cc = r % 6, c_ % 6
                on = (rr in (0, 2) or cc in (0, 2)) or (rr == 1 and cc == 1)
            else:
                on = random.random() < 0.5
            if on and (r * 9 + c_) / 81 <= reveal:
                cr.rectangle(ox + c_ * q, oy + r * q, q - 1, q - 1); cr.set_source_rgba(0.06, 0.08, 0.14, 0.9 * a); cr.fill()
    scan = (t * 0.8) % 1.0
    cr.new_path(); cr.move_to(ox - 10, oy + scan * 9 * q); cr.line_to(ox + 9 * q + 10, oy + scan * 9 * q); cr.set_source_rgba(*TEAL, 0.9 * a); cr.set_line_width(4); cr.stroke()
    bk = back((k - 0.35) * 3)
    if bk > 0:
        cr.set_dash([14, 12]); cr.new_path(); cr.move_to(ox + 70, oy - 20); cr.curve_to(ox + 140, 900, 700, 860, 760, 930); cr.set_source_rgba(*TEAL, 0.8 * a); cr.set_line_width(5); cr.stroke(); cr.set_dash([])
        cr.save(); cr.translate(800, 930); cr.scale(bk, bk); cr.rotate(0.06)
        rrect(cr, -190, -110, 380, 230, 26); cr.set_source_rgba(*ORANGE, a); cr.fill()
        cr.rectangle(-190, -60, 380, 40); cr.set_source_rgba(*INK, 0.85 * a); cr.fill()
        rrect(cr, -150, 0, 70, 50, 8); cr.set_source_rgba(1, 0.9, 0.6, a); cr.fill()
        text(cr, "$$$", 80, 80, 64, INK, stroke=0, alpha=a)
        cr.restore()
    cr.restore()

def crosshair(cr, t, a, x, y, r, c):
    cr.new_path(); cr.arc(x, y, r, 0, 2 * math.pi); cr.set_source_rgba(*c, a); cr.set_line_width(7); cr.stroke()
    cr.new_path(); cr.move_to(x - r - 30, y); cr.line_to(x - 18, y); cr.move_to(x + 18, y); cr.line_to(x + r + 30, y)
    cr.move_to(x, y - r - 30); cr.line_to(x, y - 18); cr.move_to(x, y + 18); cr.line_to(x, y + r + 30); cr.stroke()

def hunter(cr, t, a, cx, cy, s):
    """Generic hunter silhouette: cap, vest, no likeness of anyone."""
    cr.save(); cr.translate(cx, cy); cr.scale(s, s)
    c = (0.10, 0.12, 0.14)
    cr.new_path(); cr.move_to(-70, 0); cr.line_to(-55, -260); cr.line_to(55, -260); cr.line_to(70, 0); cr.line_to(15, 0); cr.line_to(0, -150); cr.line_to(-15, 0); cr.close_path(); cr.set_source_rgba(*c, a); cr.fill()
    cr.new_path(); cr.move_to(-95, -250); cr.curve_to(-100, -420, 100, -420, 95, -250); cr.close_path(); cr.set_source_rgba(0.30, 0.36, 0.20, a); cr.fill()
    cr.new_path(); cr.arc(0, -470, 58, 0, 2 * math.pi); cr.set_source_rgba(*c, a); cr.fill()
    cr.new_path(); cr.move_to(-62, -490); cr.curve_to(-60, -560, 60, -560, 62, -490); cr.line_to(130, -480); cr.line_to(62, -470); cr.close_path(); cr.set_source_rgba(*ORANGE, a); cr.fill()
    cr.restore()

def m_choice(cr, t, k, a=1.0):
    base = 1400
    swamp_water(cr, t, a, base)
    ape(cr, t, a, 300, base, 0.48, step=False)
    hunter(cr, t, a, 780, base, 0.75)
    pulse = 0.5 + 0.5 * math.sin(t * 5)
    sel = 0 if (t % 2.4) < 1.2 else 1
    crosshair(cr, t, a * (0.6 + 0.4 * pulse * (sel == 0)), 300, base - 300, 70, PINK)
    crosshair(cr, t, a * (0.6 + 0.4 * pulse * (sel == 1)), 780, base - 300, 70, ORANGE)
    reeds(cr, t, a, base + 5, skip=(160, 920))

MOTIFS.update({"ape": m_ape, "flyer": m_flyer, "effigy": m_effigy, "heli": m_heli, "shack": m_shack, "frog": m_frog, "qr": m_qr, "choice": m_choice})


# ---- Nancy / cell tower motifs (original drawings) ----
RED = (0.86, 0.16, 0.18)

def hill(cr, a, base=1400, top=1180):
    cr.new_path(); cr.move_to(0, base); cr.curve_to(220, top + 40, 380, top - 20, 560, top); cr.curve_to(760, top + 20, 900, top + 90, W, base - 60)
    cr.line_to(W, H); cr.line_to(0, H); cr.close_path(); cr.set_source_rgba(0.05, 0.08, 0.10, a); cr.fill()

def m_celltower(cr, t, k, a=1.0):
    """Red-and-white lattice cell mast on a hilltop, fenced hut with a locked door, warning speaker."""
    hill(cr, a)
    x, top, base = 600, 690, 1190
    n = 8
    for j in range(n):  # striped mast
        y0 = base - (base - top) * j / n; y1 = base - (base - top) * (j + 1) / n
        w0 = 70 - 52 * j / n; w1 = 70 - 52 * (j + 1) / n
        c = RED if j % 2 == 0 else (0.95, 0.95, 0.95)
        cr.set_source_rgba(*c, a); cr.set_line_width(6)
        cr.new_path(); cr.move_to(x - w0, y0); cr.line_to(x - w1, y1); cr.move_to(x + w0, y0); cr.line_to(x + w1, y1)
        cr.move_to(x - w0, y0); cr.line_to(x + w1, y1); cr.move_to(x + w0, y0); cr.line_to(x - w1, y1); cr.stroke()
    for dx in (-26, 26):  # antenna panels
        rrect(cr, x + dx - 10, top + 20, 20, 70, 5); cr.set_source_rgba(0.85, 0.85, 0.88, a); cr.fill()
    on = 1.0 if int(t * 1.6) % 2 == 0 else 0.25
    cr.new_path(); cr.arc(x, top - 10, 13, 0, 2 * math.pi); cr.set_source_rgba(*RED, on * a); cr.fill()
    for i in range(3):
        r = ((t * 110 + i * 80) % 240) + 24
        cr.new_path(); cr.arc(x, top - 10, r, -math.pi * 0.85, -math.pi * 0.15); cr.set_source_rgba(*TEAL, a * 0.55 * (1 - r / 270)); cr.set_line_width(4); cr.stroke()
    hx, hy = 330, 1220  # hut
    cr.rectangle(hx - 110, hy - 150, 220, 150); cr.set_source_rgba(0.55, 0.58, 0.60, a); cr.fill()
    cr.rectangle(hx - 125, hy - 165, 250, 22); cr.set_source_rgba(0.35, 0.38, 0.40, a); cr.fill()
    cr.rectangle(hx - 38, hy - 120, 76, 120); cr.set_source_rgba(0.20, 0.24, 0.28, a); cr.fill()
    cr.new_path(); cr.arc(hx + 22, hy - 58, 7, 0, 2 * math.pi); cr.set_source_rgba(*ORANGE, a); cr.fill()
    rrect(cr, hx + 8, hy - 52, 30, 26, 4); cr.set_source_rgba(*ORANGE, a); cr.fill()  # padlock
    cr.new_path(); cr.arc(hx + 23, hy - 52, 10, math.pi, 0); cr.set_source_rgba(*ORANGE, a); cr.set_line_width(5); cr.stroke()
    shake = math.sin(t * 40) * 4 * ease((k - 0.4) * 3)  # door being forced
    cr.rectangle(hx - 38 + shake, hy - 120, 4, 120); cr.set_source_rgba(1, 1, 1, 0.5 * a); cr.fill()
    px, py = 150, 1090  # speaker
    cr.rectangle(px - 4, py, 8, 150); cr.set_source_rgba(0.5, 0.5, 0.55, a); cr.fill()
    cr.new_path(); cr.move_to(px - 10, py - 18); cr.line_to(px + 30, py - 40); cr.line_to(px + 30, py + 20); cr.line_to(px - 10, py + 2); cr.close_path()
    cr.set_source_rgba(0.8, 0.8, 0.85, a); cr.fill()
    for i in range(3):
        rr = 40 + i * 26 + (t * 40 % 26)
        cr.new_path(); cr.arc(px + 30, py - 10, rr, -0.6, 0.6); cr.set_source_rgba(*PINK, a * 0.7 * (1 - i / 3)); cr.set_line_width(5); cr.stroke()
    cr.set_source_rgba(0.75, 0.80, 0.85, 0.55 * a); cr.set_line_width(2)  # chain-link fence
    for fx in range(60, 1040, 26):
        cr.new_path(); cr.move_to(fx, 1250); cr.line_to(fx + 26, 1340); cr.move_to(fx + 26, 1250); cr.line_to(fx, 1340); cr.stroke()
    cr.set_line_width(6)
    for fx in range(60, 1060, 160):
        cr.new_path(); cr.move_to(fx, 1240); cr.line_to(fx, 1345); cr.stroke()
    cr.new_path(); cr.move_to(60, 1250); cr.line_to(1020, 1250); cr.stroke()
    rrect(cr, 700, 1265, 260, 60, 6); cr.set_source_rgba(0.95, 0.95, 0.95, a); cr.fill()
    text(cr, "KEEP OUT", 830, 1310, 40, RED, FONT, stroke=0, alpha=a)

def m_call(cr, t, k, a=1.0):
    """Phone ringing with an incoming call from an unknown number."""
    vib = math.sin(t * 50) * 6 * (1 if int(t * 1.5) % 2 == 0 else 0)
    cr.save(); cr.translate(W / 2 + vib, 1060); cr.rotate(-0.05)
    for i in range(3):
        r = ((t * 160 + i * 70) % 210) + 330
        cr.new_path(); cr.arc(0, 0, r, -0.5, 0.5); cr.set_source_rgba(*PINK, a * 0.5 * (1 - (r - 330) / 210)); cr.set_line_width(6); cr.stroke()
        cr.new_path(); cr.arc(0, 0, r, math.pi - 0.5, math.pi + 0.5); cr.stroke()
    rrect(cr, -170, -320, 340, 640, 50); cr.set_source_rgba(*INK, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, a); cr.set_line_width(8); cr.stroke()
    rrect(cr, -140, -280, 280, 560, 26); cr.set_source_rgba(0.10, 0.12, 0.20, a); cr.fill()
    text(cr, "INCOMING CALL", 0, -210, 30, (0.7, 0.8, 0.9), FONT2, stroke=0, alpha=a)
    cr.new_path(); cr.arc(0, -90, 70, 0, 2 * math.pi); cr.set_source_rgba(0.25, 0.30, 0.40, a); cr.fill()
    text(cr, "?", 0, -62, 90, WHITE, stroke=0, alpha=a)
    text(cr, "UNKNOWN", 0, 40, 50, WHITE, stroke=0, alpha=a)
    for bx, c in ((-70, RED), (70, (0.2, 0.8, 0.4))):
        pr = 1 + 0.08 * math.sin(t * 8) if bx > 0 else 1
        cr.new_path(); cr.arc(bx, 190, 42 * pr, 0, 2 * math.pi); cr.set_source_rgba(*c, a); cr.fill()
    cr.restore()

def monitor(cr, a, cx=540, cy=1050, w=760, h=470):
    rrect(cr, cx - w / 2, cy - h / 2, w, h, 26); cr.set_source_rgba(*INK, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, a); cr.set_line_width(8); cr.stroke()
    rrect(cr, cx - w / 2 + 30, cy - h / 2 + 30, w - 60, h - 60, 14); cr.set_source_rgba(0.05, 0.10, 0.16, a); cr.fill()
    cr.rectangle(cx - 50, cy + h / 2, 100, 60); cr.set_source_rgba(*INK, a); cr.fill(); rrect(cr, cx - 160, cy + h / 2 + 55, 320, 26, 10); cr.fill()

def m_spyscreen(cr, t, k, a=1.0):
    """Hut computer: a 'data checks' list with the two names ticking off, plus a pink sticky note."""
    monitor(cr, a)
    text(cr, "DATA CHECKS TO DO", 200, 900, 44, ORANGE, FONT, anchor="l", stroke=0, alpha=a)
    rows = ["LUCIA CAMINOS", "JASON DUVAL"]
    for i, r in enumerate(rows):
        kk = ease((k - 0.25 - i * 0.2) * 4); y = 990 + i * 95
        rrect(cr, 200, y - 52, 560, 74, 12); cr.set_source_rgba(0.10, 0.20, 0.28, a); cr.fill()
        text(cr, r, 225, y, 40, WHITE, FONT2, anchor="l", stroke=0, alpha=a)
        if kk > 0:
            cr.new_path(); cr.move_to(700, y - 18); cr.line_to(716, y); cr.line_to(744, y - 36)
            cr.set_source_rgba(*TEAL, kk * a); cr.set_line_width(9); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
    for j in range(3):
        cr.rectangle(200, 1150 + j * 22, 360 - j * 80, 10); cr.set_source_rgba(0.4, 0.6, 0.7, 0.5 * a); cr.fill()
    note(cr, 820, 1160, 150, 130, 0.12, a, c=(1.0, 0.62, 0.78))
    pin(cr, 820, 1105, a)

def m_ledger(cr, t, k, a=1.0):
    """Spreadsheet of collected data with cells filling in and a highlighted total row."""
    monitor(cr, a, cy=1060)
    x0, y0, cw, rh = 200, 870, 170, 52
    for r in range(5):
        for c in range(4):
            fill = ease((k * 1.6 - (r * 4 + c) * 0.05) * 4)
            cr.rectangle(x0 + c * cw, y0 + r * rh, cw - 6, rh - 6); cr.set_source_rgba(0.10, 0.20, 0.28, a); cr.fill()
            if fill > 0:
                cr.rectangle(x0 + c * cw + 12, y0 + r * rh + 18, (cw - 40) * fill * (0.5 + 0.5 * ((r * 7 + c * 3) % 5) / 4), 12)
                cr.set_source_rgba(*(TEAL if c else WHITE), 0.7 * a); cr.fill()
    ty = y0 + 5 * rh + 6
    rrect(cr, x0, ty, 4 * cw - 6, 64, 10); cr.set_source_rgba(*PINK, a); cr.fill()
    text(cr, "TOTAL TO DATE", x0 + 20, ty + 45, 38, WHITE, FONT, anchor="l", stroke=0, alpha=a)
    text(cr, "$$$", x0 + 4 * cw - 30, ty + 45, 38, WHITE, FONT, anchor="r", stroke=0, alpha=a)

def garage(cr, t, a, open_k, gx=300, base=1360, gw=480, gh=330):
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.06, 0.09, 0.08, a); cr.fill()
    cr.rectangle(gx - 40, base - gh - 60, gw + 80, gh + 60); cr.set_source_rgba(0.16, 0.36, 0.24, a); cr.fill()  # green wooden garage
    for j in range(0, gw + 80, 34):
        cr.new_path(); cr.move_to(gx - 40 + j, base - gh - 60); cr.line_to(gx - 40 + j, base); cr.set_source_rgba(0.10, 0.26, 0.17, a); cr.set_line_width(3); cr.stroke()
    cr.new_path(); cr.move_to(gx - 70, base - gh - 60); cr.line_to(gx + gw / 2, base - gh - 150); cr.line_to(gx + gw + 70, base - gh - 60); cr.close_path()
    cr.set_source_rgba(0.22, 0.20, 0.18, a); cr.fill()
    cr.rectangle(gx, base - gh, gw, gh); cr.set_source_rgba(0.03, 0.04, 0.05, a); cr.fill()
    if open_k > 0.05:
        g = cairo.LinearGradient(0, base - gh, 0, base); g.add_color_stop_rgba(0, 1, 0.85, 0.55, 0.10 * a); g.add_color_stop_rgba(1, 1, 0.85, 0.55, 0.35 * a * open_k)
        cr.rectangle(gx, base - gh, gw, gh); cr.set_source(g); cr.fill()
        offroader(cr, t, a * ease(open_k * 1.5), gx + gw / 2, base - 20)
    door = 1 - 0.85 * open_k
    cr.rectangle(gx, base - gh, gw, gh * door); cr.set_source_rgba(0.80, 0.78, 0.72, a); cr.fill()
    for j in range(1, 7):
        y = base - gh + j * gh * door / 7; cr.new_path(); cr.move_to(gx, y); cr.line_to(gx + gw, y); cr.set_source_rgba(0.58, 0.56, 0.52, a); cr.set_line_width(3); cr.stroke()

def offroader(cr, t, a, cx, by):
    """Generic boxy two-door off-roader, white with a brown stripe (original drawing)."""
    cr.save(); cr.translate(cx, by)
    cr.new_path(); cr.move_to(-190, -40); cr.line_to(-190, -120); cr.line_to(-120, -125); cr.line_to(-95, -215); cr.line_to(60, -215); cr.line_to(70, -125); cr.line_to(190, -120); cr.line_to(195, -40); cr.close_path()
    cr.set_source_rgba(0.95, 0.93, 0.88, a); cr.fill()
    cr.rectangle(-190, -105, 385, 18); cr.set_source_rgba(0.50, 0.32, 0.18, a); cr.fill()
    cr.new_path(); cr.move_to(-85, -200); cr.line_to(-105, -132); cr.line_to(-10, -132); cr.line_to(-10, -200); cr.close_path(); cr.set_source_rgba(0.45, 0.70, 0.85, 0.8 * a); cr.fill()
    cr.rectangle(5, -200, 50, 68); cr.fill()
    for wx in (-115, 120):
        cr.new_path(); cr.arc(wx, -38, 48, 0, 2 * math.pi); cr.set_source_rgba(*INK, a); cr.fill()
        cr.new_path(); cr.arc(wx, -38, 20, 0, 2 * math.pi); cr.set_source_rgba(0.7, 0.7, 0.72, a); cr.fill()
    gl = 0.7 + 0.3 * math.sin(t * 3)
    cr.new_path(); cr.arc(182, -100, 12, 0, 2 * math.pi); cr.set_source_rgba(1, 0.95, 0.7, gl * a); cr.fill()
    cr.restore()

def m_keypad(cr, t, k, a=1.0):
    """Closed green garage with a side keypad typing in the code 6156; the light turns green."""
    garage(cr, t, a, 0.0, gx=200)
    kx, ky = 860, 1020
    rrect(cr, kx - 120, ky - 230, 240, 420, 24); cr.set_source_rgba(0.12, 0.14, 0.17, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, a); cr.set_line_width(5); cr.stroke()
    code = "6156"; n = min(4, int(max(0.0, k - 0.1) * 9))
    rrect(cr, kx - 95, ky - 205, 190, 70, 10); cr.set_source_rgba(0.03, 0.12, 0.10, a); cr.fill()
    text(cr, code[:n] if n else "_", kx, ky - 150, 54, ORANGE, FONT, stroke=0, alpha=a)
    for i in range(12):
        bx = kx - 62 + (i % 3) * 62; by = ky - 95 + (i // 3) * 62
        lab = "123456789*0#"[i]; pressed = n > 0 and lab == code[n - 1] and (t * 9) % 1 < 0.5
        rrect(cr, bx - 24, by - 24, 48, 48, 8); cr.set_source_rgba(*(ORANGE if pressed else (0.30, 0.33, 0.38)), a); cr.fill()
        text(cr, lab, bx, by + 12, 30, WHITE, FONT2, stroke=0, alpha=a)
    led = (0.2, 0.9, 0.4) if n >= 4 else RED
    cr.new_path(); cr.arc(kx, ky + 170, 12, 0, 2 * math.pi); cr.set_source_rgba(*led, a); cr.fill()

def m_crawler(cr, t, k, a=1.0):
    """Garage door rolls up to reveal the white off-roader inside."""
    garage(cr, t, a, ease(k * 2.2))

def m_cabinet(cr, t, k, a=1.0):
    """Filing cabinet drawer slides open: a note with 7522 rises out; a glowing '?' lock waits nowhere."""
    cx, base = 400, 1380
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.20, 0.13, 0.08, a); cr.fill()
    for j in range(0, W, 90):
        cr.new_path(); cr.move_to(j, base); cr.line_to(j - 40, H); cr.set_source_rgba(0.12, 0.08, 0.05, a); cr.set_line_width(3); cr.stroke()
    cr.rectangle(cx - 160, base - 560, 320, 560); cr.set_source_rgba(0.42, 0.46, 0.50, a); cr.fill()
    for d in range(4):
        y = base - 545 + d * 137
        rrect(cr, cx - 145, y, 290, 125, 6); cr.set_source_rgba(0.50, 0.55, 0.60, a); cr.fill()
        rrect(cr, cx - 40, y + 20, 80, 18, 6); cr.set_source_rgba(0.25, 0.28, 0.30, a); cr.fill()
    op = ease((k - 0.05) * 3)  # top drawer slides out
    y = base - 545
    rrect(cr, cx - 145 + op * 120, y - op * 20, 290, 125, 6); cr.set_source_rgba(0.58, 0.62, 0.66, a); cr.fill()
    rrect(cr, cx - 40 + op * 120, y + 20 - op * 20, 80, 18, 6); cr.set_source_rgba(0.25, 0.28, 0.30, a); cr.fill()
    nk = back((k - 0.3) * 3)
    if nk > 0:
        cr.save(); cr.translate(cx + 300, y + 60 - 50 * nk); cr.rotate(-0.08); cr.scale(nk, nk)
        note(cr, 0, 0, 260, 150, 0, a, c=(0.98, 0.96, 0.88), label="7522", lc=RED, size=78); cr.restore()
    lk = ease((k - 0.55) * 3); gl = 0.6 + 0.4 * math.sin(t * 4)
    if lk > 0:
        lx, ly = 830, 1200
        cr.new_path(); cr.arc(lx, ly, 120, 0, 2 * math.pi); cr.set_source_rgba(*PINK, 0.18 * gl * lk * a); cr.fill()
        cr.new_path(); cr.arc(lx, ly - 40, 50, math.pi, 0); cr.set_source_rgba(*PINK, lk * a); cr.set_line_width(16); cr.stroke()
        rrect(cr, lx - 75, ly - 40, 150, 120, 16); cr.set_source_rgba(*PINK, lk * a); cr.fill()
        text(cr, "?", lx, ly + 52, 100, WHITE, stroke=0, alpha=lk * a)

MOTIFS.update({"celltower": m_celltower, "call": m_call, "spyscreen": m_spyscreen, "ledger": m_ledger,
               "keypad": m_keypad, "crawler": m_crawler, "cabinet": m_cabinet})

# ---- Lake Bonner HOA killer motifs (original drawings, nothing graphic) ----
CHIFFON = (0.96, 0.94, 0.86)

def m_hoa_notice(cr, t, k, a=1.0):
    """HOA violation notice slides in on a clipboard; a red FINAL NOTICE stamp slams down."""
    sl = ease(k * 3)
    cr.save(); cr.translate(540, 1080 + (1 - sl) * 500); cr.rotate(-0.06)
    rrect(cr, -300, -340, 600, 680, 22); cr.set_source_rgba(0.38, 0.26, 0.16, a); cr.fill()
    rrect(cr, -110, -370, 220, 70, 14); cr.set_source_rgba(0.70, 0.72, 0.75, a); cr.fill()
    cr.rectangle(-260, -290, 520, 600); cr.set_source_rgba(*CHIFFON, a); cr.fill()
    text(cr, "HOMEOWNERS", 0, -220, 46, INK, FONT, stroke=0, alpha=a)
    text(cr, "ASSOCIATION", 0, -170, 46, INK, FONT, stroke=0, alpha=a)
    text(cr, "VIOLATION NOTICE", 0, -105, 38, RED, FONT, stroke=0, alpha=a)
    for j in range(7):
        cr.rectangle(-210, -60 + j * 42, 420 - (j % 3) * 70, 12); cr.set_source_rgba(*INK, 0.35 * a); cr.fill()
    sk = back((k - 0.35) * 4)
    if sk > 0:
        cr.save(); cr.translate(20, 170); cr.rotate(-0.22); cr.scale(1.6 - 0.6 * min(1, sk), 1.6 - 0.6 * min(1, sk))
        rrect(cr, -220, -62, 440, 124, 14); cr.set_source_rgba(*RED, 0.9 * a); cr.set_line_width(12); cr.stroke()
        text(cr, "FINAL NOTICE", 0, 22, 66, RED, FONT, stroke=0, alpha=0.9 * a)
        cr.restore()
    cr.restore()

def m_lakehood(cr, t, k, a=1.0):
    """Ring of suburban houses around a small moonlit lake, one window glowing red."""
    cr.rectangle(0, 1020, W, H - 1020); cr.set_source_rgba(0.04, 0.10, 0.07, a); cr.fill()
    cr.save(); cr.translate(540, 1230); cr.scale(1, 0.36); cr.new_path(); cr.arc(0, 0, 380, 0, 2 * math.pi); cr.restore()
    cr.set_source_rgba(0.06, 0.20, 0.30, a); cr.fill()
    for i in range(5):
        y = 1180 + i * 22; w = 260 - i * 30 + math.sin(t * 2 + i) * 20
        cr.new_path(); cr.move_to(540 - w / 2, y); cr.line_to(540 + w / 2, y); cr.set_source_rgba(0.95, 0.93, 0.85, 0.18 * a); cr.set_line_width(4); cr.stroke()
    houses = [(110, 1080, 0.9), (270, 1040, 0.8), (430, 1025, 0.75), (650, 1025, 0.75), (810, 1040, 0.8), (970, 1080, 0.9),
              (90, 1380, 1.2), (990, 1380, 1.2)]
    for i, (x, y, s) in enumerate(houses):
        cr.save(); cr.translate(x, y); cr.scale(s, s)
        cr.rectangle(-60, -60, 120, 60); cr.set_source_rgba(0.80, 0.78, 0.72, a); cr.fill()
        cr.new_path(); cr.move_to(-72, -60); cr.line_to(0, -105); cr.line_to(72, -60); cr.close_path(); cr.set_source_rgba(0.30, 0.22, 0.22, a); cr.fill()
        evil = i == 0
        gl = (0.6 + 0.4 * math.sin(t * 3)) if evil else 1
        cr.rectangle(-40, -45, 30, 26); cr.set_source_rgba(*((0.95, 0.15, 0.18) if evil else (1, 0.85, 0.5)), gl * a); cr.fill()
        cr.rectangle(10, -45, 30, 26); cr.set_source_rgba(1, 0.85, 0.5, (0.25 if i % 2 else 0.9) * a); cr.fill()
        cr.restore()

def m_paintwall(cr, t, k, a=1.0):
    """Backyard wall: approved white on one side, a red-painted WHITE WASH scrawl dripping on the other."""
    base = 1390
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.05, 0.12, 0.07, a); cr.fill()
    cr.rectangle(70, 760, 940, base - 760); cr.set_source_rgba(0.78, 0.74, 0.64, a); cr.fill()
    for j in range(780, base, 60):
        cr.new_path(); cr.move_to(70, j); cr.line_to(1010, j); cr.set_source_rgba(0.62, 0.58, 0.50, a); cr.set_line_width(3); cr.stroke()
    cov = ease(k * 1.6)
    cr.rectangle(70, 760, 300 * cov + 10, base - 760); cr.set_source_rgba(*CHIFFON, a); cr.fill()
    rx = 70 + 300 * cov  # paint roller
    rrect(cr, rx - 18, 900, 36, 200, 12); cr.set_source_rgba(*CHIFFON, a); cr.fill_preserve(); cr.set_source_rgba(0.5, 0.5, 0.5, a); cr.set_line_width(3); cr.stroke()
    cr.new_path(); cr.move_to(rx, 1000); cr.line_to(rx + 60, 1000); cr.line_to(rx + 60, 1220); cr.set_source_rgba(0.35, 0.35, 0.38, a); cr.set_line_width(10); cr.stroke()
    sk = ease((k - 0.25) * 2.5)
    cr.save(); cr.translate(700, 1010); cr.rotate(-0.06)
    text(cr, "WHITE", 0, 0, 120, RED, FONT, stroke=0, alpha=sk * a)
    text(cr, "WASH", 0, 140, 120, RED, FONT, stroke=0, alpha=sk * a)
    for dx, ln in ((-140, 70), (-40, 110), (60, 60), (150, 95)):
        d = ln * ease((k - 0.45) * 2)
        cr.new_path(); cr.move_to(dx, 150); cr.line_to(dx, 150 + d); cr.set_source_rgba(*RED, sk * a); cr.set_line_width(10); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
    cr.restore()
    cr.new_path(); cr.arc(220, 820, 30, 0, 2 * math.pi); cr.set_source_rgba(*TEAL, a); cr.fill()
    cr.new_path(); cr.move_to(206, 820); cr.line_to(218, 834); cr.line_to(238, 806); cr.set_source_rgba(*INK, a); cr.set_line_width(7); cr.stroke()

def mower(cr, a, x, y, s=1.0):
    cr.save(); cr.translate(x, y); cr.scale(s, s)
    rrect(cr, -90, -60, 180, 60, 18); cr.set_source_rgba(0.85, 0.25, 0.15, a); cr.fill()
    rrect(cr, -40, -90, 70, 34, 8); cr.set_source_rgba(0.25, 0.25, 0.28, a); cr.fill()
    cr.new_path(); cr.move_to(70, -50); cr.line_to(170, -200); cr.line_to(210, -200); cr.set_source_rgba(0.75, 0.75, 0.78, a); cr.set_line_width(9); cr.stroke()
    for wx in (-60, 60):
        cr.new_path(); cr.arc(wx, 0, 26, 0, 2 * math.pi); cr.set_source_rgba(*INK, a); cr.fill()
    cr.restore()

def m_mower(cr, t, k, a=1.0):
    """Overgrown yard, a lawnmower, and a garage with a red glow seeping out under the door."""
    base = 1380
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.05, 0.12, 0.07, a); cr.fill()
    gx, gw, gh = 380, 520, 360
    cr.rectangle(gx - 40, base - gh - 50, gw + 80, gh + 50); cr.set_source_rgba(0.80, 0.77, 0.70, a); cr.fill()
    cr.rectangle(gx, base - gh, gw, gh); cr.set_source_rgba(0.72, 0.70, 0.65, a); cr.fill()
    for j in range(1, 8):
        y = base - gh + j * gh / 8; cr.new_path(); cr.move_to(gx, y); cr.line_to(gx + gw, y); cr.set_source_rgba(0.55, 0.53, 0.50, a); cr.set_line_width(3); cr.stroke()
    pr = 0.6 + 0.4 * math.sin(t * 2.5); sp = ease(k * 1.5)
    cr.rectangle(gx, base - 12, gw, 12); cr.set_source_rgba(0.95, 0.10, 0.15, pr * a); cr.fill()
    cr.save(); cr.translate(gx + gw / 2, base + 30); cr.scale(1, 0.18); cr.new_path(); cr.arc(0, 0, 60 + 260 * sp, 0, 2 * math.pi); cr.restore()
    cr.set_source_rgba(0.60, 0.04, 0.08, 0.85 * a); cr.fill()
    random.seed(21)
    for i in range(70):  # untrimmed grass
        gx2 = random.uniform(0, W); h = random.uniform(40, 120) * (1 if gx2 < gx - 30 or gx2 > gx + gw + 30 else 0.4)
        sw = math.sin(t * 1.5 + i) * 8
        cr.new_path(); cr.move_to(gx2, base + 40); cr.curve_to(gx2, base, gx2 + sw, base - h * 0.6, gx2 + sw * 2, base + 40 - h)
        cr.set_source_rgba(0.12, 0.40, 0.18, a); cr.set_line_width(7); cr.stroke()
    mower(cr, a, 190, base + 10, 1.1)

def m_pool(cr, t, k, a=1.0):
    """Backyard pool at night with ripples, a floating ring and a SWIMMING ONLY sign."""
    base = 980
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.24, 0.22, 0.21, a); cr.fill()
    rrect(cr, 110, 1040, 860, 380, 40); cr.set_source_rgba(0.85, 0.85, 0.82, a); cr.fill()
    rrect(cr, 135, 1065, 810, 330, 30)
    g = cairo.LinearGradient(0, 1065, 0, 1395); g.add_color_stop_rgba(0, 0.10, 0.75, 0.80, a); g.add_color_stop_rgba(1, 0.03, 0.35, 0.55, a); cr.set_source(g); cr.fill()
    for i in range(6):
        y = 1110 + i * 48; ph = t * 2 + i
        cr.new_path()
        for xx in range(160, 930, 20):
            yy = y + math.sin(xx / 45 + ph) * 6; (cr.move_to if xx == 160 else cr.line_to)(xx, yy)
        cr.set_source_rgba(1, 1, 1, 0.25 * a); cr.set_line_width(3); cr.stroke()
    rx, ry = 640 + math.sin(t * 0.8) * 30, 1240 + math.sin(t * 1.3) * 8
    cr.save(); cr.translate(rx, ry); cr.scale(1, 0.45)
    cr.new_path(); cr.arc(0, 0, 70, 0, 2 * math.pi); cr.arc_negative(0, 0, 32, 2 * math.pi, 0); cr.set_source_rgba(*PINK, a); cr.fill()
    cr.restore()
    for lx in (180, 220):  # ladder
        cr.new_path(); cr.move_to(lx, 1040); cr.curve_to(lx, 1000, lx + 40, 1000, lx + 40, 1040); cr.set_source_rgba(0.8, 0.82, 0.85, a); cr.set_line_width(8); cr.stroke()
    sx = 830
    cr.rectangle(sx - 6, 760, 12, 230); cr.set_source_rgba(0.9, 0.9, 0.9, a); cr.fill()
    rrect(cr, sx - 150, 740, 300, 130, 12); cr.set_source_rgba(0.96, 0.96, 0.96, a); cr.fill_preserve(); cr.set_source_rgba(*RED, a); cr.set_line_width(8); cr.stroke()
    text(cr, "SWIMMING", sx, 795, 44, RED, FONT, stroke=0, alpha=a)
    text(cr, "ONLY", sx, 848, 44, RED, FONT, stroke=0, alpha=a)

def m_container(cr, t, k, a=1.0):
    """Construction site: padlocked shipping container, bolt cutters snap the lock, a noise meter over 50 dB."""
    base = 1390
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.30, 0.22, 0.14, a); cr.fill()
    cx, cy, cw, ch = 130, 960, 820, 430
    cr.rectangle(cx, cy, cw, ch); cr.set_source_rgba(0.12, 0.38, 0.62, a); cr.fill()
    for j in range(cx + 20, cx + cw, 34):
        cr.rectangle(j, cy + 14, 14, ch - 28); cr.set_source_rgba(0.08, 0.28, 0.48, a); cr.fill()
    for dx in (cx + cw / 2 - 6, cx + cw / 2 + 6):
        cr.new_path(); cr.move_to(dx, cy); cr.line_to(dx, cy + ch); cr.set_source_rgba(*INK, a); cr.set_line_width(4); cr.stroke()
    for bx in (cx + cw / 2 - 60, cx + cw / 2 + 60):
        cr.new_path(); cr.move_to(bx, cy + 20); cr.line_to(bx, cy + ch - 20); cr.set_source_rgba(0.75, 0.75, 0.78, a); cr.set_line_width(10); cr.stroke()
    lx, ly = cx + cw / 2, cy + 230; snap = ease((k - 0.3) * 4)
    rrect(cr, lx - 34, ly + snap * 60, 68, 58, 8); cr.set_source_rgba(*ORANGE, a); cr.fill()
    cr.new_path(); cr.arc(lx + snap * 20, ly + snap * 60, 24, math.pi, -0.3 if snap > 0.5 else 0); cr.set_source_rgba(*ORANGE, a); cr.set_line_width(9); cr.stroke()
    ck = ease(k * 3) * (1 - snap * 0.6)  # bolt cutter jaws
    cr.save(); cr.translate(lx + 40, ly - 30); cr.rotate(-0.7)
    for sgn in (-1, 1):
        cr.new_path(); cr.move_to(0, 0); cr.line_to(240, sgn * (14 + 20 * (1 - snap))); cr.set_source_rgba(0.85, 0.15, 0.15, ck * a); cr.set_line_width(16); cr.stroke()
    cr.restore()
    mx, my = 260, 830  # noise meter
    rrect(cr, mx - 120, my - 90, 240, 170, 20); cr.set_source_rgba(*INK, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, a); cr.set_line_width(5); cr.stroke()
    lvl = 0.5 + 0.5 * abs(math.sin(t * 5)) * ease(k * 2)
    for i in range(8):
        on = i / 8 < lvl; c = RED if i >= 5 else TEAL
        cr.rectangle(mx - 95 + i * 24, my + 40 - i * 12, 18, 12 + i * 12); cr.set_source_rgba(*c, (1 if on else 0.2) * a); cr.fill()
    text(cr, "dB", mx + 70, my - 40, 40, WHITE, FONT, stroke=0, alpha=a)

def m_notices(cr, t, k, a=1.0):
    """Wall of pinned FINAL NOTICE flyers and four photo frames with red X marks."""
    cr.save(); cr.translate(0, 50); _notices(cr, t, k, a); cr.restore()

def _notices(cr, t, k, a):
    x0, y0, w, h = 90, 760, 900, 620
    cr.rectangle(x0, y0, w, h); cr.set_source_rgba(0.42, 0.36, 0.30, a); cr.fill()
    flyers = [(210, 870, -0.06), (420, 850, 0.05), (660, 870, -0.04), (870, 860, 0.07), (300, 1260, 0.04), (780, 1265, -0.06)]
    for i, (x, y, r) in enumerate(flyers):
        kk = ease((k * 1.4 - i * 0.08) * 4)
        if kk <= 0: continue
        cr.save(); cr.translate(x, y); cr.rotate(r)
        cr.rectangle(-85, -100, 170, 200); cr.set_source_rgba(*CHIFFON, kk * a); cr.fill()
        text(cr, "FINAL", 0, -50, 34, RED, FONT, stroke=0, alpha=kk * a); text(cr, "NOTICE", 0, -14, 34, RED, FONT, stroke=0, alpha=kk * a)
        for j in range(4):
            cr.rectangle(-60, 20 + j * 20, 120 - (j % 2) * 30, 8); cr.set_source_rgba(*INK, 0.35 * kk * a); cr.fill()
        cr.restore(); pin(cr, x, y - 92, kk * a)
    for i, x in enumerate((210, 420, 660, 870)):
        y = 1070; kk = ease((k * 1.4 - 0.4 - i * 0.1) * 4)
        if kk <= 0: continue
        cr.rectangle(x - 80, y - 75, 160, 150); cr.set_source_rgba(0.95, 0.95, 0.95, kk * a); cr.fill()
        cr.rectangle(x - 68, y - 63, 136, 110); cr.set_source_rgba(0.20, 0.28, 0.36, kk * a); cr.fill()
        cr.new_path(); cr.arc(x, y - 22, 22, 0, 2 * math.pi); cr.set_source_rgba(0.08, 0.12, 0.16, kk * a); cr.fill()
        cr.new_path(); cr.arc(x, y + 40, 40, math.pi, 0); cr.fill()
        cr.new_path(); cr.move_to(x - 60, y - 55); cr.line_to(x + 60, y + 40); cr.move_to(x + 60, y - 55); cr.line_to(x - 60, y + 40)
        cr.set_source_rgba(*RED, kk * a); cr.set_line_width(9); cr.stroke()
        pin(cr, x, y - 68, kk * a)

def m_spray(cr, t, k, a=1.0):
    """Pepper spray can hissing an orange cloud across the frame, a kitchen knife glinting behind it."""
    cx, cy = 220, 1130
    rrect(cr, cx - 55, cy - 120, 110, 260, 20); cr.set_source_rgba(0.85, 0.12, 0.15, a); cr.fill()
    rrect(cr, cx - 40, cy - 165, 80, 50, 8); cr.set_source_rgba(0.20, 0.20, 0.22, a); cr.fill()
    rrect(cr, cx - 45, cy - 40, 90, 80, 8); cr.set_source_rgba(0.96, 0.96, 0.96, a); cr.fill()
    text(cr, "PEPPER", cx, cy + 8, 22, RED, FONT, stroke=0, alpha=a)
    sp = ease(k * 2.5)
    random.seed(33)
    for i in range(46):
        u = random.random(); d = (u * 700 + t * 120) % 700 * sp
        px = cx + 40 + d; py = cy - 150 + math.sin(i * 1.7) * d * 0.25; r = 14 + d * 0.12
        cr.new_path(); cr.arc(px, py, r, 0, 2 * math.pi); cr.set_source_rgba(1.0, 0.55, 0.15, 0.22 * a * (1 - d / 760)); cr.fill()
    kk = ease((k - 0.45) * 3)
    if kk > 0:
        cr.save(); cr.translate(760, 1220 - 60 * kk); cr.rotate(-0.9)
        rrect(cr, -30, 0, 60, 170, 12); cr.set_source_rgba(0.18, 0.12, 0.08, kk * a); cr.fill()
        cr.new_path(); cr.move_to(-28, 0); cr.line_to(-28, -300); cr.curve_to(-10, -330, 20, -320, 30, -290); cr.line_to(30, 0); cr.close_path()
        cr.set_source_rgba(0.82, 0.85, 0.88, kk * a); cr.fill()
        gl = max(0.0, math.sin(t * 3)) ** 8
        cr.new_path(); cr.arc(10, -250, 24, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 1, gl * kk * a); cr.fill()
        cr.restore()

def m_dirtbike(cr, t, k, a=1.0):
    """Generic dirt bike rolling out of a dark garage (original drawing)."""
    base = 1370
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.06, 0.09, 0.08, a); cr.fill()
    cr.rectangle(140, 900, 800, base - 900); cr.set_source_rgba(0.03, 0.04, 0.05, a); cr.fill()
    g = cairo.LinearGradient(0, 900, 0, base); g.add_color_stop_rgba(0, 1, 0.85, 0.55, 0.05 * a); g.add_color_stop_rgba(1, 1, 0.85, 0.55, 0.30 * a)
    cr.rectangle(140, 900, 800, base - 900); cr.set_source(g); cr.fill()
    cr.rectangle(140, 900, 800, 90); cr.set_source_rgba(0.75, 0.72, 0.66, a); cr.fill()
    bx = 540 + (1 - ease(k * 2)) * -300
    cr.save(); cr.translate(bx, base - 75)
    for wx in (-170, 170):
        cr.new_path(); cr.arc(wx, 0, 75, 0, 2 * math.pi); cr.set_source_rgba(*INK, a); cr.set_line_width(26); cr.stroke()
        cr.new_path(); cr.arc(wx, 0, 14, 0, 2 * math.pi); cr.set_source_rgba(0.7, 0.7, 0.72, a); cr.fill()
    cr.set_source_rgba(0.70, 0.72, 0.75, a); cr.set_line_width(12)
    cr.new_path(); cr.move_to(-170, 0); cr.line_to(-40, -110); cr.line_to(60, -110); cr.line_to(170, 0); cr.stroke()
    cr.new_path(); cr.move_to(170, 0); cr.line_to(120, -190); cr.stroke()
    cr.new_path(); cr.move_to(-150, -150); cr.line_to(40, -150); cr.line_to(70, -110); cr.line_to(-60, -100); cr.close_path(); cr.set_source_rgba(*ORANGE, a); cr.fill()
    rrect(cr, -190, -175, 170, 34, 12); cr.set_source_rgba(0.12, 0.12, 0.14, a); cr.fill()
    cr.new_path(); cr.move_to(90, -200); cr.line_to(150, -200); cr.set_source_rgba(0.12, 0.12, 0.14, a); cr.set_line_width(12); cr.stroke()
    cr.new_path(); cr.move_to(140, -170); cr.line_to(220, -140); cr.line_to(200, -90); cr.close_path(); cr.set_source_rgba(*TEAL, a); cr.fill()
    cr.restore()

MOTIFS.update({"hoa_notice": m_hoa_notice, "lakehood": m_lakehood, "paintwall": m_paintwall, "mower": m_mower, "pool": m_pool,
               "container": m_container, "notices": m_notices, "spray": m_spray, "dirtbike": m_dirtbike})

# ---- Port Gellhorn missing tourists motifs (original drawings, nothing graphic) ----
def silhouette(cr, x, y, s, c, a):
    cr.new_path(); cr.arc(x, y - 30 * s, 24 * s, 0, 2 * math.pi); cr.set_source_rgba(*c, a); cr.fill()
    cr.new_path(); cr.arc(x, y + 34 * s, 44 * s, math.pi, 0); cr.close_path(); cr.fill()

def m_tipline(cr, t, k, a=1.0):
    """Smartphone ringing: KELLY COUNTY TIP LINE calling, pulsing rings, a red dot."""
    sh = math.sin(t * 40) * 6 * (math.sin(t * 3) > 0.2)
    cr.save(); cr.translate(540 + sh, 1090 + (1 - ease(k * 3)) * 400); cr.rotate(-0.05)
    for i in range(3):
        r = 280 + ((t * 160 + i * 110) % 330)
        cr.new_path(); cr.arc(0, 0, r, 0, 2 * math.pi); cr.set_source_rgba(*TEAL, 0.35 * a * (1 - (r - 280) / 330)); cr.set_line_width(6); cr.stroke()
    rrect(cr, -190, -330, 380, 660, 46); cr.set_source_rgba(0.08, 0.08, 0.10, a); cr.fill()
    rrect(cr, -170, -300, 340, 600, 30); cr.set_source_rgba(0.03, 0.10, 0.16, a); cr.fill()
    text(cr, "INCOMING CALL", 0, -210, 32, TEAL, FONT, stroke=0, alpha=a)
    cr.new_path(); cr.arc(0, -90, 66, 0, 2 * math.pi); cr.set_source_rgba(0.20, 0.26, 0.32, a); cr.fill()
    text(cr, "?", 0, -62, 80, WHITE, FONT, stroke=0, alpha=a)
    text(cr, "KELLY COUNTY", 0, 40, 40, WHITE, FONT, stroke=0, alpha=a)
    text(cr, "TIP LINE", 0, 92, 48, ORANGE, FONT, stroke=0, alpha=a)
    for x, c in ((-80, RED), (80, (0.15, 0.75, 0.35))):
        cr.new_path(); cr.arc(x, 210, 42, 0, 2 * math.pi); cr.set_source_rgba(*c, a); cr.fill()
    cr.restore()

def m_motel(cr, t, k, a=1.0):
    """Roadside motel at night with a flickering MOTEL sign and a board of MISSING posters."""
    base = 1390
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.10, 0.10, 0.12, a); cr.fill()
    cr.rectangle(60, 1010, 960, base - 1010); cr.set_source_rgba(0.55, 0.42, 0.38, a); cr.fill()
    cr.rectangle(40, 990, 1000, 34); cr.set_source_rgba(0.30, 0.20, 0.22, a); cr.fill()
    for i in range(7):
        x = 95 + i * 135
        cr.rectangle(x, 1160, 70, base - 1160); cr.set_source_rgba(0.18, 0.28, 0.36, a); cr.fill()
        text(cr, str(i + 1), x + 35, 1200, 30, BONE, FONT, stroke=0, alpha=a)
        on = 1 if (i * 3 + int(t * 2)) % 5 else 0.3
        cr.rectangle(x - 45, 1060, 40, 50); cr.set_source_rgba(1, 0.82, 0.45, on * 0.85 * a); cr.fill()
    fl = 1 if math.sin(t * 13) > -0.7 else 0.25
    rrect(cr, 640, 790, 340, 130, 16); cr.set_source_rgba(0.05, 0.05, 0.08, a); cr.fill_preserve(); cr.set_source_rgba(*PINK, fl * a); cr.set_line_width(6); cr.stroke()
    text(cr, "MOTEL", 810, 880, 82, PINK, FONT, stroke=0, alpha=fl * a)
    cr.rectangle(800, 920, 20, 70); cr.set_source_rgba(0.25, 0.25, 0.28, a); cr.fill()
    bx, by = 90, 760  # poster board
    cr.rectangle(bx, by, 480, 260); cr.set_source_rgba(0.42, 0.33, 0.24, a); cr.fill()
    for i in range(3):
        kk = ease((k * 1.5 - i * 0.15) * 4)
        if kk <= 0: continue
        px = bx + 85 + i * 155; py = by + 130
        cr.save(); cr.translate(px, py); cr.rotate((-0.06, 0.05, -0.03)[i])
        cr.rectangle(-65, -100, 130, 200); cr.set_source_rgba(0.96, 0.95, 0.90, kk * a); cr.fill()
        text(cr, "MISSING", 0, -68, 26, RED, FONT, stroke=0, alpha=kk * a)
        cr.rectangle(-45, -55, 90, 90); cr.set_source_rgba(0.55, 0.60, 0.65, kk * a); cr.fill()
        silhouette(cr, 0, -5, 0.8, (0.15, 0.18, 0.22), kk * a)
        text(cr, "?", 0, 80, 40, INK, FONT, stroke=0, alpha=kk * a)
        cr.restore(); pin(cr, px, py - 95, kk * a)

def _locker(cr, x, y, w, h, openk, a, photo=True, couple=False, glow=0.0):
    cr.rectangle(x, y, w, h); cr.set_source_rgba(0.05, 0.05, 0.06, a); cr.fill()
    if photo:
        fx, fy = x + w / 2, y + h * 0.35
        cr.rectangle(fx - 70, fy - 80, 140, 160); cr.set_source_rgba(0.75, 0.62, 0.35, a); cr.fill()
        cr.rectangle(fx - 56, fy - 66, 112, 132); cr.set_source_rgba(0.55, 0.58, 0.62, a); cr.fill()
        if couple:
            silhouette(cr, fx - 24, fy + 10, 0.8, (0.12, 0.14, 0.18), a); silhouette(cr, fx + 26, fy + 14, 0.72, (0.12, 0.14, 0.18), a)
        else:
            silhouette(cr, fx, fy + 10, 0.9, (0.12, 0.14, 0.18), a)
        if glow:
            cr.new_path(); cr.arc(fx, fy, 95 + 8 * math.sin(glow * 6), 0, 2 * math.pi); cr.set_source_rgba(*RED, 0.9 * a); cr.set_line_width(8); cr.stroke()
    cr.rectangle(x + 20, y + h * 0.7, w - 40, 14); cr.set_source_rgba(0.25, 0.25, 0.28, a); cr.fill()
    dw = w * (1 - 0.85 * openk)  # door swings open to the left
    cr.rectangle(x, y, dw, h); cr.set_source_rgba(0.30, 0.38, 0.40, a); cr.fill()
    if dw > 30:
        for j in range(4):
            cr.rectangle(x + dw * 0.2, y + 30 + j * 22, dw * 0.6, 8); cr.set_source_rgba(0.12, 0.15, 0.16, a); cr.fill()
        cr.rectangle(x + dw - 24, y + h / 2 - 30, 10, 60); cr.set_source_rgba(0.70, 0.72, 0.74, a); cr.fill()

def m_lockers(cr, t, k, a=1.0):
    """Red-lit warehouse room: a row of lockers swinging open on pinned victim photos, the fourth stays shut."""
    cr.rectangle(0, 740, W, 700); cr.set_source_rgba(0.16, 0.02, 0.04, 0.8 * a); cr.fill()
    bulb = 0.6 + 0.4 * (math.sin(t * 9) > -0.5)
    g = cairo.RadialGradient(540, 760, 20, 540, 760, 700); g.add_color_stop_rgba(0, 1, 0.15, 0.15, 0.45 * bulb * a); g.add_color_stop_rgba(1, 1, 0.15, 0.15, 0)
    cr.set_source(g); cr.rectangle(0, 740, W, 700); cr.fill()
    for i in range(4):
        op = ease((k * 1.5 - i * 0.2) * 3) if i < 3 else 0
        _locker(cr, 90 + i * 230, 860, 210, 520, op, a)
    cr.new_path(); cr.move_to(540, 740); cr.line_to(540, 790); cr.set_source_rgba(0.3, 0.3, 0.3, a); cr.set_line_width(4); cr.stroke()
    cr.new_path(); cr.arc(540, 805, 18, 0, 2 * math.pi); cr.set_source_rgba(1, 0.3, 0.3, bulb * a); cr.fill()

def m_locker4(cr, t, k, a=1.0):
    """Close-up: the fourth locker creaks open on a framed photo of two people, circled in red."""
    cr.rectangle(0, 740, W, 700); cr.set_source_rgba(0.16, 0.02, 0.04, 0.85 * a); cr.fill()
    op = ease(k * 2.2)
    cr.save(); cr.translate(540, 1100); cr.scale(1.5, 1.5)
    _locker(cr, -140, -230, 280, 460, op, a, couple=True, glow=t if op > 0.8 else 0.0)
    cr.restore()
    text(cr, "4", 540 - 250, 880, 90, RED, FONT, stroke=8, alpha=a)

def m_pinkcar(cr, t, k, a=1.0):
    """Junkyard at dusk: grey wrecks stacked behind a fence, one pink car with its trunk popping open, chains inside."""
    base = 1380
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.22, 0.18, 0.14, a); cr.fill()
    for i, (x, y, w) in enumerate(((60, 1050, 300), (330, 1000, 330), (680, 1040, 320), (120, 930, 260), (720, 930, 260))):
        rrect(cr, x, y, w, 90, 20); cr.set_source_rgba(0.30 + 0.05 * (i % 2), 0.32, 0.34, a); cr.fill()
    cx, cy = 540, 1290
    lid = ease((k - 0.3) * 3)
    rrect(cr, cx - 330, cy - 90, 660, 130, 30); cr.set_source_rgba(1.0, 0.45, 0.70, a); cr.fill()
    cr.new_path(); cr.move_to(cx - 220, cy - 90); cr.line_to(cx - 150, cy - 180); cr.line_to(cx + 120, cy - 180); cr.line_to(cx + 190, cy - 90); cr.close_path(); cr.set_source_rgba(0.95, 0.40, 0.65, a); cr.fill()
    cr.new_path(); cr.move_to(cx - 190, cy - 95); cr.line_to(cx - 140, cy - 165); cr.line_to(cx + 110, cy - 165); cr.line_to(cx + 160, cy - 95); cr.close_path(); cr.set_source_rgba(0.12, 0.16, 0.22, a); cr.fill()
    for wx in (cx - 200, cx + 200):
        cr.new_path(); cr.arc(wx, cy + 40, 52, 0, 2 * math.pi); cr.set_source_rgba(*INK, a); cr.fill()
    rrect(cr, cx + 235, cy - 20, 170, 56, 8); cr.set_source_rgba(0.96, 0.96, 0.92, a); cr.fill()  # plate on the rear
    text(cr, "PRTYGRL", cx + 320, cy + 22, 34, INK, FONT, stroke=0, alpha=a)
    cr.save(); cr.translate(cx + 190, cy - 90); cr.rotate(-1.1 * lid)  # trunk lid
    rrect(cr, 0, -14, 140, 28, 8); cr.set_source_rgba(1.0, 0.45, 0.70, a); cr.fill(); cr.restore()
    if lid > 0.3:
        for j in range(5):
            cr.new_path(); cr.arc(cx + 240 + j * 26, cy - 100 + math.sin(j + t * 2) * 4, 11, 0, 2 * math.pi); cr.set_source_rgba(0.72, 0.74, 0.78, lid * a); cr.set_line_width(6); cr.stroke()
    for x in range(0, W, 46):  # chain-link fence top
        cr.new_path(); cr.move_to(x, 860); cr.line_to(x + 23, 890); cr.line_to(x + 46, 860); cr.set_source_rgba(0.6, 0.62, 0.65, 0.6 * a); cr.set_line_width(3); cr.stroke()
    cr.new_path(); cr.move_to(0, 875); cr.line_to(W, 875); cr.set_source_rgba(0.6, 0.62, 0.65, 0.6 * a); cr.set_line_width(5); cr.stroke()

def m_body23(cr, t, k, a=1.0):
    """Split panel: car roof sinking in dark water (2) and a trailer with a floorboard prised up (3)."""
    cr.save(); cr.rectangle(60, 760, 470, 620); cr.clip()
    cr.rectangle(60, 760, 470, 620); cr.set_source_rgba(0.05, 0.12, 0.18, a); cr.fill()
    cr.new_path(); cr.move_to(140, 1040); cr.curve_to(170, 940, 230, 880, 250, 820); cr.set_source_rgba(0.10, 0.08, 0.07, a); cr.set_line_width(18); cr.stroke()
    cr.new_path(); cr.move_to(230, 880); cr.line_to(320, 840); cr.set_line_width(9); cr.stroke()
    wy = 1060
    sink = 20 * ease(k * 2)
    cr.new_path(); cr.move_to(170, wy + 30 + sink); cr.line_to(220, wy - 40 + sink); cr.line_to(400, wy - 40 + sink); cr.line_to(450, wy + 30 + sink); cr.close_path(); cr.set_source_rgba(0.55, 0.58, 0.62, a); cr.fill()
    cr.rectangle(240, wy - 26 + sink, 70, 40); cr.rectangle(325, wy - 26 + sink, 60, 40); cr.set_source_rgba(0.10, 0.16, 0.22, a); cr.fill()
    cr.rectangle(60, wy, 470, 380); cr.set_source_rgba(0.04, 0.22, 0.28, 0.85 * a); cr.fill()
    for i in range(5):
        y = wy + 10 + i * 30; cr.new_path(); cr.move_to(90 + (t * 30 + i * 60) % 80, y); cr.line_to(300 + (t * 30 + i * 60) % 80, y); cr.set_source_rgba(1, 1, 1, 0.15 * a); cr.set_line_width(3); cr.stroke()
    for i in range(6):
        by = wy + 260 - ((t * 60 + i * 50) % 260)
        cr.new_path(); cr.arc(300 + math.sin(t + i) * 30, by, 7, 0, 2 * math.pi); cr.set_source_rgba(0.8, 0.97, 1, 0.6 * a); cr.set_line_width(2); cr.stroke()
    text(cr, "2", 110, 840, 80, ORANGE, FONT, stroke=8, alpha=a)
    cr.restore()
    cr.save(); cr.rectangle(550, 760, 470, 620); cr.clip()
    cr.rectangle(550, 760, 470, 620); cr.set_source_rgba(0.08, 0.07, 0.10, a); cr.fill()
    rrect(cr, 590, 880, 400, 250, 40); cr.set_source_rgba(0.35, 0.55, 0.75, a); cr.fill()
    cr.rectangle(590, 990, 400, 20); cr.set_source_rgba(0.85, 0.85, 0.85, a); cr.fill()
    cr.rectangle(640, 920, 90, 60); cr.set_source_rgba(1, 0.85, 0.5, 0.6 * a); cr.fill()
    cr.rectangle(850, 940, 80, 190); cr.set_source_rgba(0.15, 0.22, 0.30, a); cr.fill()
    fy = 1240
    for j in range(8):  # floorboards
        x = 570 + j * 56; lift = ease((k - 0.3) * 3) if j == 3 else 0
        cr.save(); cr.translate(x, fy); cr.rotate(-0.5 * lift); cr.translate(0, -50 * lift)
        cr.rectangle(0, 0, 50, 120); cr.set_source_rgba(0.50, 0.36, 0.24, a); cr.fill(); cr.restore()
    if ease((k - 0.3) * 3) > 0.5:
        cr.rectangle(570 + 3 * 56, fy, 50, 120); cr.set_source_rgba(0.02, 0.02, 0.03, a); cr.fill()
        text(cr, "?", 570 + 3 * 56 + 25, fy + 80, 50, RED, FONT, stroke=0, alpha=a)
    text(cr, "3", 980, 840, 80, ORANGE, FONT, stroke=8, alpha=a)
    cr.restore()

def m_mine(cr, t, k, a=1.0):
    """Abandoned mine mouth in a hillside: timber frame, rails, swinging lantern, rocks sliding off a boarded pit."""
    base = 1390
    cr.new_path(); cr.move_to(0, 900); cr.curve_to(300, 720, 700, 700, W, 880); cr.line_to(W, base); cr.line_to(0, base); cr.close_path()
    cr.set_source_rgba(0.24, 0.18, 0.14, a); cr.fill()
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.14, 0.11, 0.09, a); cr.fill()
    cr.new_path(); cr.move_to(380, base - 60); cr.line_to(380, 980); cr.curve_to(380, 900, 700, 900, 700, 980); cr.line_to(700, base - 60); cr.close_path()
    cr.set_source_rgba(0.01, 0.01, 0.02, a); cr.fill()
    for x in (360, 700):
        cr.rectangle(x, 950, 30, base - 1010); cr.set_source_rgba(0.42, 0.28, 0.16, a); cr.fill()
    cr.rectangle(340, 930, 400, 34); cr.set_source_rgba(0.42, 0.28, 0.16, a); cr.fill()
    for i in range(2):
        cr.new_path(); cr.move_to(470 + i * 140, base - 60); cr.line_to(300 + i * 480, H - 380); cr.set_source_rgba(0.55, 0.55, 0.58, a); cr.set_line_width(8); cr.stroke()
    sw = math.sin(t * 2) * 0.3
    cr.save(); cr.translate(540, 964); cr.rotate(sw)
    cr.new_path(); cr.move_to(0, 0); cr.line_to(0, 60); cr.set_source_rgba(0.3, 0.3, 0.3, a); cr.set_line_width(4); cr.stroke()
    fl = 0.7 + 0.3 * math.sin(t * 17)
    g = cairo.RadialGradient(0, 85, 5, 0, 85, 160); g.add_color_stop_rgba(0, 1, 0.75, 0.35, 0.5 * fl * a); g.add_color_stop_rgba(1, 1, 0.75, 0.35, 0)
    cr.set_source(g); cr.arc(0, 85, 160, 0, 2 * math.pi); cr.fill()
    rrect(cr, -18, 62, 36, 46, 8); cr.set_source_rgba(1, 0.8, 0.4, fl * a); cr.fill()
    cr.restore()
    px, py = 180, 1300  # boarded pit with rocks
    for j in range(4):
        cr.rectangle(px - 120 + j * 62, py - 20, 56, 40); cr.set_source_rgba(0.45, 0.32, 0.20, a); cr.fill()
    random.seed(44); slide = ease((k - 0.35) * 2.5)
    for i in range(7):
        rx = px - 100 + random.uniform(0, 200); ry = py - 40 - random.uniform(0, 50); r = random.uniform(22, 36)
        dx = (rx - px) * 2.5 * slide; dy = 60 * slide
        cr.new_path(); cr.arc(rx + dx, ry + dy, r, 0, 2 * math.pi); cr.set_source_rgba(0.40, 0.38, 0.36, a); cr.fill()
    if slide > 0.6:
        pr = 0.5 + 0.5 * math.sin(t * 6)
        cr.new_path(); cr.arc(px, py, 150, 0, 2 * math.pi); cr.set_source_rgba(*PINK, 0.6 * pr * a); cr.set_line_width(6); cr.stroke()

def m_ferris(cr, t, k, a=1.0):
    """Abandoned fairground Ferris wheel overgrown with vines, behind a red fence; the lowest cabin glows."""
    cx, cy, R = 540, 985, 285
    base = 1400
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.06, 0.08, 0.07, a); cr.fill()
    for sx in (-1, 1):
        cr.new_path(); cr.move_to(cx, cy); cr.line_to(cx + sx * 220, base); cr.set_source_rgba(0.35, 0.38, 0.42, a); cr.set_line_width(16); cr.stroke()
    rot = 0.08 * math.sin(t * 0.7) * ease(k * 2)
    cr.new_path(); cr.arc(cx, cy, R, 0, 2 * math.pi); cr.set_source_rgba(0.55, 0.58, 0.62, a); cr.set_line_width(10); cr.stroke()
    cr.new_path(); cr.arc(cx, cy, R - 40, 0, 2 * math.pi); cr.set_line_width(4); cr.stroke()
    n = 10
    for i in range(n):
        ang = rot + i * 2 * math.pi / n
        ex, ey = cx + math.cos(ang) * R, cy + math.sin(ang) * R
        cr.new_path(); cr.move_to(cx, cy); cr.line_to(ex, ey); cr.set_source_rgba(0.50, 0.53, 0.57, a); cr.set_line_width(5); cr.stroke()
        low = i == 2  # the one nearest the bottom (angle ~ pi/2 * 0.8)
        cr.new_path(); cr.move_to(ex, ey); cr.line_to(ex, ey + 30); cr.set_line_width(4); cr.stroke()
        glow = (0.55 + 0.45 * math.sin(t * 4)) if low and k > 0.35 else 0
        rrect(cr, ex - 38, ey + 28, 76, 64, 14); cr.set_source_rgba(*((1.0, 0.35, 0.60) if glow else (0.30, 0.42, 0.40)), (0.5 + 0.5 * glow if glow else 1) * a); cr.fill()
        if low and glow:
            text(cr, "?", ex, ey + 80, 44, WHITE, FONT, stroke=0, alpha=a)
    cr.new_path(); cr.arc(cx, cy, 24, 0, 2 * math.pi); cr.set_source_rgba(0.35, 0.38, 0.42, a); cr.fill()
    random.seed(55)
    for i in range(14):  # vines
        ang = random.uniform(0, 2 * math.pi); r0 = R + random.uniform(-10, 10)
        x0, y0 = cx + math.cos(ang) * r0, cy + math.sin(ang) * r0
        cr.new_path(); cr.move_to(x0, y0); cr.curve_to(x0 + 20, y0 + 40, x0 - 20, y0 + 80, x0 + 5, y0 + 120 + math.sin(t + i) * 6)
        cr.set_source_rgba(0.15, 0.45, 0.20, a); cr.set_line_width(7); cr.stroke()
    for x in range(40, W, 60):  # red fence
        cr.rectangle(x, base - 60, 12, 60); cr.set_source_rgba(*RED, a); cr.fill()
    cr.rectangle(0, base - 52, W, 10); cr.rectangle(0, base - 20, W, 10); cr.set_source_rgba(*RED, a); cr.fill()

MOTIFS.update({"tipline": m_tipline, "motel": m_motel, "lockers": m_lockers, "locker4": m_locker4, "pinkcar": m_pinkcar,
               "body23": m_body23, "mine": m_mine, "ferris": m_ferris})

# ---- President's bunkers (original drawings) ----
def code_pad(cr, t, k, a, code, kx, ky, start=0.1, speed=9, s=1.0):
    """Generic wall/tree keypad that types `code`; LED turns green when complete."""
    cr.save(); cr.translate(kx, ky); cr.scale(s, s)
    rrect(cr, -130, -230, 260, 430, 24); cr.set_source_rgba(0.12, 0.14, 0.17, a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, a); cr.set_line_width(5); cr.stroke()
    n = min(len(code), int(max(0.0, k - start) * speed))
    rrect(cr, -108, -205, 216, 70, 10); cr.set_source_rgba(0.03, 0.12, 0.10, a); cr.fill()
    text(cr, code[:n] if n else "_", 0, -150, 50, ORANGE, FONT, stroke=0, alpha=a, maxw=200)
    for i in range(12):
        bx = -62 + (i % 3) * 62; by = -95 + (i // 3) * 62
        lab = "123456789*0#"[i]; pressed = n > 0 and n < len(code) + 1 and lab == code[n - 1] and (t * 9) % 1 < 0.5
        rrect(cr, bx - 24, by - 24, 48, 48, 8); cr.set_source_rgba(*(ORANGE if pressed else (0.30, 0.33, 0.38)), a); cr.fill()
        text(cr, lab, bx, by + 12, 30, WHITE, FONT2, stroke=0, alpha=a)
    led = (0.2, 0.9, 0.4) if n >= len(code) else RED
    cr.new_path(); cr.arc(0, 170, 12, 0, 2 * math.pi); cr.set_source_rgba(*led, a); cr.fill()
    cr.restore()
    return n >= len(code)

def tank(cr, t, a, cx, by, s=1.0):
    """Generic Cold War style tank silhouette (original drawing, no real model)."""
    cr.save(); cr.translate(cx, by); cr.scale(s, s)
    olive, dark = (0.30, 0.36, 0.22), (0.16, 0.19, 0.12)
    rrect(cr, -250, -90, 500, 90, 45); cr.set_source_rgba(*dark, a); cr.fill()  # tracks
    for i in range(6):
        wx = -200 + i * 80; rot = t * 4
        cr.new_path(); cr.arc(wx, -45, 30, 0, 2 * math.pi); cr.set_source_rgba(0.36, 0.38, 0.32, a); cr.fill()
        cr.new_path(); cr.move_to(wx + math.cos(rot) * 24, -45 + math.sin(rot) * 24); cr.line_to(wx - math.cos(rot) * 24, -45 - math.sin(rot) * 24)
        cr.set_source_rgba(*dark, a); cr.set_line_width(5); cr.stroke()
    cr.new_path(); cr.move_to(-270, -90); cr.line_to(-230, -150); cr.line_to(240, -150); cr.line_to(280, -90); cr.close_path(); cr.set_source_rgba(*olive, a); cr.fill()  # hull
    cr.new_path(); cr.move_to(-120, -150); cr.curve_to(-110, -250, 110, -250, 130, -150); cr.close_path(); cr.set_source_rgba(0.34, 0.40, 0.25, a); cr.fill()  # turret
    cr.rectangle(110, -212, 300, 22); cr.set_source_rgba(*olive, a); cr.fill()  # barrel
    cr.rectangle(395, -218, 28, 34); cr.set_source_rgba(*dark, a); cr.fill()
    cr.new_path(); cr.arc(-20, -250, 26, math.pi, 0); cr.set_source_rgba(*dark, a); cr.fill()  # hatch
    star_path(cr, -160, -120, 20); cr.set_source_rgba(0.9, 0.9, 0.85, 0.8 * a); cr.fill()
    cr.restore()

def m_tank(cr, t, k, a=1.0):
    """Hangar bay door rolls up, floodlights, a tank rolls out."""
    base = 1400
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.10, 0.11, 0.12, a); cr.fill()
    for j in range(0, W, 120):
        cr.rectangle(j, base + 6, 60, 10); cr.set_source_rgba(*ORANGE, 0.6 * a); cr.fill()
    cr.rectangle(40, 700, W - 80, base - 700); cr.set_source_rgba(0.22, 0.24, 0.26, a); cr.fill()  # bunker wall
    cr.rectangle(110, 800, W - 220, base - 800); cr.set_source_rgba(0.02, 0.03, 0.04, a); cr.fill()  # bay
    op = ease(k * 2.0)
    g = cairo.LinearGradient(0, 800, 0, base); g.add_color_stop_rgba(0, 1, 0.9, 0.6, 0.05 * a); g.add_color_stop_rgba(1, 1, 0.9, 0.6, 0.30 * op * a)
    cr.rectangle(110, 800, W - 220, base - 800); cr.set_source(g); cr.fill()
    tank(cr, t, a, 470 + 60 * ease((k - 0.2) * 1.5), base - 20, 0.95)
    dh = (base - 800) * (1 - op)  # door panel
    cr.rectangle(110, 800, W - 220, dh); cr.set_source_rgba(0.45, 0.48, 0.44, a); cr.fill()
    for y in range(800, int(800 + dh), 60):
        cr.new_path(); cr.move_to(110, y); cr.line_to(W - 110, y); cr.set_source_rgba(0.30, 0.32, 0.30, a); cr.set_line_width(4); cr.stroke()
    for x in (110, W - 110):  # hazard stripes on the frame
        for j in range(0, base - 800, 60):
            cr.rectangle(x - 18, 800 + j, 36, 30); cr.set_source_rgba(*(ORANGE if (j // 60) % 2 else INK), a); cr.fill()
    bl = 0.6 + 0.4 * math.sin(t * 6)
    for x in (200, W - 200):
        cr.new_path(); cr.arc(x, 750, 22, 0, 2 * math.pi); cr.set_source_rgba(*RED, bl * a); cr.fill()

def m_memorial(cr, t, k, a=1.0):
    """Curved wall of memorial plaques at night; an old man sits slumped against it with a bottle."""
    base = 1390
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.14, 0.13, 0.16, a); cr.fill()
    for i in range(9):  # curved wall of plaques
        ang = math.pi * (0.12 + 0.76 * i / 8)
        x = 540 - math.cos(ang) * 470; y = 1000 - math.sin(ang) * 120
        h = 330 + math.sin(ang) * 40
        cr.rectangle(x - 52, y, 104, base - y); cr.set_source_rgba(0.55, 0.52, 0.48, a); cr.fill()
        rrect(cr, x - 38, y + 30, 76, 96, 6); cr.set_source_rgba(0.75, 0.62, 0.30, a); cr.fill()
        for j in range(3):
            cr.rectangle(x - 26, y + 52 + j * 22, 52, 6); cr.set_source_rgba(0.40, 0.32, 0.14, a); cr.fill()
    fl = 0.8 + 0.2 * math.sin(t * 9)  # candles / flowers at the base
    for x in (300, 420, 660, 780):
        cr.rectangle(x - 8, base - 40, 16, 40); cr.set_source_rgba(0.95, 0.92, 0.85, a); cr.fill()
        cr.new_path(); cr.arc(x, base - 50, 9, 0, 2 * math.pi); cr.set_source_rgba(1, 0.75, 0.3, fl * a); cr.fill()
    sx, sy = 560, base - 10  # seated old man silhouette
    c = (0.04, 0.04, 0.06)
    cr.new_path(); cr.arc(sx - 40, sy - 235, 36, 0, 2 * math.pi); cr.set_source_rgba(*c, a); cr.fill()
    cr.new_path(); cr.move_to(sx - 95, sy - 190); cr.curve_to(sx - 20, sy - 200, sx + 10, sy - 120, sx + 10, sy - 60); cr.line_to(sx - 100, sy - 60); cr.close_path(); cr.fill()
    cr.new_path(); cr.move_to(sx - 20, sy - 70); cr.line_to(sx + 130, sy - 60); cr.line_to(sx + 140, sy); cr.line_to(sx + 105, sy); cr.line_to(sx + 100, sy - 30); cr.line_to(sx - 40, sy - 20); cr.close_path(); cr.fill()
    cr.save(); cr.translate(sx + 60, sy - 110); cr.rotate(0.5 + 0.08 * math.sin(t * 1.5))  # bottle
    rrect(cr, -14, -40, 28, 70, 8); cr.set_source_rgba(0.25, 0.55, 0.30, 0.9 * a); cr.fill(); cr.rectangle(-6, -62, 12, 26); cr.fill(); cr.restore()
    for i in range(3):  # drunk "z" bubbles
        p = (t * 0.5 + i / 3) % 1
        text(cr, "?", sx - 10 + 40 * p, sy - 300 - 120 * p, 40 + 30 * p, TEAL, stroke=0, alpha=a * (1 - p))

def m_blueprint(cr, t, k, a=1.0):
    """Projector beam throws a fallout-shelter blueprint on the wall; a tape recorder plays."""
    sx, sy, sw, sh = 150, 720, 780, 470
    cr.rectangle(sx, sy, sw, sh); cr.set_source_rgba(0.90, 0.92, 0.95, 0.12 * a); cr.fill()
    p = ease(k * 2.5)
    cr.save(); cr.rectangle(sx, sy, sw, sh); cr.clip()
    cr.set_source_rgba(*TEAL, 0.9 * a * p); cr.set_line_width(5)
    rooms = [(200, 790, 220, 150), (420, 790, 180, 150), (600, 790, 280, 320), (200, 940, 400, 170)]
    for (x, y, w, h) in rooms: cr.rectangle(x, y, w, h); cr.stroke()
    cr.set_line_width(2)
    for i in range(0, sw, 40):
        cr.new_path(); cr.move_to(sx + i, sy); cr.line_to(sx + i, sy + sh); cr.set_source_rgba(*TEAL, 0.15 * a * p); cr.stroke()
    cr.new_path(); cr.arc(740, 950, 60, 0, 2 * math.pi); cr.set_source_rgba(*PINK, 0.9 * a * p); cr.set_line_width(6); cr.stroke()
    text(cr, "SHELTER", 310, 1060, 40, WHITE, FONT2, stroke=0, alpha=a * p)
    cr.restore()
    g = cairo.LinearGradient(540, 1330, 540, 1190); g.add_color_stop_rgba(0, 1, 1, 0.9, 0.35 * a); g.add_color_stop_rgba(1, 1, 1, 0.9, 0.05 * a)
    cr.new_path(); cr.move_to(500, 1330); cr.line_to(sx, sy + sh); cr.line_to(sx + sw, sy + sh); cr.line_to(580, 1330); cr.close_path(); cr.set_source(g); cr.fill()
    cr.rectangle(0, 1370, W, H - 1370); cr.set_source_rgba(0.20, 0.13, 0.08, a); cr.fill()  # table
    rrect(cr, 440, 1300, 200, 80, 14); cr.set_source_rgba(0.25, 0.27, 0.30, a); cr.fill()  # projector
    cr.new_path(); cr.arc(540, 1330, 26, 0, 2 * math.pi); cr.set_source_rgba(1, 1, 0.9, a); cr.fill()
    rrect(cr, 740, 1290, 220, 90, 10); cr.set_source_rgba(0.12, 0.12, 0.14, a); cr.fill()  # tape recorder
    for rx in (800, 900):
        cr.new_path(); cr.arc(rx, 1330, 22, 0, 2 * math.pi); cr.set_source_rgba(0.6, 0.6, 0.62, a); cr.fill()
        ang = t * 5; cr.new_path(); cr.move_to(rx, 1330); cr.line_to(rx + math.cos(ang) * 20, 1330 + math.sin(ang) * 20); cr.set_source_rgba(*INK, a); cr.set_line_width(4); cr.stroke()
    for i in range(3):
        r = 30 + ((t * 60 + i * 30) % 90)
        cr.new_path(); cr.arc(850, 1290, r, -math.pi * 0.8, -math.pi * 0.2); cr.set_source_rgba(*ORANGE, a * 0.7 * (1 - r / 120)); cr.set_line_width(4); cr.stroke()

def m_bunkerdoor(cr, t, k, a=1.0):
    """Small rocky island with a round graffiti-covered bunker door and a keypad typing 010317."""
    cr.rectangle(0, 1340, W, H - 1340); cr.set_source_rgba(0.03, 0.18, 0.26, a); cr.fill()
    for i in range(5):
        y = 1360 + i * 24; x = (t * 40 + i * 90) % 200
        for j in range(-1, 7):
            cr.new_path(); cr.move_to(x + j * 200, y); cr.line_to(x + j * 200 + 80, y); cr.set_source_rgba(0.6, 0.9, 1, 0.25 * a); cr.set_line_width(3); cr.stroke()
    cr.new_path(); cr.move_to(60, 1350); cr.curve_to(140, 900, 820, 880, 1020, 1350); cr.close_path(); cr.set_source_rgba(0.32, 0.30, 0.27, a); cr.fill()
    cx, cy, r = 440, 1160, 170  # round door
    cr.new_path(); cr.arc(cx, cy, r + 26, 0, 2 * math.pi); cr.set_source_rgba(0.20, 0.20, 0.20, a); cr.fill()
    cr.new_path(); cr.arc(cx, cy, r, 0, 2 * math.pi); cr.set_source_rgba(0.50, 0.52, 0.52, a); cr.fill()
    for i in range(8):
        ang = i * math.pi / 4
        cr.new_path(); cr.arc(cx + math.cos(ang) * (r - 24), cy + math.sin(ang) * (r - 24), 9, 0, 2 * math.pi); cr.set_source_rgba(0.30, 0.30, 0.32, a); cr.fill()
    cr.set_line_cap(cairo.LINE_CAP_ROUND)  # graffiti scribbles
    for (c, pts) in ((PINK, [(350, 1100), (390, 1060), (420, 1120), (470, 1070), (520, 1110)]), (TEAL, [(340, 1210), (400, 1250), (460, 1200), (530, 1240)]), (ORANGE, [(380, 1160), (430, 1150), (480, 1175)])):
        cr.new_path(); cr.move_to(*pts[0])
        for p in pts[1:]: cr.line_to(*p)
        cr.set_source_rgba(*c, 0.8 * a); cr.set_line_width(10); cr.stroke()
    ok = code_pad(cr, t, k, a, "010317", 780, 1090, start=0.15, speed=10, s=0.72)
    if ok:
        pr = 0.5 + 0.5 * math.sin(t * 6)
        cr.new_path(); cr.arc(cx, cy, r + 40, 0, 2 * math.pi); cr.set_source_rgba(0.2, 0.9, 0.4, 0.7 * pr * a); cr.set_line_width(8); cr.stroke()

def m_alienphoto(cr, t, k, a=1.0):
    """Framed old photo: a suited man shaking hands with a grey alien on a mountain peak."""
    kk = back(k * 2.5)
    cr.save(); cr.translate(540, 1060); cr.rotate(-0.04 + 0.02 * math.sin(t)); cr.scale(0.8 + 0.2 * kk, 0.8 + 0.2 * kk)
    rrect(cr, -330, -300, 660, 600, 14); cr.set_source_rgba(0.42, 0.27, 0.12, a); cr.fill()
    cr.rectangle(-290, -260, 580, 520); cr.set_source_rgba(0.93, 0.90, 0.82, a); cr.fill()
    cr.rectangle(-270, -240, 540, 440); cr.set_source_rgba(0.08, 0.10, 0.16, a); cr.fill()
    random.seed(3)
    for _ in range(30):
        cr.new_path(); cr.arc(random.uniform(-260, 260), random.uniform(-230, -20), random.uniform(1, 3), 0, 2 * math.pi); cr.set_source_rgba(1, 1, 0.9, 0.7 * a); cr.fill()
    cr.new_path(); cr.move_to(-270, 200); cr.line_to(-120, -20); cr.line_to(-40, 40); cr.line_to(60, -90); cr.line_to(270, 200); cr.close_path()
    cr.set_source_rgba(0.30, 0.32, 0.36, a); cr.fill()
    cr.new_path(); cr.move_to(20, -40); cr.line_to(60, -90); cr.line_to(100, -40); cr.close_path(); cr.set_source_rgba(0.9, 0.92, 0.95, a); cr.fill()
    dk = (0.03, 0.04, 0.06)
    cr.new_path(); cr.arc(-80, 30, 28, 0, 2 * math.pi); cr.set_source_rgba(*dk, a); cr.fill()  # man
    cr.new_path(); cr.move_to(-125, 190); cr.line_to(-115, 70); cr.curve_to(-100, 55, -60, 55, -45, 70); cr.line_to(-35, 190); cr.close_path(); cr.fill()
    cr.new_path(); cr.move_to(-50, 95); cr.line_to(0, 115); cr.set_line_width(16); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.stroke()
    gr = (0.62, 0.70, 0.66)  # grey alien
    cr.save(); cr.translate(70, 20); cr.scale(1, 1.25); cr.new_path(); cr.arc(0, 0, 38, 0, 2 * math.pi); cr.restore(); cr.set_source_rgba(*gr, a); cr.fill()
    for ex in (-15, 15):
        cr.save(); cr.translate(70 + ex, 25); cr.rotate(0.5 if ex < 0 else -0.5); cr.scale(1, 0.55); cr.new_path(); cr.arc(0, 0, 14, 0, 2 * math.pi); cr.restore(); cr.set_source_rgba(*INK, a); cr.fill()
    cr.new_path(); cr.move_to(45, 190); cr.line_to(55, 80); cr.curve_to(62, 66, 80, 66, 88, 80); cr.line_to(98, 190); cr.close_path(); cr.set_source_rgba(*gr, a); cr.fill()
    cr.new_path(); cr.move_to(55, 100); cr.line_to(5, 115); cr.set_line_width(10); cr.stroke()
    gl = 0.5 + 0.5 * math.sin(t * 5)
    cr.new_path(); cr.arc(2, 115, 26, 0, 2 * math.pi); cr.set_source_rgba(*TEAL, 0.35 * gl * a); cr.fill()
    text(cr, "CLASSIFIED", 0, 245, 34, RED, FONT, stroke=0, alpha=a)
    cr.restore()

def m_redphone(cr, t, k, a=1.0):
    """Red desk phone rattling; a radio beside it reads out four numbers."""
    cr.rectangle(0, 1330, W, H - 1330); cr.set_source_rgba(0.25, 0.15, 0.09, a); cr.fill()
    rg = ease(k * 4) * (1 - ease((k - 0.45) * 5))
    sh = math.sin(t * 45) * 7 * rg
    cr.save(); cr.translate(300 + sh, 1250)
    cr.new_path(); cr.move_to(-150, 80); cr.line_to(-110, -40); cr.line_to(110, -40); cr.line_to(150, 80); cr.close_path(); cr.set_source_rgba(0.80, 0.08, 0.10, a); cr.fill()
    lift = ease((k - 0.4) * 4) * 90
    cr.save(); cr.translate(0, -lift); cr.rotate(-0.25 * lift / 90)
    rrect(cr, -170, -100, 340, 60, 30); cr.set_source_rgba(0.90, 0.12, 0.14, a); cr.fill()
    cr.restore()
    cr.new_path(); cr.arc(0, 25, 50, 0, 2 * math.pi); cr.set_source_rgba(0.95, 0.90, 0.85, a); cr.fill()
    for i in range(10):
        ang = i * 2 * math.pi / 10
        cr.new_path(); cr.arc(math.cos(ang) * 34, 25 + math.sin(ang) * 34, 7, 0, 2 * math.pi); cr.set_source_rgba(*INK, a); cr.fill()
    cr.restore()
    for i in range(2):
        if rg > 0.05:
            r = 190 + ((t * 200 + i * 60) % 120)
            cr.new_path(); cr.arc(300, 1220, r, -math.pi * 0.85, -math.pi * 0.15); cr.set_source_rgba(*RED, a * rg * (1 - (r - 190) / 120)); cr.set_line_width(6); cr.stroke()
    rx, ry = 790, 1190  # radio
    rrect(cr, rx - 190, ry - 130, 380, 260, 20); cr.set_source_rgba(0.40, 0.30, 0.20, a); cr.fill()
    rrect(cr, rx - 160, ry - 100, 320, 90, 10); cr.set_source_rgba(0.03, 0.12, 0.10, a); cr.fill()
    code = "5297"; n = min(4, int(max(0.0, k - 0.45) * 9))
    text(cr, " ".join(code[:n]) if n else "...", rx, ry - 35, 60, ORANGE, FONT, stroke=0, alpha=a)
    for j in range(5):
        cr.new_path(); cr.move_to(rx - 150, ry + 20 + j * 18); cr.line_to(rx + 20, ry + 20 + j * 18); cr.set_source_rgba(0.2, 0.15, 0.1, a); cr.set_line_width(6); cr.stroke()
    for dx in (80, 140):
        cr.new_path(); cr.arc(rx + dx, ry + 60, 24, 0, 2 * math.pi); cr.set_source_rgba(0.85, 0.80, 0.70, a); cr.fill()
    cr.new_path(); cr.move_to(rx + 120, ry - 130); cr.line_to(rx + 180, ry - 300); cr.set_source_rgba(0.75, 0.75, 0.78, a); cr.set_line_width(5); cr.stroke()

def m_safe(cr, t, k, a=1.0):
    """Wall safe: four number wheels shuffle 5297 into 2975, then the door swings open on a glow."""
    cx, cy = 540, 1090
    rrect(cr, cx - 320, cy - 300, 640, 600, 30); cr.set_source_rgba(0.20, 0.22, 0.25, a); cr.fill()
    op = ease((k - 0.6) * 3)
    if op > 0:
        g = cairo.RadialGradient(cx, cy, 20, cx, cy, 300); g.add_color_stop_rgba(0, 1, 0.85, 0.5, 0.8 * a); g.add_color_stop_rgba(1, 1, 0.85, 0.5, 0.1 * a)
        rrect(cr, cx - 280, cy - 260, 560, 520, 20); cr.set_source(g); cr.fill()
    cr.save(); cr.translate(cx - 280, 0); cr.scale(1 - 0.75 * op, 1); cr.translate(-(cx - 280), 0)
    rrect(cr, cx - 280, cy - 260, 560, 520, 20); cr.set_source_rgba(0.42, 0.45, 0.48, a); cr.fill_preserve(); cr.set_source_rgba(0.28, 0.30, 0.32, a); cr.set_line_width(8); cr.stroke()
    src, dst = "5297", "2975"
    m = ease((k - 0.15) * 3)
    for i, ch in enumerate(src):
        j = dst.index(ch)
        x = cx - 180 + (i + (j - i) * m) * 120; y = cy - 90 - math.sin(m * math.pi) * 60 * (1 if (j - i) > 0 else -1)
        rrect(cr, x - 48, y - 62, 96, 124, 12); cr.set_source_rgba(*INK, a); cr.fill()
        text(cr, ch, x, y + 30, 86, ORANGE if m > 0.95 else WHITE, FONT, stroke=0, alpha=a)
    cr.new_path(); cr.arc(cx, cy + 130, 70, 0, 2 * math.pi); cr.set_source_rgba(0.30, 0.32, 0.34, a); cr.fill()
    for i in range(3):
        ang = t * 0.5 + i * 2 * math.pi / 3
        cr.new_path(); cr.move_to(cx, cy + 130); cr.line_to(cx + math.cos(ang) * 90, cy + 130 + math.sin(ang) * 90); cr.set_source_rgba(0.75, 0.78, 0.80, a); cr.set_line_width(12); cr.stroke()
    cr.restore()

def m_obsess(cr, t, k, a=1.0):
    """Old pistol on a cloth; a photo of a dark field with an X flips to show OBSESS on the back."""
    cr.rectangle(0, 1150, W, H - 1150); cr.set_source_rgba(0.35, 0.08, 0.10, a); cr.fill()
    cr.save(); cr.translate(250, 1250); cr.rotate(-0.12)  # generic old pistol silhouette
    c = (0.18, 0.18, 0.20)
    cr.new_path(); cr.move_to(-150, -40); cr.line_to(130, -40); cr.line_to(130, -5); cr.line_to(-40, -5); cr.line_to(-60, 90); cr.line_to(-120, 90); cr.line_to(-110, -5); cr.line_to(-150, -5); cr.close_path()
    cr.set_source_rgba(*c, a); cr.fill()
    cr.new_path(); cr.arc(-50, 10, 22, 0, math.pi); cr.set_source_rgba(*c, a); cr.set_line_width(6); cr.stroke()
    for gy in (20, 45, 70):
        cr.new_path(); cr.move_to(-112, gy); cr.line_to(-66, gy); cr.set_source_rgba(0.45, 0.30, 0.15, a); cr.set_line_width(5); cr.stroke()
    cr.restore()
    text(cr, "1922", 250, 1120, 50, ORANGE, FONT, stroke=6, alpha=a)
    fk = ease((k - 0.35) * 3)  # photo flip
    sx = abs(math.cos(fk * math.pi))
    back_side = fk > 0.5
    cr.save(); cr.translate(700, 1050); cr.rotate(0.06); cr.scale(max(0.02, sx), 1)
    cr.rectangle(-220, -260, 440, 480); cr.set_source_rgba(0.95, 0.93, 0.86, a); cr.fill()
    if not back_side:
        cr.rectangle(-190, -230, 380, 360); cr.set_source_rgba(0.05, 0.08, 0.06, a); cr.fill()
        cr.new_path(); cr.move_to(-190, 40); cr.curve_to(-60, 0, 60, 20, 190, -10); cr.line_to(190, 130); cr.line_to(-190, 130); cr.close_path(); cr.set_source_rgba(0.08, 0.14, 0.08, a); cr.fill()
        cr.set_source_rgba(*RED, a); cr.set_line_width(12); cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.new_path(); cr.move_to(-30, 30); cr.line_to(30, 90); cr.move_to(30, 30); cr.line_to(-30, 90); cr.stroke()
    else:
        cr.scale(-1 if fk < 0.5 else 1, 1)
        text(cr, "OBSESS", 0, 20, 96, RED, FONT, stroke=0, alpha=a)
        cr.new_path(); cr.move_to(-160, 60); cr.line_to(160, 50); cr.set_source_rgba(*RED, 0.8 * a); cr.set_line_width(6); cr.stroke()
    cr.restore()

def m_hatch(cr, t, k, a=1.0):
    """Forest floor: square metal hatch in the leaves, a keypad fixed to a tree types OBSESS as 085355."""
    base = 1380
    cr.rectangle(0, base - 40, W, H - base + 40); cr.set_source_rgba(0.08, 0.12, 0.07, a); cr.fill()
    cr.rectangle(760, 700, 130, base - 700); cr.set_source_rgba(0.22, 0.15, 0.10, a); cr.fill()  # trunk
    for y in range(720, base, 70):
        cr.new_path(); cr.move_to(770, y); cr.curve_to(800, y + 20, 850, y - 10, 880, y + 15); cr.set_source_rgba(0.14, 0.09, 0.06, a); cr.set_line_width(4); cr.stroke()
    ok = code_pad(cr, t, k, a, "085355", 825, 1020, start=0.25, speed=10, s=0.62)
    op = ease((k - 0.75) * 4)
    hx, hy = 360, 1350  # hatch (perspective)
    cr.new_path(); cr.move_to(hx - 220, hy + 60); cr.line_to(hx - 160, hy - 60); cr.line_to(hx + 160, hy - 60); cr.line_to(hx + 220, hy + 60); cr.close_path()
    cr.set_source_rgba(0.35, 0.38, 0.40, a); cr.fill()
    if op > 0:
        cr.new_path(); cr.move_to(hx - 190, hy + 45); cr.line_to(hx - 140, hy - 45); cr.line_to(hx + 140, hy - 45); cr.line_to(hx + 190, hy + 45); cr.close_path()
        cr.set_source_rgba(0.9, 1, 0.9, 0.5 * op * a); cr.fill()
        cr.new_path(); cr.move_to(hx - 140, hy - 45); cr.line_to(hx - 140, hy - 45 - 260 * op); cr.line_to(hx + 140, hy - 45 - 260 * op); cr.line_to(hx + 140, hy - 45); cr.close_path()
        cr.set_source_rgba(0.45, 0.48, 0.50, a); cr.fill()
    for i in range(12):  # leaves
        random.seed(90 + i); lx = random.uniform(40, 1040); ly = random.uniform(base - 30, base + 80)
        cr.save(); cr.translate(lx, ly); cr.rotate(random.uniform(0, 3)); cr.scale(1, 0.5); cr.new_path(); cr.arc(0, 0, 18, 0, 2 * math.pi); cr.restore()
        cr.set_source_rgba(0.55, 0.35, 0.12, 0.8 * a); cr.fill()
    # letter -> digit mapping card
    L, D = "OBSESS", "085355"
    for i in range(6):
        x = 120 + i * 100; y = 820
        rrect(cr, x - 42, y - 48, 84, 96, 10); cr.set_source_rgba(*INK, 0.85 * a); cr.fill()
        m = ease((k - 0.1 - i * 0.08) * 4)
        text(cr, L[i] if m < 0.5 else D[i], x, y + 24, 66, RED if m < 0.5 else ORANGE, FONT, stroke=0, alpha=a)

def m_tvchair(cr, t, k, a=1.0):
    """Dark control room: a lone chair faces an old TV showing a hypnotic spiral."""
    base = 1400
    cr.rectangle(0, base, W, H - base); cr.set_source_rgba(0.06, 0.06, 0.08, a); cr.fill()
    tx, ty = 540, 960
    g = cairo.RadialGradient(tx, ty, 40, tx, ty, 520); g.add_color_stop_rgba(0, *TEAL, 0.25 * a); g.add_color_stop_rgba(1, *TEAL, 0)
    cr.set_source(g); cr.paint()
    rrect(cr, tx - 250, ty - 200, 500, 380, 30); cr.set_source_rgba(0.30, 0.25, 0.20, a); cr.fill()
    cr.save(); rrect(cr, tx - 210, ty - 165, 360, 310, 40); cr.clip()
    cr.set_source_rgba(0.85, 0.95, 0.95, a); cr.paint()
    cr.translate(tx - 30, ty - 10); cr.rotate(t * 2.5)
    cr.new_path()
    for i in range(300):
        ang = i * 0.12; r = i * 0.9
        (cr.move_to if i == 0 else cr.line_to)(math.cos(ang) * r, math.sin(ang) * r)
    cr.set_source_rgba(*INK, a); cr.set_line_width(12); cr.stroke()
    cr.restore()
    for j in range(2):
        cr.new_path(); cr.arc(tx + 195, ty - 90 + j * 70, 18, 0, 2 * math.pi); cr.set_source_rgba(0.6, 0.55, 0.5, a); cr.fill()
    for lx in (tx - 180, tx + 180):
        cr.new_path(); cr.move_to(lx, ty + 180); cr.line_to(lx + (lx - tx) * 0.2, ty + 260); cr.set_source_rgba(0.2, 0.18, 0.15, a); cr.set_line_width(10); cr.stroke()
    c = (0.02, 0.02, 0.03)  # chair silhouette (back view)
    cr.rectangle(400, 1170, 280, 200); cr.set_source_rgba(*c, a); cr.fill()
    cr.rectangle(380, 1330, 320, 40); cr.fill()
    for lx in (400, 660):
        cr.rectangle(lx, 1370, 20, 40); cr.fill()
    for i in range(2):
        rr = ((t * 80 + i * 60) % 120) + 200
        cr.new_path(); cr.arc(tx - 30, ty - 10, rr, 0, 2 * math.pi); cr.set_source_rgba(*PINK, 0.25 * a * (1 - (rr - 200) / 120)); cr.set_line_width(4); cr.stroke()

MOTIFS.update({"tank": m_tank, "memorial": m_memorial, "blueprint": m_blueprint, "bunkerdoor": m_bunkerdoor, "alienphoto": m_alienphoto,
               "redphone": m_redphone, "safe": m_safe, "obsess": m_obsess, "hatch": m_hatch, "tvchair": m_tvchair})

# ---------------- scene layouts ----------------
def s_hook(cr, sc, t, k):
    text(cr, sc.get("title", ""), W / 2, 330, 110, col(sc.get("title_color"), TEAL), maxw=W - 120, stroke=14)
    if sc.get("subtitle"): text(cr, sc["subtitle"], W / 2, 420, 62, WHITE, maxw=W - 120, stroke=12)
    if sc.get("pill"): pill_text(cr, sc["pill"], W / 2, 600, 54, PINK, k=back((k - 0.25) * 3), rot=-0.05)

def s_pill(cr, sc, t, k):
    pill_text(cr, sc["pill"], W / 2, sc.get("y", 480), 56, col(sc.get("color"), PINK), k=back(k * 3), rot=-0.04)

def s_bigtext(cr, sc, t, k):
    kk = back(k * 3)
    if kk <= 0: return
    cr.save(); cr.translate(W / 2, 560); cr.scale(kk, kk)
    text(cr, sc["big"], 0, 0, sc.get("size", 190), col(sc.get("color"), ORANGE), maxw=W - 100, stroke=18)
    if sc.get("small"): text(cr, sc["small"], 0, 100, 56, WHITE, maxw=W - 120, stroke=10)
    cr.restore()

def s_counter(cr, sc, t, k):
    v = sc.get("from", 0) + (sc["to"] - sc.get("from", 0)) * ease(k * 1.25)
    fmt = sc.get("format", "{:.0f}")
    text(cr, sc.get("prefix", "") + fmt.format(v) + sc.get("unit", ""), W / 2, 520, 170, TEAL, maxw=W - 100, stroke=16)
    if sc.get("label"): text(cr, sc["label"], W / 2, 620, 56, WHITE, maxw=W - 120, stroke=10)

def s_reveal(cr, sc, t, k):
    items = sc["items"]; n = len(items)
    for i, it in enumerate(items):
        kk = back((k - i / max(1, n) * 0.85) * 3.5)
        if kk <= 0: continue
        y = 420 + i * 150
        cr.save(); cr.translate(W / 2, y); cr.scale(kk, kk)
        c = col(it.get("color"), [WHITE, TEAL, ORANGE, PINK][i % 4]) if isinstance(it, dict) else [WHITE, TEAL, ORANGE, PINK][i % 4]
        s = it["text"] if isinstance(it, dict) else it
        tw = text(cr, s, 0, 0, sc.get("size", 96), c, maxw=W - 120, stroke=14)
        if isinstance(it, dict) and it.get("strike") and k > (i + 0.6) / n * 0.85:
            cr.new_path(); cr.move_to(-tw / 2 - 20, -30); cr.line_to(tw / 2 + 20, -42); cr.set_source_rgb(*PINK); cr.set_line_width(14); cr.stroke()
        cr.restore()

def s_checklist(cr, sc, t, k):
    for i, (s, ok) in enumerate(sc["items"]):
        kk = ease((k - i * 0.12) * 4)
        if kk <= 0: continue
        y = 460 + i * 160
        cr.save(); cr.translate((1 - kk) * -300, 0)
        rrect(cr, 110, y, 860, 124, 30); cr.set_source_rgba(*PANEL, 0.92 * kk); cr.fill()
        c = TEAL if ok else PINK
        cr.new_path(); cr.arc(186, y + 62, 38, 0, 2 * math.pi); cr.set_source_rgba(*c, kk); cr.fill()
        cr.set_source_rgba(*INK, kk); cr.set_line_width(10); cr.set_line_cap(cairo.LINE_CAP_ROUND); cr.new_path()
        if ok: cr.move_to(168, y + 63); cr.line_to(182, y + 77); cr.line_to(206, y + 47)
        else: cr.move_to(170, y + 46); cr.line_to(202, y + 78); cr.move_to(202, y + 46); cr.line_to(170, y + 78)
        cr.stroke()
        text(cr, s.upper(), 252, y + 80, 48, WHITE, anchor="l", stroke=0, alpha=kk, maxw=680)
        cr.restore()

def s_map(cr, sc, t, k):
    a = ease(k * 3)
    cr.save(); cr.translate(0, (1 - back(k * 2.5)) * 120)
    rrect(cr, 90, 400, 900, 760, 40); cr.set_source_rgba(*PANEL, 0.92 * a); cr.fill_preserve(); cr.set_source_rgba(*TEAL, 0.8 * a); cr.set_line_width(4); cr.stroke()
    side = sc.get("land", "east")
    pts = [(760, 470), (700, 590), (720, 730), (650, 870), (690, 1010), (620, 1120)]
    if side == "west": pts = [(W - x, y) for x, y in pts]
    edge = 990 if side == "east" else 90
    cr.new_path(); cr.move_to(edge, 440)
    for p in pts: cr.line_to(*p)
    cr.line_to(edge, 1120); cr.close_path(); cr.set_source_rgba(0.12, 0.35, 0.30, a); cr.fill()
    lx = 850 if side == "east" else 230
    if sc.get("region"): text(cr, sc["region"].upper(), lx, 800, 40, (0.8, 1, 0.9), FONT2, stroke=0, alpha=a, maxw=260)
    if sc.get("place"):
        cr.save(); cr.translate(540, 830); cr.rotate(-0.5); cr.scale(1, 0.28); cr.new_path(); cr.arc(0, 0, 80, 0, 2 * math.pi); cr.restore()
        cr.set_source_rgba(0.75, 0.7, 0.5, a); cr.fill()
        text(cr, sc["place"].upper(), 540, 930, 40, WHITE, stroke=6, alpha=a, maxw=520)
    mx, my = {"west": (290, 790), "east": (790, 790), "north": (540, 560), "south": (540, 1060), "southeast": (790, 1040),
              "northeast": (790, 560), "southwest": (290, 1040), "northwest": (290, 560)}.get(sc.get("direction", "west"), (290, 790))
    p = ease((k - 0.2) * 2)
    cr.set_dash([18, 14]); cr.set_line_width(6); cr.set_source_rgba(*PINK, a); cr.new_path(); cr.move_to(540, 830); cr.line_to(540 + (mx - 540) * p, 830 + (my - 830) * p); cr.stroke(); cr.set_dash([])
    if p > 0.95:
        pr = 26 + 10 * math.sin(t * 6)
        cr.new_path(); cr.arc(mx, my, pr, 0, 2 * math.pi); cr.set_source_rgba(*PINK, 0.35); cr.fill()
        cr.new_path(); cr.arc(mx, my, 16, 0, 2 * math.pi); cr.set_source_rgba(*PINK, 1); cr.fill()
        text(cr, sc.get("marker", "HERE"), mx, my - 50, 46, PINK, stroke=8)
    text(cr, "N", 160, 500, 36, TEAL, stroke=0, alpha=a); cr.new_path(); cr.move_to(160, 515); cr.line_to(160, 570); cr.set_source_rgba(*TEAL, a); cr.set_line_width(4); cr.stroke()
    cr.restore()

def s_cta(cr, sc, t, k):
    kk = back(k * 3)
    if kk <= 0: return
    cr.save(); cr.translate(W / 2, 600); cr.scale(kk, kk)
    text(cr, sc.get("big", "FOLLOW"), 0, 0, 170, ORANGE, maxw=W - 100, stroke=18)
    pill_text(cr, sc.get("button", "FOLLOW FOR MORE"), 0, 120, 56, TEAL, INK)
    cr.restore()

def s_plain(cr, sc, t, k):
    pass

LAYOUTS = {"hook": s_hook, "pill": s_pill, "bigtext": s_bigtext, "counter": s_counter, "reveal": s_reveal,
           "checklist": s_checklist, "map": s_map, "cta": s_cta, "plain": s_plain}

# ---------------- captions ----------------
chunks = []
for ln in LINES:
    words = ln["text"].split(); groups, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) == 3 or w.endswith((".", ",", "?", "!")): groups.append(cur); cur = []
    if cur: groups.append(cur)
    total = sum(len(" ".join(g)) for g in groups); t0, span = ln["start"], ln["end"] - ln["start"]
    for g in groups:
        d = span * len(" ".join(g)) / total; chunks.append((t0, t0 + d, g)); t0 += d

def norm(w):
    return w.lower().strip(".,!?'\"").replace("'s", "")

def caption(cr, t):
    for (a, b, g) in chunks:
        if a <= t < b + 0.05:
            k = back((t - a) / 0.16); size = 92
            cr.save(); cr.translate(W / 2, 1460); cr.scale(0.7 + 0.3 * k, 0.7 + 0.3 * k)
            cr.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); cr.set_font_size(size)
            parts = [w.upper() for w in g]; widths = [cr.text_extents(p)[4] for p in parts]; sp = 26
            total = sum(widths) + sp * (len(parts) - 1)
            if total > W - 120: cr.scale((W - 120) / total, (W - 120) / total)
            x = -total / 2
            for w, p, wd in zip(g, parts, widths):
                text(cr, p, x, 0, size, ORANGE if norm(w) in HL or any(ch.isdigit() for ch in w) else WHITE, anchor="l", stroke=16); x += wd + sp
            cr.restore(); return

# ---------------- watermark ----------------
def watermark(cr):
    cr.save(); cr.translate(44, 64); s = 0.13; cr.push_group()
    cr.save(); cr.scale(s, s)
    cr.new_path(); cr.move_to(400, 150); cr.curve_to(515, 150, 600, 235, 600, 345); cr.curve_to(600, 470, 470, 560, 400, 650)
    cr.curve_to(330, 560, 200, 470, 200, 345); cr.curve_to(200, 235, 285, 150, 400, 150); cr.close_path()
    cr.set_source_rgb(0.06, 0.16, 0.23); cr.fill_preserve(); cr.set_source_rgb(*TEAL); cr.set_line_width(40); cr.stroke()
    cr.new_path(); cr.arc(400, 650, 26, 0, 2 * math.pi); cr.set_source_rgb(*PINK); cr.fill()
    text(cr, "MD", 400, 400, 170, WHITE, FONT, stroke=0)
    cr.restore()
    text(cr, "MD's GtaVI", 90, 58, 40, WHITE, FONT, anchor="l", stroke=6)
    cr.pop_group_to_source(); cr.paint_with_alpha(0.82); cr.restore()

def vignette(cr):
    g = cairo.RadialGradient(W / 2, H / 2, H * 0.25, W / 2, H / 2, H * 0.75)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, 0.55); cr.set_source(g); cr.paint()

def frame(cr, t):
    i = len(LINES) - 1
    for j, ln in enumerate(LINES):
        if t < ln["end"] + 0.28: i = j; break
    ln, sc = LINES[i], SCENES[i]
    k = (t - ln["start"]) / max(0.01, ln["end"] - ln["start"])
    dark = 0.0
    for j, s2 in enumerate(SCENES[: i + 1]):
        if s2.get("dark"): dark = ease((t - LINES[j]["start"] + 0.3) / 1.2)
    THEMES.get(sc.get("theme", THEME), bg_ocean)(cr, t, dark)
    for m in ([sc["motif"]] if isinstance(sc.get("motif"), str) else sc.get("motif", [])):
        fade = ease((t - ln["start"] + 0.4) / 0.8) if sc.get("motif_fade", True) else 1.0
        MOTIFS[m](cr, t, k, a=sc.get("motif_alpha", 0.9) * fade)
    vignette(cr)
    LAYOUTS[sc.get("type", "plain")](cr, sc, t, k)
    watermark(cr)
    caption(cr, t)

surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); cr = cairo.Context(surf); cr.set_antialias(cairo.ANTIALIAS_GOOD)
if STILLS:
    for tt in STILLS:
        cr.save(); frame(cr, tt); cr.restore(); surf.write_to_png(f"{OUT}_{tt:05.1f}.png")
    sys.exit()
n = int(DUR * FPS)
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", OUT], stdin=subprocess.PIPE)
for f in range(n):
    cr.save(); frame(cr, f / FPS); cr.restore(); surf.flush(); ff.stdin.write(bytes(surf.get_data()))
ff.stdin.close(); ff.wait()
print("rendered", n, "frames")
