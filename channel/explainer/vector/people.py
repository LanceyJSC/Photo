"""Flat-vector Romans for the Pompeii scenes, drawn by hand in code.

person(...) returns an SVG group. Local units: feet at y=0, top of head at about y=-200; x grows the way the
person faces. Light comes from the left of the screen, so the far side of each shape gets a shade tone.
"""


def _shade(hexc, f):
    c = [int(hexc[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{max(0, min(255, int(v * f))):02x}" for v in c)


SKINS = ["#e8b896", "#d9a07a", "#c48760", "#a8704e", "#f0c8a8"]
HAIRS = ["#2b1f1a", "#4a3022", "#6b4a2e", "#1e1816", "#8a6a4a", "#b9b2a8"]


def person(x, y, *, s=1.0, face=1, kind="man", cloth="#3f6e8c", cloak=None, skin="#e2ad85", hair="#2b1f1a",
           phase=0.0, carry=None, pillow=False, hood=False, child=False):
    """phase -1..1 swings the stride. kind: man (knee tunic) or woman (long stola + palla)."""
    k = 0.62 if child else 1.0
    g = []
    p = phase
    sk_d = _shade(skin, 0.82)
    cl_d = _shade(cloth, 0.78)
    cl_l = _shade(cloth, 1.12)
    hip_y = -96
    # stride: front foot forward, back foot back; knees bend a little
    fx, bx = 22 * p, -22 * p

    def leg(fx_, col, w=7):
        kx = fx_ * 0.45 + (4 if fx_ > 0 else -2)
        return (f'<path d="M{-w / 2 + fx_ * 0.1:.1f},{hip_y} Q{kx - w / 2:.1f},-48 {fx_ - 3:.1f},-6 L{fx_ + 4:.1f},-6 '
                f'Q{kx + w / 2:.1f},-48 {w / 2 + fx_ * 0.1:.1f},{hip_y} Z" fill="{col}"/>'
                f'<path d="M{fx_ - 5:.1f},-7 L{fx_ + 9:.1f},-7 Q{fx_ + 12:.1f},-2 {fx_ + 9:.1f},0 L{fx_ - 5:.1f},0 Z" fill="#4a3226"/>')

    g.append(f'<g transform="translate({x},{y}) scale({s * k * face},{s * k})">')
    g.append('<ellipse cx="0" cy="0" rx="26" ry="5" fill="#2a1d18" opacity="0.22"/>')
    # back leg, back arm first (darker), then body, then front leg/arm
    g.append(leg(bx, sk_d))
    if kind == "man":
        g.append(leg(fx, skin))
    # back arm
    ba = -p
    g.append(f'<path d="M-4,-158 Q{-8 + ba * 14:.1f},-130 {-4 + ba * 22:.1f},-104" stroke="{sk_d}" stroke-width="7" fill="none" stroke-linecap="round"/>')
    if kind == "man":
        # knee-length tunic, belted, bloused over the belt, slightly flared hem
        g.append(f'<path d="M-17,-162 C-20,-140 -19,-128 -16,-118 C-22,-100 -24,-84 -22,-70 L22,-70 C24,-84 22,-100 16,-118 '
                 f'C19,-128 20,-140 17,-162 C8,-168 -8,-168 -17,-162 Z" fill="{cloth}"/>')
        g.append(f'<path d="M5,-166 C14,-164 18,-160 17,-162 C20,-140 19,-128 16,-118 C22,-100 24,-84 22,-70 L8,-70 C10,-90 10,-104 6,-118 Z" fill="{cl_d}"/>')
        g.append(f'<path d="M-10,-112 C-12,-96 -12,-84 -14,-72 M0,-112 C1,-96 0,-84 1,-72 M9,-110 C12,-96 14,-84 15,-72" stroke="{cl_d}" stroke-width="1.6" fill="none" opacity="0.8"/>')
        g.append(f'<path d="M-17,-121 Q0,-116 17,-121 L17,-115 Q0,-110 -17,-115 Z" fill="#5b3b28"/>')
        g.append(f'<path d="M-16,-160 Q-4,-150 -10,-130" stroke="{cl_l}" stroke-width="2" fill="none" opacity="0.6"/>')
    else:
        # long stola to the ankles, gathered at the waist, hem swaying with the stride
        hem = 6 * p
        g.append(f'<path d="M-15,-162 C-19,-138 -17,-124 -15,-116 C-22,-80 -26,-40 -24,-4 Q0,{2 + hem:.1f} 24,-4 '
                 f'C26,-40 22,-80 15,-116 C17,-124 19,-138 15,-162 C6,-168 -6,-168 -15,-162 Z" fill="{cloth}"/>')
        g.append(f'<path d="M4,-166 C14,-164 16,-160 15,-162 C19,-138 17,-124 15,-116 C22,-80 26,-40 24,-4 L10,-2 C12,-40 12,-80 6,-116 Z" fill="{cl_d}"/>')
        for xx in (-12, -4, 4, 12):
            g.append(f'<path d="M{xx * 0.4:.1f},-112 C{xx * 0.8:.1f},-80 {xx * 1.1:.1f},-40 {xx * 1.2:.1f},-6" stroke="{cl_d}" stroke-width="1.5" fill="none" opacity="0.7"/>')
        g.append(f'<path d="M-15,-119 Q0,-114 15,-119" stroke="{_shade(cloth, 0.6)}" stroke-width="3" fill="none"/>')
        g.append(f'<path d="M{fx - 5:.1f},-6 L{fx + 9:.1f},-6 Q{fx + 12:.1f},-1 {fx + 9:.1f},1 L{fx - 5:.1f},1 Z" fill="#4a3226"/>')
    # cloak / palla draped across from the far shoulder
    if cloak:
        ck_d = _shade(cloak, 0.8)
        if kind == "man":
            g.append(f'<path d="M-18,-164 C-6,-170 12,-168 20,-160 C24,-140 26,-118 22,-92 C14,-100 6,-118 2,-134 C-6,-144 -14,-150 -18,-164 Z" fill="{cloak}"/>')
            g.append(f'<path d="M10,-164 C18,-160 22,-150 24,-136 C26,-118 24,-104 22,-92 C18,-104 14,-124 10,-140 Z" fill="{ck_d}"/>')
        else:
            g.append(f'<path d="M-17,-166 C-8,-176 12,-174 20,-160 C26,-130 24,-100 20,-80 C10,-96 2,-120 -4,-136 C-10,-146 -16,-152 -17,-166 Z" fill="{cloak}"/>')
            g.append(f'<path d="M12,-166 C20,-156 24,-140 24,-120 C24,-104 22,-90 20,-80 C16,-100 14,-122 12,-140 Z" fill="{ck_d}"/>')
    # neck and head in profile: skull, nose, chin, ear; hair over the back of the head
    g.append(f'<path d="M-5,-172 L5,-172 L6,-162 L-6,-162 Z" fill="{sk_d}"/>')
    g.append(f'<path d="M-12,-188 C-12,-202 -2,-208 6,-206 C14,-204 16,-196 15,-190 L19,-184 L15,-182 '
             f'C16,-178 14,-174 10,-172 C4,-170 -2,-170 -6,-172 C-12,-176 -13,-182 -12,-188 Z" fill="{skin}"/>')
    g.append(f'<path d="M-6,-172 C-12,-176 -13,-182 -12,-188 C-8,-184 -6,-178 -2,-172 Z" fill="{sk_d}"/>')
    if hood:
        pc = cloak or cloth
        g.append(f'<path d="M-16,-186 C-18,-206 0,-216 12,-208 C18,-204 18,-198 16,-196 C8,-202 -4,-200 -8,-188 C-10,-178 -12,-172 -18,-166 C-20,-174 -18,-180 -16,-186 Z" fill="{pc}"/>')
    elif kind == "man":
        g.append(f'<path d="M-13,-190 C-14,-204 -2,-212 8,-208 C14,-206 16,-202 15,-198 C8,-200 2,-198 0,-194 C-2,-188 -4,-184 -8,-180 C-12,-182 -13,-186 -13,-190 Z" fill="{hair}"/>')
    else:
        g.append(f'<path d="M-13,-190 C-14,-206 0,-212 10,-207 C16,-204 16,-198 14,-198 C6,-202 0,-199 -2,-192 C-4,-186 -6,-182 -10,-178 C-13,-182 -14,-186 -13,-190 Z" fill="{hair}"/>')
        g.append(f'<circle cx="-14" cy="-190" r="6" fill="{hair}"/>')                      # bun
    g.append(f'<circle cx="-2" cy="-188" r="2.4" fill="{sk_d}"/>')                            # ear
    if pillow:          # Pliny: they tied pillows on their heads against the falling stones
        g.append('<path d="M-20,-206 C-18,-218 18,-220 22,-208 C24,-200 18,-198 0,-198 C-16,-198 -22,-200 -20,-206 Z" fill="#e9dcc4"/>'
                 '<path d="M4,-218 C14,-216 22,-212 22,-208 C24,-200 18,-198 6,-198 Z" fill="#cdbfa6"/>'
                 '<path d="M-14,-200 C-16,-190 -12,-184 -10,-180 M14,-200 C14,-192 12,-186 12,-182" stroke="#8a6a4a" stroke-width="1.6" fill="none"/>')
    # front arm (lit), hand
    fa = p
    if carry == "jar":          # both arms round an amphora held against the chest
        g.append('<path d="M10,-156 Q24,-140 22,-122" stroke="%s" stroke-width="7" fill="none" stroke-linecap="round"/>' % skin)
        g.append('<path d="M14,-152 C8,-150 6,-138 8,-120 C10,-104 18,-96 26,-96 C34,-96 40,-104 40,-120 C40,-138 36,-150 30,-152 Z" fill="#c0724a"/>'
                 '<path d="M30,-152 C36,-150 40,-138 40,-120 C40,-104 34,-96 28,-96 C34,-110 34,-136 30,-152 Z" fill="#9c5634"/>'
                 '<rect x="18" y="-162" width="10" height="11" rx="2" fill="#a85f3d"/>'
                 '<path d="M12,-128 Q20,-118 30,-124" stroke="%s" stroke-width="7" fill="none" stroke-linecap="round"/>' % skin)
    elif carry == "bundle":     # a bundle slung over the shoulder
        # a bundle on the back, held by a strap across the chest
        g.insert(2, '<path d="M-40,-150 C-46,-170 -30,-182 -14,-176 C-4,-172 -2,-150 -8,-132 C-14,-118 -36,-122 -40,-150 Z" fill="#a8845a"/>'
                    '<path d="M-14,-176 C-4,-172 -2,-150 -8,-132 C-12,-140 -12,-160 -14,-176 Z" fill="#86663f"/>'
                    '<path d="M-36,-160 C-30,-150 -24,-146 -16,-146" stroke="#86663f" stroke-width="2" fill="none"/>')
        g.append('<path d="M-12,-162 L14,-124" stroke="#5a3d2a" stroke-width="3.5"/>')
        g.append(f'<path d="M6,-158 Q{8 + fa * 14:.1f},-130 {4 + fa * 24:.1f},-104" stroke="{skin}" stroke-width="7" fill="none" stroke-linecap="round"/>'
                 f'<circle cx="{4 + fa * 24:.1f}" cy="-102" r="4.2" fill="{skin}"/>')
    elif carry == "child":      # holding a child's hand (the child is drawn separately)
        g.append(f'<path d="M6,-158 Q{10 + fa * 6:.1f},-130 {14 + fa * 6:.1f},-110" stroke="{skin}" stroke-width="7" fill="none" stroke-linecap="round"/>')
    else:
        g.append(f'<path d="M6,-158 Q{8 + fa * 14:.1f},-130 {4 + fa * 24:.1f},-104" stroke="{skin}" stroke-width="7" fill="none" stroke-linecap="round"/>'
                 f'<circle cx="{4 + fa * 24:.1f}" cy="-102" r="4.2" fill="{skin}"/>')
    g.append('</g>')
    return "".join(g)
