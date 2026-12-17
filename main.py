# Night-shift mission patch: crescent moon, helmeted operator, orbit ring, EST. 3AM.
import math, os, struct, zlib

S = 2
W = 1024 * S
buf = bytearray(W * W * 3)

def _span(y, x0, x1, col):
    if y < 0 or y >= W:
        return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

def rect(x, y, w, h, col):
    for yy in range(int(y * S), int((y + h) * S)):
        _span(yy, x * S, (x + w) * S, col)

def ell(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * S), int((cy + ry) * S) + 1):
        t = ((yy / S - cy) / ry) ** 2
        if t >= 1:
            continue
        dx = rx * math.sqrt(1 - t)
        _span(yy, (cx - dx) * S, (cx + dx) * S, col)

def ring(cx, cy, r, wdt, col):
    ro, ri = r + wdt / 2, r - wdt / 2
    for yy in range(int((cy - ro) * S), int((cy + ro) * S) + 1):
        dy = yy / S - cy
        if abs(dy) >= ro:
            continue
        dxo = math.sqrt(ro * ro - dy * dy)
        if abs(dy) < ri:
            dxi = math.sqrt(ri * ri - dy * dy)
            _span(yy, (cx - dxo) * S, (cx - dxi) * S, col)
            _span(yy, (cx + dxi) * S, (cx + dxo) * S, col)
        else:
            _span(yy, (cx - dxo) * S, (cx + dxo) * S, col)

def poly(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * S), int(max(ys) * S) + 1):
        y = yy / S
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i] * S, xs[i + 1] * S, col)

def line(x1, y1, x2, y2, wdt, col):
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1
    px, py = -dy / n * wdt / 2, dx / n * wdt / 2
    poly([(x1 + px, y1 + py), (x2 + px, y2 + py), (x2 - px, y2 - py), (x1 - px, y1 - py)], col)
    ell(x1, y1, wdt / 2, wdt / 2, col)
    ell(x2, y2, wdt / 2, wdt / 2, col)

def arc(cx, cy, r, a0, a1, wdt, col, ry=None):
    steps = max(12, int(abs(a1 - a0) * r / 6))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + r * math.cos(a), cy + (ry or r) * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], wdt, col)
        prev = p

def bez(p0, p1, p2, p3, wdt, col):
    prev = p0
    for i in range(1, 41):
        t = i / 40; u = 1 - t
        p = (u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
             u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1])
        line(prev[0], prev[1], p[0], p[1], wdt, col)
        prev = p

def heart(cx, cy, size, col, tilt=0.0, bend=0.0):
    pts = []
    for i in range(72):
        t = 2 * math.pi * i / 72
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t)
        # crooked: left lobe swells, tip bends sideways
        if x < 0:
            x *= 1.35; y *= 1.08
        else:
            x *= 0.72
        x += bend * max(0.0, -y) / 17.0
        a = math.radians(tilt)
        xr = x * math.cos(a) - (-y) * math.sin(a)
        yr = x * math.sin(a) + (-y) * math.cos(a)
        pts.append((cx + xr * size / 17.0, cy + yr * size / 17.0))
    poly(pts, col)

def star(cx, cy, r, col):
    pts = []
    for i in range(8):
        a = math.pi / 2 + i * math.pi / 4
        rr = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rr * math.cos(a), cy - rr * math.sin(a)))
    poly(pts, col)

def save(path):
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3; r1 = r0 + W * 3; o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x; i1 = r1 + 6 * x; j = o + 3 * x
            out[j] = (buf[i0] + buf[i0+3] + buf[i1] + buf[i1+3]) // 4
            out[j+1] = (buf[i0+1] + buf[i0+4] + buf[i1+1] + buf[i1+4]) // 4
            out[j+2] = (buf[i0+2] + buf[i0+5] + buf[i1+2] + buf[i1+5]) // 4
    raw = b''.join(b'\x00' + bytes(out[y*3072:(y+1)*3072]) for y in range(1024))
    def chunk(tag, data):
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    os.chmod(path, 0o644)

# --- Night-shift operator mission patch ---
NAVY=(13,27,51); INNAVY=(18,38,68); CREAM=(246,234,205); ORANGE=(242,128,44)
DORANGE=(204,96,30); TEAL=(64,178,178); WHITE=(255,252,240)

GLYPH={
 'N':["10001","11001","10101","10011","10001","10001","10001"],
 'I':["01110","00100","00100","00100","00100","00100","01110"],
 'G':["01110","10001","10000","10111","10001","10001","01111"],
 'H':["10001","10001","10001","11111","10001","10001","10001"],
 'T':["11111","00100","00100","00100","00100","00100","00100"],
 'S':["01111","10000","10000","01110","00001","00001","11110"],
 'F':["11111","10000","10000","11110","10000","10000","10000"],
 'E':["11111","10000","10000","11110","10000","10000","11111"],
 'A':["01110","10001","10001","11111","10001","10001","10001"],
 'M':["10001","11011","10101","10101","10001","10001","10001"],
 '3':["11110","00001","00001","01110","00001","00001","11110"],
 '.':["00000","00000","00000","00000","00000","01100","01100"],
 ' ':["00000"]*7,
}
def arc_text(text, radius, center_deg, span_deg, cell, col, flip=False):
    n=len(text)
    for i,ch in enumerate(text):
        if ch==' ':
            continue
        frac = i/(n-1) if n>1 else 0.5
        if flip:
            t=math.radians(center_deg+span_deg/2-span_deg*frac)
            up=(-math.sin(t),math.cos(t)); right=(-math.cos(t),-math.sin(t))
        else:
            t=math.radians(center_deg-span_deg/2+span_deg*frac)
            up=(math.sin(t),-math.cos(t)); right=(math.cos(t),math.sin(t))
        cx,cy=512+radius*math.sin(t),512-radius*math.cos(t)
        g=GLYPH[ch]
        for row in range(7):
            for cc in range(5):
                if g[row][cc]=='1':
                    lx=(cc-2)*cell; ly=(3-row)*cell
                    px,py=cx+right[0]*lx+up[0]*ly, cy+right[1]*lx+up[1]*ly
                    h=cell*0.52
                    poly([(px+right[0]*h+up[0]*h,py+right[1]*h+up[1]*h),
                          (px-right[0]*h+up[0]*h,py-right[1]*h+up[1]*h),
                          (px-right[0]*h-up[0]*h,py-right[1]*h-up[1]*h),
                          (px+right[0]*h-up[0]*h,py+right[1]*h-up[1]*h)],col)

rect(0,0,1024,1024,NAVY)
for sx,sy,sr in [(80,120,10),(940,90,12),(70,900,11),(950,920,10),(140,520,8),(900,500,8)]:
    star(sx,sy,sr,CREAM)
# patch body
ell(512,512,472,472,ORANGE)
ell(512,512,448,448,CREAM)
ell(512,512,340,340,INNAVY)
# inner scene: stars + crescent moon
for sx,sy,sr in [(300,300,16),(720,270,13),(770,420,11),(265,470,11),(640,215,10)]:
    star(sx,sy,sr,CREAM)
ell(345,345,105,105,CREAM)
ell(395,318,92,92,INNAVY)          # crescent cut
star(455,255,20,ORANGE)
# orbit ring behind operator
arc(512,600,285,195,345,13,TEAL,ry=105)
# operator profile, facing right
poly([(330,852),(695,852),(630,685),(395,685)],CREAM)
poly([(330,852),(695,852),(668,762),(357,762)],ORANGE)
rect(478,625,74,80,CREAM)                                     # neck
ell(515,490,148,158,CREAM)                                    # helmet/head
ell(562,490,114,130,TEAL)
ell(562,490,98,114,(16,52,72))
ell(600,465,20,20,ORANGE)                                     # eye
arc(585,540,42,20,140,11,TEAL,ry=30)                          # calm smile line
ell(425,505,34,44,ORANGE); ell(425,505,15,20,INNAVY)          # ear dial
line(515,338,515,268,13,CREAM); ell(515,248,24,24,ORANGE)     # antenna
arc(515,490,148,180,300,14,ORANGE,ry=158)                     # helmet stripe
ell(512,800,30,30,INNAVY); star(512,800,19,CREAM)             # chest badge
# orbit ring in front, lower arc + planet
arc(512,600,285,15,165,13,TEAL,ry=105)
ell(782,640,30,30,ORANGE); ring(782,640,46,9,CREAM)
# redraw ring band over any scene overflow, then lettering
ring(512,512,394,108,CREAM)
ring(512,512,460,24,ORANGE)
ring(512,512,340,12,ORANGE)
arc_text("NIGHT SHIFT",394,0,128,11.5,NAVY)
arc_text("EST. 3AM",394,180,74,11.5,NAVY,flip=True)
ell(118,512,17,17,ORANGE); ell(906,512,17,17,ORANGE)

star(512,95,9,CREAM)  # north star above the patch
# Final output: downsampled 1024x1024 PNG of the night-shift mission patch.
assert len(buf) == W * W * 3, "frame buffer size mismatch"
save('/output/entry.png')
