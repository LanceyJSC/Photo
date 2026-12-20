"""East End people of 1888 in the flat vector style (feet at y=0, facing +x). Built on figures.figure."""
from __future__ import annotations

from .figures import figure

SKIN = ["#e8b48e", "#d9a07a", "#f0c4a2", "#c98e68", "#e2ad85"]
HAIR = ["#3a2a20", "#5a3a26", "#2a1c16", "#7a5a3a", "#4a3428", "#8a6a4a"]

WOMEN = [dict(gown="#4a3a44", shirt="#8a6a6a", shawl="#7a4a3a", hat="bonnet", hat_col="#2a2228"),
         dict(gown="#3a4250", shirt="#c8b8a0", shawl="#5a6a5a", bun=True),
         dict(gown="#5a4636", shirt="#a89078", shawl="#3e3a4a", hat="bonnet", hat_col="#4a3a30"),
         dict(gown="#2e2e3a", shirt="#7a5a5a", shawl="#8a6a4a", bun=True, tool="basket"),
         dict(gown="#4e3a2e", shirt="#b0a088", shawl="#6a3a3a", hat="bonnet", hat_col="#1e1a1e")]

MEN = [dict(legs="#3a3632", shirt="#d8d0c0", coat="#4a4038", coat_len=-90, hat="flatcap", hat_col="#3a3530"),
       dict(legs="#2e2c30", shirt="#c8c0b0", coat="#2e3440", coat_len=-90, hat="bowler", hat_col="#1e1c1e"),
       dict(legs="#4a4038", shirt="#e0d8c8", coat="#5a4a3a", coat_len=-90, hat="flatcap", hat_col="#5a5048"),
       dict(legs="#26242a", shirt="#e8e2d6", coat="#1e1c22", coat_len=-70, hat="tophat", hat_col="#141216"),
       dict(legs="#3e3a36", shirt="#b8ae9c", coat="#46423e", coat_len=-90, hat="bowler", hat_col="#2a2622")]


def woman(x, y, s=1.0, face=1, phase=0.0, k=0, **kw):
    look = dict(WOMEN[k % len(WOMEN)], skin=SKIN[k % 5], hair=HAIR[(k + 2) % 6])
    look.update(kw)
    return figure(x, y, s=s, face=face, phase=phase, **look)


def man(x, y, s=1.0, face=1, phase=0.0, k=0, **kw):
    look = dict(MEN[k % len(MEN)], skin=SKIN[(k + 1) % 5], hair=HAIR[k % 6])
    look.update(kw)
    return figure(x, y, s=s, face=face, phase=phase, **look)


def constable(x, y, s=1.0, face=1, phase=0.0, lantern=True, k=0):
    return figure(x, y, s=s, face=face, phase=phase, legs="#1a2030", shirt="#1e2638", coat="#1e2638", coat_len=-70,
                  hat="helmet", hat_col="#141a26", belt="#141414", tool="lantern" if lantern else None,
                  skin=SKIN[(k + 3) % 5], hair=HAIR[(k + 1) % 6])


def lineup(d, t):
    """Dev: everyone side by side."""
    d.rect(0, 0, 1920, 1080, "#c8c0b4")
    xs = 120
    for k in range(5):
        d.add(woman(xs, 900, 2.0, 1, 0.6 * (k % 2 * 2 - 1), k)); xs += 150
    for k in range(5):
        d.add(man(xs, 900, 2.0, -1, 0.5 * (k % 2 * 2 - 1), k)); xs += 150
    d.add(constable(xs, 900, 2.0, -1, 0.3))
