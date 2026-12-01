"""Shot list + renderer for the Short "Anak Pertama".

Usage:
  python anak_pertama.py preview <shot_idx> [t_frac]   -> scratch PNG
  python anak_pertama.py render                          -> images/, animations/, storyboard.json, subtitles.srt
"""
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool

import skia

sys.path.insert(0, os.path.dirname(__file__))
from engine import *  # noqa
from engine import _vgrad, _radial

PROJECT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../output/anak-pertama"))
TIM = json.load(open(os.path.join(PROJECT, "timings.json")))
PH = TIM["phrases"]
VO_END = TIM["duration"]
TOTAL = round(VO_END + 1.4, 2)


def T(i):
    return PH[i]["start"]


def E(i):
    return PH[i]["end"]


def crowd(c, t, n=9, y=FLOOR - 30, h=290, alpha=0.3, speed=60, x_range=(-100, 1180), seed=1, side=None):
    import random
    rnd = random.Random(seed)
    cols = ["#6A5A7A", "#4F6E6A", "#7A5A4F", "#55607A", "#6E6A50", "#7A4F63"]
    span = x_range[1] - x_range[0]
    for i in range(n):
        x0 = rnd.uniform(*x_range)
        sp = speed * rnd.uniform(0.7, 1.3) * (1 if rnd.random() < 0.5 else -1) if side is None else speed * side * rnd.uniform(0.6, 1.2)
        x = x_range[0] + ((x0 - x_range[0] + t * sp) % span)
        hh = h * rnd.uniform(0.88, 1.08)
        f = 1 if sp > 0 else -1
        Person("crowd", x, hh, facing=f, expr="smile", pose=walk(t * 6 + i, 18), y=y + rnd.uniform(-10, 10),
               alpha=alpha, crowd_color=rnd.choice(cols)).draw(c)


# ------------------------------------------------------------------ shots
def s_open(c, ta, s0, s1):
    bg_spot(c)
    crowd(c, ta, alpha=0.22, y=FLOOR - 40)
    spotlight(c, 540, 1.0)
    hero = Person("hero", 540, 240, facing=0, expr="neutral", pose=dict(STAND, dy=0.004 * math.sin(ta * 2)))
    hero.draw(c)
    hx, hy = hero.head_top()
    icon(c, "?", hx, hy - 62, prog(ta, s0 + 0.9, 0.35))


def s_grow(c, ta, s0, s1):
    bg_spot(c)
    g = smooth((ta - (T(1) + 0.15)) / 1.1)
    Person("hero", 340, 240, facing=1, expr="neutral", alpha=0.28 * g, glow=0.3).draw(c)
    hero = Person("hero", 560, lerp(240, 380, g), facing=0, expr="neutral" if g < 0.6 else "smile",
                  pose=lerp_pose(STAND, HIPS, g))
    hero.draw(c)
    hx, hy = hero.head_top()
    icon(c, "clock", hx, hy - 62, prog(ta, T(1) + 0.9, 0.35), ring=GOLD)


def s_kecil(c, ta, s0, s1):
    bg_room(c, "warm")
    window(c, 790, 900)
    spotlight(c, 520, 0.7, "#FFE2B0")
    hero = Person("hero", 520, 240, facing=0, expr="happy", pose=dict(HOLD_BOTH, dy=0.006 * math.sin(ta * 3)))
    hero.draw(c)
    toy_car(c, (hero.hand_l[0] + hero.hand_r[0]) / 2, (hero.hand_l[1] + hero.hand_r[1]) / 2 - 6, 1.0)
    hx, hy = hero.head_top()
    icon(c, "heart", hx, hy - 62, prog(ta, s0 + 0.25, 0.35))


def s_rebut(c, ta, s0, s1):
    bg_room(c, "warm", lamp_x=520)
    window(c, 140, 900)
    t_arrive, t_grab = T(3) + 0.8, T(3) + 1.35
    w = prog(ta, s0, t_arrive - s0)
    sx = lerp(840, 600, w)
    sis_pose = walk(ta * 9, 20) if ta < t_arrive else lerp_pose(STAND, REACH, prog(ta, t_arrive, 0.35))
    sis_face = -1
    sis_expr = "smile"
    if ta > t_grab + 0.35:
        sis_face, sis_pose, sis_expr = 1, HOLD, "happy"
        sx = lerp(600, 690, prog(ta, t_grab + 0.35, 0.8))
    sad = prog(ta, T(4) - 0.1, 0.5)
    hero_pose = lerp_pose(HOLD, dict(SAD, head=14), sad) if ta > t_grab else HOLD
    hero = Person("hero", 430, 240, facing=1, expr="neutral" if ta > t_grab else "happy", pose=hero_pose)
    hero.draw(c)
    sis = Person("sister", sx, 180, facing=sis_face, expr=sis_expr, pose=sis_pose)
    sis.draw(c)
    if ta < t_grab:
        toy_car(c, hero.hand_r[0] + 18, hero.hand_r[1] - 4, 0.9)
    else:
        toy_car(c, sis.hand_r[0] + 14, sis.hand_r[1] - 4, 0.9)
    hx, hy = hero.head_top()
    icon(c, "…", hx, hy - 60, prog(ta, T(4) + 0.15, 0.35), ring="#8E8A93")


def s_ibu(c, ta, s0, s1):
    bg_room(c, "warm", lamp_x=600)
    window(c, 860, 880)
    sis = Person("sister", 900, 180, facing=1, expr="happy", pose=dict(HOLD, dy=0.006 * math.sin(ta * 4)))
    sis.draw(c)
    toy_car(c, sis.hand_r[0] + 14, sis.hand_r[1] - 4, 0.9)
    point = prog(ta, T(6) - 0.2, 0.4)
    mom = Person("mother", 680, 360, facing=-1, expr="neutral", pose=lerp_pose(STAND, dict(REACH, ra=55, rf=25, lean=5), point))
    mom.draw(c)
    hero = Person("hero", 420, 240, facing=1, expr="neutral", pose=dict(SAD, head=lerp(6, 20, point)))
    hero.draw(c)
    mx, my = mom.head_top()
    bubble(c, "Kamu kan kakak.", mx - 40, my - 24, prog(ta, T(6) - 0.05, 0.35), tail_dir=1)


def s_pulang(c, ta, s0, s1):
    bg_street(c, offset=(ta - s0) * 150, tone="dusk")
    ph = ta * 7.5
    hp = walk(ph, 22); hp["la"] = -28; hp["lf"] = 6
    sp = walk(ph + 1.3, 22); sp["ra"] = 30; sp["rf"] = -4
    sis = Person("sister_school", 440, 205, facing=1, expr="happy", pose=sp, extras={"backpack"})
    hero = Person("hero", 575, 300, facing=1, expr="smile", pose=hp, extras={"backpack"})
    sis.draw(c)
    hero.draw(c)
    c.drawLine(*hero.hand_l, *sis.hand_r, stroke(CREAM, 7))
    hx, hy = hero.head_top()
    icon(c, "clock", hx, hy - 62, prog(ta, T(8) + 0.05, 0.35), ring=GOLD)


def s_dapur(c, ta, s0, s1):
    bg_room(c, "warm", lamp_x=560)
    window(c, 150, 870, w=130, h=160)
    scrub = math.sin(ta * 9) * 12
    hero = Person("hero", 360, 300, facing=0, expr="neutral",
                  pose=dict(STAND, la=-30 + scrub, lf=-40, ra=30 - scrub, rf=40))
    hero.draw(c)
    counter(c, 360, w=320, h=165)
    for i in range(4):
        c.drawOval(skia.Rect.MakeXYWH(240 + i * 4, FLOOR - 185 - i * 9, 74, 18), fill("#EDE7DA"))
    c.drawOval(skia.Rect.MakeXYWH(398, FLOOR - 183 + math.sin(ta * 9) * 3, 84, 20), fill("#EDE7DA"))
    mom = Person("mother", 770, 360, facing=-1, expr="neutral",
                 pose=dict(STAND, ra=60 + 10 * math.sin(ta * 4), rf=40, la=-10))
    mom.draw(c)
    counter(c, 720, w=230, h=165)
    c.drawRRect(rrect(640, FLOOR - 200, 120, 32, 10), fill("#2C2C30"))
    for k in range(3):
        path = skia.Path()
        x0 = 665 + k * 35
        y0 = FLOOR - 210
        path.moveTo(x0, y0)
        for j in range(1, 7):
            path.lineTo(x0 + 9 * math.sin(ta * 3 + j + k), y0 - j * 16 - ((ta * 40) % 16))
        c.drawPath(path, stroke("#F4EEE2", 4, 0.25))
    sis = Person("sister", 560, 170, facing=1, expr="happy", pose=dict(SIT, dy=-0.27, la=40, lf=30, ra=55, rf=20))
    sis.draw(c)
    toy_car(c, sis.hand_r[0] + 22, FLOOR - 12, 0.8)
    hx, hy = hero.head_top()
    icon(c, "heart", hx, hy - 60, prog(ta, s0 + 0.6, 0.35))


def _kids_outside(c, x, y, w, h, t):
    _vgrad(c, y, y + h, "#E79A64", "#F6CF94", x0=x, x1=x + w)
    c.drawCircle(x + w * 0.78, y + h * 0.3, 34, fill("#FFF1C9", 0.9))
    c.drawRect(skia.Rect.MakeXYWH(x, y + h * 0.78, w, h * 0.22), fill("#7D6A4E"))
    base = y + h * 0.8
    for i, kx in enumerate((0.2, 0.45, 0.72)):
        jump = abs(math.sin(t * 5 + i * 1.7)) * 26
        Person("crowd", x + w * kx, 120, facing=1 if i % 2 else -1, expr="happy",
               pose=walk(t * 8 + i, 26), y=base - jump, crowd_color=["#4E79B4", "#D9453C", "#5A8C5A"][i]).draw(c)
    bx = x + w * (0.3 + 0.35 * (0.5 + 0.5 * math.sin(t * 2.2)))
    by = base - 30 - abs(math.sin(t * 4.4)) * 90
    c.drawCircle(bx, by, 13, fill("#F4F1E6"))


def s_jendela(c, ta, s0, s1):
    bg_room(c, "dim", lamp_x=300)
    window(c, 560, 880, w=420, h=340, scene=_kids_outside, t=ta)
    _radial(c, 770, 1050, 420, "#F6B87A", 0.18)
    turn = ta > T(11) - 0.05
    sis = Person("sister", 150, 170, facing=1, expr="happy", pose=dict(SIT, dy=-0.27, la=40, lf=30, ra=55, rf=20))
    sis.draw(c)
    toy_car(c, sis.hand_r[0] + 22, FLOOR - 12, 0.8)
    hero = Person("hero", 380, 300, facing=-1 if turn else 1, expr="neutral" if not turn else "smile",
                  pose=dict(SAD, head=8) if not turn else dict(STAND, head=10))
    hero.draw(c)
    hx, hy = hero.head_top()
    icon(c, "heart", hx, hy - 60, prog(ta, T(11) + 0.35, 0.35))


def s_kuliah(c, ta, s0, s1):
    bg_spot(c, x=430)
    hero = Person("hero", 430, 330, facing=1, expr="happy", pose=dict(HOLD, dy=0.004 * math.sin(ta * 2)))
    hero.draw(c)
    brochure(c, hero.hand_r[0] + 22, hero.hand_r[1] - 10, 1.1)
    a = prog(ta, s0 + 0.35, 0.5)
    if a > 0:
        hx, hy = hero.head_top()
        for k, (dx, dy, r) in enumerate(((60, -20, 10), (110, -60, 16))):
            c.drawCircle(hx + dx, hy + dy, r, fill("#2A2426", a))
            c.drawCircle(hx + dx, hy + dy, r, stroke(GOLD, 3, a))
        cx, cy = 790, 960
        c.drawCircle(cx, cy, 150 * back_out(a), fill("#1E1A1C", 0.95 * a))
        c.drawCircle(cx, cy, 150 * back_out(a), stroke(GOLD, 4, a))
        s = back_out(a)
        c.save(); c.translate(cx, cy); c.scale(s, s)
        c.drawRect(skia.Rect.MakeLTRB(-70, -10, 70, 60), fill("#C9CFDA", a))
        path = skia.Path(); path.moveTo(-85, -10); path.lineTo(0, -60); path.lineTo(85, -10); path.close()
        c.drawPath(path, fill("#E7B24A", a))
        for px in (-50, -18, 14, 46):
            c.drawRect(skia.Rect.MakeXYWH(px, 2, 10, 50), fill("#8C96A8", a))
        text(c, "UNIVERSITAS", 0, 95, 22, "#F6F1E7", a, spacing=2)
        c.restore()


def s_ayah(c, ta, s0, s1):
    bg_room(c, "blue", lamp_x=640)
    door(c, 70, open_amt=1.0 - prog(ta, s0 + 1.4, 0.6))
    clock(c, 540, 930, hour=11, minute=0)
    walk_p = prog(ta, s0, 1.8)
    fx = lerp(170, 400, walk_p)
    fpose = walk(ta * 5, 14, base=TIRED) if walk_p < 1 else TIRED
    dad = Person("father_work", fx, 390, facing=1, expr="sad", pose=fpose)
    dad.draw(c)
    c.drawRRect(rrect(dad.hand_r[0] - 26, dad.hand_r[1] - 4, 52, 40, 6), fill("#3B2E26"))
    fade = prog(ta, s0 + 1.0, 0.6)
    hero = Person("hero", 800, 330, facing=-1, expr="smile" if fade < 0.5 else "neutral",
                  pose=lerp_pose(HOLD, dict(HOLD, ra=20, rf=40, head=10), fade))
    hero.draw(c)
    brochure(c, hero.hand_r[0] - 22, hero.hand_r[1] - 10, 1.0)
    dx, dy = dad.head_top()
    icon(c, "clock", dx, dy - 62, prog(ta, s0 + 0.5, 0.35), ring=GOLD)


def s_pilih(c, ta, s0, s1):
    bg_room(c, "warm", lamp_x=560)
    table(c, 640, w=280, h=170)
    put = prog(ta, T(14) + 0.1, 0.6)
    hero = Person("hero", 460, 330, facing=1, expr="neutral",
                  pose=lerp_pose(HOLD, dict(GIVE, ra=50, rf=35, head=12), put))
    hero.draw(c)
    bx = lerp(hero.hand_r[0] + 22, 640, prog(ta, T(14) + 0.45, 0.35))
    by = lerp(hero.hand_r[1] - 10, FLOOR - 170 - 6, prog(ta, T(14) + 0.45, 0.35))
    if ta > T(14) + 0.8:
        c.save(); c.translate(640, FLOOR - 176); c.scale(1, 0.35)
        brochure(c, 0, -40, 1.0); c.restore()
    else:
        brochure(c, bx, by, 1.0)
    hx, hy = hero.head_top()
    icon(c, "case", hx, hy - 60, prog(ta, T(14) + 0.7, 0.35), ring=GOLD)


def s_adik_sekolah(c, ta, s0, s1):
    bg_spot(c, x=510, tint="#FFE7C2")
    sis = Person("sister_school", 585, 255, facing=-1, expr="happy", pose=dict(STAND, dy=0.006 * math.sin(ta * 4)),
                 extras={"backpack"})
    sis.draw(c)
    pat = math.sin(ta * 8) * 6 if ta > s0 + 0.3 else 0
    hero = Person("hero", 420, 345, facing=1, expr="happy", pose=dict(STAND, ra=84 + pat, rf=14))
    hero.draw(c)
    sx, sy = sis.head_top()
    icon(c, "book", sx + 40, sy - 70, prog(ta, s0 + 0.2, 0.35), ring=GOLD)


def s_gaji(c, ta, s0, s1):
    bg_spot(c, x=540, tint="#FFE1A6", strength=1.3)
    hero = Person("hero", 540, 370, facing=0, expr="smile", pose=dict(HOLD_BOTH, dy=0.004 * math.sin(ta * 2)), extras={"tie"})
    hero.draw(c)
    ex, ey = (hero.hand_l[0] + hero.hand_r[0]) / 2, (hero.hand_l[1] + hero.hand_r[1]) / 2 - 8
    _radial(c, ex, ey, 110, "#FFE1A6", 0.35)
    envelope(c, ex, ey, 1.2, label="GAJI")
    hx, hy = hero.head_top()
    icon(c, "env", hx, hy - 62, prog(ta, s0 + 0.15, 0.35), ring=GOLD)


def s_toko(c, ta, s0, s1):
    bg_street(c, offset=300, tone="night")
    shop(c, 610, 1010, ta)
    wp = prog(ta, s0, 1.25)
    x = lerp(90, 410, wp)
    look = wp >= 1
    pose = walk(ta * 7, 22) if not look else dict(STAND, head=-6)
    hero = Person("hero", x, 370, facing=1, expr="smile" if look else "neutral", pose=pose, extras={"tie"})
    hero.draw(c)
    hx, hy = hero.head_top()
    icon(c, "shoe", hx, hy - 62, prog(ta, s0 + 1.35, 0.35))


def s_semester(c, ta, s0, s1):
    bg_room(c, "warm", lamp_x=560)
    window(c, 860, 880)
    give = prog(ta, T(18) + 0.05, 0.45)
    hero = Person("hero", 420, 370, facing=1, expr="smile", pose=lerp_pose(HOLD, GIVE, give), extras={"tie"})
    hero.draw(c)
    reach = prog(ta, T(18) + 0.35, 0.4)
    got = ta > T(18) + 0.95
    sis = Person("sister", 670, 300, facing=-1, expr="happy" if got else "smile",
                 pose=lerp_pose(STAND, REACH, reach) if not got else lerp_pose(REACH, HOLD, prog(ta, T(18) + 0.95, 0.4)))
    sis.draw(c)
    if got:
        envelope(c, sis.hand_r[0] - 26, sis.hand_r[1] - 6, 0.9, label="SEMESTER")
    else:
        envelope(c, hero.hand_r[0] + 30, hero.hand_r[1] - 6, 0.9, label="SEMESTER")
    sx, sy = sis.head_top()
    icon(c, "heart", sx, sy - 60, prog(ta, T(18) + 1.15, 0.35))


def s_sekarang(c, ta, s0, s1):
    bg_room(c, "blue", lamp_x=600)
    look = prog(ta, T(20) - 0.1, 0.3)
    fam = [Person("father_old", 170, 370, facing=1, expr="neutral", pose=dict(TIRED, head=4)),
           Person("mother", 320, 345, facing=1, expr="neutral"),
           Person("sister", 910, 335, facing=-1, expr="neutral")]
    hero = Person("hero", 640, 380, facing=0 if look < 0.5 else 0, expr="neutral", pose=STAND)
    for p in fam:
        p.draw(c)
    hero.draw(c)
    hx, hy = hero.head_top()
    fly = prog(ta, T(20) + 0.1, 0.8)
    for k, p in enumerate(fam):
        px, py = p.head_top()
        ap = prog(ta, T(19) + 0.25 + 0.25 * k, 0.35)
        x = lerp(px, hx, fly)
        y = lerp(py - 58, hy - 62, fly) - math.sin(fly * math.pi) * 120
        if fly < 1:
            icon(c, "!", x, y, ap)
    if fly >= 1:
        icon(c, "!", hx, hy - 66, 1.0, r=44)


def s_capek(c, ta, s0, s1):
    bg_room(c, "blue", lamp=False)
    window(c, 760, 860)
    _radial(c, 820, 960, 380, "#BFD2FF", 0.12)
    bed(c, 470, w=440)
    hero = Person("hero", 430, 380, facing=1, expr="sad",
                  pose=dict(SIT, dy=-0.137, la=30, lf=55, ra=36, rf=55, head=24, lean=10), glow=0.6)
    hero.draw(c)
    phone(c, (hero.hand_l[0] + hero.hand_r[0]) / 2 + 8, (hero.hand_l[1] + hero.hand_r[1]) / 2 - 10, 1.0)
    hx, hy = hero.head_top()
    if ta < T(22) - 0.1:
        icon(c, "battery", hx, hy - 62, prog(ta, T(21) + 0.1, 0.35))
    else:
        icon(c, "chat", hx, hy - 62, prog(ta, T(22) - 0.1, 0.35))


def s_tanya(c, ta, s0, s1):
    bg_spot(c, x=540, base="#0A0B10", tint="#E3E9FF")
    hero = Person("hero", 540, 380, facing=0, expr="neutral", pose=dict(STAND, dy=0.004 * math.sin(ta * 2)))
    hero.draw(c)
    hx, hy = hero.head_top()
    icon(c, "?", hx, hy - 62, prog(ta, s0 + 0.35, 0.35), ring="#9FB3E0")


def s_payung(c, ta, s0, s1):
    c.clear(col("#0B0F18"))
    from engine import _vgrad
    _vgrad(c, STAGE_TOP - 80, FLOOR, "#0B0F18", "#1D2840")
    _vgrad(c, FLOOR, STAGE_BOT, "#10141D", "#05060A")
    fam = [Person("father_old", 245, 370, facing=0, expr="smile"),
           Person("mother", 370, 345, facing=0, expr="smile"),
           Person("sister", 495, 335, facing=0, expr="smile")]
    for p in fam:
        p.draw(c)
    hero = Person("hero", 770, 380, facing=-1, expr="smile", pose=dict(STAND, ra=150, rf=18, head=-4))
    hero.draw(c)
    cx, top = 390, 1000
    rect = skia.Rect.MakeLTRB(cx - 250, top, cx + 250, top + 230)
    path = skia.Path(); path.addArc(rect, 180, 180); path.close()
    c.drawLine(cx, top + 115, *hero.hand_r, stroke("#2A2522", 7))
    c.drawPath(path, fill("#7E3B46"))
    for k in range(-2, 3):
        c.drawLine(cx, top, cx + k * 100, top + 115, stroke("#5E2A33", 3))
    c.save()
    c.clipRect(skia.Rect.MakeLTRB(cx - 250, top + 100, cx + 250, FLOOR + 20), skia.ClipOp.kDifference)
    rain(c, ta, density=190)
    c.restore()
    # wet splashes at hero feet
    for k in range(4):
        ph = (ta * 3 + k * 0.37) % 1
        c.drawOval(skia.Rect.MakeXYWH(700 + k * 40 - 12 * ph, FLOOR - 4, 24 * ph + 4, 6), stroke("#A9BCD8", 2, 0.5 * (1 - ph)))
    hx, hy = hero.head_top()
    icon(c, "heart", hx, hy - 62, prog(ta, T(25) + 0.2, 0.35))


def s_kuat(c, ta, s0, s1):
    bg_spot(c, x=520, strength=0.9)
    from engine import _vgrad
    for k in range(9):
        dx = (k * 150 - (ta * 120) % 150)
        c.drawLine(dx, FLOOR + 30, dx + 60, FLOOR + 30, stroke("#3A3A44", 4, 0.7))
    hero = Person("hero", 520, 380, facing=1, expr="neutral", pose=walk(ta * 4.5, 14, base=CARRY))
    j = hero.joints()
    box(c, j["sho"][0] - 0.17 * 380, j["sho"][1] + 0.09 * 380, 1.25)
    hero.draw(c)


def s_jalan(c, ta, s0, s1):
    c.clear(col("#07070A"))
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(380, 0), skia.Point(1080, 0)],
                                               [col(GOLD, 0.0), col(GOLD, 0.55)]))
    c.drawRect(skia.Rect.MakeLTRB(380, FLOOR - 6, 1080, FLOOR + 14), p)
    from engine import _radial
    _radial(c, 1080, FLOOR - 120, 620, "#FFD59A", 0.22 + 0.04 * math.sin(ta * 2))
    x = lerp(330, 560, prog(ta, s0, s1 - s0))
    hero = Person("hero", x, 380, facing=1, expr="neutral", pose=walk(ta * 4.5, 14, base=CARRY))
    j = hero.joints()
    box(c, j["sho"][0] - 0.17 * 380, j["sho"][1] + 0.09 * 380, 1.25)
    hero.draw(c)


LAP = dict(SIT, dy=-0.125, la=34, lf=70, ra=40, rf=70)


def _bench_scene(c, ta, sis_x, sis_pose, hero_pose, hero_expr, take=0.0):
    bg_room(c, "warm", lamp_x=520)
    window(c, 820, 880)
    bench(c, 380, w=300, h=120)
    hero = Person("hero", 380, 380, facing=1, expr=hero_expr, pose=hero_pose)
    hero.draw(c)
    sis = Person("sister", sis_x, 345, facing=-1, expr="smile", pose=sis_pose)
    sis.draw(c)
    lap = ((hero.hand_l[0] + hero.hand_r[0]) / 2 + 10, (hero.hand_l[1] + hero.hand_r[1]) / 2 - 30)
    held = ((sis.hand_l[0] + sis.hand_r[0]) / 2 - 10, (sis.hand_l[1] + sis.hand_r[1]) / 2 - 30)
    k = smooth(take)
    box(c, lerp(lap[0], held[0], k), lerp(lap[1], held[1], k) - math.sin(k * math.pi) * 40, 0.85)
    return hero, sis


def s_rumahmu(c, ta, s0, s1):
    arrive = prog(ta, T(29) + 0.2, 1.6)
    sx = lerp(1000, 580, arrive)
    if arrive < 1:
        sp = walk(ta * 7, 20)
    else:
        sp = lerp_pose(STAND, dict(REACH, ra=78, rf=20), prog(ta, T(30) + 0.1, 0.5))
    up = prog(ta, T(30) + 0.6, 0.8)
    hp = lerp_pose(dict(LAP, head=26, lean=14), dict(LAP, head=6, lean=6), up)
    _bench_scene(c, ta, sx, sp, hp, "sad" if up < 0.5 else "neutral")


def s_biar(c, ta, s0, s1):
    lift = prog(ta, T(31) - 0.1, 0.8)
    sp = lerp_pose(dict(REACH, ra=78, rf=20), dict(HOLD_BOTH, la=30, lf=50, ra=36, rf=50), lift)
    hp = lerp_pose(dict(LAP, head=6, lean=6), dict(SIT, dy=-0.125, la=10, lf=20, ra=14, rf=20, head=-4, lean=2), lift)
    hero, sis = _bench_scene(c, ta, 600, sp, hp, "happy" if lift > 0.6 else "neutral", take=lift)
    sx, sy = sis.head_top()
    bubble(c, "Kak, sekarang… biar aku.", sx + 40, sy - 26, prog(ta, T(31) + 0.05, 0.35), tail_dir=-1, size=28)
    hx, hy = hero.head_top()
    icon(c, "heart", hx, hy - 60, prog(ta, T(31) + 1.0, 0.35))


def s_akhir(c, ta, s0, s1):
    bg_sunset(c, ta)
    crowd(c, ta, n=6, alpha=0.5, h=300, x_range=(-120, 400), side=-1, seed=4, speed=40)
    crowd(c, ta, n=6, alpha=0.5, h=300, x_range=(680, 1200), side=1, seed=5, speed=40)
    hero = Person("hero", 540, 380, facing=0, expr="smile", pose=dict(STAND, dy=0.004 * math.sin(ta * 2)), glow=1.3)
    hero.draw(c)
    hx, hy = hero.head_top()
    icon(c, "star", hx, hy - 62, prog(ta, T(32) + 0.5, 0.35), ring=GOLD)


def s_atap(c, ta, s0, s1):
    bg_sunset(c, ta, strength=lerp(0.8, 1.15, prog(ta, s0, s1 - s0)))
    fam = [Person("father_old", 290, 360, facing=0, expr="happy"),
           Person("mother", 420, 340, facing=0, expr="happy"),
           Person("sister", 550, 330, facing=0, expr="happy")]
    for p in fam:
        p.draw(c)
    raise_ = prog(ta, T(34) - 0.6, 0.7)
    up = dict(STAND, la=-172, lf=0, ra=172, rf=0)
    hero = Person("hero", 800, 380, facing=0, expr="smile", pose=lerp_pose(STAND, up, raise_), glow=1.3)
    hero.draw(c)
    hy = hero.hand_r[1] if raise_ > 0.95 else FLOOR - 0.74 * 380 - 0.32 * 380
    roof(c, 170, 800, FLOOR - 650, hy, prog(ta, T(34) - 0.1, 1.4))
    icon(c, "house", 485, FLOOR - 720, prog(ta, T(34) + 1.4, 0.4), ring=GOLD)


# shot table: (first phrase, fn, camera(z0, z1, dx0, dx1), meta)
SHOTS = [
    (0, s_open, (1.0, 1.08, 0, 0), "Anak kecil stickman bercahaya berdiri sendiri di bawah sorot lampu, kerumunan samar berlalu di belakang. Ikon '?' muncul."),
    (1, s_grow, (1.04, 1.0, 0, 0), "Si anak tumbuh cepat menjadi dewasa di bawah sorot lampu; bayangan masa kecilnya tertinggal di samping. Ikon jam."),
    (2, s_kecil, (1.0, 1.06, 0, 0), "Waktu kecil: si kakak memegang mobil mainan merah dengan bahagia di ruang tamu hangat. Ikon hati."),
    (3, s_rebut, (1.0, 1.06, 0, 0), "Adik perempuan kecil datang dan merebut mobil mainannya. Si kakak diam, menunduk. Ikon '…'."),
    (5, s_ibu, (1.0, 1.08, -20, -40), "Ibu menunjuk ke arah si kakak: 'Kamu kan kakak.' Si kakak menunduk, adik bermain di belakang."),
    (7, s_pulang, (1.0, 1.04, 0, 0), "Jalan pulang sore: si kakak berseragam menggandeng tangan adiknya, latar kota bergerak. Ikon jam."),
    (9, s_dapur, (1.0, 1.05, 0, 0), "Dapur: si kakak mencuci piring, ibu memasak, adik bermain di lantai."),
    (10, s_jendela, (1.0, 1.06, 0, 0), "Di luar jendela teman-teman bermain bola; si kakak menatap, lalu berbalik ke adiknya. Ikon hati."),
    (12, s_kuliah, (1.0, 1.06, 0, 0), "Lulus SMA: si kakak memegang brosur kampus, membayangkan universitas di gelembung pikiran."),
    (13, s_ayah, (1.0, 1.05, 0, 0), "Jam 11 malam, ayah pulang lembur dengan tubuh membungkuk; senyum si kakak memudar."),
    (14, s_pilih, (1.0, 1.06, 0, 0), "Si kakak meletakkan brosur di meja dan memilih bekerja. Ikon tas kerja."),
    (15, s_adik_sekolah, (1.0, 1.06, 0, 0), "Si kakak menepuk kepala adiknya yang berseragam sekolah dengan tas punggung. Ikon buku."),
    (16, s_gaji, (1.0, 1.08, 0, 0), "Gaji pertama: si kakak (berdasi) memegang amplop gaji yang bercahaya."),
    (17, s_toko, (1.0, 1.04, 0, 0), "Malam di jalan, si kakak berhenti di depan etalase toko sepatu 'BARU' yang diimpikannya."),
    (18, s_semester, (1.0, 1.06, 0, 0), "Si kakak memberikan amplop 'SEMESTER' kepada adiknya yang sudah remaja."),
    (19, s_sekarang, (1.0, 1.05, 0, 0), "Ayah tua, ibu, dan adik masing-masing punya masalah (ikon '!'), semuanya terbang ke kepala si kakak."),
    (21, s_capek, (1.0, 1.1, 0, 20), "Malam sunyi: si kakak duduk di tepi ranjang, menunduk memegang ponsel. Ikon baterai lemah lalu ikon chat."),
    (23, s_tanya, (1.0, 1.08, 0, 0), "Si kakak berdiri sendiri di bawah sorot lampu biru dingin. Ikon '?'."),
    (24, s_payung, (1.08, 1.0, 0, 0), "Hujan malam: si kakak memayungi seluruh keluarga, dirinya sendiri kehujanan."),
    (26, s_kuat, (1.0, 1.05, 0, 0), "Si kakak memikul kotak besar di punggung, terus berjalan."),
    (28, s_jalan, (1.0, 1.04, 0, 0), "Satu-satunya jalan bercahaya di depan; si kakak terus melangkah sambil memikul beban."),
    (29, s_rumahmu, (1.0, 1.05, 0, 0), "Si kakak duduk lelah di bangku; adiknya yang sudah dewasa datang dan menyentuh bahunya."),
    (31, s_biar, (1.0, 1.06, 0, 0), "Sang adik mengangkat kotak beban itu: 'Kak, sekarang… biar aku.' Si kakak tersenyum."),
    (32, s_akhir, (1.0, 1.06, 0, 0), "Senja keemasan, kerumunan berlalu, si kakak bersinar di tengah. Ikon bintang."),
    (33, s_atap, (1.06, 1.0, 0, 0), "Keluarga tersenyum di bawah atap bercahaya yang ditopang kedua tangan si kakak."),
]


def shot_bounds():
    b = []
    for k, sh in enumerate(SHOTS):
        s0 = 0.0 if k == 0 else round(T(sh[0]) - 0.12, 3)
        b.append(s0)
    b.append(TOTAL)
    return [(b[k], b[k + 1]) for k in range(len(SHOTS))]


BOUNDS = shot_bounds()


def phrase_at(ta):
    idx = None
    for i, p in enumerate(PH):
        if ta >= p["start"] - 0.06:
            idx = i
    return idx


def render_frame(c, ta, k, captions=True):
    s0, s1 = BOUNDS[k]
    fn = SHOTS[k][1]
    z0, z1, d0, d1 = SHOTS[k][2]
    u = smooth((ta - s0) / max(0.01, s1 - s0))
    z = lerp(z0, z1, u)
    c.clear(col("#000000"))
    c.save()
    c.translate(540 + lerp(d0, d1, u), 1150)
    c.scale(z, z)
    c.translate(-540, -1150)
    fn(c, ta, s0, s1)
    c.restore()
    # transition dip
    if k == 0:
        a = 1 - clamp(ta / 0.6)
    else:
        a = 0.9 * (1 - clamp((ta - s0) / 0.22))
    if a > 0:
        c.drawRect(skia.Rect.MakeWH(W, H), fill("#000000", a))
    stage_frame(c)
    if captions:
        i = phrase_at(ta)
        if i is not None:
            p = PH[i]
            ap = (ta - (p["start"] - 0.06)) / 0.25
            lab_new = i == 0 or PH[i - 1]["label"] != p["label"]
            caption(c, p["label"], p["text"], ap, ap if lab_new else 1.0)
    end_a = clamp((ta - (TOTAL - 1.0)) / 0.9)
    if end_a > 0:
        c.drawRect(skia.Rect.MakeWH(W, H), fill("#000000", end_a))


def render_shot(k):
    s0, s1 = BOUNDS[k]
    f0, f1 = round(s0 * FPS), round(s1 * FPS)
    out = os.path.join(PROJECT, "animations", f"scene_{k + 1:02d}.mp4")
    surf = skia.Surface(W, H)
    c = surf.getCanvas()
    # keyframe still (no captions)
    mid = (s0 + s1) / 2 + 0.25 * (s1 - s0)
    render_frame(c, mid, k, captions=False)
    surf.makeImageSnapshot().save(os.path.join(PROJECT, "images", f"scene_{k + 1:02d}.png"), skia.kPNG)
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                             "-pix_fmt", "yuv420p", "-r", str(FPS), out], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        render_frame(c, f / FPS, k)
        proc.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    proc.stdin.close()
    proc.wait()
    return k, f1 - f0


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_docs():
    with open(os.path.join(PROJECT, "subtitles.srt"), "w") as f:
        for i, p in enumerate(PH):
            end = min(PH[i + 1]["start"] - 0.05, p["end"] + 0.6) if i + 1 < len(PH) else p["end"] + 0.8
            f.write(f"{i + 1}\n{srt_time(p['start'])} --> {srt_time(end)}\n{p['text'].replace('*', '')}\n\n")
    board = {"project": "anak-pertama", "title": "Anak Pertama", "resolution": "1080x1920", "fps": FPS,
             "duration": TOTAL, "style": "Minimalist cinematic 2D stickman; dark stage; glowing white hero; "
                                         "flat-coloured family; icon badges; serif captions with gold keywords",
             "characters": {
                 "Kakak (hero)": "glowing cream-white stickman, round head, no clothes; grows from child (240px) to adult (380px); tie when working",
                 "Adik": "girl with dark ponytail, pink dress (school uniform: white shirt, red skirt)",
                 "Ibu": "hair bun, beige blouse, long brown skirt",
                 "Ayah": "short dark hair, white shirt + green checkered sarong; blue work shirt + tie; later grey hair"},
             "scenes": []}
    for k, (fi, fn, cam, desc) in enumerate(SHOTS):
        s0, s1 = BOUNDS[k]
        last = SHOTS[k + 1][0] if k + 1 < len(SHOTS) else len(PH)
        vo = " ".join(PH[i]["text"].replace("*", "") for i in range(fi, last))
        board["scenes"].append({
            "scene": k + 1, "start": round(s0, 2), "end": round(s1, 2), "duration": round(s1 - s0, 2),
            "chapter": PH[fi]["label"], "voiceover": vo, "visual": desc,
            "camera": f"slow {'push-in' if cam[1] > cam[0] else 'pull-back'} {cam[0]:.2f}x→{cam[1]:.2f}x, eye level",
            "lighting": fn.__name__,
            "image_prompt": f"Minimalist 2D stickman illustration, vertical 9:16, dark cinematic stage, soft spotlight. {desc}",
            "animation_prompt": "Subtle natural motion: idle breathing, gentle gestures matching narration, slow camera move, short dip-to-black cut.",
            "image": f"images/scene_{k + 1:02d}.png", "clip": f"animations/scene_{k + 1:02d}.mp4"})
        board["scenes"][-1]["lighting"] = {
            "s_open": "black stage, single warm spotlight", "s_grow": "black stage, single warm spotlight",
            "s_payung": "cold blue night, rain", "s_akhir": "golden sunset rays", "s_atap": "golden sunset rays",
            "s_capek": "cold moonlight", "s_tanya": "cold blue spotlight", "s_ayah": "cold blue night interior",
            "s_sekarang": "cool interior", "s_jalan": "darkness with a single golden path",
        }.get(fn.__name__, "warm interior lamp / spotlight")
    json.dump(board, open(os.path.join(PROJECT, "storyboard.json"), "w"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "preview":
        k = int(sys.argv[2]); frac = float(sys.argv[3]) if len(sys.argv) > 3 else 0.6
        s0, s1 = BOUNDS[k]
        surf = skia.Surface(W, H)
        render_frame(surf.getCanvas(), lerp(s0, s1, frac), k)
        out = sys.argv[4] if len(sys.argv) > 4 else f"/tmp/preview_{k}.png"
        surf.makeImageSnapshot().save(out, skia.kPNG)
        print(out, BOUNDS[k])
    elif cmd == "render":
        os.makedirs(os.path.join(PROJECT, "images"), exist_ok=True)
        os.makedirs(os.path.join(PROJECT, "animations"), exist_ok=True)
        write_docs()
        order = sorted(range(len(SHOTS)), key=lambda k: -(BOUNDS[k][1] - BOUNDS[k][0]))
        with Pool(4) as pool:
            for k, n in pool.imap_unordered(render_shot, order):
                print(f"scene {k + 1:02d}: {n} frames", flush=True)
