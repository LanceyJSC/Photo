"""Non-Roman people in the same flat style as people.py (feet at y=0, head near -206, facing +x):
an 18th-century digger, a 19th-century archaeologist, and visitors of today. Drawn by hand in code."""
from __future__ import annotations

from .people import _shade


def figure(x, y, *, s=1.0, face=1, phase=0.0, skin="#e2ad85", hair="#3a2a20", legs="#3d3a48", shoes="#2a2020",
           shirt="#e8e2d6", coat=None, coat_len=-96, hat=None, hat_col="#2a2228", bag=None, tool=None, dig=0.0,
           shorts=False, skirt=None, gown=None, shawl=None, bun=False, belt=None):
    """phase -1..1 swings the stride. dig 0..1 bends to a spade. hat: tophat, tricorn, cap, sunhat, ballcap."""
    p = phase
    g = [f'<g transform="translate({x:.1f},{y:.1f}) scale({s * face:.3f},{s:.3f})">',
         '<ellipse cx="0" cy="0" rx="26" ry="5" fill="#2a1d18" opacity="0.22"/>']
    sk_d = _shade(skin, 0.82)
    lg_d = _shade(legs, 0.75)
    fx, bx = 22 * p, -22 * p
    lean = 18 * dig

    def leg(fx_, col):
        kx = fx_ * 0.45 + (4 if fx_ > 0 else -2)
        w = 9
        bare = skin if shorts else col
        out = (f'<path d="M{-w / 2 + fx_ * 0.1:.1f},-100 Q{kx - w / 2:.1f},-50 {fx_ - 4:.1f},-8 L{fx_ + 5:.1f},-8 '
               f'Q{kx + w / 2:.1f},-50 {w / 2 + fx_ * 0.1:.1f},-100 Z" fill="{bare}"/>')
        if shorts:
            out += (f'<path d="M{-w / 2 - 1 + fx_ * 0.1:.1f},-100 L{kx - w / 2 - 1:.1f},-62 L{kx + w / 2 + 1:.1f},-62 '
                    f'L{w / 2 + 1 + fx_ * 0.1:.1f},-100 Z" fill="{col}"/>')
        out += (f'<path d="M{fx_ - 6:.1f},-9 L{fx_ + 10:.1f},-9 Q{fx_ + 14:.1f},-3 {fx_ + 10:.1f},0 L{fx_ - 6:.1f},0 Z" fill="{shoes}"/>')
        return out
    if gown:                       # a Victorian floor-length skirt: the hem sways with the stride
        sw = 8 * p
        gd = _shade(gown, 0.8)
        g.append(f'<path d="M{fx - 6:.1f},-6 L{fx + 12:.1f},-6 Q{fx + 15:.1f},-1 {fx + 11:.1f},0 L{fx - 6:.1f},0 Z" fill="{shoes}"/>')
        g.append(f'<path d="M-17,-108 C-22,-80 -30,-40 {-34 + sw:.1f},-6 Q0,{-1 + abs(sw) * 0.2:.1f} {34 + sw:.1f},-6 '
                 f'C30,-40 22,-80 17,-108 Z" fill="{gown}"/>')
        g.append(f'<path d="M4,-108 C10,-80 18,-40 {24 + sw:.1f},-6 L{34 + sw:.1f},-6 C30,-40 22,-80 17,-108 Z" fill="{gd}"/>')
        g.append(f'<path d="M{-34 + sw:.1f},-6 Q0,{-1 + abs(sw) * 0.2:.1f} {34 + sw:.1f},-6" stroke="{gd}" stroke-width="3" fill="none"/>')
    else:
        g.append(leg(bx, lg_d))
        g.append(leg(fx, legs))
    if skirt:
        g.append(f'<path d="M-16,-104 C-20,-80 -22,-62 -22,-50 L22,-50 C22,-62 20,-80 16,-104 Z" fill="{skirt}"/>')
    body = f"rotate({lean:.1f} 0 -100)"
    g.append(f'<g transform="{body}">')
    if bag == "backpack":
        g.append('<path d="M-34,-170 C-36,-176 -18,-180 -12,-172 L-10,-120 C-12,-112 -30,-112 -34,-120 Z" fill="#c4562f"/>'
                 '<path d="M-34,-140 L-12,-140" stroke="#8a3a20" stroke-width="2"/>')
    # back arm
    sl = coat or shirt
    g.append(f'<path d="M-4,-158 Q{-8 - p * 14:.1f},-130 {-4 - p * 22:.1f},-106" stroke="{_shade(sl, 0.8)}" stroke-width="9" fill="none" stroke-linecap="round"/>')
    # torso: shirt, then coat over it
    g.append(f'<path d="M-16,-164 C-19,-140 -18,-120 -17,-98 L17,-98 C18,-120 19,-140 16,-164 C8,-170 -8,-170 -16,-164 Z" fill="{shirt}"/>')
    g.append(f'<path d="M6,-168 C14,-166 16,-164 16,-164 C19,-140 18,-120 17,-98 L8,-98 C10,-120 10,-140 6,-168 Z" fill="{_shade(shirt, 0.85)}"/>')
    if coat:
        cd = _shade(coat, 0.78)
        g.append(f'<path d="M-18,-166 C-21,-140 -20,-118 -20,{coat_len} L-2,{coat_len} L4,-150 L10,{coat_len} L20,{coat_len} '
                 f'C21,-118 21,-140 18,-166 C8,-172 -8,-172 -18,-166 Z" fill="{coat}"/>')
        g.append(f'<path d="M8,-168 C16,-166 18,-166 18,-166 C21,-140 21,-118 20,{coat_len} L12,{coat_len} C12,-120 12,-140 8,-168 Z" fill="{cd}"/>')
        g.append(f'<path d="M4,-162 L-2,-140" stroke="{cd}" stroke-width="2"/>')
    if belt:
        g.append(f'<rect x="-19" y="-112" width="39" height="6" fill="{belt}"/><rect x="2" y="-113" width="7" height="8" fill="#c9b27a"/>')
    if shawl:                      # a knitted shawl over the shoulders, crossed at the front
        sd = _shade(shawl, 0.8)
        g.append(f'<path d="M-20,-168 C-24,-150 -22,-132 -14,-122 L4,-136 L16,-124 C22,-134 22,-152 18,-168 C8,-174 -10,-174 -20,-168 Z" fill="{shawl}"/>')
        g.append(f'<path d="M-14,-122 L4,-136 L16,-124 L4,-128 Z" fill="{sd}"/>'
                 f'<path d="M-18,-156 L14,-156 M-18,-146 L16,-146" stroke="{sd}" stroke-width="1.5" opacity="0.6"/>')
    # head
    g.append(f'<path d="M-5,-174 L5,-174 L6,-164 L-6,-164 Z" fill="{sk_d}"/>')
    g.append(f'<path d="M-12,-190 C-12,-204 -2,-210 6,-208 C14,-206 16,-198 15,-192 L19,-186 L15,-184 '
             f'C16,-180 14,-176 10,-174 C4,-172 -2,-172 -6,-174 C-12,-178 -13,-184 -12,-190 Z" fill="{skin}"/>')
    g.append(f'<path d="M-13,-192 C-14,-206 -2,-214 8,-210 C14,-208 16,-204 15,-200 C8,-202 2,-200 0,-196 C-2,-190 -4,-186 -8,-182 C-12,-184 -13,-188 -13,-192 Z" fill="{hair}"/>')
    g.append(f'<circle cx="-2" cy="-190" r="2.4" fill="{sk_d}"/>')
    if bun:
        g.append(f'<circle cx="-14" cy="-196" r="7" fill="{hair}"/>')
    if hat == "tophat":
        g.append(f'<rect x="-14" y="-246" width="26" height="40" rx="2" fill="{hat_col}"/><rect x="-20" y="-210" width="38" height="5" rx="2" fill="{hat_col}"/>'
                 f'<rect x="-14" y="-216" width="26" height="4" fill="#5a4a40"/>')
    elif hat == "tricorn":
        g.append(f'<path d="M-24,-204 C-18,-214 -10,-222 0,-222 C10,-222 18,-214 24,-204 C14,-208 -14,-208 -24,-204 Z" fill="{hat_col}"/>'
                 f'<path d="M-12,-212 C-10,-226 10,-226 12,-212 Z" fill="{hat_col}"/>')
    elif hat == "cap":
        g.append(f'<path d="M-14,-200 C-14,-216 14,-216 16,-202 L22,-200 L-14,-198 Z" fill="{hat_col}"/>')
    elif hat == "sunhat":
        g.append(f'<ellipse cx="2" cy="-204" rx="26" ry="5" fill="{hat_col}"/><path d="M-12,-204 C-12,-220 14,-220 14,-204 Z" fill="{hat_col}"/>'
                 f'<rect x="-12" y="-208" width="26" height="4" fill="{_shade(hat_col, 0.7)}"/>')
    elif hat == "bowler":
        g.append(f'<path d="M-13,-202 C-13,-224 15,-224 15,-202 Z" fill="{hat_col}"/><ellipse cx="1" cy="-202" rx="21" ry="4" fill="{hat_col}"/>')
    elif hat == "flatcap":
        g.append(f'<path d="M-14,-200 C-16,-214 10,-218 18,-206 L26,-202 C18,-198 -6,-196 -14,-200 Z" fill="{hat_col}"/>')
    elif hat == "helmet":          # a Metropolitan Police custodian helmet
        g.append(f'<path d="M-15,-200 C-16,-222 -10,-240 2,-242 C14,-240 19,-222 18,-200 Z" fill="{hat_col}"/>'
                 f'<circle cx="2" cy="-244" r="3.5" fill="{hat_col}"/><ellipse cx="2" cy="-200" rx="20" ry="3.5" fill="{hat_col}"/>'
                 f'<path d="M8,-226 L14,-222 L12,-214 L6,-214 L4,-222 Z" fill="#c9b27a"/>')
    elif hat == "bonnet":
        hd = _shade(hat_col, 0.7)
        g.append(f'<path d="M-16,-184 C-21,-206 -8,-220 6,-219 C15,-218 20,-210 18,-200 L12,-201 C6,-204 -2,-201 -6,-194 '
                 f'C-9,-189 -11,-186 -16,-184 Z" fill="{hat_col}"/>'
                 f'<path d="M18,-200 L12,-201" stroke="{hd}" stroke-width="3" stroke-linecap="round"/>'
                 f'<path d="M-8,-188 Q-6,-178 6,-172" stroke="{hd}" stroke-width="2.5" fill="none"/>')
    elif hat == "ballcap":
        g.append(f'<path d="M-13,-200 C-13,-218 14,-218 15,-202 Z" fill="{hat_col}"/><path d="M12,-203 L30,-200 L14,-198 Z" fill="{_shade(hat_col, 0.8)}"/>')
    if bag == "backpack":
        g.append('<path d="M-10,-166 C-2,-150 4,-130 2,-112" stroke="#8a3a20" stroke-width="3" fill="none"/>')
    elif bag == "camera":
        g.append('<path d="M-12,-166 L14,-126" stroke="#2a2a2a" stroke-width="2"/><rect x="8" y="-132" width="14" height="10" rx="2" fill="#2a2a2a"/>'
                 '<circle cx="15" cy="-127" r="3" fill="#6a7a8a"/>')
    # front arm and tool
    if tool == "spade":
        g.append('<path d="M10,-150 L34,-40" stroke="#8a5c3a" stroke-width="5"/>'
                 '<path d="M28,-46 L44,-50 L46,-20 C46,-12 36,-10 32,-16 Z" fill="#8a8a90"/>')
        g.append(f'<path d="M6,-158 Q14,-140 18,-118" stroke="{sl}" stroke-width="9" fill="none" stroke-linecap="round"/>'
                 f'<circle cx="19" cy="-116" r="4.5" fill="{skin}"/>')
    elif tool == "bucket":
        g.append(f'<path d="M6,-158 Q12,-130 14,-104" stroke="{sl}" stroke-width="9" fill="none" stroke-linecap="round"/>'
                 '<path d="M2,-104 Q14,-116 26,-104" stroke="#5a5a5a" stroke-width="2" fill="none"/>'
                 '<path d="M2,-100 L26,-100 L23,-72 L5,-72 Z" fill="#8a8a8a"/><path d="M2,-100 L26,-100 L25,-94 L3,-94 Z" fill="#f2efe8"/>')
    elif tool == "lantern":
        g.append(f'<path d="M6,-158 Q16,-136 22,-120" stroke="{sl}" stroke-width="9" fill="none" stroke-linecap="round"/>'
                 '<circle cx="28" cy="-100" r="30" fill="#ffd27a" opacity="0.18"/>'
                 '<rect x="20" y="-114" width="16" height="22" rx="3" fill="#2a2420"/><rect x="23" y="-110" width="10" height="13" fill="#ffd27a"/>'
                 '<path d="M24,-114 L28,-122 L32,-114" stroke="#2a2420" stroke-width="2" fill="none"/>')
    elif tool == "pen":
        g.append(f'<path d="M6,-158 Q22,-146 30,-136" stroke="{sl}" stroke-width="9" fill="none" stroke-linecap="round"/>'
                 '<path d="M30,-136 L42,-150" stroke="#2a2020" stroke-width="2.5"/>')
    elif tool == "basket":
        g.append(f'<path d="M6,-158 Q12,-130 14,-112" stroke="{sl}" stroke-width="9" fill="none" stroke-linecap="round"/>'
                 '<path d="M4,-112 Q16,-132 28,-112" stroke="#7a5a3a" stroke-width="3" fill="none"/>'
                 '<path d="M2,-112 L30,-112 L26,-94 L6,-94 Z" fill="#a47a4a"/><path d="M4,-106 L28,-106 M5,-100 L27,-100" stroke="#7a5a3a" stroke-width="1.5"/>')
    elif tool == "notebook":
        g.append(f'<path d="M6,-158 Q20,-140 26,-128" stroke="{sl}" stroke-width="9" fill="none" stroke-linecap="round"/>'
                 '<rect x="22" y="-140" width="18" height="24" fill="#e9e0c8" transform="rotate(-12 31 -128)"/>')
    else:
        g.append(f'<path d="M6,-158 Q{8 + p * 14:.1f},-130 {4 + p * 22:.1f},-106" stroke="{sl}" stroke-width="9" fill="none" stroke-linecap="round"/>'
                 f'<circle cx="{4 + p * 22:.1f}" cy="-103" r="4.5" fill="{skin}"/>')
    g.append("</g></g>")
    return "".join(g)


def tourist(x, y, s, face, phase, k=0):
    looks = [dict(shirt="#e8553e", legs="#3a4a6a", hat="sunhat", hat_col="#e8d8b0", bag="backpack", shorts=True),
             dict(shirt="#3f8fc0", legs="#d8cdb8", hat="ballcap", hat_col="#2a3a5a", bag="camera"),
             dict(shirt="#f2e6c8", legs="#5a7a4a", skirt="#5a7a4a", hat="sunhat", hat_col="#f4f0e6"),
             dict(shirt="#6aa05a", legs="#2a2a34", bag="backpack", shorts=True, hair="#c9a06a"),
             dict(shirt="#f0c040", legs="#4a4a5a", hat="ballcap", hat_col="#c43a2a", skin="#a8704e", hair="#1a1414"),
             dict(shirt="#b06ab0", legs="#e8e2d6", skirt="#e8e2d6", bag="camera", skin="#f0c8a8", hair="#6b4a2e")]
    return figure(x, y, s=s, face=face, phase=phase, **looks[k % len(looks)])
