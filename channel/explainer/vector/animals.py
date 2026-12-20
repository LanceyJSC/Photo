"""Flat-vector mule, Roman cart and dog, drawn by hand in code. Feet at y=0, facing +x; light from the left."""


def mule(x, y, s=1.0, face=1, step=0.0):
    C, D, L, M = "#7d6858", "#5e4c40", "#9a8470", "#c2ae96"      # coat, shade, highlight, muzzle
    g = [f'<g transform="translate({x},{y}) scale({s * face},{s})">',
         '<ellipse cx="10" cy="0" rx="110" ry="7" fill="#2a1d18" opacity="0.22"/>']
    a = 10 * step

    def leg_front(x0, col, sw):
        return (f'<path d="M{x0 - 7},-66 C{x0 - 8},-52 {x0 - 6 + sw},-40 {x0 - 5 + sw},-30 L{x0 - 4 + sw * 1.4},-8 '
                f'L{x0 + 5 + sw * 1.4},-8 L{x0 + 5 + sw},-30 C{x0 + 6 + sw},-40 {x0 + 8},-54 {x0 + 9},-66 Z" fill="{col}"/>'
                f'<path d="M{x0 - 6 + sw * 1.4},-9 L{x0 + 7 + sw * 1.4},-9 L{x0 + 9 + sw * 1.4},0 L{x0 - 6 + sw * 1.4},0 Z" fill="#2f241e"/>')

    def leg_hind(x0, col, sw):
        return (f'<path d="M{x0 - 12},-80 C{x0 - 18},-58 {x0 - 14 + sw},-44 {x0 - 4 + sw},-34 L{x0 - 4 + sw * 1.4},-8 '
                f'L{x0 + 5 + sw * 1.4},-8 L{x0 + 5 + sw},-36 C{x0 + 4 + sw},-48 {x0 + 8},-62 {x0 + 12},-78 Z" fill="{col}"/>'
                f'<path d="M{x0 - 6 + sw * 1.4},-9 L{x0 + 7 + sw * 1.4},-9 L{x0 + 9 + sw * 1.4},0 L{x0 - 6 + sw * 1.4},0 Z" fill="#2f241e"/>')

    # far legs (shaded) first
    g.append(leg_hind(-38, D, -a))
    g.append(leg_front(52, D, a))
    # tail
    g.append(f'<path d="M-80,-92 C-92,-80 -94,-62 -90,-46" stroke="{D}" stroke-width="5" fill="none" stroke-linecap="round"/>'
             f'<path d="M-92,-56 C-100,-44 -96,-30 -88,-26 C-84,-36 -84,-46 -88,-56 Z" fill="#3a2e27"/>')
    # body, neck and head in one outline
    g.append(f'<path d="M-72,-98 C-40,-110 20,-108 50,-102 C62,-106 78,-132 92,-150 L106,-160 C116,-156 130,-134 138,-120 '
             f'C143,-112 140,-102 131,-101 C123,-102 113,-110 104,-116 C96,-112 86,-96 76,-82 C68,-70 58,-60 46,-56 '
             f'L-46,-56 C-62,-58 -76,-66 -80,-78 C-84,-88 -80,-95 -72,-98 Z" fill="{C}"/>')
    # belly and under-neck shade, back highlight
    g.append(f'<path d="M-46,-56 L46,-56 C58,-60 68,-70 76,-82 C70,-74 58,-68 44,-66 L-40,-66 C-56,-66 -70,-70 -80,-78 C-76,-66 -62,-58 -46,-56 Z" fill="{D}"/>')
    g.append(f'<path d="M-68,-98 C-40,-108 20,-106 48,-100" stroke="{L}" stroke-width="4" fill="none" stroke-linecap="round" opacity="0.8"/>')
    # the hindquarter and shoulder muscles, softly
    g.append(f'<path d="M-40,-96 C-58,-92 -66,-80 -60,-64" stroke="{D}" stroke-width="2" fill="none" opacity="0.5"/>'
             f'<path d="M50,-98 C40,-86 38,-74 44,-60" stroke="{D}" stroke-width="2" fill="none" opacity="0.5"/>')
    # muzzle, nostril, eye, ears, mane
    g.append(f'<path d="M126,-118 C134,-114 140,-108 138,-104 C134,-100 126,-100 120,-104 C118,-110 120,-116 126,-118 Z" fill="{M}"/>'
             '<circle cx="133" cy="-109" r="1.8" fill="#2f241e"/>'
             '<path d="M110,-140 C113,-143 118,-143 120,-140" stroke="#1f1814" stroke-width="2.4" fill="none" stroke-linecap="round"/>')
    g.append(f'<path d="M100,-156 C92,-178 90,-196 96,-202 C104,-192 108,-174 108,-158 Z" fill="{D}"/>'
             f'<path d="M106,-160 C104,-182 108,-198 116,-202 C118,-188 116,-172 112,-158 Z" fill="{C}"/>'
             f'<path d="M109,-162 C108,-178 111,-190 115,-196" stroke="{M}" stroke-width="2" fill="none" opacity="0.6"/>')
    g.append(f'<path d="M50,-104 C66,-112 80,-134 94,-152 L100,-148 C86,-130 72,-110 56,-100 Z" fill="#3a2e27"/>')
    g.append('<path d="M52,-106 C62,-116 76,-134 88,-152 L96,-156 C92,-146 84,-134 76,-122 C70,-114 62,-108 56,-102 Z" fill="#3a2e27"/>')
    # harness: collar, bridle, girth strap
    g.append('<path d="M60,-104 C72,-112 84,-90 76,-74 C72,-70 66,-72 64,-78 C68,-88 66,-98 60,-104 Z" fill="#6b3f26"/>'
             '<path d="M60,-104 C72,-112 84,-90 76,-74" stroke="#c99a52" stroke-width="2" fill="none"/>'
             '<path d="M104,-150 L132,-116 M108,-126 L126,-112" stroke="#4a2c1c" stroke-width="3" fill="none"/>'
             '<path d="M10,-104 L8,-56" stroke="#4a2c1c" stroke-width="6"/><circle cx="9" cy="-80" r="3" fill="#c99a52"/>')
    # near legs (lit)
    g.append(leg_hind(-66, C, a))
    g.append(leg_front(38, C, -a))
    g.append('</g>')
    return "".join(g)


def cart(x, y, s=1.0, face=1, wheel=0.0):
    """A two-wheeled Roman cart (plaustrum) with solid cross-barred wheels, loaded and roped."""
    W1, W2, W3 = "#8a5c3a", "#6e4529", "#a8744c"
    g = [f'<g transform="translate({x},{y}) scale({s * face},{s})">',
         '<ellipse cx="0" cy="0" rx="100" ry="7" fill="#2a1d18" opacity="0.22"/>']
    # shafts reaching forward to the mule's collar
    g.append(f'<path d="M60,-66 C120,-72 180,-84 232,-92" stroke="{W2}" stroke-width="7" stroke-linecap="round" fill="none"/>'
             f'<path d="M60,-66 C120,-72 180,-84 232,-92" stroke="{W3}" stroke-width="2" stroke-linecap="round" fill="none" opacity="0.7"/>')
    # load: sacks, rolled rug, amphora, rope
    g.append('<path d="M-70,-92 C-74,-120 -44,-130 -30,-112 C-24,-104 -26,-92 -30,-90 Z" fill="#cdb48c"/>'
             '<path d="M-44,-126 C-30,-122 -24,-108 -30,-90 L-40,-90 C-36,-104 -38,-116 -44,-126 Z" fill="#b29a72"/>'
             '<path d="M-36,-92 C-40,-126 -6,-138 10,-118 C16,-108 14,-96 10,-92 Z" fill="#d9c39b"/>'
             '<path d="M-4,-132 C8,-128 16,-114 10,-92 L0,-92 C4,-108 2,-122 -4,-132 Z" fill="#bea67e"/>'
             '<rect x="8" y="-112" width="62" height="20" rx="10" fill="#a8553f"/><rect x="8" y="-104" width="62" height="4" fill="#d9c9a8"/>'
             '<ellipse cx="70" cy="-102" rx="6" ry="10" fill="#7d3a2a"/>'
             '<path d="M30,-112 C26,-126 30,-140 38,-144 C46,-140 50,-126 46,-112 Z" fill="#c0724a"/>'
             '<path d="M42,-142 C48,-136 50,-124 46,-112 L40,-112 C44,-124 44,-134 42,-142 Z" fill="#9c5634"/>'
             '<rect x="34" y="-152" width="8" height="10" fill="#a85f3d"/>'
             '<path d="M-66,-104 C-30,-116 20,-116 66,-102" stroke="#4a3426" stroke-width="2.5" fill="none"/>'
             '<path d="M-20,-120 L-24,-90 M28,-118 L30,-92" stroke="#4a3426" stroke-width="2.5"/>')
    # the box: planked sides with posts and a rail
    g.append(f'<path d="M-78,-92 L72,-92 L66,-56 L-72,-56 Z" fill="{W1}"/>')
    for k in range(4):
        g.append(f'<line x1="-76" y1="{-84 + k * 9}" x2="70" y2="{-84 + k * 9}" stroke="{W2}" stroke-width="1.6"/>')
    for px in (-70, -20, 30, 64):
        g.append(f'<rect x="{px - 3}" y="-96" width="7" height="42" fill="{W2}"/>')
    g.append(f'<rect x="-80" y="-98" width="154" height="7" rx="2" fill="{W3}"/>')
    g.append(f'<rect x="-74" y="-58" width="144" height="6" fill="{W2}"/>')
    # solid wheel with cross bars and an iron tyre
    g.append('<circle cx="-6" cy="-30" r="31" fill="#3e2a1e"/><circle cx="-6" cy="-30" r="27" fill="#8a5c3a"/>'
             f'<g transform="rotate({wheel:.1f} -6 -30)"><path d="M-33,-30 L21,-30 M-6,-57 L-6,-3" stroke="#6e4529" stroke-width="7"/>'
             '<circle cx="-19" cy="-43" r="2.4" fill="#4a2e1c"/><circle cx="7" cy="-17" r="2.4" fill="#4a2e1c"/></g>'
             '<path d="M-24,-48 C-14,-54 2,-54 12,-48" stroke="#a8744c" stroke-width="2" fill="none" opacity="0.8"/>'
             '<circle cx="-6" cy="-30" r="8" fill="#5a3a26"/><circle cx="-6" cy="-30" r="3" fill="#2a1d18"/>')
    g.append('</g>')
    return "".join(g)


def dog(x, y, s=1.0, face=1, phase=0.0):
    """A lean, dark Roman dog with a red collar, running."""
    C, D, L = "#3b3533", "#27221f", "#5a514c"
    g = [f'<g transform="translate({x},{y}) scale({s * face},{s})">',
         '<ellipse cx="0" cy="0" rx="40" ry="4" fill="#2a1d18" opacity="0.22"/>']
    e = 0.6 + 0.4 * phase

    def leg(pts, col, w):
        d = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        return (f'<path d="{d}" stroke="{col}" stroke-width="{w}" fill="none" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<ellipse cx="{pts[-1][0] + 2:.1f}" cy="{pts[-1][1]:.1f}" rx="5" ry="3" fill="{col}"/>')
    front_far = [(30, -36), (38 + 4 * e, -22), (46 + 6 * e, -12), (52 + 8 * e, -5)]
    hind_far = [(-22, -34), (-36 - 6 * e, -26), (-48 - 10 * e, -14), (-58 - 14 * e, -6)]
    g.append(leg(front_far, D, 6) + leg(hind_far, D, 7))
    # tail up and curved
    g.append(f'<path d="M-30,-40 C-42,-46 -48,-58 -44,-68" stroke="{C}" stroke-width="5" fill="none" stroke-linecap="round"/>')
    # body: deep chest, tucked waist; head with pointed snout and pricked ears
    g.append(f'<path d="M-32,-42 C-20,-48 6,-46 20,-44 C28,-46 34,-52 40,-58 L46,-62 C52,-62 58,-58 64,-54 L70,-52 '
             f'C70,-48 66,-46 60,-46 C54,-46 50,-44 46,-40 C40,-32 34,-24 26,-22 C14,-26 0,-30 -14,-28 C-24,-28 -32,-32 -32,-42 Z" fill="{C}"/>')
    g.append(f'<path d="M46,-62 L44,-76 L52,-64 Z M52,-62 L54,-76 L58,-62 Z" fill="{D}"/>')
    g.append(f'<path d="M-28,-44 C-10,-48 10,-46 22,-44" stroke="{L}" stroke-width="2.5" fill="none" stroke-linecap="round"/>')
    g.append('<circle cx="54" cy="-56" r="1.8" fill="#e8d8b8"/><circle cx="69" cy="-51" r="1.8" fill="#111"/>')
    g.append('<path d="M38,-56 C42,-50 44,-44 44,-40" stroke="#b33a2a" stroke-width="4" fill="none"/><circle cx="44" cy="-40" r="2" fill="#d9b24a"/>')
    # near legs
    front = [(22, -34), (28 + 3 * e, -20), (36 + 6 * e, -10), (42 + 8 * e, -2)]
    hind = [(-26, -32), (-40 - 4 * e, -22), (-50 - 8 * e, -10), (-60 - 10 * e, -2)]
    g.append(leg(front, C, 6) + leg(hind, C, 8))
    g.append('</g>')
    return "".join(g)


def near_shaft(x, y, s=1.0, face=1):
    """The cart's near shaft, drawn over the mule so it reads as running along its side to the collar."""
    return (f'<g transform="translate({x},{y}) scale({s * face},{s})">'
            '<path d="M60,-66 C120,-70 180,-80 232,-90" stroke="#6e4529" stroke-width="7" stroke-linecap="round" fill="none"/>'
            '<path d="M60,-67 C120,-71 180,-81 232,-91" stroke="#a8744c" stroke-width="2" stroke-linecap="round" fill="none"/></g>')
