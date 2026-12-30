#!/usr/bin/env python3
"""Render the self-contained profile showcase. No network or live metrics."""
import argparse
import base64
import datetime
import hashlib
import html
import importlib.util
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Scene lengths in seconds: identity, Burmalstu, HWMonitor, TorrentPlayer, DynamicIsland, GDF AI, Activity.
SCENE_LENGTHS = (6, 8, 5, 5, 12.8, 7, 6)
SCENE_STARTS = tuple(sum(SCENE_LENGTHS[:i]) for i in range(len(SCENE_LENGTHS)))
CYCLE = sum(SCENE_LENGTHS)
# DynamicIsland: three equal slots. Per slot: expand, wait, reveal, hold, fade, contract, rest.
EXPAND, WAIT, REVEAL, ISLAND_HOLD, FADE_OUT, CONTRACT, REST = 1.0, .1, .3, 1.3, .3, 1.0, .1
ISLAND_SLOT = round(EXPAND + WAIT + REVEAL + ISLAND_HOLD + FADE_OUT + CONTRACT + REST, 6)
ISLAND_INDEX = 4
ACTIVITY_INDEX = len(SCENE_LENGTHS) - 1
assert ISLAND_SLOT * 3 + .5 <= SCENE_LENGTHS[ISLAND_INDEX]


def pct(seconds):
    """Seconds on the shared cycle clock as a CSS keyframe percentage."""
    return f'{seconds / CYCLE * 100:.6f}%'


def timing_css():
    n = len(SCENE_LENGTHS)
    island_start = SCENE_STARTS[ISLAND_INDEX]
    d0 = SCENE_LENGTHS[0]
    c = f'{CYCLE:g}s'
    fade = .7
    css = f'.scene{{opacity:0;animation:scene-0 {c} ease-in-out infinite}}.s0{{opacity:1}}'
    css += ''.join(f'.s{i}{{animation-name:scene-{i};animation-delay:{SCENE_STARTS[i]:g}s}}' for i in range(1, n)) + '\n'
    for i, d in enumerate(SCENE_LENGTHS):
        css += f'@keyframes scene-{i}{{0%{{opacity:0;transform:translateY(4px)}}{pct(fade)},{pct(d - fade)}{{opacity:1;transform:translateY(0)}}{pct(d)},100%{{opacity:0;transform:translateY(-4px)}}}}\n'
    css += f'.chapter-progress{{stroke-dasharray:1;animation:chapter-0 {c} linear infinite}}'
    css += ''.join(f'.p{i}{{animation-name:chapter-{i}}}' for i in range(1, n)) + '\n'
    for i, d in enumerate(SCENE_LENGTHS):
        css += f'@keyframes chapter-{i}{{0%{{stroke-dashoffset:1}}{pct(d)},100%{{stroke-dashoffset:0}}}}\n'
    # Activity scene: bars grow in as the scene appears.
    a_start = SCENE_STARTS[ACTIVITY_INDEX]
    css += f'.act-bar{{transform-box:fill-box;transform-origin:50% 100%;animation:act-grow {c} cubic-bezier(.2,.7,.2,1) both infinite}}\n'
    css += f'@keyframes act-grow{{0%{{opacity:0;transform:scaleY(.02)}}{pct(.3)}{{opacity:1}}{pct(1.9)},100%{{opacity:1;transform:scaleY(1)}}}}\n'
    css += f'.act-peak{{animation:act-peak {c} ease both infinite;animation-delay:{a_start:g}s}}\n'
    css += f'@keyframes act-peak{{0%,{pct(3.7)}{{opacity:0}}{pct(4.3)},100%{{opacity:1}}}}\n'
    # Identity entrance sequences share the cycle clock, so they replay on every loop.
    end, off = d0 - .14, d0
    css += f'/* All entrance sequences share the {c} cycle clock. */\n'
    css += f'.intro-kicker,.intro-subtitle,.intro-fact{{animation:intro-reveal {c} ease both infinite}}\n.intro-subtitle{{animation-delay:.3s}}\n'
    css += f'@keyframes intro-reveal{{0%,{pct(.8)}{{opacity:0;transform:translateY(10px)}}{pct(2.0)},{pct(d0 - .28)}{{opacity:1;transform:translateY(0)}}{pct(off)},100%{{opacity:0;transform:translateY(-3px)}}}}\n'
    css += f'.name-mask{{animation:name-type {c} cubic-bezier(.22,.61,.36,1) infinite}}\n'
    css += f'@keyframes name-type{{0%,{pct(.4)}{{width:0;opacity:0;transform:translateY(6px)}}{pct(3.1)},{pct(end)}{{width:230px;opacity:1;transform:translateY(0)}}{pct(off)},100%{{width:0;opacity:0}}}}\n'
    css += f'.intro-trace,.intro-rule,.intro-wire{{stroke-dasharray:1;animation:trace {c} ease both infinite}}\n'
    css += f'@keyframes trace{{0%,{pct(.4)}{{stroke-dashoffset:1}}{pct(3.1)},{pct(end)}{{stroke-dashoffset:0}}{pct(off)},100%{{stroke-dashoffset:1}}}}\n'
    css += f'.intro-laptop{{animation:laptop-assemble {c} cubic-bezier(.2,.7,.2,1) both infinite;animation-delay:.14s;transform-box:fill-box;transform-origin:center}}\n'
    css += f'@keyframes laptop-assemble{{0%,{pct(.8)}{{opacity:0;transform:translateY(22px) scale(.94)}}{pct(2.4)},{pct(end)}{{opacity:1;transform:translateY(0) scale(1)}}{pct(off)},100%{{opacity:0;transform:translateY(0) scale(1)}}}}\n'
    css += f'.intro-app{{animation:app-arrive {c} cubic-bezier(.16,.9,.25,1) both infinite;transform-box:fill-box;transform-origin:center}}\n'
    css += f'@keyframes app-arrive{{0%,{pct(.8)}{{opacity:0;transform:translateY(10px) scale(.94)}}{pct(3.1)},{pct(end)}{{opacity:1;transform:translateY(0) scale(1)}}{pct(off)},100%{{opacity:0;transform:translateY(0) scale(1)}}}}\n'
    # DynamicIsland: the notch contracts between three real feature modes.
    L, H = ISLAND_SLOT, ISLAND_HOLD
    expand, contract_at, compact = EXPAND, EXPAND + WAIT + REVEAL + H + FADE_OUT, L - REST
    shell = f'0%,{pct(compact)},{pct(L)},{pct(L + compact)},{pct(2 * L)},{pct(2 * L + compact)},100%{{transform:scale(var(--compact-x),.25)}}'
    for k, scale in enumerate(('1,1', '.86,1', '.9,.65')):
        shell += f'{pct(k * L + expand)},{pct(k * L + contract_at)}{{transform:scale({scale})}}'
    css += f'.island-shell{{transform-box:fill-box;transform-origin:50% 0;animation:notch-morph {c} cubic-bezier(.4,0,.15,1) {island_start}s both infinite}}\n'
    css += f'@keyframes notch-morph{{{shell}}}\n'
    css += f'.music-mode,.timer-mode,.alert-mode{{opacity:0;animation:feature-mode {c} ease both infinite}}\n'
    css += f'.music-mode{{animation-delay:{island_start}s}}.timer-mode{{animation-delay:{island_start + L:g}s}}.alert-mode{{animation-delay:{island_start + 2 * L:g}s}}\n'
    css += f'@keyframes feature-mode{{0%,{pct(EXPAND + WAIT)}{{opacity:0;transform:translateY(3px)}}{pct(EXPAND + WAIT + REVEAL)},{pct(EXPAND + WAIT + REVEAL + H)}{{opacity:1;transform:translateY(0)}}{pct(EXPAND + WAIT + REVEAL + H + FADE_OUT)},100%{{opacity:0;transform:translateY(-2px)}}}}\n'
    return css


def text(x, y, value, size=14, cls='', extra=''):
    return f'<text x="{x}" y="{y}" font-size="{size}" class="{cls}" {extra}>{html.escape(str(value))}</text>'


_CW = None


def contribution_module():
    """The contribution generator owns the calendar data model; reuse its helpers."""
    global _CW
    if _CW is None:
        spec = importlib.util.spec_from_file_location('contribution_world', ROOT / 'scripts/contribution_world.py')
        _CW = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_CW)
    return _CW


def load_calendar(path=None):
    return json.loads(Path(path or ROOT / 'assets/contribution-world/calendar.json').read_text(encoding='utf-8'))


def image_uri(appdir, name):
    raw = (appdir / name).read_bytes()
    if not raw.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('Expected a PNG app icon: ' + name)
    return 'data:image/png;base64,' + base64.b64encode(raw).decode('ascii')


def render(theme, mobile=False, appdir=None, calendar=None):
    appdir = appdir or ROOT / 'assets/apps'
    cw = contribution_module()
    calendar = calendar if calendar is not None else load_calendar()
    days = cw.validate(calendar)
    weeks = cw.weekly(calendar)
    info = cw.stats(days)
    icons = {name: image_uri(appdir, name + '.png') for name in ('dynamic-island', 'hwmonitor', 'clipshot')}
    w, h = (420, 620) if mobile else (900, 500)
    dark = theme == 'dark'
    bg, panel, fg, muted, line, accent, green = (
        ('#0d1017', '#141924', '#e8eaf2', '#9aa4b8', '#30384b', '#a69bf7', '#86c7ae') if dark else
        ('#f4f5fa', '#e9edf5', '#202638', '#59677b', '#bfc9dc', '#6756b3', '#26715a'))
    def rect(x,y,width,height,rx=8,cls='panel',extra=''):
        return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{rx}" class="{cls}" {extra}/>'
    def icon(name,x,y,size):
        return f'<image href="{icons[name]}" x="{x}" y="{y}" width="{size}" height="{size}"/>'
    def path(d,cls='line',extra=''):
        return f'<path d="{d}" class="{cls}" fill="none" {extra}/>'
    def heading(index, name, lines):
        b=text(28 if mobile else 44,74,str(index).zfill(2)+' / '+name,24 if mobile else 27,'strong')
        for i,value in enumerate(lines):b+=text(28 if mobile else 44,104+i*23,value,14 if mobile else 16,'muted')
        return b
    def frame(index,body,footer):
        bar=''
        count=len(SCENE_LENGTHS)
        for j in range(count):
            x=28+j*(w-56)/count
            d=f'M{x:.1f} {h-37}h{(w-56)/count-4:.1f}'
            bar+=f'<path d="{d}" stroke="{line}" stroke-width="2"/>'
            if j==index:
                bar+=f'<path class="chapter-progress p{index}" d="{d}" pathLength="1" stroke="{accent}" stroke-width="2" style="animation-delay:{SCENE_STARTS[index]:g}s"/>'
        return f'<g class="scene s{index}">{body}{bar}'+text(44,h-18,footer,9 if mobile else 10,'mono muted')+'</g>'

    body = rect(.5,.5,w-1,h-1,16,'background')
    body += '<rect x="18" y="52" width="'+str(w-36)+'" height="'+str(h-110)+'" fill="url(#grid)" opacity=".35"/>'
    for x,y,sx,sy in [(16,16,1,1),(w-16,16,-1,1),(16,h-16,1,-1),(w-16,h-16,-1,-1)]:
        body+=path(f'M{x} {y+18*sy}V{y}h{18*sx}',extra='stroke-width="1.2"')
    body+=text(w-28,32,'gdfaler',12,'mono muted','text-anchor="end"')

    # Identity. All copy is factual and also available as text below the image.
    x=28 if mobile else 48
    identity=text(x,79,'PROFILE / SOFTWARE ENGINEERING',10,'mono accent intro-kicker','letter-spacing="2"')
    identity+=f'<defs><clipPath id="name-mask"><rect class="name-mask" x="{x}" y="85" width="230" height="75"/></clipPath></defs>'
    identity+='<g clip-path="url(#name-mask)">'+text(x,145,'Egor',54 if mobile else 66,'strong')+'</g>'
    identity+=path(f'M{x} 168h{220 if mobile else 290}','accent-stroke intro-rule', 'stroke-width="1.5" pathLength="1"')
    identity+='<g class="intro-subtitle">'
    if mobile:
        identity+=text(x,202,'Native apps and systems.',18,'muted')+text(x,229,'Backend services and AI.',18,'muted')
        start,gap,keyx,valx=279,31,28,120
    else:
        identity+=text(x,208,'Native apps, systems and AI services.',23,'muted')
        start,gap,keyx,valx=269,32,48,157
    identity+='</g>'
    for i,(key,value) in enumerate([('study','CS @ BMSTU'),('native','Swift / AppKit / C++'),('backend','Python / .NET / PostgreSQL'),('AI','PyTorch / local models')]):
        identity+=f'<g class="intro-fact" style="animation-delay:{.67+i*.34:.2f}s">'+text(keyx,start+i*gap,key,11,'mono muted')+text(valx,start+i*gap,value,11 if mobile else 13,'mono')+'</g>'
    lx,ly,lw,lh=(112,418,196,116) if mobile else (620,162,220,157)
    identity+='<g class="intro-laptop">'
    identity+=rect(lx,ly,lw,lh,9,'outline intro-trace','pathLength="1"')
    identity+=path(f'M{lx-12} {ly+lh+8}h{lw+24}l-10 8h-{lw+4}z','line intro-trace','pathLength="1"')
    identity+=f'<defs><clipPath id="screen-glass"><rect x="{lx+2}" y="{ly+2}" width="{lw-4}" height="{lh-4}" rx="7"/></clipPath><linearGradient id="glass-base" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{fg}" stop-opacity=".09"/><stop offset=".48" stop-color="{fg}" stop-opacity=".015"/><stop offset="1" stop-color="{accent}" stop-opacity=".035"/></linearGradient><linearGradient id="glass-sheen"><stop stop-color="{fg}" stop-opacity="0"/><stop offset=".4" stop-color="{fg}" stop-opacity=".025"/><stop offset=".57" stop-color="{fg}" stop-opacity=".16"/><stop offset="1" stop-color="{fg}" stop-opacity="0"/></linearGradient></defs>'
    identity+=f'<g clip-path="url(#screen-glass)"><rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" fill="url(#glass-base)"/><path class="intro-screen-sheen" d="M{lx-lw*1.7} {ly-lh*.5}h{lw*1.45}l{lh*.65} {lh*2}h-{lw*1.45}z" fill="url(#glass-sheen)" style="--sheen-travel:{lw*3.8}px"/></g>'
    identity+=rect(lx+lw*.33,ly,lw*.34,13,5,'notch')
    identity+='</g>'
    if not mobile:
        for i in range(3):
            tx=658+i*72
            identity+=path(f'M{lx+lw/2} {ly+lh+16}v4H{tx}v5','line intro-wire','pathLength="1"')
    for i,name in enumerate(('dynamic-island','hwmonitor','clipshot')):
        identity+=f'<g class="intro-app" style="animation-delay:{.98+i*.31:.2f}s"><g class="app-float" style="animation-delay:-{i*.85:.2f}s">'+icon(name,(147.5 if mobile else 638)+i*(48 if mobile else 72),552 if mobile else 349,29 if mobile else 40)+'</g></g>'
    body+=frame(0,identity,'Egor / CS student at BMSTU')

    # Burmalstu: the explicit catalog route skips model inference. The four
    # containers shown here are the search path, omitting SSO and ingestion.
    stage = heading(1, 'Burmalstu', [
        'The university assistant searches the catalog',
        'and links each book to its library record.'
    ] if mobile else ['The university assistant finds books and links to their library records.'])
    mid = 'text-anchor="middle"'
    period = CYCLE / 14  # Two request/response passes, phase-locked to the scene.
    def catalog_delay(phase):
        return f'style="animation-delay:{SCENE_STARTS[1] + .38 + phase * period:.3f}s"'
    containers = [
        ('API Gateway', 'YARP / .NET', 'Routes requests', 'M-10 0H10M5-5L10 0 5 5M-5-9V-5M-5 5V9'),
        ('AI Call', 'FastAPI', 'Builds the reply', 'M-10-8H10V5H-3L-8 10V5H-10ZM-5-3H5M-5 1H1'),
        ('AI Context', 'ASP.NET Core', 'Finds books', 'M-11-8Q-4-10 0-6Q4-10 11-8V7Q4 5 0 9Q-4 5-11 7ZM0-6V9'),
        ('Elasticsearch', 'Search index', 'Stores metadata', 'M-9-7A9 3 0 1 0 9-7A9 3 0 1 0-9-7V7A9 3 0 0 0 9 7V-7M-9 0A9 3 0 0 0 9 0'),
    ]
    stage += f'<g style="--period:{period:.6f}s">'
    x0, y0, dx, dy, bw, bh = (46, 184, 0, 90, 328, 54) if mobile else (54, 207, 216, 0, 144, 132)
    bx, by, bwall, bhall = (28, 145, 364, 380) if mobile else (36, 146, 828, 226)
    stage += rect(bx, by, bwall, bhall, 12, '', f'fill="none" stroke="{muted}" stroke-dasharray="4 5" stroke-opacity=".6"')
    stage += text(bx+18, by+24 if mobile else by+31, 'BMSTU PORTAL', 11, 'mono muted')
    stage += text(bx+bwall-18, by+24 if mobile else by+31, 'C4 / CONTAINERS', 11, 'mono muted', 'text-anchor="end"')
    for i, (name, stack, role, glyph) in enumerate(containers):
        nx, ny = x0 + i * dx, y0 + i * dy
        stage += rect(nx, ny, bw, bh, 9, 'outline catalog-node', catalog_delay(.12*i))
        ix, iy = (nx+26, ny+27) if mobile else (nx+72, ny+26)
        stage += path(glyph, 'accent-stroke', f'transform="translate({ix} {iy})" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"')
        if mobile:
            stage += text(nx+52, ny+22, name, 15, 'strong')
            stage += text(nx+52, ny+40, stack + '  /  ' + role, 12, 'muted')
        else:
            stage += text(ix, ny+63, name, 16, 'strong', mid)
            stage += text(ix, ny+85, stack, 11, 'mono accent', mid)
            stage += text(ix, ny+111, role, 13, 'muted', mid)
        if i == 3:
            break
        verb = ('forwards', 'requests', 'queries')[i]
        if mobile:
            ax, ay = nx+26, ny+bh
            outbound, inbound = f'M{ax} {ay}v34', f'M{ax} {ay+34}v-34'
            tip = f'M{ax-4} {ay+29}l4 5 4-5'
            stage += text(ax+26, ay+22, verb + ' / HTTP', 11, 'mono muted')
        else:
            ax, ay = nx+bw, ny+bh/2
            outbound, inbound = f'M{ax} {ay}h70', f'M{ax+70} {ay}h-70'
            tip = f'M{ax+65} {ay-4}l5 4-5 4'
            stage += text(ax+36, ay-11, verb, 11, 'mono muted', mid)
            stage += text(ax+36, ay+22, 'HTTP', 10, 'mono muted', mid)
        stage += path(outbound + tip, '', f'stroke="{muted}" stroke-width="1.2"')
        for route, color, phase in ((outbound, accent, .12*i), (inbound, green, .46 + .12*(2-i))):
            stage += path(route, 'catalog-hop', f'pathLength="1" stroke="{color}" {catalog_delay(phase)}')
    for lx, color, label in ((46 if mobile else 55, accent, 'Catalog query'), (217 if mobile else 324, green, 'Search results')):
        ly = 551 if mobile else 411
        stage += path(f'M{lx} {ly-4}h17', '', f'stroke="{color}" stroke-width="3" stroke-linecap="round"')
        stage += text(lx+27, ly, label, 12 if mobile else 13, 'mono')
    stage += '</g>'
    body += frame(1, stage, 'Burmalstu / library search · selected containers')


    # HWMonitor: interfaces and capabilities only, never sample temperatures or rates.
    stage=heading(2,'HWMonitor',['A closer look at', 'Apple Silicon.'] if mobile else ['A closer look at Apple Silicon.'])
    cx,cy=(210,309) if mobile else (334,290)
    core=112 if mobile else 136
    stage+=rect(cx-core/2-9,cy-core/2-9,core+18,core+18,14,'core-halo')
    stage+='<g class="hw-core">'+rect(cx-core/2,cy-core/2,core,core,9,'outline')
    for i in range(7):
        k=(i-3)*12
        stage+=path(f'M{cx-core/2-8} {cy+k}h8M{cx+core/2} {cy+k}h8M{cx+k} {cy-core/2-8}v8M{cx+k} {cy+core/2}v8','line')
    stage+=icon('hwmonitor',cx-41,cy-41,82)+'</g>'
    boxes=[(26,220,'temperature'),(292,220,'power'),(26,366,'processes'),(292,366,'frequency')] if mobile else [(48,192,'temperature'),(486,192,'power'),(48,346,'processes'),(486,346,'frequency')]
    for i,(bx,by,label) in enumerate(boxes):
        bw=102 if mobile else 134
        stage+=rect(bx,by,bw,46,7,'outline sensor-node',f'style="animation-delay:-{i*.85:.1f}s"')+text(bx+bw/2,by+28,label,10 if mobile else 12,'mono','text-anchor="middle"')
        left=i%2==0;port=cx+(-core/2 if left else core/2);yy=cy+(-18 if i<2 else 18)
        edge=bx+bw if left else bx;mid=(port+edge)/2
        d=f'M{port} {yy}H{mid}V{by+23}H{edge}'
        stage+=path(d,'line')+path(d,'signal','stroke-width="1.8"')
        for packet in range(3):
            stage+=f'<circle class="bus-packet" r="2.6" fill="{accent if packet%2==0 else green}" style="offset-path:path(\'{d}\');animation-delay:-{i*.57+packet*1.17:.2f}s"/>'
    if mobile:
        stage+=text(28,472,'SMC / IOReport / process statistics',12,'mono')
        stage+=text(28,503,'Temperatures, power and processes.',14,'muted')
        stage+=text(28,531,'Native Swift / Apple Silicon',12,'mono muted')
    else:
        stage+=text(668,188,'UNDER THE HOOD',10,'mono muted')
        for i,label in enumerate(('SMC','IOReport','Process statistics')):stage+=text(668,234+i*40,label,14,'mono')
        stage+=text(668,377,'Native Swift',12,'mono muted')
    body+=frame(2,stage,'HWMonitor / capability diagram')

    # TorrentPlayer: visual explanation of streaming, with its actual MVP status.
    stage=heading(3,'TorrentPlayer',['Local video playback +', 'BitTorrent streaming.'] if mobile else ['Local video playback + BitTorrent streaming.'])
    px,py,step=(34,246,18) if mobile else (68,236,23)
    for row in range(4):
        for col in range(4):
            stage+=rect(px+col*step,py+row*step,step-5,step-5,2,'piece '+('filled' if (col+row)%3 else ''),extra=f'style="animation-delay:-{(row*4+col)*.25:.2f}s"')
    bx,by,bw,bh=(159,253,89,58) if mobile else (253,248,112,69)
    stage+=rect(bx,by,bw,bh,7,'outline')
    for i in range(4):stage+=rect(bx+12+i*(bw-24)/4,by+18,(bw-32)/4,22,3,'buffer-cell',f'style="animation-delay:-{i*.5:.2f}s"')
    vx,vy,vw,vh=(291,236,101,84) if mobile else (454,215,140,112)
    stage+=rect(vx,vy,vw,vh,8,'outline')
    reel_step=32 if mobile else 44
    stage+=f'<defs><clipPath id="video-window"><rect x="{vx+5}" y="{vy+5}" width="{vw-10}" height="{vh-10}" rx="4"/></clipPath></defs><g clip-path="url(#video-window)"><g class="video-reel" style="--reel-step:-{reel_step}px">'
    for i in range(7):
        rx=vx-10+i*reel_step
        stage+=rect(rx,vy+10,reel_step-7,vh-20,4,'video-cell')
    stage+='</g></g>'
    stage+=f'<path class="play-symbol" d="M{vx+vw*.42} {vy+vh*.3}v{vh*.4}l{vw*.24}-{vh*.2}z" fill="{accent}"/>'
    for ax,ay,end in [(px+step*4+3,by+bh/2,bx-10),(bx+bw+10,by+bh/2,vx-10)]:
        stage+=path(f'M{ax} {ay}H{end}m-5-4 5 4-5 4','accent-stroke','stroke-width="1.3"')
        for packet in range(2 if mobile else 3):
            stage+=f'<rect class="stream-packet" x="-3" y="-3" width="6" height="6" rx="1.5" fill="{green}" style="offset-path:path(\'M{ax} {ay}H{end}\');animation-delay:-{packet*.87:.2f}s"/>'
    for tx,label in [(px+(step*3+step-5)/2,'pieces'),(bx+bw/2,'buffer'),(vx+vw/2,'playback')]:stage+=text(tx,358 if mobile else 365,label,11,'mono muted','text-anchor="middle"')
    if mobile:
        stage+=text(28,450,'Swift / AppKit / C++',13,'mono')
        stage+=text(28,481,'libtorrent / mpv',13,'mono muted')
        stage+=text(28,530,'EARLY MVP',11,'mono accent','letter-spacing="2"')
    else:
        stage+=text(660,186,'NATIVE PLAYER',11,'mono muted')
        stage+=text(660,232,'Swift / AppKit',13,'mono')+text(660,270,'C++ / libtorrent',13,'mono')+text(660,308,'mpv playback',13,'mono')
        stage+=text(660,377,'EARLY MVP',11,'mono accent','letter-spacing="2"')
    body+=frame(3,stage,'TorrentPlayer / streaming · early MVP' if mobile else 'TorrentPlayer / streaming architecture · early MVP')

    # DynamicIsland: schematic of real functions, without fictitious media metadata.
    stage=heading(4,'DynamicIsland',['Music, timers and alerts', 'around the MacBook notch.'] if mobile else ['Music, timers and alerts around the MacBook notch.'])
    sx,sy,sw,sh=(30,192,360,211) if mobile else (52,166,536,254)
    stage+=rect(sx,sy,sw,sh,12,'outline')
    stage+=path(f'M{sx-8} {sy+sh+9}h{sw+16}l-14 8H{sx+6}z','line')
    cx=sx+sw/2;ny=sy-1;nw=210 if mobile else 254
    # The leader is drawn under the island and anchored to the real notch, so it never dangles while the island contracts.
    stage+=path(f'M{cx} {sy+23}V{sy+138}h-{90 if mobile else 140}','accent-stroke','stroke-dasharray="3 5"')
    stage+=rect(cx-45,ny,90,24,10,'notch')
    stage+=f'<g class="island-shell" style="--compact-x:{90/nw:.6f}">'+rect(cx-nw/2,ny,nw,96,25,'island')+'</g>'
    stage+='<g class="music-mode">'+text(cx-30,ny+34,'Music',15,'light strong')
    for i,height in enumerate((14,26,36,22,30,12)):
        stage+=f'<rect class="equalizer q{i%3}" x="{cx-68+i*9}" y="{ny+72-height}" width="4" height="{height}" rx="2" fill="#a69bf7"/>'
    stage+=f'<path d="M{cx+22} {ny+51}v18l14-9z" fill="#e8eaf2"/>'
    stage+=path(f'M{cx+46} {ny+52}v16m6-16v16','light-stroke','stroke-width="2"')+'</g>'
    stage+='<g class="timer-mode">'+f'<circle cx="{cx-45}" cy="{ny+47}" r="21" fill="none" stroke="#77708f" stroke-width="3"/>'
    stage+=f'<circle class="timer-ring" cx="{cx-45}" cy="{ny+47}" r="21" fill="none" stroke="#a69bf7" stroke-width="3" stroke-dasharray="84 48"/>'
    stage+=text(cx-9,ny+53,'Timer',17,'light strong')+'</g>'
    stage+='<g class="alert-mode">'
    stage+=path(f'M{cx-68} {ny+39}v-9a13 13 0 0 1 26 0v9M{cx-68} {ny+33}h5v12h-5zM{cx-47} {ny+33}h5v12h-5z','light-stroke','stroke-width="2"')
    stage+=text(cx-27,ny+40,'Headphones',14,'light strong')+'</g>'
    stage+=text(sx+20,sy+159,'a useful notch',12,'mono muted')
    if mobile:
        stage+=text(28,464,'Music controls / timers / system alerts',12,'mono')
        stage+=text(28,494,'Swift · SwiftUI',13,'muted')
        stage+=text(28,530,'DynamicIsland',12,'mono accent')
    else:
        for y,label in [(185,'IN THE APP'),(230,'Music controls'),(269,'Timers'),(308,'System alerts')]:
            stage+=text(650,y,label,11 if y==185 else 15,'mono muted' if y==185 else '')
        stage+=text(650,376,'Swift / SwiftUI',12,'mono muted')
    body+=frame(4,stage,'DynamicIsland / interface schematic')

    # A five-step prefix diagram illustrates the causal mask, not learned weights.
    stage = heading(5, 'GDF AI', [
        'A small PyTorch transformer predicts the next',
        'token using only the tokens seen so far.'
    ] if mobile else ['A PyTorch transformer predicts the next token from the tokens it has seen.'])
    period = CYCLE / 16
    stage += f'<g style="--period:{period:.6f}s">'
    sx, sy, sw, sh = (28, 157, 364, 272) if mobile else (48, 149, 548, 268)
    stage += rect(sx, sy, sw, sh, 12, 'outline')
    first, pitch, size = (105, 40, 33) if mobile else (168, 60, 49)
    step_x, out_x = (58, 351) if mobile else (99, 530)
    for hx, label in ((step_x, 'STEP'), (first + 2*pitch, 'VISIBLE TOKENS'), (out_x, 'PREDICT')):
        stage += text(hx, sy+30, label, 10 if mobile else 11, 'mono muted', 'text-anchor="middle"')
    for row in range(5):
        cy = sy + 64 + row * 43
        start = SCENE_STARTS[5] + .44 + row * period * .19
        stage += text(step_x, cy+4, f'{row+1:02}', 12, 'mono muted', 'text-anchor="middle"')
        for col in range(5):
            cx = first + col*pitch
            if col > row:
                stage += f'<circle cx="{cx}" cy="{cy}" r="2" fill="{muted}" opacity=".48"/>'
                continue
            at = start + period * .017 * col
            stage += rect(cx-size/2, cy-15, size, 30, 6, 'token-cell',
                          f'fill="{accent}" stroke="{accent}" style="animation-delay:{at:.3f}s"')
            stage += text(cx, cy+5, f't{col+1}', 13, 'mono', 'text-anchor="middle"')
        right = first + pitch*4 + size/2 + 9
        dest = out_x - size/2 - 10
        stage += path(f'M{right} {cy}H{dest}m-5-4 5 4-5 4', '', f'stroke="{muted}" stroke-width="1.4"')
        stage += rect(out_x-size/2, cy-15, size, 30, 6, 'token-cell',
                      f'fill="{green}" stroke="{green}" style="animation-delay:{start+period*.093:.3f}s"')
        stage += text(out_x, cy+5, f't{row+2}', 13, 'mono strong', f'text-anchor="middle" style="fill:{green}"')
    stage += '</g>'
    if mobile:
        stage += text(28, 469, 'DEFAULT MODEL', 11, 'mono muted')
        stage += text(28, 499, '4 decoder blocks · 4 heads per block', 15)
        stage += text(28, 529, '128-token context · KV cache', 14, 'mono muted')
    else:
        stage += text(650, 186, 'DEFAULT MODEL', 11, 'mono muted')
        for i, label in enumerate(('4 decoder blocks', '4 heads per block', '128-token context')):
            stage += text(650, 231 + 39*i, label, 15)
        stage += text(650, 376, 'PyTorch / KV cache', 12, 'mono muted')
    body += frame(5, stage, 'GDF AI / causal attention · next-token prediction')


    # Activity: real weekly totals from the saved GitHub calendar; nothing invented.
    a_start = SCENE_STARTS[ACTIVITY_INDEX]
    demo = calendar.get('source') == 'synthetic-demo'
    levels = ['#252c3c', '#6b6397', '#8175bb', '#a69bf7', '#d6cffb'] if dark else ['#dde2ed', '#b6acd9', '#9b8cc9', '#7c69b7', '#6756b3']
    stage = heading(ACTIVITY_INDEX, 'Activity', ['GitHub contributions', 'over the last year.'] if mobile else ['GitHub contributions over the last year.'])
    card = (30, 192, 360, 211) if mobile else (52, 166, 536, 254)
    x0, x1, base, maxh = (46, 374, 368, 128) if mobile else (74, 566, 378, 168)
    stage += rect(*card, 12, 'outline')
    stage += path(f'M{x0} {base + .5}H{x1}')
    count_weeks = len(weeks)
    pitch = (x1 - x0) / count_weeks
    barw = max(2.0, pitch * .62)
    peak = max(total for *_, total in weeks)
    for index, (first, last, total) in enumerate(weeks):
        bx = x0 + index * pitch + (pitch - barw) / 2
        if total:
            bh = cw.bar_height(total, peak, maxh)
            level = min(4, 1 + int(4 * (total - 1) / peak))
            stage += f'<rect class="act-bar" x="{bx:.2f}" y="{base - bh:.2f}" width="{barw:.2f}" height="{bh:.2f}" rx="1.6" fill="{levels[level]}" style="animation-delay:{a_start + index * .035:.2f}s"/>'
        else:
            stage += f'<rect x="{bx:.2f}" y="{base - 1.2:.2f}" width="{barw:.2f}" height="1.2" fill="{line}"/>'
    for index, name in cw.month_labels(weeks):
        stage += path(f'M{x0 + index * pitch + pitch / 2:.2f} {base + 4}v4') + text(f'{x0 + index * pitch:.2f}', base + 22, name, 9, 'mono muted')
    if peak:
        pi = next(i for i, (*_, t) in enumerate(weeks) if t == peak)
        px_ = min(max(x0 + pi * pitch + pitch / 2, x0 + 52), x1 - 52)
        stage += text(f'{px_:.2f}', f'{base - cw.bar_height(peak, peak, maxh) - 10:.2f}', f'peak week · {peak}', 10, 'mono accent act-peak', 'text-anchor="middle"')
    best = info['best']
    best_text = f"best day {best['contributionCount']} · {datetime.date.fromisoformat(best['date']).strftime('%b %d')}" if best else 'no activity yet'
    span = 'LAST 12 MONTHS' if info['days'] >= 360 else f"LAST {info['days']} DAYS"
    streak_text = f"streak {info['streak']} day{'s' if info['streak'] != 1 else ''} · {info['last30']} in 30 days"
    if mobile:
        stage += text(28, 464, f"{info['total']:,} contributions · {info['active']} active days", 12, 'mono')
        stage += text(28, 494, best_text, 13, 'muted')
        stage += text(28, 530, 'GitHub / ' + span.lower(), 12, 'mono accent')
    else:
        stage += text(650, 185, span, 11, 'mono muted')
        stage += text(650, 230, f"{info['total']:,} contributions", 15) + text(650, 269, f"{info['active']} active days", 15) + text(650, 308, best_text, 15)
        stage += text(650, 376, streak_text, 11, 'mono muted')
    body += frame(ACTIVITY_INDEX, stage, 'Activity / ' + ('synthetic demo, not real activity' if demo else f"{days[0]['date']} — {days[-1]['date']} · GitHub"))

    css = f':root{{--fg:{fg};--muted:{muted};--line:{line};--accent:{accent};--panel:{panel};--bg:{bg}}}' + '''
text{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif;fill:var(--fg)}
.mono{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}.strong{font-weight:650}
.muted{fill:var(--muted)}.accent{fill:var(--accent)}.background{fill:var(--bg)}.panel{fill:var(--panel)}
.outline{fill:var(--panel);stroke:var(--line);stroke-width:1.2}.line{stroke:var(--line)}.accent-stroke{stroke:var(--accent)}
.light{fill:#e8eaf2}.light-stroke{stroke:#e8eaf2}.notch,.island{fill:#07090f}.island{stroke:#665b9d;stroke-width:1.3}
__TIMING__
.intro-screen-sheen{animation:screen-sheen 7s cubic-bezier(.4,0,.2,1) infinite}
@keyframes screen-sheen{0%,12%{transform:translateX(0);opacity:0}25%{opacity:1}85%{transform:translateX(var(--sheen-travel));opacity:.3}100%{transform:translateX(var(--sheen-travel));opacity:0}}
.app-float{animation:app-float 5s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:center}
@keyframes app-float{to{transform:translateY(1.5px)}}
.equalizer{transform-box:fill-box;transform-origin:bottom;animation:eq .9s ease-in-out infinite alternate}.q1{animation-delay:-.2s}.q2{animation-delay:-.4s}
@keyframes eq{to{transform:scaleY(.2)}}.timer-ring{transform-box:fill-box;transform-origin:center;animation:turn 3.6s linear infinite}@keyframes turn{to{transform:rotate(360deg)}}
/* Packets follow the real connection paths in the schematic; no telemetry values are displayed. */
.signal{stroke:var(--accent);stroke-dasharray:10 130;animation:signal 3.5s linear infinite;opacity:.55}@keyframes signal{to{stroke-dashoffset:140}}
.bus-packet{offset-distance:100%;offset-rotate:0deg;animation:bus-packet 3.5s linear infinite}
@keyframes bus-packet{0%{offset-distance:100%;opacity:0}8%,92%{opacity:1}100%{offset-distance:0%;opacity:0}}
.core-halo{fill:none;stroke:var(--accent);stroke-width:1;transform-box:fill-box;transform-origin:center;animation:core-halo 3.5s ease-out infinite}
@keyframes core-halo{0%{opacity:.4;transform:scale(.92)}100%{opacity:0;transform:scale(1.16)}}
.sensor-node{animation:sensor-poll 3.5s ease infinite}@keyframes sensor-poll{0%,100%{stroke:var(--line)}45%{stroke:var(--accent)}}
.piece{fill:var(--panel);stroke:var(--line);stroke-width:1;animation:piece 4s ease-in-out infinite}.filled{fill:var(--accent)}
@keyframes piece{0%,100%{fill:var(--panel);opacity:.5}45%,60%{fill:var(--accent);opacity:1}}
.buffer-cell{fill:var(--accent);animation:buffer-shift 2s ease-in-out infinite}@keyframes buffer-shift{0%,100%{opacity:.2}50%{opacity:.9}}
.stream-packet{offset-distance:0%;offset-rotate:0deg;animation:stream-packet 2.6s linear infinite}
@keyframes stream-packet{0%{offset-distance:0%;opacity:0}12%,88%{opacity:1}100%{offset-distance:100%;opacity:0}}
.video-reel{animation:reel 2.6s linear infinite}@keyframes reel{to{transform:translateX(var(--reel-step))}}
.video-cell{fill:var(--accent);fill-opacity:.07;stroke:var(--accent);stroke-opacity:.16;stroke-width:1}
.play-symbol{transform-box:fill-box;transform-origin:center;animation:play-pulse 2.6s ease-in-out infinite}@keyframes play-pulse{0%,100%{opacity:.7;transform:scale(.94)}50%{opacity:1;transform:scale(1)}}
.catalog-hop{opacity:0;stroke-width:3.4;stroke-linecap:round;stroke-dasharray:.24 1.76;animation:catalog-flow var(--period) linear both infinite}
@keyframes catalog-flow{0%{stroke-dashoffset:.24;opacity:0}2%,10%{opacity:1}12%,100%{stroke-dashoffset:-1;opacity:0}}
.catalog-node{animation:catalog-focus var(--period) ease both infinite}
@keyframes catalog-focus{0%,22%,100%{stroke:var(--line)}5%,12%{stroke:var(--accent)}}
.token-cell{fill-opacity:.08;stroke-opacity:.42;animation:token-scan var(--period) ease both infinite}
@keyframes token-scan{0%,25%,100%{fill-opacity:.08;stroke-opacity:.42}6%,15%{fill-opacity:.25;stroke-opacity:1}}

@media(prefers-reduced-motion:reduce){
*{animation:none!important}.scene{opacity:0;transform:none}.s0{opacity:1}
.intro-kicker,.intro-subtitle,.intro-fact,.intro-laptop,.intro-app{opacity:1!important;transform:none!important}
.name-mask{width:230px!important;opacity:1!important;transform:none!important}.intro-trace,.intro-rule,.intro-wire,.chapter-progress{stroke-dashoffset:0!important}
.intro-screen-sheen,.bus-packet,.stream-packet,.core-halo{display:none}
}
'''.replace('__TIMING__', timing_css())
    desc=('Egor, gdfaler. CS student at BMSTU. Native apps, systems and AI services. The animation shows library search in Burmalstu, Apple silicon monitoring in HWMonitor, streaming in TorrentPlayer, controls in DynamicIsland, next-token prediction in GDF AI, and a weekly chart of GitHub contributions (' + f"{info['total']} contributions, {info['active']} active days, longest streak {info['streak']} days; " + ('synthetic demo data' if demo else 'GitHub data through ' + days[-1]['date']) + '). The diagrams illustrate project capabilities. TorrentPlayer is an early MVP. Links to each project follow the image.')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc"><title id="title">gdfaler / projects under the hood</title><desc id="desc">{html.escape(desc)}</desc><defs><pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="{line}" stroke-width=".45"/></pattern></defs><style>{css}</style>{body}</svg>'''



def badge(name, theme):
    width = 24 + len(name) * 7.2
    bg, fg, line = ('#0d1017','#a69bf7','#30384b') if theme=='dark' else ('#f4f5fa','#6756b3','#bfc9dc')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.1f}" height="28" viewBox="0 0 {width:.1f} 28" role="img" aria-labelledby="title"><title id="title">{html.escape(name)} repository</title><rect x=".5" y=".5" width="{width-1:.1f}" height="27" rx="7" fill="{bg}" stroke="{line}"/><text x="12" y="18" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="12" fill="{fg}">{html.escape(name)}</text></svg>'

def generate(out,appdir=None,calendar=None):
    files={f'showcase-{theme}{"-mobile" if mobile else ""}.svg':render(theme,mobile,appdir,calendar) for theme in ('dark','light') for mobile in (False,True)}
    for theme in ('dark','light'):
        for name in ('DynamicIsland','HWMonitor','TorrentPlayer','ClipShot'):
            files[f'link-{name.lower()}-{theme}.svg']=badge(name,theme)
    out.mkdir(parents=True,exist_ok=True)
    for name,content in files.items():
        temp=out/(name+'.tmp');temp.write_text(content,encoding='utf-8');temp.replace(out/name)


VERSION_REF = re.compile(r'(assets/[\w./-]+\.svg)\?v=[0-9a-f]{12}')


def content_version(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


def sync_readme_versions(readme=None, root=None):
    """Point every `assets/*.svg?v=` reference in the README at its file's current hash.

    GitHub caches README images by URL, so the query must change whenever the file does.
    Returns the number of references that changed.
    """
    readme, root = Path(readme or ROOT / 'README.md'), Path(root or ROOT)
    changed = 0
    def fix(match):
        nonlocal changed
        new = f'{match.group(1)}?v={content_version(root / match.group(1))}'
        changed += new != match.group(0)
        return new
    source = readme.read_text(encoding='utf-8')
    updated = VERSION_REF.sub(fix, source)
    if updated != source:
        readme.write_text(updated, encoding='utf-8')
    return changed


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir',type=Path,default=ROOT/'assets/showcase')
    p.add_argument('--calendar',type=Path,default=None,help='saved contribution calendar JSON (default: assets/contribution-world/calendar.json)')
    p.add_argument('--no-sync',action='store_true',help='do not touch README ?v= hashes (used by the publishing workflow)')
    p.add_argument('--sync-only',action='store_true',help='only refresh README ?v= hashes (e.g. after regenerating Contribution World)')
    args=p.parse_args()
    if not args.sync_only:
        generate(args.output_dir,calendar=load_calendar(args.calendar));print('Rendered showcase and project navigation SVGs.')
    if not args.no_sync:
        print(f'Updated {sync_readme_versions()} README image version(s).')
