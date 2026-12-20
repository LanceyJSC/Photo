"""Jack the Ripper in the flat-vector look: one set per chapter. Every cut, camera move and label is tied to
the word the narrator is saying (Set.w). House rule: no blood, no bodies, no re-enactment of the killings."""
from __future__ import annotations

from .engine import Note, Pin, Set, Shot, lerp_cam, register
from .ripper_views import (STREET, alley, board, calendar, chalk, evidence, glimpse, hunt, label_view, letter, lodging,
                           london, memo, names, parcel, press, shawl, slums, street, world, _cell)
from .svg import clamp01, ease

FULL = (960.0, 540.0, 1.0)


def push(t, t0, t1, a, b):
    return lerp_cam(a, b, ease((t - t0) / max(0.1, t1 - t0)))


def drift(t, a=FULL, b=(960.0, 560.0, 1.06), dur=14.0):
    return lerp_cam(a, b, clamp01(t / dur))


def ramp(t, t0, dur):
    return clamp01((t - t0) / max(0.05, dur))


# ====================================================================== intro
@register("intro")
class Intro(Set):
    def build(self):
        t_aut, t_east = self.w(0, "autumn", lead=0.3), self.w(0, "london's", lead=0.2)
        t_five, t_ten = self.w(0, "five", lead=0.2), self.w(0, "ten", lead=0.2)
        t1, t_never = self.line_t(1) - 0.1, self.w(1, "never", lead=0.2)
        t_arg, t_who = self.w(1, "arguing", lead=0.3), self.w(1, "who", lead=0.1)

        def night(d, t):
            street(d, t + 4, leaves=1.0, fog_amt=0.4)

        def cal(d, t):
            calendar(d, t, marks=ramp(t, t_five + 0.2, 2.6), span=ramp(t, t_ten, 1.2))

        def shadow(d, t):
            street(d, t + 20, fog_amt=0.8, silhouette=ramp(t, t1, 1.4), people=[], leaves=0.4)

        def arguing(d, t):
            board(d, t, cards=0.2 + 0.8 * ramp(t, t_arg, 1.8))
            d.rect(0, 0, 1920, 1080, "#0a0810", f'opacity="{0.55 * ramp(t, t_who, 0.6):.2f}"')

        self.shots = [Shot(0.0, night, lambda t: drift(t, FULL, (900, 560, 1.1), t_five), lambda t: 900.0,
                           lambda t: [Note("AUTUMN 1888", t_aut, "pill"), Note("LONDON'S EAST END", t_east, "title")]),
                      Shot(t_five, cal, lambda t: push(t, t_five, t_ten + 1, (960, 450, 1.0), (960, 520, 1.0)),
                           lambda t: 960.0 + 400 * clamp01((t - t_five) / 3.0) - 400,
                           lambda t: [Note("FIVE WOMEN", t_five + 0.2, "title")]),
                      Shot(t1, shadow, lambda t: push(t, t1, t_arg, (1250, 560, 1.25), (1400, 600, 1.5)), lambda t: 1430.0,
                           lambda t: [Note("NEVER CAUGHT", t_never, "title")]),
                      Shot(t_arg, arguing, lambda t: drift(t - t_arg, (960, 540, 1.15), FULL, 4), lambda t: 960.0,
                           lambda t: [Note("130+ YEARS OF ARGUMENT", t_arg + 0.2, "title", t_who),
                                      Note("JACK THE RIPPER", t_who + 0.1, "big")]),
                      Shot(self.dur + 50, self.thumb_draw)]
        self.thumb = (self.dur + 50, (1180.0, 560.0, 1.35))

    def thumb_draw(self, d, t):
        street(d, 7.0, fog_amt=0.9, silhouette=1.0, people=[], leaves=0.3)


# ====================================================================== Whitechapel
@register("streets")
class Streets(Set):
    def build(self):
        t_wc, t_poor, t_rich = self.w(0, "whitechapel", lead=0.3), self.w(0, "poorest", lead=0.3), self.w(0, "richest", lead=0.2)
        t1, t_lodg, t_four = self.line_t(1) - 0.1, self.w(1, "lodging", lead=0.2), self.w(1, "fourpence", lead=0.3)
        t_those, t_walk, t_morn = self.w(1, "those", lead=0.3), self.w(1, "walked", lead=0.2), self.w(1, "morning", lead=0.2)
        t2, t_lamps, t_fog = self.line_t(2) - 0.1, self.w(2, "lamps", lead=0.3), self.w(2, "fog", lead=0.3)

        def wc(d, t):
            street(d, t, fog_amt=0.3)

        def city(d, t):
            london(d, t, split=ramp(t, t_rich, 0.8))

        def doss(d, t):
            lodging(d, t, beds=ramp(t, t1, max(0.8, t_lodg + 0.6 - t1)), coins=ramp(t, t_four, 1.2))

        def walking(d, t):
            u = ramp(t, t_walk, max(1.0, t2 - t_walk))
            street(d, t * 0.8 + 9, night=1 - 0.75 * u, lamps=1 - u, fog_amt=0.3,
                   people=[("w", 0, 300, 0.45, 1), ("w", 2, 1300, 0.4, -1), ("m", 3, 900, 0.5, 1)])

        def court(d, t):
            alley(d, t, fog_amt=0.9 * ramp(t, t_fog, 3.0), lamp=ramp(t, t_lamps, 0.5) * (0.9 + 0.1 * (t % 0.37 > 0.05)))

        self.shots = [Shot(0.0, wc, lambda t: drift(t, (960, 520, 1.12), FULL, t_poor), lambda t: 960.0,
                           lambda t: [Note("WHITECHAPEL", t_wc, "title"), Note("1888", t_wc + 0.6, "pill")]),
                      Shot(t_poor, city, lambda t: push(t, t_poor, t_rich + 0.8, (1400, 520, 1.5), (960, 500, 1.02)),
                           lambda t: 1400.0 - 820 * ramp(t, t_rich - 0.3, 1.0),
                           lambda t: [Pin(1420, 600, "THE EAST END: POOREST", t_poor + 0.2, dy=-250),
                                      Pin(420, 420, "THE CITY: RICHEST", t_rich, dy=-150)]),
                      Shot(t1, doss, lambda t: push(t, t_four - 0.3, t_four + 1.0, FULL, (1440, 660, 1.6)),
                           lambda t: 900.0 + 560 * ramp(t, t_four - 0.3, 1.3),
                           lambda t: [Note("A COMMON LODGING HOUSE", t_lodg, "title", t_four),
                                      Pin(1570, 690, "FOURPENCE A NIGHT", t_four + 0.6, dx=-120, dy=-180)]),
                      Shot(t_those, walking, lambda t: drift(t - t_those, (960, 600, 1.15), (960, 560, 1.05), 6),
                           lambda t: 900.0,
                           lambda t: [Note("NO FOURPENCE? WALK ALL NIGHT", t_those + 0.2, "title"),
                                      Note("UNTIL MORNING", t_morn, "pill")]),
                      Shot(t2, court, lambda t: drift(t - t2, (980, 560, 1.0), (980, 580, 1.15), 7), lambda t: 980.0,
                           lambda t: [Note("NARROW ALLEYS", t2 + 0.4, "title"), Note("FEW GAS LAMPS", t_lamps, "sub"),
                                      Note("FOG OFF THE RIVER", t_fog, "sub")])]


# ====================================================================== the five
@register("five")
class Five(Set):
    def build(self):
        ts = [self.w(0, "mary", 0, 0.2), self.w(0, "annie", lead=0.2), self.w(0, "elizabeth", lead=0.2),
              self.w(0, "catherine", lead=0.2), self.w(0, "mary", 1, 0.2)]
        t1, t_cent, t_pros = self.line_t(1) - 0.1, self.w(1, "century", lead=0.2), self.w(1, "prostitutes", lead=0.2)
        t2, t_hist, t_little = self.line_t(2) - 0.1, self.w(2, "historian", lead=0.3), self.w(2, "little", lead=0.2)
        t_pov, t_now = self.w(2, "poverty", lead=0.3), self.w(2, "nowhere", lead=0.3)
        xs = [220 + k * 370 for k in range(5)]

        def shown(t):
            return sum(ease(clamp01((t - tk) / 0.5)) for tk in ts)

        def wall(d, t):
            names(d, t, shown=shown(t), candles=1.0)

        def cam(t):
            k = max([i for i, tk in enumerate(ts) if t >= tk - 0.2] or [0])
            if t > ts[-1] + 1.4:
                return push(t, ts[-1] + 1.4, ts[-1] + 2.6, (xs[4], 520, 1.5), (960, 540, 1.0))
            prev = xs[max(0, k - 1)]
            u = ease(clamp01((t - ts[k] + 0.2) / 0.6)) if k else 1.0
            return (prev + (xs[k] - prev) * u, 520.0, 1.5)

        def paper(d, t):
            label_view(d, t, stamp=ramp(t, t_pros, 0.5), strike=ramp(t, t_little + 0.3, 0.6), book=ramp(t, t_hist, 0.8),
                       icons=0.5 * ramp(t, t_pov, 0.6) + 0.5 * ramp(t, t_now, 0.6))

        def ui_paper(t):
            return [Note("FOR MORE THAN A CENTURY", t_cent, "pill", t2),
                    Note("THE HISTORIAN'S VIEW", t_hist + 0.3, "pill"),
                    Note("LITTLE EVIDENCE", t_little, "title", t_pov),
                    Note("WHAT THEY SHARED", t_pov, "title")]

        self.shots = [Shot(0.0, wall, cam, lambda t: cam(t)[0], lambda t: [Note("THE FIVE", 0.2, "title", ts[0] + 0.4)]),
                      Shot(t1, paper, lambda t: push(t, t2, t_hist + 0.8, (620, 600, 1.1), FULL),
                           lambda t: 600.0 + 820 * ramp(t, t_hist, 0.8) - 820 * ramp(t, t_pov - 0.2, 0.8), ui_paper)]


# ====================================================================== the letters
@register("letters")
class Letters(Set):
    def build(self):
        t_lt = self.w(0, "letters", lead=0.3)
        t1, t_sep, t_news = self.line_t(1) - 0.1, self.w(1, "september", lead=0.2), self.w(1, "news", lead=0.2)
        t_let, t_red, t_signed = self.w(1, "letter", lead=0.1), self.w(1, "red", lead=0.2), self.w(1, "signed", lead=0.2)
        t_jack = self.w(1, "jack", lead=0.15)
        t2, t_hund, t_hoax = self.line_t(2) - 0.1, self.w(2, "hundreds", lead=0.2), self.w(2, "hoax", lead=0.2)
        t_jour = self.w(2, "journalist", lead=0.2)
        t3, t_oct, t_george = self.line_t(3) - 0.1, self.w(3, "october", lead=0.2), self.w(3, "george", lead=0.2)
        t_vig, t_box = self.w(3, "vigilance", lead=0.2), self.w(3, "small", lead=0.2)
        t_hell, t_half = self.w(3, "letter", lead=0.2), self.w(3, "half", lead=0.2)

        def pile(d, t):
            press(d, t, copies=0.05 + 0.3 * ramp(t, 0.2, 2.0))

        def desk(d, t):
            letter(d, t, write=ramp(t, t_let, max(1.0, t_signed - t_let)), sign=ramp(t, t_jack, 1.1),
                   envelope=ramp(t, t1, 0.6))

        def cam_desk(t):
            if t < t_signed:
                return push(t, t_news, t_news + 0.8, (1300, 480, 1.25), (800, 520, 1.1))
            return push(t, t_signed, t_jack + 0.4, (800, 520, 1.1), (740, 900, 1.9))

        def papers(d, t):
            press(d, t, spin=ramp(t, t2, 1.3), copies=ramp(t, t_hund, 2.5), hoax=ramp(t, t_jour, 0.8))

        def box(d, t):
            parcel(d, t, box=ramp(t, t_box, 0.7), note=ramp(t, t_hell, 0.8), lusk=1 - ramp(t, t_hell, 0.6))

        self.shots = [Shot(0.0, pile, lambda t: drift(t, (960, 540, 1.2), FULL, 3), lambda t: 960.0,
                           lambda t: [Note("THE LETTERS", t_lt, "title")]),
                      Shot(t1, desk, cam_desk, lambda t: 1350.0 - 590 * ramp(t, t_let - 0.3, 0.8),
                           lambda t: [Note("LATE SEPTEMBER 1888", t_sep, "pill"),
                                      Pin(1480, 330, "A LONDON NEWS AGENCY", t_news, dx=-40, dy=200, t1=t_signed),
                                      Note("IN RED INK", t_red, "title", t_signed)]),
                      Shot(t2, papers, lambda t: drift(t - t2, FULL, (960, 560, 1.08), 9),
                           lambda t: 960.0 + 520 * ramp(t, t_jour, 0.8),
                           lambda t: [Note("HUNDREDS OF COPYCATS", t_hund, "title", t_hoax),
                                      Note("A HOAX?", t_hoax, "title"),
                                      Pin(1310, 760, "A JOURNALIST?", t_jour + 0.5, dx=-260, dy=-160)]),
                      Shot(t3, box, lambda t: drift(t - t3, (960, 560, 1.1), FULL, 8),
                           lambda t: 1450.0 - 830 * ramp(t, t_box - 0.2, 0.7) + 700 * ramp(t, t_hell, 0.8),
                           lambda t: [Note("OCTOBER 1888", t_oct, "pill"), Note("GEORGE LUSK", t_george, "title"),
                                      Note("WHITECHAPEL VIGILANCE COMMITTEE", t_vig, "sub"),
                                      Pin(560, 640, "HALF A HUMAN KIDNEY", t_half, dx=60, dy=-300)])]


# ====================================================================== the hunt
@register("hunt")
class Hunt(Set):
    def build(self):
        t_threw, t_two, t_80 = self.w(0, "threw", lead=0.3), self.w(0, "two", lead=0.2), self.w(0, "eighty", lead=0.2)
        t_hound = self.w(0, "bloodhounds", lead=0.3)
        t1, t_chalk, t_torn = self.line_t(1) - 0.1, self.w(1, "chalk", lead=0.2), self.w(1, "torn", lead=0.2)
        t_apron, t_wash = self.w(1, "apron", lead=0.2), self.w(1, "washed", lead=0.2)
        t_comm, t_photo, t_riot = self.w(1, "commissioner's", lead=0.2), self.w(1, "photographed", lead=0.3), self.w(1, "riot", lead=0.2)
        t2, t_noth = self.line_t(2) - 0.1, self.w(2, "nothing", lead=0.2)
        t_fp, t_bl = self.w(2, "fingerprints", lead=0.1), self.w(2, "blood", lead=0.1)
        t_dna, t_cam = self.w(2, "dna", lead=0.1), self.w(2, "cameras", lead=0.1)
        t_just, t_glim = self.w(2, "just", lead=0.3), self.w(2, "glimpsed", lead=0.3)

        def police(d, t):
            hunt(d, t, cops=3, hounds=ramp(t, t_hound, 0.6), poster_on=ramp(t, t_threw, 0.6))

        def wall(d, t):
            chalk(d, t, write=ramp(t, t_chalk, 1.5), cloth=ramp(t, t_torn, 0.5), wash=ramp(t, t_wash, 2.4),
                  camera=ramp(t, t_photo, 1.0))

        def cards(d, t):
            def x(tk):
                return ease(clamp01((t - tk) / 0.5))
            evidence(d, t, cards=4 * ramp(t, t2, 1.2), crosses=x(t_fp) + x(t_bl) + x(t_dna) + x(t_cam))

        def dark(d, t):
            glimpse(d, t, shape=ramp(t, t_glim, 0.8))

        self.shots = [Shot(0.0, police, lambda t: drift(t, (960, 560, 1.1), FULL, 9), lambda t: 900.0,
                           lambda t: [Note("2,000+ QUESTIONED", t_two, "title", t_hound),
                                      Note("ABOUT 80 HELD", t_80, "sub", t_hound),
                                      Note("EVEN BLOODHOUNDS", t_hound + 0.2, "title")]),
                      Shot(t1, wall, lambda t: push(t, t_wash, t_photo, (900, 500, 1.15), (800, 540, 1.0)),
                           lambda t: 640.0 + 700 * ramp(t, t_torn, 0.6) - 700 * ramp(t, t_wash, 0.6),
                           lambda t: [Pin(640, 320, "A CHALK MESSAGE", t_chalk + 0.6, dy=-170, t1=t_wash),
                                      Pin(1370, 776, "A SCRAP OF APRON", t_apron, dy=-220, t1=t_wash),
                                      Note("WASHED AWAY", t_wash, "title", t_photo),
                                      Note("ON THE COMMISSIONER'S ORDERS", t_comm, "sub", t_photo),
                                      Note("NEVER PHOTOGRAPHED", t_photo + 0.2, "title", t_riot),
                                      Note("HE FEARED A RIOT", t_riot, "title")]),
                      Shot(t2, cards, lambda t: drift(t - t2, (960, 600, 1.05), (960, 560, 1.0), 4),
                           lambda t: 300.0 + 440 * min(3.0, sum(t >= x for x in (t_bl, t_dna, t_cam))),
                           lambda t: [Note("ALMOST NOTHING TO GO ON", t_noth, "title"), Note("1888", t2 + 0.3, "pill")]),
                      Shot(t_just, dark, lambda t: push(t, t_just, t_glim + 1.5, (1100, 600, 1.0), (1000, 560, 1.2)),
                           lambda t: 1000.0 + 500 * (1 - ramp(t, t_glim, 1.0)),
                           lambda t: [Note("ONLY GLIMPSES IN THE DARK", t_just + 0.3, "title")])]


# ====================================================================== the suspects
@register("suspects")
class Suspects(Set):
    def build(self):
        t_over, t_hund, t_named = self.w(0, "over", lead=0.3), self.w(0, "hundred", lead=0.2), self.w(0, "named", lead=0.2)
        t_barb, t_paint = self.w(0, "barber", lead=0.2), self.w(0, "painter", lead=0.2)
        t1, t_memo, t_three = self.line_t(1) - 0.1, self.w(1, "memo", lead=0.3), self.w(1, "three", lead=0.2)
        t_pol, t_aaron = self.w(1, "polish-born", lead=0.2), self.w(1, "aaron", lead=0.2)
        t2, t_dna, t_shawl = self.line_t(2) - 0.1, self.w(2, "dna", lead=0.2), self.w(2, "shawl", lead=0.2)
        t_link, t_exp = self.w(2, "linked", lead=0.2), self.w(2, "experts", lead=0.3)

        def wall(d, t):
            board(d, t, cards=0.04 + 0.96 * ramp(t, t_over, max(1.0, t_named - t_over)),
                  barber=ramp(t, t_barb, 0.6), painter=ramp(t, t_paint, 0.6))

        def paper(d, t):
            memo(d, t, lines=3 * ramp(t, t_three, 1.2), ring=ramp(t, t_aaron, 0.8))

        def lab(d, t):
            shawl(d, t, helix=ramp(t, t_dna, 0.8), doubt=ramp(t, t_exp, 0.6))

        self.shots = [Shot(0.0, wall, lambda t: push(t, 0, t_named, (960, 540, 1.6), FULL), lambda t: 960.0 - 400 * ramp(t, t_barb, 0.6) + 800 * ramp(t, t_paint, 0.6),
                           lambda t: [Note("WHO WAS HE?", 0.2, "title", t_hund),
                                      Note("100+ SUSPECTS", t_hund, "title")]),
                      Shot(t1, paper, lambda t: push(t, t_aaron - 0.3, t_aaron + 0.9, (960, 540, 1.0), (992, 762, 1.85)),
                           lambda t: 960.0,
                           lambda t: [Note("1894", t1 + 0.3, "pill"), Note("A POLICE MEMO", t_memo, "title", t_aaron),
                                      Note("THREE NAMES", t_three, "sub", t_aaron),
                                      Note("AARON KOSMINSKI", t_aaron + 0.3, "title"),
                                      Note("A BARBER, BORN IN POLAND", t_aaron + 0.9, "sub")]),
                      Shot(t2, lab, lambda t: drift(t - t2, FULL, (980, 540, 1.06), 10),
                           lambda t: 620.0 + 840 * ramp(t, t_dna, 0.8) - 500 * ramp(t, t_exp, 0.6),
                           lambda t: [Note("2019", t2 + 0.3, "pill"),
                                      Pin(560, 330, "A SHAWL", t_shawl, dy=-140),
                                      Note("A DNA LINK TO KOSMINSKI?", t_link, "title"),
                                      Note("OTHER EXPERTS DISAGREE", t_exp + 0.4, "sub")])]


# ====================================================================== the legacy
@register("legacy")
class Legacy(Set):
    def build(self):
        t_stop, t_mark = self.w(0, "stopped", lead=0.3), self.w(0, "mark", lead=0.3)
        t1, t_fear, t_world = self.line_t(1) - 0.1, self.w(1, "fear", lead=0.2), self.w(1, "around", lead=0.3)
        t2, t_mis, t_clear = self.line_t(2) - 0.1, self.w(2, "misery", lead=0.3), self.w(2, "cleared", lead=0.3)
        nov = _cell(3, 9)

        def cal(d, t):
            calendar(d, t, marks=1.0, after=ramp(t, t_stop, 0.8))

        def papers(d, t):
            press(d, t, spin=ramp(t, t1, 1.2))

        def globe(d, t):
            world(d, t, spread=ramp(t, t_world + 0.2, 2.4))

        def slum(d, t):
            slums(d, t, clear=ramp(t, t_clear, 3.2))

        self.shots = [Shot(0.0, cal, lambda t: push(t, 0, t_stop + 1, (960, 540, 1.0), (nov[0], nov[1] + 40, 1.7)),
                           lambda t: nov[0],
                           lambda t: [Note("THEN THEY STOPPED", t_stop, "title"), Note("9 NOVEMBER 1888", t_stop + 0.6, "sub")]),
                      Shot(t1, papers, lambda t: FULL, lambda t: 960.0,
                           lambda t: [Note("FEAR SELLS", t_fear, "title")]),
                      Shot(t_world, globe, lambda t: drift(t - t_world, (960, 560, 1.2), (960, 540, 1.0), 3),
                           lambda t: 960.0, lambda t: [Note("AROUND THE WORLD", t_world + 0.3, "title")]),
                      Shot(t2, slum, lambda t: drift(t - t2, (960, 640, 1.3), (960, 560, 1.05), 7),
                           lambda t: 960.0,
                           lambda t: [Note("THE MISERY OF THE EAST END", t_mis, "title", t_clear),
                                      Note("SLUMS CLEARED", t_clear + 0.4, "title"),
                                      Note("1890s", t_clear + 1.0, "pill")])]


# ====================================================================== the takeaway
@register("takeaway")
class Takeaway(Set):
    def build(self):
        t_never = self.w(0, "never", lead=0.3)
        t1, t_names, t_rem = self.line_t(1) - 0.1, self.w(1, "names", lead=0.3), self.w(1, "remembered", lead=0.3)

        def fogged(d, t):
            street(d, t + 30, fog_amt=0.9, silhouette=1 - ramp(t, t_never, 2.2), people=[])

        def wall(d, t):
            names(d, t, shown=5 * ramp(t, t_names, 2.2), candles=1.0, warm=1.0 + 0.3 * ramp(t, t_rem, 1.0))

        self.shots = [Shot(0.0, fogged, lambda t: push(t, 0, t1, (1350, 580, 1.4), (1200, 560, 1.2)), lambda t: 1400.0,
                           lambda t: [Note("WE MAY NEVER KNOW WHO HE WAS", t_never, "title")]),
                      Shot(t1, wall, lambda t: drift(t - t1, (960, 500, 1.12), (960, 540, 1.0), 6),
                           lambda t: 220.0 + 1480 * ramp(t, t_names, 2.2),
                           lambda t: [Note("BUT WE KNOW THEIR NAMES", t_names, "title")])]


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
            street(d, t + 40, fog_amt=0.7, people=[])
            d.rect(0, 0, 1920, 1080, "#05060c", 'opacity="0.5"')

        self.shots = [Shot(0.0, draw, lambda t: (960.0, 540.0, 1.0 + 0.04 * clamp01(t / 6)), lambda t: 960.0,
                           lambda t: [Note(name, 0.2, "end_name"), Note(tag, 0.6, "end_tag"), Note(nxt, 1.0, "end_next")])]
