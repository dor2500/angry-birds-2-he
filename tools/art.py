"""art.py : draws the cartoon characters (all original vector art) into art/<name>.png.

One 1024x1024 sheet per character, cut into parts so the game can animate them.
Head space is 560x560: x=280 is the middle, y=540 the ground, 480 px the body width.
    python art.py [name ...]      also writes art/preview.png
"""
import os, sys, io
from PIL import Image

ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art')
OUT = '#2e1a14'
# part -> (sheet x, sheet y, w, h, head-space centre x, centre y) ; eyes/brow are the left one, mirrored for the right
EX, EY = 92, 318
PARTS = {
    'head': (0, 0, 560, 560, 280, 280),
    'eye_open': (566, 0, 146, 136, 280 - EX, EY), 'eye_1': (716, 0, 146, 136, 280 - EX, EY), 'eye_2': (866, 0, 146, 136, 280 - EX, EY),
    'eye_3': (566, 140, 146, 136, 280 - EX, EY), 'eye_closed': (716, 140, 146, 136, 280 - EX, EY),
    'pupil': (870, 144, 60, 60, 280 - EX + 8, EY + 4), 'brow': (566, 284, 170, 90, 280 - EX, EY - 70),
    'nose': (746, 284, 180, 150, 280, 372), 'over': (566, 440, 450, 134, 280, EY),
}
MOUTHS = ['smile', 'smirk', 'grin', 'laugh', 'angry', 'sad', 'scared', 'wide', 'oh', 'small_oh', 'lip', 'shout']
for i, m in enumerate(MOUTHS):
    PARTS['m_' + m] = (4 + (i % 4) * 255, 584 + (i // 4) * 146, 250, 142, 280, 446)


def shade(c, f):
    r, g, b = (int(c[i:i + 2], 16) for i in (1, 3, 5))
    t = 255 if f > 0 else 0; f = abs(f)
    return '#%02x%02x%02x' % tuple(round(v + (t - v) * f) for v in (r, g, b))


def P(d, fill='none', st=OUT, w=9, extra=''):
    if st == OUT and w >= 7: w = round(w * 1.45, 1)      # pigs are tiny on screen: keep the outline readable
    return f'<path d="{d}" fill="{fill}" stroke="{st}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {extra}/>'


def suit(c, shirt, tie, vneck=False):
    s = P('M96 540 C104 494 160 476 214 468 L346 468 C400 476 456 494 464 540 Z', c)
    s += P('M214 466 L280 540 L346 466 Z', shirt, w=7)
    if tie: s += P('M262 500 L298 500 L306 540 L254 540 Z', tie, w=6)
    s += P('M212 464 L172 500 L238 540', shade(c, .12), w=7) + P('M348 464 L388 500 L322 540', shade(c, .12), w=7)
    return s


FACES = {   # jaw outlines, ears are separate
    'jowl': 'M92 286 C88 176 170 118 280 118 C390 118 472 176 468 286 C470 330 486 366 478 414 C468 482 384 512 280 512 C176 512 92 482 82 414 C74 366 90 330 92 286 Z',
    'square': 'M96 280 C92 170 172 118 280 118 C388 118 468 170 464 280 C464 340 466 390 446 438 C424 488 350 512 280 512 C210 512 136 488 114 438 C94 390 96 340 96 280 Z',
    'round': 'M78 312 C78 190 168 116 280 116 C392 116 482 190 482 312 C482 440 396 512 280 512 C164 512 78 440 78 312 Z',
    'long': 'M108 270 C104 160 180 104 280 104 C380 104 456 160 452 270 C452 350 450 402 424 450 C400 494 340 514 280 514 C220 514 160 494 136 450 C110 402 108 350 108 270 Z',
}


def head(c):
    sk, f = c['skin'], FACES[c['face']]
    dk = shade(sk, -.16)
    s = c.get('back', '') + suit(*c['suit'])
    for m in ('', 'transform="translate(560 0) scale(-1 1)"'):
        s += f'<g {m}>' + P('M100 292 C58 262 34 296 42 338 C48 376 76 396 104 380 Z', sk) + P('M88 312 C66 306 58 326 66 348 C70 358 80 362 88 358', 'none', shade(sk, -.4), 6) + '</g>'
    s += f'<clipPath id="f"><path d="{f}"/></clipPath>' + P(f, sk)
    s += '<g clip-path="url(#f)">'
    s += f'<path d="M500 60 L500 540 L60 540 C330 520 430 400 440 230 C444 170 420 120 380 90 Z" fill="{dk}" opacity=".55"/>'
    s += f'<ellipse cx="190" cy="180" rx="70" ry="34" transform="rotate(-24 190 180)" fill="#fff" opacity=".22"/>'
    s += f'<ellipse cx="136" cy="404" rx="44" ry="30" fill="{c.get("blush", "#e0604a")}" opacity=".30"/><ellipse cx="424" cy="404" rx="44" ry="30" fill="{c.get("blush", "#e0604a")}" opacity=".30"/>'
    s += c.get('in', '') + '</g>' + c.get('front', '') + P(f, 'none')
    return s + c.get('top', '')


def eye(c, k):
    sk, x, y = c['skin'], 73, 68
    e = f'<circle cx="{x}" cy="{y}" r="50"'
    lid = shade(sk, -.10); s = ''
    bag = c.get('bags', 0)
    if bag: s += P(f'M{x-46} {y+40} Q{x} {y+74} {x+46} {y+38}', shade(sk, -.12), shade(sk, -.42), 5)
    if k == 'closed':
        return s + e + f' fill="{lid}" stroke="{OUT}" stroke-width="10"/>' + P(f'M{x-49} {y+8} Q{x} {y+38} {x+49} {y+8}', 'none', w=8)
    s += e + ' fill="#fff"/>'
    s += f'<clipPath id="e"><circle cx="{x}" cy="{y}" r="50"/></clipPath>'
    cut = {'open': -30, '1': -16, '2': 2, '3': 22}[k] + c.get('lid', 0)
    s += f'<g clip-path="url(#e)">' + P(f'M0 -20 L150 -20 L150 {y+cut+4} Q{x} {y+cut-14} 0 {y+cut} Z', lid, w=7) + '</g>'
    return s + e + f' fill="none" stroke="{OUT}" stroke-width="10"/>'


def mouth(c, k):
    if c.get('beard') and k in ('smile', 'smirk', 'lip', 'sad'):
        d = {'smile': 'M66 52 Q125 70 184 52 Q125 120 66 52 Z', 'smirk': 'M70 70 Q140 70 184 46 Q150 112 70 70 Z', 'lip': 'M70 74 Q125 46 180 74 Q125 100 70 74 Z', 'sad': 'M66 94 Q125 24 184 94 Q125 70 66 94 Z'}[k]
        return P(d, c['lip'], w=8)
    x, y = 125, 66; lip = c.get('lip', '#a84a3c'); s = ''
    IN, TEE, TON = '#5a1414', '#fffdf2', '#e2675a'
    def op(d, teeth='', tongue=''):
        return f'<clipPath id="m"><path d="{d}"/></clipPath>' + P(d, IN, w=0) + f'<g clip-path="url(#m)">{tongue}{teeth}</g>' + P(d, 'none', w=8)
    def T(d): return P(d, TEE, w=4)
    def tg(cx, cy, rx, ry): return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{TON}"/>'
    if k == 'smile': return P('M66 56 Q125 104 184 56', w=9) + P('M54 60 Q62 48 72 52 M196 60 Q188 48 178 52', w=7) + P('M104 100 Q125 110 146 100', 'none', lip, 6)
    if k == 'smirk': return P('M74 74 Q140 88 180 50', w=9) + P('M174 40 Q190 44 190 60', w=7) + P('M108 100 Q128 106 148 96', 'none', lip, 6)
    if k == 'lip': return P('M72 74 Q125 62 178 74', w=9) + P('M100 96 Q125 104 150 96', 'none', lip, 6)
    if k == 'grin': return op('M52 40 Q125 64 198 40 Q190 110 125 112 Q60 110 52 40 Z', T('M40 20 H210 V120 H40 Z') + P('M50 78 Q125 94 200 78 M88 30 V120 M125 30 V120 M162 30 V120', 'none', '#a89a84', 4))
    if k == 'laugh': return op('M46 32 Q125 58 204 32 Q200 132 125 134 Q50 132 46 32 Z', T('M40 0 H210 V60 Q125 80 40 60 Z'), tg(125, 128, 50, 28))
    if k == 'angry': return op('M54 98 Q62 40 125 38 Q188 40 196 98 Q125 74 54 98 Z', T('M40 20 H210 V110 H40 Z') + P('M50 74 Q125 50 200 74 M90 30 V110 M125 30 V110 M160 30 V110', 'none', '#a89a84', 4))
    if k == 'sad': return P('M68 92 Q125 40 182 92', w=9) + P('M100 104 Q125 94 150 104', 'none', lip, 6)
    if k == 'scared': return op('M44 62 Q64 34 86 46 Q106 32 126 44 Q146 32 166 46 Q188 34 206 62 Q202 100 180 98 Q160 112 140 100 Q124 112 106 100 Q86 112 68 98 Q46 100 44 62 Z', T('M30 20 H220 V120 H30 Z') + P('M40 72 H210 M84 30 V110 M125 30 V110 M166 30 V110', 'none', '#a89a84', 4))
    if k == 'wide': return op('M40 86 Q40 26 125 26 Q210 26 210 86 Q206 124 125 112 Q44 124 40 86 Z', T('M30 0 H220 V48 Q125 60 30 48 Z'), tg(125, 112, 54, 20))
    if k == 'oh': return op('M125 18 C168 18 174 50 172 78 C170 112 154 130 125 130 C96 130 80 112 78 78 C76 50 82 18 125 18 Z', T('M70 0 H180 V36 Q125 48 70 36 Z'), tg(125, 126, 34, 22))
    if k == 'small_oh': return op('M125 40 C150 40 154 58 152 74 C150 94 140 102 125 102 C110 102 100 94 98 74 C96 58 100 40 125 40 Z', '', tg(125, 102, 20, 12))
    if k == 'shout': return op('M58 30 Q125 6 192 30 Q216 70 188 128 Q125 144 62 128 Q34 70 58 30 Z', T('M40 0 H210 V40 Q125 52 40 40 Z') + T('M80 124 Q125 112 170 124 V150 H80 Z'), tg(125, 112, 46, 22))


def nose(c):
    sk = c['skin']; w = c.get('nose', 1)
    d = f'M{90-14*w} 18 C{90-20*w} 56 {90-58*w} 72 {90-54*w} 102 C{90-50*w} 124 {90-26*w} 118 90 124 C{90+26*w} 118 {90+50*w} 124 {90+54*w} 102 C{90+58*w} 72 {90+20*w} 56 {90+14*w} 18'
    s = P(d, shade(sk, c.get('nosetint', -.05)), 'none', 0) + P(f'M{90-22*w} 60 C{90-44*w} 72 {90-60*w} 80 {90-54*w} 104 C{90-48*w} 124 {90-26*w} 116 90 124 C{90+26*w} 116 {90+48*w} 124 {90+54*w} 104 C{90+60*w} 80 {90+44*w} 72 {90+22*w} 60', w=8)
    s += f'<ellipse cx="{90-22*w}" cy="106" rx="10" ry="6" fill="{OUT}"/><ellipse cx="{90+22*w}" cy="106" rx="10" ry="6" fill="{OUT}"/>'
    return s + f'<ellipse cx="{90-14*w}" cy="78" rx="13" ry="8" fill="#fff" opacity=".45"/>'


def pupil(c):
    return f'<circle cx="30" cy="30" r="24" fill="{c["iris"]}" stroke="{OUT}" stroke-width="4"/><circle cx="30" cy="30" r="12" fill="#120a08"/><circle cx="38" cy="21" r="7" fill="#fff"/>'


def brow(c):
    b = c['brow']; t = c.get('browt', 1)
    return P(f'M20 {58} C48 {40-14*t} 104 {34-12*t} 150 {46} C146 {58+6*t} 128 {58+4*t} 108 {54+6*t} C78 {50+8*t} 48 {58+6*t} 20 58 Z', b, w=6)


def wr(sk, *ds):   # wrinkles
    return P(' '.join(ds), 'none', shade(sk, -.36), 6)


def chars():
    C = {}
    sk = '#eeb68c'; w = '#e3e6ea'
    C['bibi'] = dict(face='jowl', skin=sk, suit=('#1d2a4d', '#ffffff', '#2f6fd0'), iris='#6b5a3a', brow='#b9bcc2', browt=1.1, bags=1, lid=6, nose=1.08,
        top=P('M104 200 C112 130 180 110 280 110 C380 110 448 130 460 200 L440 220 C420 160 380 150 300 156 C220 160 150 150 120 220 Z', '#c3c8cf', w=0) + P('M92 300 C70 250 72 196 104 158 C120 176 128 214 122 262 C116 280 104 290 92 300 Z', '#c3c8cf') + P('M468 300 C490 250 488 196 456 158 C440 176 432 214 438 262 C444 280 456 290 468 300 Z', '#c3c8cf')
        + P('M108 190 C92 120 150 66 250 58 C362 48 470 96 464 196 C452 168 430 152 400 148 C330 140 250 176 176 158 C150 154 124 166 108 190 Z', w)
        + P('M136 146 C190 92 300 76 400 108 M210 158 C270 120 350 108 432 140', 'none', '#a9afb8', 6),
        **{'in': wr(sk, 'M178 214 Q280 196 382 214', 'M200 236 Q280 222 360 236', 'M166 402 Q142 436 152 474', 'M394 402 Q418 436 408 474')})
    sk = '#dd9f74'
    C['lapid'] = dict(face='square', skin=sk, suit=('#26282e', '#15161a', None), iris='#4c3a28', brow='#3c3a3c', browt=1.25, nose=.98, lid=2,
        top=P('M96 304 C78 250 78 200 96 160 L130 180 C132 220 126 268 114 296 Z', '#8c9098') + P('M464 304 C482 250 482 200 464 160 L430 180 C428 220 434 268 446 296 Z', '#8c9098')
        + P('M94 196 C70 128 104 66 176 62 C210 30 310 20 372 50 C446 56 492 122 466 196 C450 170 428 160 404 166 C350 128 250 132 196 168 C160 152 116 160 94 196 Z', '#b4b8bf')
        + P('M150 148 C160 104 214 74 280 84 M226 144 C250 100 330 78 396 104 M330 136 C364 112 412 116 440 146', 'none', '#82868f', 6),
        **{'in': wr(sk, 'M190 224 Q280 208 370 224', 'M172 400 Q150 430 160 462', 'M388 400 Q410 430 400 462', 'M268 492 Q280 484 292 492')})
    sk = '#f0bd98'
    beard = '#4a3426'
    knit = ''.join(P(f'M{150+i*0} {150-i*20} Q280 {118-i*24} {410-i*0} {150-i*20}', 'none', '#c9cdd6', 5) for i in range(3))
    C['bengvir'] = dict(face='round', skin=sk, suit=('#2a3140', '#ffffff', None), iris='#4a3424', brow='#4a3426', browt=.8, nose=1.0,
        front=f'<g clip-path="url(#f)">' + P('M70 330 C96 344 104 380 128 398 C176 392 220 398 280 398 C340 398 384 392 432 398 C456 380 464 344 490 330 L490 530 L70 530 Z', beard, w=7)
        + P('M130 440 Q150 470 146 500 M190 470 Q206 490 204 510 M370 470 Q354 490 356 510 M430 440 Q410 470 414 500', 'none', '#6e523e', 6) + '</g>',
        top=P('M82 318 C64 250 84 176 134 146 C146 178 132 214 122 240 C116 270 106 300 82 318 Z', beard) + P('M478 318 C496 250 476 176 426 146 C414 178 428 214 438 240 C444 270 454 300 478 318 Z', beard)
        + P('M112 176 C120 84 196 44 280 44 C364 44 440 84 448 176 C400 146 340 136 280 136 C220 136 160 146 112 176 Z', '#fbfbfd') + f'<g opacity=".9">{knit}</g>',
        over='glasses', lip='#d07a68', beard=1)
    sk = '#f2c4a2'
    C['gantz'] = dict(face='long', skin=sk, suit=('#2c4a7a', '#ffffff', '#7fb4e6'), iris='#3f9be0', brow='#8b8580', browt=.8, nose=1.04, lid=4,
        top=P('M108 300 C88 240 90 186 116 150 L142 178 C142 220 134 268 122 292 Z', '#a7a39f') + P('M452 300 C472 240 470 186 444 150 L418 178 C418 220 426 268 438 292 Z', '#a7a39f')
        + P('M110 190 C96 104 176 54 280 54 C384 54 464 104 450 190 C438 160 420 148 396 146 C372 124 330 132 300 126 C250 118 200 128 170 146 C142 148 122 160 110 190 Z', '#bdb9b4')
        + P('M160 120 l14 -26 M206 104 l12 -26 M256 98 l8 -26 M306 98 l4 -26 M354 106 l-2 -26 M398 122 l-6 -26', 'none', '#8f8b87', 6),
        **{'in': wr(sk, 'M196 210 Q280 194 364 210', 'M206 232 Q280 220 354 232', 'M174 396 Q152 432 166 468', 'M386 396 Q408 432 394 468')})
    sk = '#e9ae88'
    C['liberman'] = dict(face='jowl', skin=sk, suit=('#33363d', '#ffffff', '#b3262e'), beard=1, lip='#c9705f', iris='#5c7488', brow='#6e6a68', browt=1.5, bags=1, lid=10, nose=1.16, nosetint=-.10,
        front='<g clip-path="url(#f)">' + P('M70 372 C110 392 128 424 166 414 C200 394 240 392 280 398 C320 392 360 394 394 414 C432 424 450 392 490 372 L490 530 L70 530 Z', '#c9c7c4', w=7)
        + P('M118 440 Q136 470 134 492 M176 456 Q190 482 190 506 M384 456 Q370 482 370 506 M442 440 Q424 470 426 492', 'none', '#98948f', 6) + '</g>',
        top=P('M92 306 C68 254 74 200 112 166 C134 186 132 226 122 262 C116 284 106 296 92 306 Z', '#b5b2af') + P('M468 306 C492 254 486 200 448 166 C426 186 428 226 438 262 C444 284 454 296 468 306 Z', '#b5b2af')
        + P('M118 172 C140 104 210 80 280 82 C350 80 420 104 442 172 C404 134 344 122 280 124 C216 122 156 134 118 172 Z', '#c9c7c4') + P('M180 122 Q230 100 290 104 M320 112 Q366 112 402 136', 'none', '#98948f', 6),
        **{'in': wr(sk, 'M180 216 Q280 194 380 216', 'M206 240 Q280 224 354 240', 'M268 262 V286', 'M292 262 V286')})
    sk = '#efb78f'; beard = '#6b442a'
    C['smotrich'] = dict(face='round', skin=sk, suit=('#3a4152', '#ffffff', None), iris='#5a3d22', brow='#5a3822', browt=1.05, nose=1.02,
        front='<g clip-path="url(#f)">' + P('M70 300 C92 330 96 376 136 392 C180 380 222 392 280 390 C338 392 380 380 424 392 C464 376 468 330 490 300 L490 530 L70 530 Z', beard, w=7)
        + P('M110 400 Q132 440 126 480 M168 440 Q186 474 184 504 M230 484 Q236 500 236 512 M330 484 Q324 500 324 512 M392 440 Q374 474 376 504 M450 400 Q428 440 434 480', 'none', '#91623f', 6) + '</g>',
        top=P('M82 306 C62 240 82 170 140 134 C156 168 138 204 126 232 C118 262 106 290 82 306 Z', beard) + P('M478 306 C498 240 478 170 420 134 C404 168 422 204 434 232 C442 262 454 290 478 306 Z', beard)
        + P('M122 176 C132 104 206 78 280 78 C354 78 428 104 438 176 C392 140 338 130 280 130 C222 130 168 140 122 176 Z', beard)
        + P('M176 112 C190 62 236 44 286 44 C340 44 380 66 392 114 C340 92 230 90 176 112 Z', '#2f4f8f') + P('M190 98 Q284 66 380 100', 'none', '#e7c14a', 7), lip='#d07a68', beard=1)
    return C


def part(c, k):
    if k == 'head': return head(c)
    if k == 'pupil': return pupil(c)
    if k == 'brow': return brow(c)
    if k == 'nose': return nose(c)
    if k.startswith('eye_'): return eye(c, k[4:])
    if k.startswith('m_'): return mouth(c, k[2:])
    if k == 'over':
        if c.get('over') != 'glasses': return ''
        a, b = 225 - EX, 225 + EX
        g = ''.join(f'<rect x="{x-68}" y="10" width="136" height="112" rx="42" fill="#bfe4ff" fill-opacity=".08" stroke="#1c1c22" stroke-width="13"/>' for x in (a, b))
        return g + P(f'M{a+68} 56 Q225 40 {b-68} 56', w=13, st='#1c1c22')


def render(svgs):
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch(channel='chrome'); pg = b.new_page(viewport={'width': 1024, 'height': 1024})
        for s in svgs:
            pg.set_content(f'<body style="margin:0;background:transparent">{s}</body>')
            out.append(Image.open(io.BytesIO(pg.screenshot(omit_background=True))).convert('RGBA'))
        b.close()
    return out


def sheet(c):
    s = ''
    for k, (x, y, w, h, *_) in PARTS.items():
        body = part(c, k)
        for i in 'fem': body = body.replace(f'id="{i}"', f'id="{i}{k}"').replace(f'url(#{i})', f'url(#{i}{k})')
        s += f'<svg x="{x}" y="{y}" width="{w}" height="{h}" viewBox="0 0 {w} {h}" overflow="hidden">{body}</svg>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="0 0 1024 1024" style="display:block">{s}</svg>'


def compose(im, mouth='smile', eyes='open'):
    """put one character together, 560x560 (used for the preview and the 2D portraits)"""
    o = Image.new('RGBA', (560, 560))
    def put(k, flip=False):
        x, y, w, h, cx, cy = PARTS[k]; p = im.crop((x, y, x + w, y + h))
        if flip: p = p.transpose(Image.FLIP_LEFT_RIGHT); cx = 560 - cx
        t = Image.new('RGBA', o.size); t.paste(p, (cx - w // 2, cy - h // 2)); o.alpha_composite(t)
    put('head')
    for f in (0, 1): put('eye_' + eyes, f); eyes != 'closed' and put('pupil', f)
    put('over')
    for f in (0, 1): put('brow', f)
    put('m_' + mouth); put('nose')
    return o


if __name__ == '__main__':
    C = chars(); os.makedirs(ART, exist_ok=True); names = sys.argv[1:] or list(C)
    for n, im in zip(names, render([sheet(C[n]) for n in names])): im.save(f'{ART}/{n}.png')
    P_ = Image.new('RGB', (560 * 3, 1120), (120, 190, 235)); ms = ['smirk', 'smile', 'angry', 'laugh', 'grin', 'shout']
    for i, n in enumerate(C):
        if os.path.exists(f'{ART}/{n}.png'):
            q = compose(Image.open(f'{ART}/{n}.png'), ms[i % 6]); P_.paste(q, (i % 3 * 560, i // 3 * 560), q)
    P_.save(f'{ART}/preview.png')
