"""Render BuiltThatWay explainer reels: 1080x1920, 30 fps, cairo -> ffmpeg.

Usage: python3 render.py <reel_id> [out.mp4]
reel_id: fuel | pen | coin | padlock
"""
import math
import subprocess
import sys

import cairo

W, H, FPS = 1080, 1920, 30
CX, CY = 540, 930  # illustration centre

BG_TOP = (0.07, 0.10, 0.17)
BG_BOT = (0.03, 0.05, 0.09)
AMBER = (1.0, 0.69, 0.13)
BLUE = (0.36, 0.66, 1.0)
WHITE = (1, 1, 1)
GREY = (0.58, 0.64, 0.73)
DARK = (0.13, 0.17, 0.25)
GREEN = (0.30, 0.85, 0.50)
RED = (1.0, 0.36, 0.36)
SILVER = (0.78, 0.80, 0.84)
GOLD = (0.95, 0.76, 0.30)
FONT = "Inter"


# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def prog(t, a, b):
    return ease((t - a) / (b - a)) if b > a else float(t >= a)


def pop(t, a, d=0.35):
    """Overshoot pop-in scale 0 -> 1."""
    x = clamp((t - a) / d)
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    return ease(x) * (1 + 0.15 * math.sin(x * math.pi))


def rgba(c, a=1.0):
    return (*c, a)


def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def font(ctx, size, bold=True):
    ctx.select_font_face(FONT, cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)


def text_w(ctx, s):
    return ctx.text_extents(s).x_advance


def text(ctx, s, x, y, size, color=WHITE, alpha=1.0, bold=True, align="c", spacing=0):
    font(ctx, size, bold)
    if spacing:
        total = sum(text_w(ctx, ch) for ch in s) + spacing * (len(s) - 1)
    else:
        total = text_w(ctx, s)
    if align == "c":
        x -= total / 2
    elif align == "r":
        x -= total
    ctx.set_source_rgba(*color, alpha)
    if spacing:
        for ch in s:
            ctx.move_to(x, y)
            ctx.show_text(ch)
            x += text_w(ctx, ch) + spacing
    else:
        ctx.move_to(x, y)
        ctx.show_text(s)
    ctx.new_path()


def wrap(ctx, s, size, maxw):
    font(ctx, size)
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if text_w(ctx, trial) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def label(ctx, s, x, y, t, a, color=AMBER, size=46):
    """Pill label that pops in at time a."""
    k = pop(t, a)
    if k <= 0:
        return
    font(ctx, size)
    tw = text_w(ctx, s)
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(k, k)
    rrect(ctx, -tw / 2 - 28, -size * 0.95, tw + 56, size * 1.45, size * 0.72)
    ctx.set_source_rgba(*color, 1)
    ctx.fill()
    text(ctx, s, 0, 0, size, BG_BOT)
    ctx.restore()


def ring(ctx, x, y, r, t, a, color=AMBER):
    """Pulsing highlight ring from time a."""
    if t < a:
        return
    k = ease((t - a) / 0.3)
    pulse = 1 + 0.08 * math.sin((t - a) * 6)
    ctx.new_path()
    ctx.set_source_rgba(*color, 0.95 * k)
    ctx.set_line_width(10)
    ctx.arc(x, y, r * pulse * (0.6 + 0.4 * k), 0, 2 * math.pi)
    ctx.stroke()


def check(ctx, x, y, s, t, a, color=GREEN):
    k = prog(t, a, a + 0.35)
    if k <= 0:
        return
    ctx.save()
    ctx.translate(x, y)
    ctx.set_source_rgba(*color, 1)
    ctx.arc(0, 0, s, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgba(*BG_BOT, 1)
    ctx.set_line_width(s * 0.22)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    pts = [(-0.45 * s, 0.02 * s), (-0.12 * s, 0.35 * s), (0.48 * s, -0.32 * s)]
    # draw progressively
    ctx.move_to(*pts[0])
    if k < 0.5:
        f = k / 0.5
        ctx.line_to(pts[0][0] + (pts[1][0] - pts[0][0]) * f, pts[0][1] + (pts[1][1] - pts[0][1]) * f)
    else:
        f = (k - 0.5) / 0.5
        ctx.line_to(*pts[1])
        ctx.line_to(pts[1][0] + (pts[2][0] - pts[1][0]) * f, pts[1][1] + (pts[2][1] - pts[1][1]) * f)
    ctx.stroke()
    ctx.restore()


def cross(ctx, x, y, s, t, a, color=RED):
    k = prog(t, a, a + 0.3)
    if k <= 0:
        return
    ctx.save()
    ctx.translate(x, y)
    ctx.set_source_rgba(*color, 1)
    ctx.arc(0, 0, s, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgba(*BG_BOT, 1)
    ctx.set_line_width(s * 0.22)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    d = 0.4 * s * k
    ctx.move_to(-d, -d); ctx.line_to(d, d)
    ctx.move_to(d, -d); ctx.line_to(-d, d)
    ctx.stroke()
    ctx.restore()


def scene(ctx, t, a, b, fn, fade=0.3):
    """Draw fn(ctx, t) with cross-fade inside [a, b]."""
    if t < a - 0.01 or t > b + 0.01:
        return
    alpha = min(clamp((t - a) / fade) if a > 0 else 1.0, clamp((b - t) / fade))
    if alpha <= 0:
        return
    ctx.push_group()
    fn(ctx, t)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(alpha)


# ---------------------------------------------------------------- FUEL
def fuel_gauge(ctx, t):
    zoom = 1 + 0.25 * prog(t, 5.6, 7.0)
    ax, ay = CX + 150, CY + 95  # arrow position
    ctx.save()
    ctx.translate(ax, ay)
    ctx.scale(zoom, zoom)
    ctx.translate(-ax, -ay)
    # dashboard panel
    rrect(ctx, CX - 400, CY - 330, 800, 620, 60)
    ctx.set_source_rgba(*DARK, 1)
    ctx.fill()
    r = 280
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(26)
    ctx.set_source_rgba(0.25, 0.30, 0.40, 1)
    ctx.arc(CX, CY + 40, r, math.radians(200), math.radians(340))
    ctx.stroke()
    ctx.set_source_rgba(*RED, 1)
    ctx.arc(CX, CY + 40, r, math.radians(200), math.radians(218))
    ctx.stroke()
    for i in range(5):
        ang = math.radians(200 + i * 35)
        ctx.set_line_width(8)
        ctx.set_source_rgba(*GREY, 1)
        ctx.move_to(CX + (r - 60) * math.cos(ang), CY + 40 + (r - 60) * math.sin(ang))
        ctx.line_to(CX + (r - 30) * math.cos(ang), CY + 40 + (r - 30) * math.sin(ang))
        ctx.stroke()
    text(ctx, "E", CX - 300, CY + 30, 60, WHITE)
    text(ctx, "F", CX + 300, CY + 30, 60, WHITE)
    # needle
    ang = math.radians(205 + 30 * prog(t, 0.2, 1.6))
    ctx.set_line_width(14)
    ctx.set_source_rgba(*AMBER, 1)
    ctx.move_to(CX, CY + 40)
    ctx.line_to(CX + (r - 50) * math.cos(ang), CY + 40 + (r - 50) * math.sin(ang))
    ctx.stroke()
    ctx.arc(CX, CY + 40, 26, 0, 2 * math.pi)
    ctx.fill()
    # pump icon
    px, py = CX - 40, CY + 110
    ctx.set_source_rgba(*WHITE, 1)
    rrect(ctx, px - 45, py - 70, 90, 140, 14)
    ctx.fill()
    ctx.set_source_rgba(*DARK, 1)
    rrect(ctx, px - 28, py - 52, 56, 40, 6)
    ctx.fill()
    ctx.set_source_rgba(*WHITE, 1)
    ctx.set_line_width(12)
    ctx.move_to(px + 45, py - 40)
    ctx.line_to(px + 80, py - 20)
    ctx.line_to(px + 80, py + 40)
    ctx.stroke()
    ctx.rectangle(px - 60, py + 62, 120, 16)
    ctx.fill()
    # the arrow (triangle) pointing right
    glow = 0.5 + 0.5 * math.sin(t * 7) if t > 0.8 else 0
    ctx.set_source_rgba(*AMBER, 1)
    ctx.move_to(ax - 26, ay - 30)
    ctx.line_to(ax + 30, ay)
    ctx.line_to(ax - 26, ay + 30)
    ctx.close_path()
    ctx.fill()
    ctx.restore()
    ring(ctx, ax, ay, 85, t, 0.8)
    label(ctx, "FUEL CAP IS THIS SIDE  →", CX, CY + 430, t, 6.6)


def car_top(ctx, x, y, cap_side, t, flash_from=None, scale=1.0, body=BLUE):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    w, h = 230, 470
    # wheels
    ctx.set_source_rgba(0.05, 0.05, 0.07, 1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            rrect(ctx, sx * (w / 2) - 22, sy * 140 - 45, 44, 90, 14)
            ctx.fill()
    rrect(ctx, -w / 2, -h / 2, w, h, 70)
    ctx.set_source_rgba(*body, 1)
    ctx.fill()
    ctx.set_source_rgba(0.08, 0.12, 0.2, 0.85)
    rrect(ctx, -w / 2 + 30, -h / 2 + 90, w - 60, 90, 24)
    ctx.fill()
    rrect(ctx, -w / 2 + 34, h / 2 - 150, w - 68, 70, 20)
    ctx.fill()
    # fuel cap
    fx = (w / 2 - 6) * cap_side
    on = True
    if flash_from is not None and t > flash_from:
        on = math.sin((t - flash_from) * 9) > -0.3
    ctx.set_source_rgba(*(AMBER if on else GREY), 1)
    rrect(ctx, fx - 20, 95, 40, 56, 10)
    ctx.fill()
    ctx.restore()


def fuel_cars(ctx, t):
    k1, k2 = pop(t, 9.2), pop(t, 10.6)
    if k1 > 0:
        ctx.save(); ctx.translate(CX - 210, CY); ctx.scale(k1, k1)
        car_top(ctx, 0, 0, -1, t, 10.6)
        ctx.restore()
    if k2 > 0:
        ctx.save(); ctx.translate(CX + 210, CY); ctx.scale(k2, k2)
        car_top(ctx, 0, 0, 1, t, 10.6, body=(0.85, 0.35, 0.40))
        ctx.restore()
    if t > 10.6:
        text(ctx, "LEFT", CX - 210, CY + 330, 44, GREY)
        text(ctx, "RIGHT", CX + 210, CY + 330, 44, GREY)
    k = pop(t, 14.6)
    if k > 0:
        ctx.save(); ctx.translate(CX, CY - 340); ctx.scale(k, k)
        text(ctx, "?", 0, 60, 180, AMBER)
        ctx.restore()


def fuel_pump(ctx, t):
    # pump on the right
    px, py = CX + 260, CY
    ctx.set_source_rgba(*DARK, 1)
    rrect(ctx, px - 70, py - 200, 140, 400, 24)
    ctx.fill()
    ctx.set_source_rgba(*AMBER, 1)
    rrect(ctx, px - 45, py - 170, 90, 70, 10)
    ctx.fill()
    ctx.set_source_rgba(*GREY, 1)
    ctx.set_line_width(10)
    ctx.move_to(px - 70, py - 40)
    ctx.curve_to(px - 130, py - 20, px - 130, py + 60, px - 105, py + 110)
    ctx.stroke()
    # car drives in from below
    yy = CY + 900 * (1 - prog(t, 17.8, 19.4))
    car_top(ctx, CX - 60, yy, 1, t)
    check(ctx, CX + 260, CY - 300, 70, t, 20.6)


# ---------------------------------------------------------------- PEN
def pen_cap(ctx, x, y, s=1.0, rot=0.0, hole_glow=0.0, color=BLUE):
    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.scale(s, s)
    w, h = 150, 430
    ctx.set_source_rgba(*color, 1)
    rrect(ctx, -w / 2, -h / 2, w, h, 40)
    ctx.fill()
    ctx.arc(0, -h / 2 + 10, w / 2, math.pi, 0)
    ctx.fill()
    # clip
    ctx.set_source_rgba(0.82, 0.86, 0.92, 1)
    rrect(ctx, w / 2 - 6, -h / 2 + 10, 34, h * 0.75, 14)
    ctx.fill()
    # hole
    if hole_glow > 0:
        ctx.set_source_rgba(*AMBER, 0.35 * hole_glow)
        ctx.arc(0, -h / 2 - 5, 52, 0, 2 * math.pi)
        ctx.fill()
    ctx.set_source_rgba(0.02, 0.03, 0.06, 1)
    ctx.save()
    ctx.translate(0, -h / 2 - 5)
    ctx.scale(1, 0.55)
    ctx.arc(0, 0, 24, 0, 2 * math.pi)
    ctx.restore()
    ctx.fill()
    ctx.restore()


def pen_intro(ctx, t):
    k = max(pop(t, 0.0, 0.5), 1e-3)
    ctx.save(); ctx.translate(CX - 60, CY + 40); ctx.scale(k, k)
    pen_cap(ctx, 0, 0, 1.15, 0, hole_glow=prog(t, 1.6, 2.0))
    ctx.restore()
    ring(ctx, CX - 60, CY + 40 - 254, 80, t, 1.7)
    if t > 2.9:
        k2 = pop(t, 2.9)
        ctx.save(); ctx.translate(CX + 260, CY + 120); ctx.scale(k2, k2)
        ctx.set_source_rgba(0.15, 0.25, 0.75, 1)
        ctx.move_to(0, -80)
        ctx.curve_to(60, 0, 60, 60, 0, 70)
        ctx.curve_to(-60, 60, -60, 0, 0, -80)
        ctx.fill()
        ctx.restore()
        text(ctx, "INK", CX + 260, CY + 240, 40, GREY)
        cross(ctx, CX + 340, CY + 40, 42, t, 3.7)


def pen_swallow(ctx, t):
    # throat funnel
    ctx.set_source_rgba(0.95, 0.55, 0.60, 0.25)
    ctx.move_to(CX - 330, CY - 380)
    ctx.curve_to(CX - 200, CY - 100, CX - 90, CY + 50, CX - 90, CY + 420)
    ctx.line_to(CX + 90, CY + 420)
    ctx.curve_to(CX + 90, CY + 50, CX + 200, CY - 100, CX + 330, CY - 380)
    ctx.close_path()
    ctx.fill()
    f = prog(t, 8.3, 9.9)
    pen_cap(ctx, CX, CY - 300 + 520 * f, 0.55 - 0.15 * f, 0.6 * math.sin(t * 3) * (1 - f))
    if t < 8.4:
        # chewing wobble
        text(ctx, "chew  chew", CX, CY + 300, 54, GREY, alpha=prog(t, 5.6, 6.0))


def pen_airway(ctx, t):
    top, bot = CY - 380, CY + 380
    tw = 130
    ctx.set_source_rgba(0.95, 0.55, 0.60, 0.22)
    ctx.rectangle(CX - tw, top, tw * 2, bot - top)
    ctx.fill()
    ctx.set_source_rgba(0.95, 0.55, 0.60, 0.9)
    ctx.set_line_width(10)
    for sx in (-1, 1):
        ctx.move_to(CX + sx * tw, top)
        ctx.line_to(CX + sx * tw, bot)
    ctx.stroke()
    text(ctx, "AIRWAY", CX - tw - 30, top + 40, 36, GREY, align="r")
    # cap stuck, hole pointing up
    pen_cap(ctx, CX, CY, 0.58, 0, hole_glow=prog(t, 12.6, 13.0))
    # air particles flowing up through cap centre
    if t > 12.6:
        a = prog(t, 12.6, 13.2)
        for i in range(14):
            ph = ((t - 12.6) * 0.55 + i / 14) % 1.0
            y = bot - ph * (bot - top)
            x = CX + 8 * math.sin(i * 1.7 + t * 4)
            ctx.set_source_rgba(*BLUE, a * (0.4 + 0.6 * math.sin(ph * math.pi)))
            ctx.arc(x, y, 12, 0, 2 * math.pi)
            ctx.fill()
        ctx.set_source_rgba(*WHITE, a)
        ctx.set_line_width(8)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for dy in (-280, 260):
            ctx.move_to(CX + 220, CY + dy + 40); ctx.line_to(CX + 220, CY + dy - 40)
            ctx.move_to(CX + 195, CY + dy - 15); ctx.line_to(CX + 220, CY + dy - 40)
            ctx.line_to(CX + 245, CY + dy - 15)
        ctx.stroke()
    label(ctx, "AIR STILL GETS THROUGH", CX, CY + 470, t, 13.6, BLUE)


def pen_standard(ctx, t):
    label(ctx, "SAFETY STANDARD", CX, CY - 380, t, 16.6)
    k1 = pop(t, 19.5)
    if k1 > 0:
        ctx.save(); ctx.translate(CX - 220, CY + 20); ctx.scale(k1, k1)
        pen_cap(ctx, 0, 0, 0.7, 0, hole_glow=1)
        ctx.restore()
        text(ctx, "VENTED", CX - 220, CY + 280, 46, WHITE)
        check(ctx, CX - 220, CY + 380, 44, t, 20.4)
    k2 = pop(t, 21.5)
    if k2 > 0:
        ctx.save(); ctx.translate(CX + 220, CY + 20); ctx.scale(k2, k2)
        pen_cap(ctx, 0, 0, 0.95, 0, color=(0.85, 0.35, 0.40))
        ctx.restore()
        text(ctx, "TOO BIG", CX + 220, CY + 280, 46, WHITE)
        check(ctx, CX + 220, CY + 380, 44, t, 22.6)
    if t > 19.5:
        text(ctx, "or", CX, CY + 30, 56, GREY)


def pen_outro(ctx, t):
    pen_cap(ctx, CX - 150, CY + 40, 1.0, 0, hole_glow=0.7 + 0.3 * math.sin(t * 6))
    # stopwatch
    k = pop(t, 24.6)
    if k > 0:
        ctx.save(); ctx.translate(CX + 200, CY + 40); ctx.scale(k, k)
        ctx.set_source_rgba(*WHITE, 1)
        ctx.set_line_width(16)
        ctx.arc(0, 0, 130, 0, 2 * math.pi)
        ctx.stroke()
        rrect(ctx, -30, -190, 60, 40, 10)
        ctx.fill()
        ang = -math.pi / 2 + (t - 24.6) * 3
        ctx.set_source_rgba(*AMBER, 1)
        ctx.set_line_width(12)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(0, 0); ctx.line_to(95 * math.cos(ang), 95 * math.sin(ang))
        ctx.stroke()
        ctx.restore()


# ---------------------------------------------------------------- COIN
def coin(ctx, x, y, r, color=SILVER, ridged=True, clipped=0.0, n=90, emboss="1"):
    ctx.save()
    ctx.translate(x, y)
    if clipped:
        ctx.rotate(0.5)
        ctx.rectangle(-2 * r, -2 * r, 2 * r + r * (1 - 0.12 * clipped), 4 * r)
        ctx.clip()
        ctx.rotate(-0.5)
    rim = tuple(c * 0.78 for c in color)
    ctx.set_source_rgba(*rim, 1)
    ctx.arc(0, 0, r, 0, 2 * math.pi)
    ctx.fill()
    if ridged:
        ctx.set_line_width(max(2, r * 0.022))
        ctx.set_source_rgba(*(c * 0.55 for c in color), 1)
        for i in range(n):
            a = 2 * math.pi * i / n
            if clipped and -0.9 < math.atan2(math.sin(a - 0.5), math.cos(a - 0.5)) < 0.9:
                continue
            ctx.move_to(r * 0.9 * math.cos(a), r * 0.9 * math.sin(a))
            ctx.line_to(r * math.cos(a), r * math.sin(a))
        ctx.stroke()
    ctx.set_source_rgba(*color, 1)
    ctx.arc(0, 0, r * 0.86, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgba(*(c * 0.85 for c in color), 1)
    ctx.set_line_width(r * 0.03)
    ctx.arc(0, 0, r * 0.72, 0, 2 * math.pi)
    ctx.stroke()
    text(ctx, emboss, 0, r * 0.22, r * 0.62, tuple(c * 0.7 for c in color))
    ctx.restore()


def coin_intro(ctx, t):
    k = max(pop(t, 0, 0.5), 1e-3)
    ctx.save(); ctx.translate(CX, CY - 80); ctx.scale(k, k)
    coin(ctx, 0, 0, 240)
    ctx.restore()
    # zoomed edge strip
    kk = prog(t, 1.5, 2.0)
    if kk > 0:
        y = CY + 260
        rrect(ctx, CX - 380, y - 70, 760, 140, 30)
        ctx.set_source_rgba(*SILVER, kk)
        ctx.fill()
        ctx.set_source_rgba(0.4, 0.42, 0.46, kk)
        ctx.set_line_width(10)
        for i in range(24):
            xx = CX - 350 + i * 30.4
            ctx.move_to(xx, y - 60); ctx.line_to(xx, y + 60)
        ctx.stroke()
        text(ctx, "THE EDGE, UP CLOSE", CX, y + 130, 38, GREY, alpha=kk)
    ring(ctx, CX + 170, CY - 250, 70, t, 1.6)


def coin_old(ctx, t):
    for i, (col, name) in enumerate(((SILVER, "SILVER"), (GOLD, "GOLD"))):
        k = pop(t, 6.3 if i == 0 else 7.4)
        if k <= 0:
            continue
        x = CX - 210 + 420 * i
        ctx.save(); ctx.translate(x, CY); ctx.scale(k, k)
        coin(ctx, 0, 0, 180, col, ridged=False, emboss="1")
        ctx.restore()
        text(ctx, name, x, CY + 270, 50, col)
    label(ctx, "1600s", CX, CY - 330, t, 3.95)


def coin_shave(ctx, t):
    cuts = [9.0, 10.6, 12.2]
    shaved = sum(1 for c in cuts if t > c + 0.6)
    r = 230 - 6 * shaved
    coin(ctx, CX, CY - 60, r, GOLD, ridged=False, emboss="1")
    # shavings pile
    for i in range(shaved * 5):
        ctx.set_source_rgba(*GOLD, 1)
        x = CX - 120 + (i * 53) % 240
        y = CY + 330 - (i // 5) * 14
        ctx.save(); ctx.translate(x, y); ctx.rotate(i * 0.7)
        ctx.rectangle(-22, -5, 44, 10)
        ctx.restore()
        ctx.fill()
    # active sliver falling
    for c in cuts:
        if c < t < c + 0.6:
            f = (t - c) / 0.6
            ang = -0.6 + c
            sx = CX + (r + 4) * math.cos(ang)
            sy = CY - 60 + (r + 4) * math.sin(ang) + 380 * f * f
            ctx.save(); ctx.translate(sx, sy); ctx.rotate(ang + f * 3)
            ctx.set_source_rgba(*GOLD, 1)
            ctx.arc(0, 0, 40, -1.2, 1.2)
            ctx.arc_negative(-14, 0, 40, 1.0, -1.0)
            ctx.close_path()
            ctx.fill()
            ctx.restore()
            # blade
            ctx.set_source_rgba(*WHITE, 0.9)
            ctx.set_line_width(8)
            bx, by = CX + (r + 30) * math.cos(ang), CY - 60 + (r + 30) * math.sin(ang)
            ctx.move_to(bx - 60 * math.sin(ang), by + 60 * math.cos(ang))
            ctx.line_to(bx + 60 * math.sin(ang), by - 60 * math.cos(ang))
            ctx.stroke()
    label(ctx, "SHAVINGS = FREE GOLD", CX, CY + 450, t, 11.7)
    label(ctx, "STILL SPENT AT FULL VALUE", CX, CY - 380, t, 13.6, BLUE, 40)


def coin_clip(ctx, t):
    k1, k2 = pop(t, 15.5), pop(t, 16.4)
    if k1 > 0:
        ctx.save(); ctx.translate(CX - 220, CY - 40); ctx.scale(k1, k1)
        coin(ctx, 0, 0, 180, GOLD, emboss="1")
        ctx.restore()
        text(ctx, "INTACT", CX - 220, CY + 220, 46, WHITE)
        check(ctx, CX - 220, CY + 320, 44, t, 16.2)
    if k2 > 0:
        ctx.save(); ctx.translate(CX + 220, CY - 40); ctx.scale(k2, k2)
        coin(ctx, 0, 0, 180, GOLD, clipped=prog(t, 16.6, 17.4), emboss="1")
        ctx.restore()
        text(ctx, "CLIPPED", CX + 220, CY + 220, 46, WHITE)
        cross(ctx, CX + 220, CY + 320, 44, t, 18.1)
        ring(ctx, CX + 220 + 160 * math.cos(0.5), CY - 40 + 160 * math.sin(0.5), 70, t, 18.1, RED)
    label(ctx, "OBVIOUS AT A GLANCE", CX, CY - 340, t, 19.2)


def coin_today(ctx, t):
    label(ctx, "TODAY", CX, CY - 380, t, 21.3, BLUE)
    k = pop(t, 21.6)
    if k > 0:
        ctx.save(); ctx.translate(CX - 200, CY - 60); ctx.scale(k, k)
        coin(ctx, 0, 0, 160, SILVER, ridged=True, emboss="10")
        ctx.restore()
        ctx.save(); ctx.translate(CX + 210, CY - 60); ctx.scale(k, k)
        coin(ctx, 0, 0, 170, (0.80, 0.62, 0.45), ridged=False, emboss="5")
        ctx.restore()
    if t > 25.0:
        a = prog(t, 25.0, 25.4)
        text(ctx, "RIDGED", CX - 200, CY + 180, 44, WHITE, a)
        text(ctx, "SMOOTH", CX + 210, CY + 180, 44, WHITE, a)
        # fingertip touching edges, alternating
        side = -1 if math.sin((t - 25) * 2.2) > 0 else 1
        fx = CX - 200 - 175 if side < 0 else CX + 210 + 185
        ctx.set_source_rgba(0.96, 0.78, 0.64, a)
        rrect(ctx, fx - 45 + (side * 40), CY - 140, 90, 200, 45)
        ctx.fill()
        ctx.set_source_rgba(*AMBER, a * 0.8)
        ctx.set_line_width(6)
        for i in range(3):
            rr = 30 + ((t * 60 + i * 30) % 90)
            ctx.arc(fx, CY - 60, rr, 0, 2 * math.pi)
            ctx.stroke()
        label(ctx, "TELL THEM APART BY TOUCH", CX, CY + 380, t, 27.3, AMBER, 42)


# ---------------------------------------------------------------- PADLOCK
def padlock_front(ctx, x, y, s=1.0, water=0.0, ice=0.0, rust=0.0, cut=False, drip_hole=False):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    # shackle
    ctx.set_source_rgba(*SILVER, 1)
    ctx.set_line_width(46)
    ctx.new_path()
    ctx.arc(0, -150, 120, math.pi, 0)
    ctx.move_to(-120, -150); ctx.line_to(-120, -60)
    ctx.move_to(120, -150); ctx.line_to(120, -60)
    ctx.stroke()
    bw, bh = 360, 320
    rrect(ctx, -bw / 2, -90, bw, bh, 40)
    ctx.set_source_rgba(*GOLD, 1)
    ctx.fill()
    if cut:
        ix, iy, iw, ih = -bw / 2 + 30, -60, bw - 60, bh - 60
        rrect(ctx, ix, iy, iw, ih, 26)
        ctx.set_source_rgba(0.10, 0.10, 0.12, 1)
        ctx.fill()
        # mechanism hint
        ctx.set_source_rgba(0.35, 0.36, 0.40, 1)
        for i in range(5):
            ctx.rectangle(-90 + i * 40, iy + 20, 18, 90)
        ctx.fill()
        if water > 0:
            lh = ih * water
            ctx.save()
            rrect(ctx, ix, iy, iw, ih, 26)
            ctx.clip()
            col = tuple(BLUE[i] * (1 - ice) + (0.85, 0.95, 1.0)[i] * ice for i in range(3))
            ctx.set_source_rgba(*col, 0.85)
            wob = 6 * math.sin(lh * 0.1) * (1 - ice)
            ctx.rectangle(ix, iy + ih - lh + wob, iw, lh + 20)
            ctx.fill()
            if ice > 0.5:
                ctx.set_source_rgba(1, 1, 1, ice)
                ctx.set_line_width(4)
                for i in range(6):
                    cx_, cy_ = ix + 40 + i * 50, iy + ih - lh / 2
                    for k in range(3):
                        a = k * math.pi / 3
                        ctx.move_to(cx_ - 18 * math.cos(a), cy_ - 18 * math.sin(a))
                        ctx.line_to(cx_ + 18 * math.cos(a), cy_ + 18 * math.sin(a))
                ctx.stroke()
            ctx.restore()
        if rust > 0:
            ctx.set_source_rgba(0.62, 0.30, 0.12, rust)
            for i in range(9):
                ctx.arc(-110 + (i * 37) % 220, iy + 30 + (i * 53) % 110, 10 + (i % 3) * 5, 0, 2 * math.pi)
                ctx.fill()
        # drain hole in bottom wall
        ctx.set_source_rgba(0.03, 0.03, 0.05, 1)
        ctx.rectangle(-14, iy + ih - 2, 28, 34)
        ctx.fill()
    else:
        ctx.set_source_rgba(0.15, 0.12, 0.05, 1)
        ctx.arc(0, 40, 32, 0, 2 * math.pi)
        ctx.fill()
        ctx.move_to(-16, 50); ctx.line_to(16, 50); ctx.line_to(10, 130); ctx.line_to(-10, 130)
        ctx.close_path()
        ctx.fill()
    ctx.restore()


def padlock_bottom(ctx, x, y, s=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    rrect(ctx, -200, -90, 400, 180, 60)
    ctx.set_source_rgba(*GOLD, 1)
    ctx.fill()
    # keyhole (big) left
    ctx.set_source_rgba(0.15, 0.12, 0.05, 1)
    ctx.arc(-70, 0, 42, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgba(0.6, 0.5, 0.2, 1)
    ctx.rectangle(-78, -30, 16, 60)
    ctx.fill()
    # tiny drain hole right
    ctx.set_source_rgba(0.02, 0.02, 0.03, 1)
    ctx.arc(95, 0, 14, 0, 2 * math.pi)
    ctx.fill()
    ctx.restore()


def pad_intro(ctx, t):
    f = prog(t, 0.6, 1.5)
    if f < 0.5:
        sy = math.cos(f * math.pi)
        ctx.save(); ctx.translate(CX, CY); ctx.scale(1, max(sy, 0.02)); ctx.translate(-CX, -CY)
        padlock_front(ctx, CX, CY - 20)
        ctx.restore()
    else:
        sy = -math.cos(f * math.pi)
        ctx.save(); ctx.translate(CX, CY); ctx.scale(1.3, 1.3 * max(sy, 0.02)); ctx.translate(-CX, -CY)
        padlock_bottom(ctx, CX, CY)
        ctx.restore()
        text(ctx, "BOTTOM VIEW", CX, CY - 220, 40, GREY, alpha=prog(t, 1.5, 1.9))
        ring(ctx, CX + 95 * 1.3, CY, 60, t, 2.2)
        if t > 4.0:
            text(ctx, "keyhole", CX - 91, CY + 200, 40, GREY)
        label(ctx, "DRAIN", CX + 123, CY + 210, t, 6.2)


def pad_rain(ctx, t):
    water = prog(t, 7.6, 11.8) * 0.75
    if t > 18.0:
        water *= 1 - prog(t, 18.4, 21.0)
    ice = prog(t, 14.5, 15.6) * (1 - prog(t, 18.0, 18.5))
    rust = prog(t, 12.6, 13.6) * 0.9
    padlock_front(ctx, CX, CY - 40, 1.25, water=water, ice=ice, rust=rust, cut=True)
    # rain
    if t < 18.0:
        a = prog(t, 7.3, 7.8) * (1 - prog(t, 17.4, 18.0))
        ctx.set_source_rgba(*BLUE, 0.8 * a)
        ctx.set_line_width(6)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(26):
            ph = (t * 1.3 + i * 0.137) % 1.0
            x = CX - 420 + (i * 97) % 840
            y = CY - 560 + ph * 520
            ctx.move_to(x, y); ctx.line_to(x - 8, y + 40)
        ctx.stroke()
    if 14.4 < t < 18.2:
        label(ctx, "FROZEN SOLID", CX, CY + 430, t, 15.8, (0.75, 0.9, 1.0))
    elif 12.2 < t <= 14.4:
        label(ctx, "RUST", CX, CY + 430, t, 12.9, (0.85, 0.45, 0.2))
    # drips out the drain
    if 18.4 < t < 21.3:
        hole_y = CY - 40 + 1.25 * (-60 + 260 + 30)
        for i in range(4):
            ph = ((t - 18.4) * 1.6 + i / 4) % 1.0
            ctx.set_source_rgba(*BLUE, 1 - ph)
            yy = hole_y + ph * 260
            ctx.move_to(CX, yy - 18)
            ctx.curve_to(CX + 14, yy, CX + 14, yy + 14, CX, yy + 16)
            ctx.curve_to(CX - 14, yy + 14, CX - 14, yy, CX, yy - 18)
            ctx.fill()
        label(ctx, "WATER OUT  ↓", CX, CY + 470, t, 19.6, BLUE)


def pad_oil(ctx, t):
    ctx.save(); ctx.translate(CX, CY); ctx.scale(1.3, 1.3); ctx.translate(-CX, -CY)
    padlock_bottom(ctx, CX, CY - 60)
    ctx.restore()
    hx, hy = CX + 95 * 1.3, CY - 60
    # oil can nozzle below, drop travelling up into hole (lock is upside-down)
    ctx.set_source_rgba(*GREY, 1)
    rrect(ctx, hx - 70, CY + 260, 140, 160, 20)
    ctx.fill()
    ctx.set_line_width(16)
    ctx.move_to(hx, CY + 260); ctx.line_to(hx, CY + 120)
    ctx.stroke()
    f = ((t - 22.6) % 1.4) / 1.4 if t > 22.6 else 0
    if t > 22.6:
        yy = CY + 110 - f * 120
        ctx.set_source_rgba(*AMBER, 1 - 0.6 * f)
        ctx.arc(hx, yy, 16, 0, 2 * math.pi)
        ctx.fill()
    label(ctx, "BONUS: OIL GOES HERE", CX, CY - 320, t, 21.5)


# ---------------------------------------------------------------- reels
REELS = {
    "fuel": dict(
        hook="The tiny arrow on your fuel gauge",
        audio="audio/fuel.mp3", end=22.32, dur=23.95,
        chunks=[("See that tiny arrow", 0), ("next to the fuel pump", 1.56), ("on your dashboard?", 2.6),
                ("It's not decoration.", 4.0), ("It points to the side of the car", 5.68),
                ("your fuel cap is on.", 7.28), ("Car makers put the filler", 9.2),
                ("on different sides,", 10.52), ("so in a rental or a friend's car", 12.0),
                ("you'd have to guess,", 14.16), ("or crane your neck in the mirror.", 15.48),
                ("One little triangle,", 17.76), ("and you pull up on the right side", 19.0),
                ("of the pump every time.", 20.4)],
        scenes=[(0, 9.1, fuel_gauge), (9.0, 17.8, fuel_cars), (17.7, 23.0, fuel_pump)],
    ),
    "pen": dict(
        hook="Why pen caps have a hole in the top",
        audio="audio/pen.mp3", end=26.64, dur=28.03,
        chunks=[("Why does your pen cap", 0), ("have a hole in the top?", 1.36), ("It's not to stop", 2.96),
                ("the ink drying out.", 3.84), ("Kids chew pen caps,", 5.36), ("and every so often,", 7.2),
                ("one gets swallowed.", 8.48), ("If a cap gets stuck", 9.96), ("in someone's airway,", 11.04),
                ("that hole can let air keep flowing", 12.56), ("until help arrives.", 14.84),
                ("Safety standards now ask", 16.56), ("for exactly that:", 17.92),
                ("caps that let air through,", 19.52), ("or are too big to swallow.", 21.44),
                ("A tiny hole", 23.56), ("that buys precious time.", 24.6)],
        scenes=[(0, 5.3, pen_intro), (5.2, 10.0, pen_swallow), (9.9, 16.6, pen_airway),
                (16.5, 23.6, pen_standard), (23.5, 27.5, pen_outro)],
    ),
    "coin": dict(
        hook="Why coins have ridges on the edge",
        audio="audio/coin.mp3", end=29.76, dur=31.25,
        chunks=[("Why do some coins", 0), ("have ridges around the edge?", 1.36), ("Centuries ago,", 3.92),
                ("coins were made of", 5.28), ("real silver and gold.", 6.24),
                ("So people shaved thin slivers", 8.32), ("off the edges,", 10.4), ("kept the metal,", 11.6),
                ("and spent the coin", 12.56), ("as if nothing happened.", 13.68),
                ("Ridged edges put a stop to that:", 15.44), ("a clipped coin was", 17.92),
                ("obvious at a glance.", 19.2), ("Today coins aren't precious metal,", 21.2),
                ("but the ridges stayed,", 23.36), ("and they help people with poor sight", 25.04),
                ("tell coins apart by touch.", 27.2)],
        scenes=[(0, 4.0, coin_intro), (3.9, 8.4, coin_old), (8.3, 15.5, coin_shave),
                (15.4, 21.3, coin_clip), (21.2, 30.5, coin_today)],
    ),
    "padlock": dict(
        hook="The tiny hole under every padlock",
        audio="audio/padlock.mp3", end=25.12, dur=26.6,
        chunks=[("Flip a padlock over,", 0), ("and there's a tiny hole", 1.52), ("in the bottom.", 2.84),
                ("It's not a second keyhole.", 4.0), ("It's a drain.", 5.92), ("Rain gets inside", 7.44),
                ("every lock left outdoors.", 8.72), ("With nowhere to go,", 10.8),
                ("that water rusts the parts,", 12.16), ("or freezes in winter", 14.36),
                ("and jams the lock solid.", 15.76), ("The little hole lets the water", 18.04),
                ("run straight out.", 19.52), ("Bonus: it's also a handy spot", 21.36),
                ("to add a drop of oil.", 23.52)],
        scenes=[(0, 7.3, pad_intro), (7.2, 21.4, pad_rain), (21.3, 26.0, pad_oil)],
    ),
}


def draw_bg(ctx):
    g = cairo.LinearGradient(0, 0, 0, H)
    g.add_color_stop_rgb(0, *BG_TOP)
    g.add_color_stop_rgb(1, *BG_BOT)
    ctx.set_source(g)
    ctx.paint()
    # subtle blueprint grid
    ctx.set_source_rgba(1, 1, 1, 0.035)
    ctx.set_line_width(2)
    for x in range(0, W + 1, 90):
        ctx.move_to(x, 0); ctx.line_to(x, H)
    for y in range(0, H + 1, 90):
        ctx.move_to(0, y); ctx.line_to(W, y)
    ctx.stroke()


def draw_header(ctx, hook, t, fade):
    text(ctx, "BUILT THAT WAY", CX, 150, 34, AMBER, alpha=fade, spacing=8)
    lines = wrap(ctx, hook, 76, 920)
    k = ease(t / 0.4)
    for i, ln in enumerate(lines):
        text(ctx, ln, CX, 270 + i * 92 + 30 * (1 - k), 76, WHITE, alpha=fade * k)


def draw_caption(ctx, chunks, end, t):
    idx = None
    for i, (_, st) in enumerate(chunks):
        if st <= t:
            idx = i
    if idx is None or t >= end:
        return
    s, st = chunks[idx]
    nxt = chunks[idx + 1][1] if idx + 1 < len(chunks) else end
    words = s.split()
    size = 66
    lines = wrap(ctx, s, size, 900)
    k = 0.9 + 0.1 * ease((t - st) / 0.12)
    ctx.save()
    ctx.translate(CX, 1560)
    ctx.scale(k, k)
    lh = 84
    y0 = -(len(lines) - 1) * lh / 2
    wi = 0
    span = max(nxt - st, 0.3) * 0.85
    for li, ln in enumerate(lines):
        font(ctx, size)
        lw = text_w(ctx, ln)
        x = -lw / 2
        for w_ in ln.split():
            on = t >= st + span * wi / len(words)
            # outline for legibility
            font(ctx, size)
            ctx.move_to(x, y0 + li * lh)
            ctx.text_path(w_)
            ctx.set_source_rgba(0, 0, 0, 0.9)
            ctx.set_line_width(10)
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.stroke_preserve()
            ctx.set_source_rgba(*(AMBER if on and wi == _cur_word(t, st, span, len(words)) else WHITE), 1)
            ctx.fill()
            x += text_w(ctx, w_ + " ")
            wi += 1
    ctx.restore()


def _cur_word(t, st, span, n):
    return min(n - 1, int((t - st) / span * n))


def draw_end(ctx, t, end, dur):
    a = prog(t, end, end + 0.35)
    ctx.set_source_rgba(*BG_BOT, 0.82 * a)
    ctx.paint()
    k = pop(t, end, 0.45)
    ctx.save()
    ctx.translate(CX, 880)
    ctx.scale(k, k)
    text(ctx, "THAT'S WHY IT'S", 0, -40, 72, WHITE)
    text(ctx, "BUILT THAT WAY.", 0, 70, 92, AMBER)
    ctx.restore()
    text(ctx, "Follow @built.thatway", CX, 1120, 48, GREY, alpha=prog(t, end + 0.5, end + 0.9), bold=False)


def render(reel_id, out):
    cfg = REELS[reel_id]
    total = cfg["dur"] + 0.8
    n = int(total * FPS)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    fo = cairo.FontOptions()
    fo.set_antialias(cairo.ANTIALIAS_GRAY)
    ctx.set_font_options(fo)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", cfg["audio"],
           "-filter_complex", "[1:a]apad,volume=1.0[a]", "-map", "0:v", "-map", "[a]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-c:a", "aac", "-b:a", "160k", "-ar", "44100",
           "-t", f"{total:.2f}", "-movflags", "+faststart", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS
        ctx.save()
        draw_bg(ctx)
        draw_header(ctx, cfg["hook"], t, 1.0)
        for a, b, fn in cfg["scenes"]:
            scene(ctx, t, a, b, fn)
        draw_caption(ctx, cfg["chunks"], cfg["end"], t)
        if t >= cfg["end"]:
            draw_end(ctx, t, cfg["end"], cfg["dur"])
        # progress bar
        ctx.set_source_rgba(1, 1, 1, 0.12)
        ctx.rectangle(0, H - 14, W, 14)
        ctx.fill()
        ctx.set_source_rgba(*AMBER, 1)
        ctx.rectangle(0, H - 14, W * t / total, 14)
        ctx.fill()
        ctx.restore()
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    p.wait()
    return p.returncode


def still(reel_id, t, out):
    cfg = REELS[reel_id]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    draw_bg(ctx)
    draw_header(ctx, cfg["hook"], t, 1.0)
    for a, b, fn in cfg["scenes"]:
        scene(ctx, t, a, b, fn)
    draw_caption(ctx, cfg["chunks"], cfg["end"], t)
    if t >= cfg["end"]:
        draw_end(ctx, t, cfg["end"], cfg["dur"])
    surf.write_to_png(out)


if __name__ == "__main__":
    rid = sys.argv[1]
    if len(sys.argv) > 2 and sys.argv[2] == "--still":
        for ts in sys.argv[3:]:
            still(rid, float(ts), f"/tmp/claude-0/s/476363564617/scratchpad/{rid}_{ts}.png")
    else:
        out = sys.argv[2] if len(sys.argv) > 2 else f"out/{rid}.mp4"
        sys.exit(render(rid, out))
