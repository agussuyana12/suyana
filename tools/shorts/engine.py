"""Minimal 2D stickman rendering engine (Skia) for emotional storytelling Shorts.

Look: dark minimalist stage, glowing white hero stickman, flat-coloured supporting
characters, icon badges, serif captions with gold keyword highlights.
"""
import math
import random

import skia

W, H = 1080, 1920
FPS = 30
FLOOR = 1420                    # y of the floor line (feet)
STAGE_TOP, STAGE_BOT = 700, 1600
SERIF = "/usr/share/fonts/truetype/crosextra/Caladea-Bold.ttf"
SANS = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
SANS_SEMI = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"

GOLD = "#E7B24A"
PINK = "#E8708F"
CREAM = "#F6F1E7"
INK = "#2A2522"

_tf = {}


def typeface(path):
    if path not in _tf:
        _tf[path] = skia.Typeface.MakeFromFile(path)
    return _tf[path]


# ----------------------------------------------------------------- utilities
def col(hexs, a=1.0):
    hexs = hexs.lstrip("#")
    r, g, b = int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16)
    return skia.ColorSetARGB(max(0, min(255, int(a * 255))), r, g, b)


def fill(c, a=1.0, blur=0):
    p = skia.Paint(AntiAlias=True, Color=col(c, a))
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def stroke(c, w, a=1.0, blur=0):
    p = skia.Paint(AntiAlias=True, Color=col(c, a), Style=skia.Paint.kStroke_Style,
                   StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap, StrokeJoin=skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_out(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def back_out(x):
    x = clamp(x)
    c1 = 1.9
    return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2


def lerp(a, b, t):
    return a + (b - a) * t


def prog(t, t0, dur):
    return smooth((t - t0) / dur) if dur > 0 else float(t >= t0)


def lerp_pose(p, q, t):
    return {k: lerp(p.get(k, 0), q.get(k, 0), t) for k in set(p) | set(q)}


def seg(x, y, a_deg, L):
    r = math.radians(a_deg)
    return x + math.sin(r) * L, y + math.cos(r) * L


def rrect(x, y, w, h, r):
    return skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)


def text(c, s, x, y, size, color, a=1.0, font=SANS, align="center", spacing=0.0):
    f = skia.Font(typeface(font), size)
    p = fill(color, a)
    if spacing:
        widths = [f.measureText(ch) + spacing for ch in s]
        tw = sum(widths) - spacing
        cx = x - tw / 2 if align == "center" else x
        for ch, w in zip(s, widths):
            c.drawString(ch, cx, y, f, p)
            cx += w
        return tw
    tw = f.measureText(s)
    cx = x - tw / 2 if align == "center" else (x - tw if align == "right" else x)
    c.drawString(s, cx, y, f, p)
    return tw


# ------------------------------------------------------------------- poses
STAND = dict(la=-9, lf=-3, ra=9, rf=3, lt=-5, ls=0, rt=5, rs=0, lean=0, head=0, dy=0)
HIPS = dict(STAND, la=-38, lf=78, ra=38, rf=-78)
ARMS_UP = dict(STAND, la=-150, lf=-10, ra=150, rf=10)
SIT = dict(STAND, lt=80, ls=-80, rt=72, rs=-72, la=20, lf=40, ra=28, rf=40, dy=-0.17, lean=6)
REACH = dict(STAND, ra=70, rf=15, la=-8)          # facing right, reaching forward
HOLD = dict(STAND, ra=28, rf=62, la=-6)            # holding something at chest, facing right
GIVE = dict(STAND, ra=62, rf=20, la=-6)
HOLD_BOTH = dict(STAND, la=24, lf=66, ra=30, rf=62)
SAD = dict(STAND, la=-4, lf=0, ra=4, rf=0, head=22, lean=5)
TIRED = dict(STAND, la=2, lf=0, ra=6, rf=0, head=24, lean=12)
CARRY = dict(STAND, la=-30, lf=-140, ra=-24, rf=-140, lean=14, head=6)  # box on back, facing right


def walk(phase, amp=24, facing=1, base=STAND):
    s = math.sin(phase)
    p = dict(base)
    p["lt"] = amp * s
    p["rt"] = -amp * s
    p["ls"] = -22 * max(0.0, -s) - 6
    p["rs"] = -22 * max(0.0, s) - 6
    if base is STAND:
        p["la"] = -0.8 * amp * s - 4
        p["ra"] = 0.8 * amp * s + 4
        p["lf"] = 14 + 8 * max(0, -s)
        p["rf"] = 14 + 8 * max(0, s)
    p["dy"] = base.get("dy", 0) + 0.012 * abs(math.cos(phase))
    return p


def mirror(p):
    q = {}
    for k, v in p.items():
        q[k] = v if k == "dy" else -v
    return q


# --------------------------------------------------------------- characters
class Person:
    """kind: hero | mother | father | father_old | father_work | sister | sister_school | crowd"""

    def __init__(self, kind, x, h, facing=1, expr="smile", pose=None, y=FLOOR, alpha=1.0,
                 extras=(), crowd_color="#5d6472", glow=1.0):
        self.kind, self.x, self.h, self.facing, self.expr = kind, x, h, facing, expr
        self.pose = dict(pose or STAND)
        self.y, self.alpha, self.extras, self.crowd_color, self.glow = y, alpha, set(extras), crowd_color, glow
        self.hand_l = self.hand_r = (x, y)
        self.head_c = (x, y - h)

    # geometry ----------------------------------------------------------
    def joints(self):
        h, p = self.h, self.pose
        if self.facing < 0:
            p = mirror(p)
        hip = (self.x, self.y - 0.44 * h - p.get("dy", 0) * h)
        lean = p.get("lean", 0)
        neck = seg(hip[0], hip[1], 180 + lean, 0.30 * h)
        sho = seg(neck[0], neck[1], lean, 0.03 * h)
        r = 0.105 * h
        hc = seg(neck[0], neck[1], 180 + lean + p.get("head", 0), 0.03 * h + r)
        j = dict(hip=hip, neck=neck, sho=sho, hc=hc, r=r)
        for side in "lr":
            e = seg(*sho, p[side + "a"], 0.165 * h)
            hnd = seg(*e, p[side + "a"] + p[side + "f"], 0.155 * h)
            k = seg(*hip, p[side + "t"], 0.22 * h)
            ft = seg(*k, p[side + "t"] + p[side + "s"], 0.22 * h)
            j[side + "e"], j[side + "h"], j[side + "k"], j[side + "ft"] = e, hnd, k, ft
        self.hand_l, self.hand_r, self.head_c = j["lh"], j["rh"], hc
        return j

    def head_top(self):
        j = self.joints()
        return j["hc"][0], j["hc"][1] - j["r"]

    # drawing -----------------------------------------------------------
    def draw(self, c):
        j = self.joints()
        h, a = self.h, self.alpha
        hero = self.kind == "hero"
        crowd = self.kind == "crowd"
        limb = CREAM if hero else ("#B9BDC6" if crowd else "#EDE3D6")
        w = (0.036 if hero else 0.027) * h
        if crowd:
            a *= 0.85

        def limbs(paint):
            path = skia.Path()
            for s in "lr":
                path.moveTo(*j["hip"]); path.lineTo(*j[s + "k"]); path.lineTo(*j[s + "ft"])
            path.moveTo(*j["hip"]); path.lineTo(*j["neck"])
            for s in "lr":
                path.moveTo(*j["sho"]); path.lineTo(*j[s + "e"]); path.lineTo(*j[s + "h"])
            c.drawPath(path, paint)

        if hero and self.glow > 0:
            g = self.glow * a
            c.drawCircle(j["hip"][0], j["hip"][1] - 0.1 * h, 0.55 * h, fill("#FFE9C2", 0.07 * g, blur=0.25 * h))
            limbs(stroke("#FFF1D6", w * 2.6, 0.55 * g, blur=0.05 * h))
            c.drawCircle(*j["hc"], j["r"] * 1.15, fill("#FFF1D6", 0.6 * g, blur=0.06 * h))

        if "backpack" in self.extras:
            self._backpack(c, j, a)

        if hero or crowd and not self._crowd_clothed():
            limbs(stroke(limb, w, a))
        else:
            # legs first, clothes over, arms after
            path = skia.Path()
            for s in "lr":
                path.moveTo(*j["hip"]); path.lineTo(*j[s + "k"]); path.lineTo(*j[s + "ft"])
            c.drawPath(path, stroke(limb, w, a))
            self._clothes(c, j, a, w)
            path = skia.Path()
            for s in "lr":
                path.moveTo(*j["sho"]); path.lineTo(*j[s + "e"]); path.lineTo(*j[s + "h"])
            c.drawPath(path, stroke(limb, w, a))

        if "tie" in self.extras and hero:
            nx, ny = j["sho"]
            hx, hy = j["hip"]
            path = skia.Path(); path.moveTo(nx, ny + 0.01 * h); path.lineTo(lerp(nx, hx, 0.55), lerp(ny, hy, 0.55))
            c.drawPath(path, stroke("#2D3A55", 0.03 * h, a))

        # head
        hx, hy = j["hc"]
        r = j["r"]
        head_col = CREAM if hero else ("#9FA4AE" if crowd else "#EBD8C2")
        c.drawCircle(hx, hy, r, fill(head_col, a))
        self._hair(c, hx, hy, r, a)
        self._face(c, hx, hy, r, a)

    def _crowd_clothed(self):
        return True

    def _torso_poly(self, j, w_top, w_bot, top_off=0.0, bot_pt=None):
        (sx, sy), (hx, hy) = j["sho"], bot_pt or j["hip"]
        sy += top_off
        return [(sx - w_top, sy), (sx + w_top, sy), (hx + w_bot, hy), (hx - w_bot, hy)]

    def _poly(self, c, pts, paint, r=0):
        path = skia.Path()
        path.moveTo(*pts[0])
        for p in pts[1:]:
            path.lineTo(*p)
        path.close()
        if r:
            paint.setPathEffect(skia.CornerPathEffect.Make(r))
        c.drawPath(path, paint)
        return path

    def _clothes(self, c, j, a, w):
        h, k = self.h, self.kind
        hip = j["hip"]
        knee_y = (j["lk"][1] + j["rk"][1]) / 2
        foot_y = (j["lft"][1] + j["rft"][1]) / 2
        shirt = {"mother": "#D8C29E", "father": "#D3CEC4", "father_old": "#BDB8AE", "father_work": "#9DB3C9",
                 "sister": "#D9799B", "sister_school": "#F1EEE8", "crowd": self.crowd_color}.get(k, "#888888")
        # top
        if k in ("sister",):
            # dress from shoulders flaring to just below knee
            pts = [(j["sho"][0] - 0.07 * h, j["sho"][1] + 0.01 * h), (j["sho"][0] + 0.07 * h, j["sho"][1] + 0.01 * h),
                   (hip[0] + 0.15 * h, knee_y + 0.03 * h), (hip[0] - 0.15 * h, knee_y + 0.03 * h)]
            self._poly(c, pts, fill(shirt, a), r=0.03 * h)
            return
        pts = self._torso_poly(j, 0.075 * h, 0.07 * h, top_off=0.005 * h)
        pts[2] = (pts[2][0], pts[2][1] + 0.02 * h)
        pts[3] = (pts[3][0], pts[3][1] + 0.02 * h)
        self._poly(c, pts, fill(shirt, a), r=0.03 * h)
        # bottom
        if k == "mother":
            pts = [(hip[0] - 0.07 * h, hip[1]), (hip[0] + 0.07 * h, hip[1]),
                   (hip[0] + 0.12 * h, foot_y - 0.05 * h), (hip[0] - 0.12 * h, foot_y - 0.05 * h)]
            self._poly(c, pts, fill("#7B5A45", a), r=0.02 * h)
        elif k in ("father", "father_old"):
            pts = [(hip[0] - 0.075 * h, hip[1]), (hip[0] + 0.075 * h, hip[1]),
                   (hip[0] + 0.095 * h, foot_y - 0.06 * h), (hip[0] - 0.095 * h, foot_y - 0.06 * h)]
            base = "#3E6A50" if k == "father" else "#5A6A62"
            path = self._poly(c, pts, fill(base, a), r=0.015 * h)
            c.save(); c.clipPath(path, doAntiAlias=True)
            step = 0.04 * h
            ln = stroke("#7FA88C" if k == "father" else "#8D9A93", 0.008 * h, 0.55 * a)
            y = hip[1]
            while y < foot_y:
                c.drawLine(hip[0] - 0.2 * h, y, hip[0] + 0.2 * h, y, ln); y += step
            x = hip[0] - 0.12 * h
            while x < hip[0] + 0.12 * h:
                c.drawLine(x, hip[1], x, foot_y, ln); x += step
            c.restore()
        elif k == "sister_school":
            pts = [(hip[0] - 0.07 * h, hip[1]), (hip[0] + 0.07 * h, hip[1]),
                   (hip[0] + 0.12 * h, knee_y + 0.02 * h), (hip[0] - 0.12 * h, knee_y + 0.02 * h)]
            self._poly(c, pts, fill("#B23B3B", a), r=0.02 * h)
        elif k in ("father_work", "crowd"):
            pc = "#343843" if k == "father_work" else _shade(self.crowd_color)
            path = skia.Path()
            for s in "lr":
                path.moveTo(*hip); path.lineTo(*j[s + "k"]); path.lineTo(*j[s + "ft"])
            c.drawPath(path, stroke(pc, w * 2.3, a))
            if k == "father_work":
                nx, ny = j["sho"]
                path = skia.Path(); path.moveTo(nx, ny + 0.01 * h); path.lineTo(lerp(nx, hip[0], 0.6), lerp(ny, hip[1], 0.6))
                c.drawPath(path, stroke("#2D3A55", 0.028 * h, a))

    def _backpack(self, c, j, a):
        h = self.h
        sx, sy = j["sho"]
        bx = sx - self.facing * 0.1 * h
        c.drawRRect(rrect(bx - 0.065 * h, sy + 0.02 * h, 0.13 * h, 0.19 * h, 0.035 * h), fill("#3F5E8C", a))
        c.drawRRect(rrect(bx - 0.05 * h, sy + 0.12 * h, 0.1 * h, 0.06 * h, 0.02 * h), fill("#33507A", a))

    def _hair(self, c, hx, hy, r, a):
        k, f = self.kind, self.facing
        hair = "#2C2421"
        if k == "mother":
            c.drawCircle(hx - f * 0.55 * r, hy - 0.75 * r, 0.42 * r, fill(hair, a))
            self._cap(c, hx, hy, r, a, hair)
        elif k in ("sister", "sister_school"):
            path = skia.Path()
            path.moveTo(hx - f * 0.8 * r, hy - 0.5 * r)
            path.cubicTo(hx - f * 1.5 * r, hy - 0.2 * r, hx - f * 1.4 * r, hy + 0.7 * r, hx - f * 1.05 * r, hy + 1.0 * r)
            c.drawPath(path, stroke(hair, 0.32 * r, a))
            self._cap(c, hx, hy, r, a, hair)
        elif k in ("father", "father_work"):
            self._cap(c, hx, hy, r, a, hair, short=True)
        elif k == "father_old":
            self._cap(c, hx, hy, r, a, "#BDBDBD", short=True)

    def _cap(self, c, hx, hy, r, a, colr, short=False):
        path = skia.Path()
        rect = skia.Rect.MakeLTRB(hx - r * 1.02, hy - r * 1.04, hx + r * 1.02, hy + r)
        path.addArc(rect, 180 + (25 if short else 0), 180 - (50 if short else 0))
        path.close()
        c.drawPath(path, fill(colr, a))

    def _face(self, c, hx, hy, r, a):
        e = self.expr
        if e == "none":
            return
        f = self.facing
        fx = 0.28 * r * f
        ink = stroke(INK, max(2.0, 0.075 * r), a)
        ex1, ex2, ey = hx + fx - 0.32 * r, hx + fx + 0.32 * r, hy - 0.02 * r
        if e in ("smile", "happy"):
            for ex in (ex1, ex2):
                path = skia.Path()
                path.moveTo(ex - 0.14 * r, ey + 0.04 * r)
                path.quadTo(ex, ey - 0.14 * r, ex + 0.14 * r, ey + 0.04 * r)
                c.drawPath(path, ink)
            path = skia.Path()
            mw = 0.26 * r if e == "smile" else 0.32 * r
            path.moveTo(hx + fx - mw, hy + 0.3 * r)
            path.quadTo(hx + fx, hy + (0.55 if e == "smile" else 0.66) * r, hx + fx + mw, hy + 0.3 * r)
            c.drawPath(path, ink)
        else:
            dot = fill(INK, a)
            dy = 0.08 * r if e == "sad" else 0
            for ex in (ex1, ex2):
                c.drawCircle(ex, ey + dy, 0.075 * r, dot)
            path = skia.Path()
            if e == "sad":
                path.moveTo(hx + fx - 0.2 * r, hy + 0.48 * r)
                path.quadTo(hx + fx, hy + 0.34 * r, hx + fx + 0.2 * r, hy + 0.48 * r)
            elif e == "closed":
                pass
            else:
                path.moveTo(hx + fx - 0.15 * r, hy + 0.4 * r); path.lineTo(hx + fx + 0.15 * r, hy + 0.4 * r)
            c.drawPath(path, ink)


def _shade(hexs, k=0.65):
    hexs = hexs.lstrip("#")
    r, g, b = (int(int(hexs[i:i + 2], 16) * k) for i in (0, 2, 4))
    return "#%02X%02X%02X" % (r, g, b)


# ------------------------------------------------------------- backgrounds
def _vgrad(c, y0, y1, c0, c1, a0=1.0, a1=1.0, x0=0, x1=W):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, y0), skia.Point(0, y1)], [col(c0, a0), col(c1, a1)]))
    c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), p)


def _radial(c, x, y, r, colr, a, a_edge=0.0):
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeRadial(skia.Point(x, y), r, [col(colr, a), col(colr, a_edge)]))
    c.drawCircle(x, y, r, p)


def bg_spot(c, x=540, tint="#FFF4DE", strength=1.0, base="#0B0B0E"):
    c.clear(col(base))
    _vgrad(c, FLOOR, STAGE_BOT, "#141418", base)
    spotlight(c, x, strength, tint)


def spotlight(c, x, strength=1.0, tint="#FFF4DE", top=STAGE_TOP - 60, spread=230):
    path = skia.Path()
    path.moveTo(x - 55, top); path.lineTo(x + 55, top); path.lineTo(x + spread, FLOOR + 10); path.lineTo(x - spread, FLOOR + 10); path.close()
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, top), skia.Point(0, FLOOR)],
                                               [col(tint, 0.03 * strength), col(tint, 0.13 * strength)]))
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18))
    c.drawPath(path, p)
    c.save(); c.scale(1, 0.18)
    _radial(c, x, (FLOOR + 6) / 0.18, spread * 1.15, tint, 0.22 * strength)
    c.restore()


def bg_room(c, tone="warm", lamp_x=540, lamp=True):
    if tone == "warm":
        top, mid, flo, glow = "#1A130E", "#46331F", "#1A130D", "#FFC877"
    elif tone == "blue":
        top, mid, flo, glow = "#0F131C", "#25304A", "#0E1119", "#BFD2FF"
    else:  # dim
        top, mid, flo, glow = "#0E0C0B", "#2A2119", "#100D0B", "#FFC877"
    c.clear(col(top))
    _vgrad(c, STAGE_TOP - 100, FLOOR, top, mid)
    _vgrad(c, FLOOR, STAGE_BOT, flo, "#070605")
    c.drawLine(0, FLOOR, W, FLOOR, stroke(_shade(mid, 1.35), 3, 0.5))
    if lamp:
        _radial(c, lamp_x, STAGE_TOP + 90, 620, glow, 0.20 if tone != "blue" else 0.08)
        path = skia.Path()
        path.addArc(skia.Rect.MakeXYWH(lamp_x - 34, STAGE_TOP + 52, 68, 44), 180, 180)
        path.close()
        c.drawPath(path, fill("#E9C27A" if tone != "blue" else "#9AA7C2", 0.9))
        c.drawCircle(lamp_x, STAGE_TOP + 76, 10, fill("#FFE7B0", 0.95 if tone != "blue" else 0.3, blur=6))


def window(c, x, y, w=150, h=190, night=True, moon=True, scene=None, t=0.0):
    c.drawRRect(rrect(x - 8, y - 8, w + 16, h + 16, 6), fill("#15151B"))
    c.save(); c.clipRect(skia.Rect.MakeXYWH(x, y, w, h))
    if scene:
        scene(c, x, y, w, h, t)
    else:
        _vgrad(c, y, y + h, "#1A2742" if night else "#E9A46A", "#2E4068" if night else "#F3C98F", x0=x, x1=x + w)
        if moon and night:
            c.drawCircle(x + w * 0.7, y + h * 0.26, 9, fill("#F4F1E6", 0.95))
            c.drawCircle(x + w * 0.7, y + h * 0.26, 18, fill("#F4F1E6", 0.25, blur=8))
    c.restore()
    c.drawLine(x + w / 2, y, x + w / 2, y + h, stroke("#15151B", 7))
    c.drawLine(x, y + h / 2, x + w, y + h / 2, stroke("#15151B", 7))


def door(c, x, open_amt=0.0, w=170, h=330, colr="#1F2A3D"):
    y = FLOOR - h
    if open_amt > 0:
        _vgrad(c, y, FLOOR, "#3A3F4C", "#22262F", x0=x, x1=x + w)
        _radial(c, x + w / 2, FLOOR - h / 2, w, "#FFD99A", 0.25 * open_amt)
        c.drawRect(skia.Rect.MakeXYWH(x, y, w * (1 - 0.8 * open_amt), h), fill(colr))
    else:
        c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), fill(colr))
        c.drawCircle(x + w - 22, y + h * 0.55, 6, fill("#8C8F99"))
    c.drawRect(skia.Rect.MakeXYWH(x - 6, y - 6, w + 12, h + 6), stroke("#151A26", 6))


def bg_street(c, offset=0.0, tone="night"):
    if tone == "night":
        c.clear(col("#0D1220"))
        _vgrad(c, STAGE_TOP - 80, FLOOR, "#0D1220", "#243052")
    else:  # dusk
        c.clear(col("#1B1420"))
        _vgrad(c, STAGE_TOP - 80, FLOOR, "#1B1420", "#6A4256")
    _vgrad(c, FLOOR, STAGE_BOT, "#11131A", "#060709")
    # buildings (slow parallax)
    rnd = random.Random(7)
    bx = -((offset * 0.35) % 1400)
    for i in range(14):
        bw = rnd.randint(110, 190)
        bh = rnd.randint(220, 430)
        xx = bx + i * 200
        if xx > W + 200:
            break
        c.drawRect(skia.Rect.MakeXYWH(xx, FLOOR - 60 - bh, bw, bh + 60), fill("#0B0F19" if tone == "night" else "#2A1D28", 0.95))
        for wy in range(int(FLOOR - 30 - bh), int(FLOOR - 80), 46):
            for wx in range(int(xx + 18), int(xx + bw - 24), 40):
                if rnd.random() < 0.32:
                    c.drawRect(skia.Rect.MakeXYWH(wx, wy, 14, 18), fill("#F2C46C", 0.55))
    # lamp posts (full parallax)
    for i in range(-1, 4):
        lx = i * 420 - (offset % 420) + 120
        c.drawLine(lx, FLOOR, lx, FLOOR - 430, stroke("#2E3340", 8))
        c.drawLine(lx, FLOOR - 430, lx + 50, FLOOR - 430, stroke("#2E3340", 8))
        _radial(c, lx + 50, FLOOR - 420, 210, "#FFD58A", 0.22)
        c.drawCircle(lx + 50, FLOOR - 420, 10, fill("#FFE6B5"))
    c.drawLine(0, FLOOR, W, FLOOR, stroke("#3A3F4E", 3, 0.6))


def bg_sunset(c, t=0.0, strength=1.0):
    c.clear(col("#120B14"))
    _radial(c, 540, 1250, 1100, "#3B1E35", 1.0, 0.0)
    _radial(c, 540, 1300, 760, "#B4566A", 0.75 * strength)
    _radial(c, 540, 1330, 460, "#F2A273", 0.75 * strength)
    c.save(); c.translate(540, 1200); c.rotate(t * 2.5)
    for i in range(24):
        c.rotate(15)
        path = skia.Path(); path.moveTo(0, 0); path.lineTo(-38, -1300); path.lineTo(38, -1300); path.close()
        c.drawPath(path, fill("#FFE2C4", 0.045 * strength))
    c.restore()
    _vgrad(c, FLOOR, STAGE_BOT, "#3A1E2A", "#0A0609", 0.85, 1.0)


def rain(c, t, x0=0, x1=W, y0=STAGE_TOP - 50, y1=FLOOR, density=170, seed=3, a=0.4):
    rnd = random.Random(seed)
    p = stroke("#A9BCD8", 2.4, a)
    span = y1 - y0
    for _ in range(density):
        x = rnd.uniform(x0, x1)
        sp = rnd.uniform(1500, 2100)
        y = y0 + ((rnd.uniform(0, span) + t * sp) % span)
        c.drawLine(x, y, x - 8, y + 34, p)


# -------------------------------------------------------------------- props
def toy_car(c, x, y, s=1.0, a=1.0):
    c.drawRRect(rrect(x - 30 * s, y - 16 * s, 60 * s, 22 * s, 8 * s), fill("#D2453E", a))
    c.drawRRect(rrect(x - 16 * s, y - 30 * s, 32 * s, 16 * s, 6 * s), fill("#E8605A", a))
    for dx in (-17, 17):
        c.drawCircle(x + dx * s, y + 8 * s, 8 * s, fill("#1E1E22", a))


def envelope(c, x, y, s=1.0, a=1.0, label=None):
    w, h = 78 * s, 50 * s
    c.drawRRect(rrect(x - w / 2, y - h / 2, w, h, 4 * s), fill("#F3E9D2", a))
    path = skia.Path(); path.moveTo(x - w / 2, y - h / 2); path.lineTo(x, y + 4 * s); path.lineTo(x + w / 2, y - h / 2)
    c.drawPath(path, stroke("#B99D6E", 3 * s, a))
    if label:
        text(c, label, x, y + h / 2 - 7 * s, 11 * s, "#8A6A3A", a)


def brochure(c, x, y, s=1.0, a=1.0):
    w, h = 66 * s, 86 * s
    c.drawRRect(rrect(x - w / 2, y - h / 2, w, h, 4 * s), fill("#F4F2EC", a))
    c.drawRect(skia.Rect.MakeXYWH(x - w / 2, y - h / 2, w, 30 * s), fill("#3D6AA8", a))
    # little campus building
    c.drawRect(skia.Rect.MakeXYWH(x - 16 * s, y + 2 * s, 32 * s, 20 * s), fill("#9AA8BF", a))
    path = skia.Path(); path.moveTo(x - 22 * s, y + 2 * s); path.lineTo(x, y - 10 * s); path.lineTo(x + 22 * s, y + 2 * s); path.close()
    c.drawPath(path, fill("#7D8CA6", a))
    text(c, "KAMPUS", x, y - h / 2 + 20 * s, 12 * s, "#FFFFFF", a)


def box(c, x, y, s=1.0, a=1.0):
    w, h = 120 * s, 100 * s
    c.drawRRect(rrect(x - w / 2, y - h / 2, w, h, 6 * s), fill("#8C6B4B", a))
    c.drawRect(skia.Rect.MakeXYWH(x - w / 2, y - 8 * s, w, 16 * s), fill("#B48E62", a))
    c.drawRRect(rrect(x - w / 2, y - h / 2, w, h, 6 * s), stroke("#6B4F36", 3 * s, a))


def phone(c, x, y, s=1.0, a=1.0):
    c.drawRRect(rrect(x - 13 * s, y - 22 * s, 26 * s, 44 * s, 5 * s), fill("#1C1E24", a))
    c.drawRRect(rrect(x - 10 * s, y - 18 * s, 20 * s, 34 * s, 3 * s), fill("#A9C3E8", 0.85 * a))
    _radial(c, x, y, 80 * s, "#A9C3E8", 0.18 * a)


def table(c, x, w=260, h=150, colr="#5A402B"):
    c.drawRRect(rrect(x - w / 2, FLOOR - h, w, 18, 4), fill(colr))
    for dx in (-w / 2 + 20, w / 2 - 20):
        c.drawLine(x + dx, FLOOR - h + 10, x + dx, FLOOR, stroke(_shade(colr, 0.8), 10))


def bench(c, x, w=300, h=120):
    c.drawRRect(rrect(x - w / 2, FLOOR - h, w, 20, 5), fill("#5C4632"))
    for dx in (-w / 2 + 24, w / 2 - 24):
        c.drawLine(x + dx, FLOOR - h + 12, x + dx, FLOOR, stroke("#46352A", 10))


def bed(c, x, w=380, h=110):
    c.drawRRect(rrect(x - w / 2, FLOOR - h, w, h, 10), fill("#2B3550"))
    c.drawRRect(rrect(x - w / 2, FLOOR - h - 14, w, 34, 12), fill("#C9CCD8", 0.85))
    c.drawRRect(rrect(x + w / 2 - 20, FLOOR - h - 120, 26, 120 + h, 8), fill("#1F2638"))


def counter(c, x, w=300, h=170):
    c.drawRect(skia.Rect.MakeXYWH(x - w / 2, FLOOR - h, w, h), fill("#3A2C22"))
    c.drawRect(skia.Rect.MakeXYWH(x - w / 2 - 6, FLOOR - h - 12, w + 12, 14), fill("#6E5641"))


def clock(c, x, y, r=34, hour=11, minute=0):
    c.drawCircle(x, y, r, fill("#E9E3D6"))
    c.drawCircle(x, y, r, stroke("#2A2522", 4))
    ha = math.radians((hour % 12 + minute / 60) * 30)
    ma = math.radians(minute * 6)
    c.drawLine(x, y, x + math.sin(ha) * r * 0.5, y - math.cos(ha) * r * 0.5, stroke("#2A2522", 4))
    c.drawLine(x, y, x + math.sin(ma) * r * 0.78, y - math.cos(ma) * r * 0.78, stroke("#2A2522", 3))


def shoe(c, x, y, s=1.0, colr="#D9453C", a=1.0):
    path = skia.Path()
    path.moveTo(x - 26 * s, y); path.lineTo(x - 26 * s, y - 16 * s); path.lineTo(x - 6 * s, y - 18 * s)
    path.quadTo(x + 4 * s, y - 8 * s, x + 26 * s, y - 6 * s); path.lineTo(x + 28 * s, y); path.close()
    c.drawPath(path, fill(colr, a))
    c.drawLine(x - 26 * s, y, x + 28 * s, y, stroke("#F4F1E6", 4 * s, a))


def umbrella(c, hx, hy, s=1.0, a=1.0, colr="#7E3B46"):
    top = hy - 250 * s
    rect = skia.Rect.MakeLTRB(hx - 230 * s, top, hx + 230 * s, top + 220 * s)
    path = skia.Path(); path.addArc(rect, 180, 180)
    # scalloped bottom
    n = 5
    for i in range(n, 0, -1):
        x0 = hx + 230 * s - (n - i) * (460 * s / n)
        x1 = x0 - 460 * s / n
        path.quadTo((x0 + x1) / 2, top + 110 * s + 26 * s, x1, top + 110 * s)
    path.close()
    c.drawPath(path, fill(colr, a))
    c.drawLine(hx, top - 18 * s, hx, hy, stroke("#2A2522", 5 * s, a))


def shop(c, x0, x1, t=0.0):
    y0 = FLOOR - 380
    c.drawRect(skia.Rect.MakeLTRB(x0 - 14, y0 - 60, x1 + 14, FLOOR), fill("#141821"))
    _vgrad(c, y0, FLOOR - 20, "#6A4729", "#3B2918", x0=x0, x1=x1)
    _radial(c, (x0 + x1) / 2, y0 + 60, 300, "#FFD08A", 0.25)
    text(c, "TOKO", (x0 + x1) / 2, y0 - 18, 30, "#F2C46C", 0.85, font=SANS, spacing=4)
    for k, sy in enumerate((y0 + 140, y0 + 270)):
        c.drawRect(skia.Rect.MakeLTRB(x0 + 20, sy, x1 - 20, sy + 10), fill("#2A1D13"))
        for i in range(3):
            sx = x0 + 70 + i * ((x1 - x0 - 140) / 2)
            special = (k == 0 and i == 1)
            if special:
                _radial(c, sx, sy - 14, 70, "#FFE3A8", 0.35 + 0.1 * math.sin(t * 4))
            shoe(c, sx, sy - 2, 1.0, "#D9453C" if special else ("#E9E3D6" if i == 0 else "#4E79B4"))
    tx, ty = x1 - 90, y0 + 30
    c.drawRRect(rrect(tx, ty, 72, 32, 6), fill("#D9453C"))
    text(c, "BARU", tx + 36, ty + 23, 19, "#FFFFFF", font=SANS)


def roof(c, x0, x1, apex_y, base_y, progress=1.0, a=1.0):
    pts = [(x0, base_y), ((x0 + x1) / 2, apex_y), (x1, base_y)]
    path = skia.Path(); path.moveTo(*pts[0]); path.lineTo(*pts[1]); path.lineTo(*pts[2])
    meas = skia.PathMeasure(path, False)
    L = meas.getLength()
    part = skia.Path()
    meas.getSegment(0, L * clamp(progress), part, True)
    c.drawPath(part, stroke("#FFE6B8", 26, 0.45 * a, blur=16))
    c.drawPath(part, stroke("#FFF3DC", 12, a))


# -------------------------------------------------------------------- icons
def icon(c, kind, x, y, appear=1.0, ring=PINK, r=36):
    if appear <= 0:
        return
    s = back_out(appear)
    a = clamp(appear * 2)
    c.save(); c.translate(x, y); c.scale(s, s)
    c.drawCircle(0, 0, r * 1.25, fill(ring, 0.25 * a, blur=12))
    c.drawCircle(0, 0, r, fill("#1C1718", 0.95 * a))
    c.drawCircle(0, 0, r, stroke(ring, 4.5, a))
    g = r / 36
    wht = "#F6F1E7"
    if kind == "heart":
        path = skia.Path()
        path.moveTo(0, 14 * g)
        path.cubicTo(-30 * g, -6 * g, -12 * g, -24 * g, 0, -10 * g)
        path.cubicTo(12 * g, -24 * g, 30 * g, -6 * g, 0, 14 * g)
        c.drawPath(path, fill(PINK, a))
    elif kind in ("?", "!", "…"):
        text(c, kind if kind != "…" else "...", 0, 13 * g if kind != "…" else 4 * g, 38 * g, wht, a, font=SANS)
    elif kind == "clock":
        c.drawCircle(0, 0, 17 * g, stroke(wht, 3.5 * g, a))
        c.drawLine(0, 0, 0, -11 * g, stroke(wht, 3.5 * g, a)); c.drawLine(0, 0, 8 * g, 4 * g, stroke(wht, 3.5 * g, a))
    elif kind == "car":
        toy_car(c, 0, 4 * g, 0.55 * g, a)
    elif kind == "cap":
        path = skia.Path(); path.moveTo(-22 * g, -4 * g); path.lineTo(0, -14 * g); path.lineTo(22 * g, -4 * g); path.lineTo(0, 6 * g); path.close()
        c.drawPath(path, fill(wht, a))
        c.drawRect(skia.Rect.MakeLTRB(-12 * g, 0, 12 * g, 12 * g), fill(wht, a))
        c.drawLine(18 * g, -4 * g, 18 * g, 12 * g, stroke(GOLD, 3 * g, a))
    elif kind == "case":
        c.drawRRect(rrect(-19 * g, -9 * g, 38 * g, 26 * g, 4 * g), fill(wht, a))
        c.drawRRect(rrect(-8 * g, -16 * g, 16 * g, 10 * g, 3 * g), stroke(wht, 3.5 * g, a))
    elif kind == "env":
        envelope(c, 0, 0, 0.5 * g, a)
    elif kind == "shoe":
        shoe(c, 0, 8 * g, 0.6 * g, "#D9453C", a)
    elif kind == "battery":
        c.drawRRect(rrect(-19 * g, -10 * g, 34 * g, 20 * g, 4 * g), stroke(wht, 3.5 * g, a))
        c.drawRect(skia.Rect.MakeXYWH(16 * g, -4 * g, 5 * g, 8 * g), fill(wht, a))
        c.drawRect(skia.Rect.MakeXYWH(-15 * g, -6 * g, 7 * g, 12 * g), fill("#E5484D", a))
    elif kind == "star":
        path = skia.Path()
        for i in range(10):
            rr = (17 if i % 2 == 0 else 7.5) * g
            ang = math.radians(-90 + i * 36)
            (path.moveTo if i == 0 else path.lineTo)(math.cos(ang) * rr, math.sin(ang) * rr)
        path.close()
        c.drawPath(path, fill(GOLD, a))
    elif kind == "chat":
        c.drawRRect(rrect(-19 * g, -14 * g, 38 * g, 24 * g, 8 * g), stroke(wht, 3.5 * g, a))
        for dx in (-8, 0, 8):
            c.drawCircle(dx * g, -2 * g, 2.5 * g, fill(wht, a))
    elif kind == "book":
        c.drawRRect(rrect(-18 * g, -14 * g, 17 * g, 28 * g, 2 * g), fill(wht, a))
        c.drawRRect(rrect(1 * g, -14 * g, 17 * g, 28 * g, 2 * g), fill(wht, a))
    elif kind == "house":
        path = skia.Path(); path.moveTo(-20 * g, -2 * g); path.lineTo(0, -18 * g); path.lineTo(20 * g, -2 * g)
        c.drawPath(path, stroke(wht, 4 * g, a))
        c.drawRect(skia.Rect.MakeLTRB(-13 * g, -2 * g, 13 * g, 16 * g), stroke(wht, 3.5 * g, a))
    c.restore()


def bubble(c, s, x, y, appear=1.0, tail_dir=-1, size=30):
    if appear <= 0:
        return
    a = clamp(appear * 1.6)
    k = back_out(appear)
    f = skia.Font(typeface(SANS_SEMI), size)
    tw = f.measureText(s)
    w, h = tw + 44, size + 30
    c.save(); c.translate(x, y); c.scale(k, k)
    c.drawRRect(rrect(-w / 2, -h, w, h, 14), fill("#F6F1E7", a))
    path = skia.Path(); path.moveTo(tail_dir * 10, -2); path.lineTo(tail_dir * 34, -2); path.lineTo(tail_dir * 6, 20); path.close()
    c.drawPath(path, fill("#F6F1E7", a))
    c.drawString(s, -tw / 2, -h / 2 + size * 0.36, f, fill(INK, a))
    c.restore()


# ----------------------------------------------------------------- captions
def parse_hl(s):
    out, on = [], False
    for tok in s.split():
        n = tok.count("*")
        clean = tok.replace("*", "")
        if n == 2:
            out.append((clean, True))
        elif n == 1:
            out.append((clean, True))
            on = not on
        else:
            out.append((clean, on))
    return out


def caption(c, label, phrase, appear=1.0, label_appear=1.0, y_pill=520, y_text=612, size=60, maxw=930):
    # pill
    if label and label_appear > 0:
        a = clamp(label_appear)
        f = skia.Font(typeface(SANS), 24)
        spacing = 2.2
        tw = sum(f.measureText(ch) + spacing for ch in label) - spacing
        pw, ph = tw + 40, 42
        c.drawRRect(rrect(540 - pw / 2, y_pill - ph / 2, pw, ph, ph / 2), fill(GOLD, 0.16 * a))
        c.drawRRect(rrect(540 - pw / 2, y_pill - ph / 2, pw, ph, ph / 2), stroke(GOLD, 2.4, 0.9 * a))
        text(c, label, 540, y_pill + 9, 24, GOLD, a, font=SANS, spacing=spacing)
    if not phrase or appear <= 0:
        return
    a = clamp(appear)
    rise = (1 - ease_out(appear)) * 16
    f = skia.Font(typeface(SERIF), size)
    sp = f.measureText(" ")
    words = parse_hl(phrase)
    lines, cur, cw = [], [], 0
    for w_, hl in words:
        ww = f.measureText(w_)
        if cur and cw + sp + ww > maxw:
            lines.append((cur, cw)); cur, cw = [], 0
        cw = cw + (sp if cur else 0) + ww
        cur.append((w_, hl, ww))
    if cur:
        lines.append((cur, cw))
    shadow = fill("#000000", 0.55 * a, blur=6)
    for li, (ln, lw) in enumerate(lines):
        x = 540 - lw / 2
        y = y_text + li * (size * 1.2) + rise
        for w_, hl, ww in ln:
            c.drawString(w_, x + 2, y + 3, f, shadow)
            c.drawString(w_, x, y, f, fill(GOLD if hl else "#F7F2E8", a))
            x += ww + sp


def stage_frame(c):
    """Black panel framing: fade scene into black above/below the stage."""
    _vgrad(c, 0, STAGE_TOP - 40, "#000000", "#000000")
    _vgrad(c, STAGE_TOP - 40, STAGE_TOP + 110, "#000000", "#000000", 1.0, 0.0)
    _vgrad(c, STAGE_BOT - 170, STAGE_BOT, "#000000", "#000000", 0.0, 1.0)
    _vgrad(c, STAGE_BOT, H, "#000000", "#000000")
    # side vignette
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(140, 0)], [col("#000000", 0.55), col("#000000", 0.0)]))
    c.drawRect(skia.Rect.MakeLTRB(0, STAGE_TOP, 140, STAGE_BOT), p)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(W, 0), skia.Point(W - 140, 0)], [col("#000000", 0.55), col("#000000", 0.0)]))
    c.drawRect(skia.Rect.MakeLTRB(W - 140, STAGE_TOP, W, STAGE_BOT), p)
