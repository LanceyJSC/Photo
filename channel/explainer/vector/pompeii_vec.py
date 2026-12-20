"""Pompeii's last day, in the flat-vector look: one set per chapter. Shots, camera moves and on-screen notes
follow the narration word by word (Set.w). The views live in pompeii_street, pompeii_bay and pompeii_views."""
from __future__ import annotations

import math

from .engine import Note, Pin, Set, Shot, lerp_cam, register
from .pompeii_bay import SPOT, bay
from .pompeii_street import SPOTS, street
from .pompeii_views import (bakery_view, bar_view, cut_view, fleet_view, inscription_view, km_y, note_view,
                            pliny_view, ruins_view, scale_view, wall_view, GROUND, ROMAN)
from .svg import clamp01, ease, ease_out

FULL = (960.0, 540.0, 1.0)


def push(t, t0, t1, a, b):
    return lerp_cam(a, b, ease((t - t0) / max(0.1, t1 - t0)))


def drift(t, a=FULL, b=(960.0, 560.0, 1.06), dur=14.0):
    """A slow push-in, so no shot is ever quite still."""
    return lerp_cam(a, b, clamp01(t / dur))


# ====================================================================== intro
@register("intro")
class Intro(Set):
    def build(self):
        t_roman = self.w(0, "roman", lead=0.3)
        t_woke = self.w(0, "woke", lead=0.4)
        t1 = self.w(0, "by", lead=0.3)
        t2 = self.w(1, "it", lead=0.3)
        t_title = self.w(1, "this", lead=0.2)
        pom = SPOT["pompeii"]

        def calm(d, t):
            bay(d, t, tod="morning", smoke=0.6)

        def street_am(d, t):
            street(d, t - t_woke + 3, light="morning", smoke=0.6, mode="calm")

        def timelapse(d, t):
            u = (t - t1) / max(0.5, t2 - t1)
            col = ease(clamp01(u / 0.25))
            if u < 0.55:
                bay(d, t, tod="day", col=col, fall=clamp01((u - 0.2) / 0.2), dark=0.6 * clamp01((u - 0.25) / 0.3),
                    lightning_at=[(t1 + 1.0, t1 + 1.15)])
            elif u < 0.85:
                bay(d, t, tod="night", col=1.0, collapse=0.6, glow=1.0, fall=0.6,
                    surge=(clamp01((u - 0.55) / 0.15), clamp01((u - 0.6) / 0.2)))
            else:
                bay(d, t, tod="morning", buried=1.0, crater=True, dark=0.3 * (1 - clamp01((u - 0.85) / 0.15)))

        def hidden(d, t):
            bay(d, t, tod="day", buried=1.0, vines=clamp01((t - t2) / 3.0), crater=True)

        def ui_calm(t):
            return [Note("AD 79", 0.4, "pill"), Pin(*pom, "POMPEII", t_roman, dy=-150)]

        def ui_tl(t):
            u = (t - t1) / max(0.5, t2 - t1)
            return [Note("THE NEXT MORNING" if u > 0.8 else "AD 79", t1 if u <= 0.8 else t1 + 0.8 * (t2 - t1), "pill")]

        def ui_hidden(t):
            yr = int(round(79 + (1748 - 79) * ease((t - t2 - 0.2) / 3.4)))
            out = [Note(f"AD {yr}", t2, "pill")]
            if t > t_title:
                out.append(Note("POMPEII'S LAST DAY", t_title, "big"))
            return out

        self.shots = [Shot(0.0, calm, lambda t: push(t, 0, t_woke, FULL, (pom[0] - 200, pom[1] - 160, 1.35)),
                           lambda t: pom[0] - 120, ui_calm),
                      Shot(t_woke, street_am, lambda t: drift(t - t_woke), lambda t: 760.0,
                           lambda t: [Note("AD 79", 0.0, "pill")]),
                      Shot(t1, timelapse, lambda t: FULL, lambda t: 820.0, ui_tl),
                      Shot(t2, hidden, lambda t: push(t, t2, self.dur, FULL, (900, 560, 1.12)), lambda t: 900.0, ui_hidden),
                      Shot(self.dur + 50, self.thumb_draw)]
        self.thumb = (self.dur + 50, (570.0, 410.0, 1.75))

    def thumb_draw(self, d, t):
        bay(d, 3.0, tod="dusk", col=1.0, fall=0.6, glow=1.0, surge=(0.4, 0.6), dark=0.1)


# ====================================================================== the town
@register("town")
class Town(Set):
    def build(self):
        t1 = self.w(1, "behind", lead=0.3)
        t2 = self.w(2, "seventeen", lead=0.3)
        c = {k: self.w(0, k, lead=0.2) for k in ("shops", "bars", "bakeries", "eleven")}
        tv, tg = self.w(1, "vesuvius", lead=0.2), self.w(1, "vineyards", lead=0.2)
        tn, tq = self.w(1, "nobody", lead=0.2), self.w(1, "quiet", lead=0.2)
        tq62, trep, twake = self.w(2, "earthquake", lead=0.3), self.w(2, "builders", lead=0.3), self.w(2, "mountain", lead=0.3)

        def st(d, t):
            street(d, t + 6, light="day", smoke=0.3, mode="calm")

        def ui_st(t):
            return [Note("ABOUT 11,000 PEOPLE", c["eleven"], "title"),
                    Pin(*SPOTS["shop"], "SHOPS", c["shops"], dy=-150),
                    Pin(*SPOTS["bar"], "SNACK BARS", c["bars"], dx=-120, dy=-170),
                    Pin(*SPOTS["bakery"], "BAKERIES", c["bakeries"], dy=-200)]

        def mountain(d, t):
            bay(d, t, tod="day", smoke=clamp01((t - tq) / 1.0) * 0.5)

        def ui_m(t):
            return [Note("MOUNT VESUVIUS", tv, "title"), Pin(*SPOT["vineyards"], "VINEYARDS", tg, dx=-160, dy=-140),
                    Note("A VOLCANO? NOBODY KNEW", tn, "sub")]

        def quake(d, t):
            sh = clamp01(1 - abs(t - tq62 - 0.9) / 0.9) if t > tq62 else 0.0
            street(d, t + 6, light="day", mode="calm" if t < tq62 else None, cart=t < tq62, dog=t < tq62, shake=sh,
                   cracks=clamp01((t - tq62 - 0.3) / 1.0), scaffold=clamp01((t - trep) / 1.2),
                   smoke=0.2 + 0.8 * clamp01((t - twake) / 0.8))

        def ui_q(t):
            return [Note("AD 62: AN EARTHQUAKE", t2 + 0.2, "title"), Pin(1100, 760, "STILL REPAIRING", trep + 0.6, dx=200, dy=-160)]

        self.shots = [Shot(0.0, st, lambda t: drift(t, FULL, (900, 600, 1.08), 12), lambda t: 960.0, ui_st),
                      Shot(t1, mountain, lambda t: push(t, t1, t1 + 3.5, FULL, (760, 470, 1.45)), lambda t: 760.0, ui_m),
                      Shot(t2, quake, lambda t: drift(t - t2, (960, 600, 1.08), (980, 640, 1.18), 10), lambda t: 980.0, ui_q)]


# ====================================================================== the eruption
@register("eruption")
class Eruption(Set):
    def build(self):
        boom = self.line_t(0) + 1.0                 # the boom in the soundtrack is cued at L1 + 1 s
        t_scale = self.w(0, "more", lead=0.4)
        t1 = self.w(1, "across", lead=0.3)
        t2 = self.w(2, "and", lead=0.3)
        t_pine = self.w(1, "pine", lead=0.3)
        t_trunk, t_top = self.w(1, "trunk", lead=0.2), self.w(1, "spreading", lead=0.2)
        t_wind, t_pomp = self.w(2, "wind", lead=0.2), self.w(2, "pompeii", lead=0.3)
        flashes = [(boom, boom + 0.22), (boom + 0.36, boom + 0.5), (boom + 4.8, boom + 4.98), (boom + 8.0, boom + 8.12)]

        def grow(t):
            if t < boom:
                return 0.0
            return 0.22 + 0.68 * ease_out((t - boom) / 4.5) + 0.1 * clamp01((t - boom - 4.5) / 7)

        def blow(d, t):
            g = grow(t)
            street(d, t + 3, light="day", ash=clamp01((t - boom) / 2.5), erupt=float(t > boom - 0.2), col=g,
                   lightning_at=flashes, flash=boom, mode="flee" if t > boom + 0.6 else "calm",
                   speed=1.0 + 0.6 * clamp01((t - boom) / 2), rain=clamp01((t - boom - 2) / 4) * 0.5, smoke=float(t < boom),
                   shake=clamp01(1 - abs(t - boom - 0.3) / 0.6) if t > boom - 0.3 else 0.0, flee_birds=float(t > boom))

        def ui_blow(t):
            return [Note("AD 79 · about 1 pm", 0.3, "pill")]

        def scale(d, t):
            scale_view(d, t, grow=ease_out((t - t_scale) / 3.2), jet_t=t_scale + 1.4, top_line=clamp01((t - t_scale - 3.2) / 0.8))

        def ui_scale(t):
            return [Note("AIRLINERS FLY AT ABOUT 11 KM", t_scale + 1.6, "sub"),
                    Note("MORE THAN 30 KM UP", t_scale + 3.2, "title")] if t > t_scale + 1.6 else []

        def pliny(d, t):
            pliny_view(d, t, pine=clamp01((t - t_pine) / 1.0))

        def ui_pliny(t):
            return [Note("MISENUM, ACROSS THE BAY", t1 + 0.4, "pill"), Pin(560, 690, "PLINY, AGE 17", t1 + 0.6, dx=160, dy=-300),
                    Pin(1660, 560, "TRUNK", t_trunk, dx=-180, dy=60), Pin(1660, 300, "SPREADING TOP", t_top, dx=-200, dy=-150),
                    Note("A STONE PINE", t_pine + 0.6, "title")]

        def wind(d, t):
            bay(d, t, tod="day", col=1.0, fall=clamp01((t - t2) / 2.0), dark=0.15)
            if t > t_wind:                         # a wind arrow over the canopy
                k = ease((t - t_wind) / 0.8)
                x1 = 860 + 600 * k
                d.add(f'<path d="M860,96 L{x1:.0f},96" stroke="#ffffff" stroke-width="10" stroke-linecap="round" opacity="0.9"/>'
                      f'<path d="M{x1 + 30:.0f},96 L{x1 - 10:.0f},72 L{x1 - 10:.0f},120 Z" fill="#ffffff" opacity="0.9"/>')

        def ui_wind(t):
            return [Note("WIND", t_wind, "title"), Pin(*SPOT["pompeii"], "POMPEII", t_pomp, dy=-200)]

        self.shots = [Shot(0.0, blow, lambda t: lerp_cam(FULL, (1010, 560, 1.075), clamp01(t / 13.2)), lambda t: 900.0, ui_blow),
                      Shot(t_scale, scale, lambda t: FULL, lambda t: 1180.0, ui_scale),
                      Shot(t1, pliny, lambda t: drift(t - t1, FULL, (1000, 560, 1.05), 10),
                           lambda t: 640.0 + 900.0 * ease(clamp01((t - t_pine + 0.2) / 1.5)), ui_pliny),
                      Shot(t2, wind, lambda t: push(t, t2, self.dur, (1000, 420, 1.15), FULL), lambda t: 1100.0, ui_wind)]


# ====================================================================== raining stones
@register("pumice")
class Pumice(Set):
    def build(self):
        t_rain, t_night = self.w(0, "rain", lead=0.2), self.w(0, "night", lead=0.3)
        t1, t_others = self.w(1, "many", lead=0.3), self.w(1, "others", lead=0.2)
        t2, t_piled, t_roofs = self.w(2, "but", lead=0.3), self.w(2, "piled", lead=0.3), self.w(2, "roofs", lead=0.2)

        def dark(t):
            return 0.2 * clamp01((t - t_rain) / 1.0) + 0.45 * clamp01((t - t_night + 0.5) / 2.0)

        def falling(d, t):
            street(d, t + 20, ash=1.0, erupt=1.0, col=1.0, rain=clamp01((t - t_rain) / 1.0), dark=dark(t),
                   pile=0.1 * clamp01((t - t_rain) / 8), mode="flee", speed=1.3, cart=t < 6, dog=t < 5, dog_x=-400)

        def running(d, t):
            street(d, t + 26, ash=1.0, erupt=1.0, col=1.0, rain=1.0, dark=dark(t), pile=0.1 + 0.12 * clamp01((t - t1) / 6),
                   mode="run", speed=1.0, cart=False, dog=False)

        def piling(d, t):
            p = 0.22 + 0.78 * ease((t - t_piled) / 3.5)
            street(d, t + 32, ash=1.0, erupt=1.0, col=1.0, rain=1.0, dark=0.6, pile=p, roofs=clamp01((t - t_roofs) / 1.6),
                   mode=None, cart=False, dog=False)

        def ui_fall(t):
            return [Note("RAINING STONES", t_rain, "title"), Note("3 PM, AND DARK AS NIGHT", t_night, "sub")]

        def ui_run(t):
            return [Note("MANY RAN", t1 + 0.2, "title"), Pin(*SPOTS["door"], "OTHERS SHELTERED INSIDE", t_others, dx=140, dy=-200)]

        def ui_pile(t):
            p = 0.22 + 0.78 * ease((t - t_piled) / 3.5)
            m = 2.5 * p
            out = [Note(f"{m:.1f} M DEEP" if m < 2.4 else "MORE THAN 2 M DEEP", t_piled, "pill")]
            if t > t_roofs:
                out.append(Note("ROOFS CAVE IN", t_roofs, "title"))
            return out

        self.shots = [Shot(0.0, falling, lambda t: drift(t, FULL, (960, 600, 1.06), 10), lambda t: 900.0, ui_fall),
                      Shot(t1, running, lambda t: FULL, lambda t: 700.0, ui_run),
                      Shot(t2, piling, lambda t: push(t, t2, self.dur, (960, 640, 1.12), FULL), lambda t: 960.0, ui_pile)]


# ====================================================================== the rescue
@register("rescue")
class Rescue(Set):
    def build(self):
        t_adm, t_ships = self.w(0, "admiral", lead=0.3), self.w(0, "warships", lead=0.3)
        t1, t_ashore = self.w(1, "the", lead=0.3), self.w(1, "went", lead=0.3)
        t_stab, t_died = self.w(1, "stabiae", lead=0.3), self.w(1, "he", 1, lead=0.3)

        def ships(d, t):
            fleet_view(d, t, dark=0.15)

        def blocked(d, t):
            fleet_view(d, t, stop=1.0, rafts=clamp01((t - t1) / 1.5), dark=0.35)

        def stabiae(d, t):
            k = ease((t - t_ashore) / 3.0)
            st = SPOT["stabiae"]
            bay(d, t, tod="night", col=1.0, fall=1.0, dark=0.25, glow=0.7, ships=[(1240 + (st[0] - 1300) * k, 800 - 60 * k, 0.5, k < 1, True)])

        def ui_ships(t):
            return [Note("PLINY THE ELDER", 0.4, "title"), Note("ADMIRAL OF THE ROMAN FLEET", t_adm, "sub"),
                    Note("SAILING TO THE RESCUE", t_ships, "sub")]

        def ui_stab(t):
            return [Pin(*SPOT["stabiae"], "STABIAE", t_stab, dy=-180), Note("HE NEVER MADE IT HOME", t_died, "title")]

        self.shots = [Shot(0.0, ships, lambda t: drift(t, FULL, (1000, 640, 1.08), 10), lambda t: 900.0, ui_ships),
                      Shot(t1, blocked, lambda t: FULL, lambda t: 960.0, lambda t: [Note("THE SHORE WAS BLOCKED", t1 + 0.6, "title")]),
                      Shot(t_ashore, stabiae, lambda t: (1420.0, 640.0, 1.6), lambda t: 1500.0, ui_stab)]


# ====================================================================== the surge
@register("surge")
class Surge(Set):
    def build(self):
        t_coll, t_aval = self.w(0, "collapse", lead=0.3), self.w(0, "avalanches", lead=0.3)
        t_pyro, t_fast = self.w(0, "pyroclastic", lead=0.2), self.w(0, "faster", lead=0.2)
        t1, t_herc = self.w(1, "the", lead=0.3), self.w(1, "herculaneum", lead=0.2)
        t_early, t_pomp = self.w(1, "early", lead=0.2), self.w(1, "pompeii", lead=0.4)
        t2, t_hot = self.w(2, "they", lead=0.3), self.w(2, "hundreds", lead=0.2)

        def flow(d, t):
            coll = clamp01((t - t_coll) / 2.5)
            sl = 0.35 * clamp01((t - t_aval) / 3.0) + 0.65 * clamp01((t - t_herc + 0.6) / 1.4)
            sr = 0.3 * clamp01((t - t_aval) / 3.0) + 0.7 * clamp01((t - t_pomp + 0.8) / 1.6)
            bay(d, t, tod="night", col=1.0, collapse=coll * 0.8, glow=1.0, fall=0.6, surge=(sl, sr),
                lightning_at=[(t_coll + 0.5, t_coll + 0.62), (t_aval + 2.0, t_aval + 2.1)])

        def ui_flow(t):
            return [Note("MIDNIGHT" if t < t_early else "7 AM", 0.3 if t < t_early else t_early, "pill"),
                    Note("PYROCLASTIC SURGES", t_pyro, "title", t1), Note("FASTER THAN ANYONE COULD RUN", t_fast, "sub", t1),
                    Pin(*SPOT["herculaneum"], "HERCULANEUM", t_herc, dx=-60, dy=-200),
                    Pin(*SPOT["pompeii"], "POMPEII", t_pomp, dy=-220)]

        def heat(d, t):
            street(d, t + 40, ash=1.0, erupt=1.0, col=0.9, collapse_col=0.7, night=1.0, rain=0.6, dark=0.62, pile=1.0,
                   roofs=1.0, glow=1.0, surge=clamp01((t - t2 - 0.3) / 3.2), mode=None, cart=False, dog=False)

        self.shots = [Shot(0.0, flow, lambda t: drift(t, FULL, (900, 520, 1.08), 14), lambda t: 900.0, ui_flow),
                      Shot(t2, heat, lambda t: FULL, lambda t: 960.0, lambda t: [Note("HUNDREDS OF DEGREES", t_hot, "title")])]


# ====================================================================== lost
@register("lost")
class Lost(Set):
    def build(self):
        t_four, t1 = self.w(0, "four", lead=0.4), self.w(1, "over", lead=0.3)
        t_forgot, t_farm = self.w(1, "forgot", lead=0.2), self.w(1, "farmers", lead=0.2)

        def after(d, t):
            bay(d, t, tod="morning", buried=1.0, crater=True, dark=0.3)

        def layers(d, t):
            cut_view(d, t, vines=0.0, ruler=clamp01((t - t_four) / 1.5))

        def ui_layers(t):
            return [Note("4 TO 6 METRES DOWN", t_four + 1.2, "title"), Pin(400, 720, "PUMICE", t_four + 0.4, dy=-60, dx=120),
                    Pin(1500, 450, "ASH FROM THE SURGES", t_four + 0.8, dy=-140),
                    Pin(700, ROMAN - 6, "POMPEII", t_four + 1.4, dy=-90, color="#ffd27a")]

        def forgot(d, t):
            cut_view(d, t, vines=clamp01((t - t_farm + 1.0) / 2.0), farmer=t > t_farm)

        def ui_forgot(t):
            yr = int(round(79 + (1748 - 79) * ease((t - t1) / 6.0)))
            return [Note(f"AD {yr}", t1, "pill"), Note("FORGOTTEN", t_forgot, "title"), Note("VINEYARDS ON TOP", t_farm, "sub")]

        self.shots = [Shot(0.0, after, lambda t: drift(t, FULL, (1100, 600, 1.15), 6), lambda t: 1100.0,
                           lambda t: [Note("WHEN IT WAS OVER", 0.3, "title")]),
                      Shot(t_four, layers, lambda t: FULL, lambda t: 760.0, ui_layers),
                      Shot(t1, forgot, lambda t: push(t, t1, self.dur, FULL, (960, 380, 1.3)), lambda t: 700.0, ui_forgot)]


# ====================================================================== found again
@register("found")
class Found(Set):
    def build(self):
        t_dig, t_insc = self.w(0, "diggers", lead=0.3), self.w(0, "inscription", lead=0.3)
        t1, t_fio = self.w(1, "in", lead=0.3), self.w(1, "giuseppe", lead=0.2)
        t_hollow, t_plaster = self.w(1, "hollow", lead=0.2), self.w(1, "plaster", lead=0.2)
        t_casts = self.w(1, "casts", lead=0.2)

        def dig(d, t):
            cut_view(d, t, vines=1.0, shaft=clamp01((t - t_dig) / 2.5), digger=t < t_dig + 2.5)

        def ui_dig(t):
            return [Note("AD 1748", 0.2, "pill"), Pin(560, 640, "BURIED WALLS", t_dig + 2.4, dx=260, dy=-120)]

        def stone(d, t):
            inscription_view(d, t, lit=clamp01((t - t_insc - 1.2) / 0.6))

        def ui_stone(t):
            return [Note("AN INSCRIPTION", t_insc, "title", t_insc + 2.6),
                    Note("“THE TOWN OF THE POMPEIANS”", t_insc + 1.2, "sub", t_insc + 2.6),
                    Note("IT WAS POMPEII", t_insc + 2.9, "title", None, "#ffb347")] if t < t1 else []

        def plaster(d, t):
            cut_view(d, t, vines=1.0, hollow=clamp01((t - t_hollow + 0.3) / 0.6), plaster=clamp01((t - t_plaster) / 3.0),
                     fiorelli=True)

        def ui_plaster(t):
            return [Note("AD 1863", t1, "pill"), Pin(1150, GROUND - 150, "GIUSEPPE FIORELLI", t_fio, dx=-300, dy=70, t1=t_casts),
                    Pin(1330, 470, "A HOLLOW IN THE ASH", t_hollow, dx=180, dy=140),
                    Pin(1160, GROUND - 70, "PLASTER", t_plaster, dx=240, dy=-10),
                    Note("THE CASTS KEEP THEIR SHAPE", t_casts, "title")]

        self.shots = [Shot(0.0, dig, lambda t: push(t, 0, 3, (760, 450, 1.25), (700, 480, 1.25)), lambda t: 650.0, ui_dig),
                      Shot(t_insc, stone, lambda t: drift(t - t_insc, FULL, (960, 540, 1.08), 8), lambda t: 960.0, ui_stone),
                      Shot(t1, plaster, lambda t: (1150.0, 420.0, 1.45), lambda t: 1200.0, ui_plaster)]


# ====================================================================== frozen in time
@register("frozen")
class Frozen(Set):
    def build(self):
        t_snap, t_loaves = self.w(0, "snapshot", lead=0.2), self.w(0, "loaves", lead=0.3)
        t1, t_slog = self.w(1, "there", lead=0.3), self.w(1, "election", lead=0.3)
        t_graf, t_bar = self.w(1, "graffiti", lead=0.2), self.w(1, "snack", lead=0.4)
        t_ducks, t_cock, t_food = self.w(1, "ducks", lead=0.2), self.w(1, "rooster", lead=0.2), self.w(1, "food", lead=0.2)

        def bakery(d, t):
            bakery_view(d, t, loaves=clamp01((t - t_loaves + 0.4) / 1.4))

        def ui_bake(t):
            return [Note("A SNAPSHOT OF ROMAN LIFE", t_snap, "title", t_loaves),
                    Note("81 LOAVES, STILL IN THE OVEN", t_loaves + 0.8, "title")]

        def walls(d, t):
            wall_view(d, t, slogan=clamp01((t - t_slog) / 1.4), graffiti=clamp01((t - t_graf) / 1.6))

        def ui_walls(t):
            return [Note("PAINTED WALLS", t1, "pill"), Pin(960, 270, "“ELECT SABINUS AEDILE”", t_slog + 1.2, dy=130),
                    Pin(330, 620, "GRAFFITI", t_graf + 0.8, dx=200, dy=-80)]

        def counter(d, t):
            bar_view(d, t, ducks=clamp01((t - t_ducks + 0.3) / 0.6), cock=clamp01((t - t_cock + 0.3) / 0.6))

        def ui_bar(t):
            return [Note("A SNACK BAR", t_bar, "title"), Pin(610, 800, "DUCKS", t_ducks, dx=-200, dy=-200),
                    Pin(1320, 760, "A ROOSTER", t_cock, dx=240, dy=-180), Note("ON THE MENU", t_food, "sub")]

        self.shots = [Shot(0.0, bakery, lambda t: push(t, t_loaves - 0.6, t_loaves + 1.6, FULL, (960, 640, 2.0)), lambda t: 960.0, ui_bake),
                      Shot(t1, walls, lambda t: drift(t - t1, FULL, (960, 500, 1.06), 8), lambda t: 960.0, ui_walls),
                      Shot(t_bar, counter, lambda t: drift(t - t_bar, (960, 640, 1.1), (960, 720, 1.2), 8), lambda t: 960.0, ui_bar)]


# ====================================================================== which day?
@register("date")
class DateSet(Set):
    def build(self):
        t_aug, t1 = self.w(0, "twenty", lead=0.2), self.w(1, "but", lead=0.3)
        t_note, t_oct, t_aut = self.w(1, "charcoal", lead=0.4), self.w(1, "seventeenth", lead=0.2), self.w(1, "autumn", lead=0.3)

        def summer(d, t):
            bay(d, t, tod="day")

        def ui_summer(t):
            return [Note("FOR CENTURIES", 0.3, "title"), Note("24 AUGUST, AD 79", t_aug, "big")]

        def note(d, t):
            note_view(d, t, strike=clamp01((t - t1) / 0.8), writing=clamp01((t - t_note) / 1.5),
                      leaves=max(0.0, t - t_aut), decode=clamp01((t - t_oct + 0.3) / 1.6))

        def ui_note(t):
            return [Note("FOUND IN 2018", t1 + 0.8, "pill"), Pin(1330, 470, "CHARCOAL", t_note + 1.0, dx=160, dy=-160, t1=t_oct - 0.3),
                    Note("= 17 OCTOBER", t_oct, "title", t_aut, "#ffb347"), Note("IN THE AUTUMN", t_aut + 0.3, "title")]

        self.shots = [Shot(0.0, summer, lambda t: drift(t, FULL, (900, 560, 1.08), 10), lambda t: 900.0, ui_summer),
                      Shot(t1, note, lambda t: FULL, lambda t: 960.0, ui_note)]


# ====================================================================== the takeaway
@register("takeaway")
class Takeaway(Set):
    def build(self):
        t_two, t_mil = self.w(0, "two", lead=0.2), self.w(0, "millions", lead=0.2)
        t1, t_act, t_hun = self.w(1, "and", lead=0.3), self.w(1, "active", lead=0.2), self.w(1, "hundreds", lead=0.2)

        def today(d, t):
            ruins_view(d, t)

        def ui_today(t):
            return [Note("POMPEII TODAY", 0.3, "pill"), Note("ABOUT TWO THIRDS UNCOVERED", t_two, "title"),
                    Note("MILLIONS OF VISITORS A YEAR", t_mil, "sub")]

        def shadow(d, t):
            tt = t - t1
            u = ease(clamp01((tt - 1.5) / 2.5))
            if u < 1:
                bay(d, t, tod="dusk", modern=True, lights=clamp01((tt - 2.0) / 3.0))
            if u > 0:
                with d.g("", u):
                    bay(d, t, tod="night", modern=True, lights=clamp01((tt - 2.0) / 3.0))

        def ui_shadow(t):
            return [Note("STILL ACTIVE", t_act, "title", t_hun), Note("LAST ERUPTED IN 1944", t_act + 0.8, "sub", t_hun),
                    Note("HUNDREDS OF THOUSANDS LIVE HERE", t_hun + 0.3, "title")]

        self.shots = [Shot(0.0, today, lambda t: drift(t, FULL, (960, 600, 1.08), 10), lambda t: 900.0, ui_today),
                      Shot(t1, shadow, lambda t: push(t, t1, self.dur, (840, 470, 1.3), FULL), lambda t: 840.0, ui_shadow)]


# ====================================================================== the end card
@register("end")
class End(Set):
    def build(self):
        ch = (self.script.data.get("_channel") or {}) if self.script else {}
        end = self.scene.data.get("end")
        end = end if isinstance(end, dict) else {}
        name = ch.get("name", "")
        tag = end.get("tagline") or ch.get("tagline") or ""
        nxt = end.get("next") or ch.get("end_card") or "Subscribe for more"

        def draw(d, t):
            bay(d, t + 20, tod="night", modern=True, lights=1.0)
            d.circle(1600, 150, 34, "#f4efe2")
            d.circle(1600, 150, 120, d.rad([(0, "#f4efe2", 0.25), (1, "#f4efe2", 0)]))
            d.rect(0, 0, 1920, 1080, "#05060c", 'opacity="0.35"')

        self.shots = [Shot(0.0, draw, lambda t: (960.0, 540.0, 1.0 + 0.04 * clamp01(t / 6)), lambda t: 960.0,
                           lambda t: [Note(name, 0.2, "end_name"), Note(tag, 0.6, "end_tag"), Note(nxt, 1.0, "end_next")])]
