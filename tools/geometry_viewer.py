#!/usr/bin/env python3
"""Offline geometry diagnostics. Geometry, HTML and comparison PNGs stay outside Git.

Uses Python's standard library. This is an orthographic wireframe diagnostic,
not a PS1 emulator, visibility oracle, texture renderer or target benchmark.
"""
from __future__ import annotations
import argparse
import hashlib
import html
import json
import math
from pathlib import Path
import struct
import zlib

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate(data):
    if data.get('schema_version') != 1:
        raise ValueError('unsupported viewer schema')
    for key in ('polygons', 'converted_polygons'):
        polygons = data.get(key)
        if not isinstance(polygons, list) or len(polygons) > 1000000:
            raise ValueError('invalid polygon list')
        for p in polygons:
            vertices = p.get('vertices', [])
            if len(vertices) not in (3, 4):
                raise ValueError('expected triangle or quad')
            if any(len(v) != 3 or any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in v) for v in vertices):
                raise ValueError('invalid vertex')
    n = len(data['polygons'])
    ids = set()
    for cell in data.get('cells', []):
        if type(cell.get('id')) is not int or cell['id'] in ids:
            raise ValueError('invalid or duplicate cell id')
        ids.add(cell['id'])
        for key in ('resident_bytes','prefetch_bytes'):
            if type(cell.get(key)) is not int or cell[key] < 0:
                raise ValueError('invalid cell memory metadata')
        if cell['prefetch_bytes'] > cell['resident_bytes']:
            raise ValueError('prefetch must be included in total resident bytes')
        bounds = cell.get('bounds', [])
        if len(bounds) != 6 or any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in bounds):
            raise ValueError('invalid cell bounds')
        if any(bounds[i] > bounds[i+3] for i in range(3)):
            raise ValueError('inverted cell bounds')
        if any(type(i) is not int or i < 0 or i >= n for i in cell.get('visible', [])):
            raise ValueError('invalid visible polygon index')
    for camera in data.get('camera_path', []):
        position = camera.get('position', [])
        if len(position) != 3 or any(not isinstance(x,(int,float)) or not math.isfinite(x) for x in position):
            raise ValueError('invalid camera position')
        if camera.get('cell') not in ids:
            raise ValueError('camera references unknown cell')
    return data


def comparison(data):
    """Strict positional equality; deliberately includes corner attributes and order."""
    original, converted = data['polygons'], data['converted_polygons']
    keys = sorted({key for polygon in original+converted for key in polygon})
    mismatches = [i for i in range(max(len(original), len(converted)))
                  if i >= len(original) or i >= len(converted)
                  or original[i] != converted[i]]
    return {'status': 'berechnet', 'original_polygons': len(original),
            'converted_polygons': len(converted), 'mismatched_polygons': len(mismatches),
            'exact_coordinate_attribute_order_match': not mismatches,
            'comparison_fields': list(keys), 'mismatch_indices': mismatches,
            'limitation': 'Complete payload record equality includes raw corner/prefix/trailer attributes when supplied; it is not texture rasterization, lighting, draw-order, animation or gameplay equivalence.'}


def project(vertex, yaw=0.35, pitch=0.3):
    x, y, z = vertex
    a = x * math.cos(yaw) + z * math.sin(yaw)
    depth = z * math.cos(yaw) - x * math.sin(yaw)
    return a, y * math.cos(pitch) - depth * math.sin(pitch)


def projection(polygons, width, height, margin=20):
    points = [project(v) for p in polygons for v in p['vertices']]
    if not points:
        return lambda v: (width / 2, height / 2)
    lo = [min(v[i] for v in points) for i in (0, 1)]
    hi = [max(v[i] for v in points) for i in (0, 1)]
    scale = min((width-2*margin)/max(1, hi[0]-lo[0]), (height-2*margin)/max(1, hi[1]-lo[1]))
    def fit(vertex):
        x, y = project(vertex)
        return (width/2 + (x-(lo[0]+hi[0])/2)*scale,
                height/2 + (y-(lo[1]+hi[1])/2)*scale)
    return fit


# Small legible raster font keeps the PNG export dependency-free.
FONT = {
'A': ['010','101','111','101','101'], 'B':['110','101','110','101','110'],
'C':['011','100','100','100','011'], 'D':['110','101','101','101','110'],
'E':['111','100','110','100','111'], 'F':['111','100','110','100','100'],
'G':['011','100','101','101','011'], 'H':['101','101','111','101','101'],
'I':['111','010','010','010','111'], 'J':['001','001','001','101','010'],
'K':['101','101','110','101','101'], 'L':['100','100','100','100','111'],
'M':['101','111','111','101','101'], 'N':['101','111','111','111','101'],
'O':['010','101','101','101','010'], 'P':['110','101','110','100','100'],
'Q':['010','101','101','111','011'], 'R':['110','101','110','101','101'],
'S':['011','100','010','001','110'], 'T':['111','010','010','010','010'],
'U':['101','101','101','101','111'], 'V':['101','101','101','101','010'],
'W':['101','101','111','111','101'], 'X':['101','101','010','101','101'],
'Y':['101','101','010','010','010'], 'Z':['111','001','010','100','111'],
'0':['111','101','101','101','111'], '1':['010','110','010','010','111'],
'2':['110','001','010','100','111'], '3':['110','001','010','001','110'],
'4':['101','101','111','001','001'], '5':['111','100','110','001','110'],
'6':['011','100','111','101','111'], '7':['111','001','010','010','010'],
'8':['111','101','111','101','111'], '9':['111','101','111','001','110'],
':':['000','010','000','010','000'], '/':['001','001','010','100','100'],
'-':['000','000','111','000','000'], '.':['000','000','000','000','010'],
' ':['000']*5, '=':['000','111','000','111','000']}


class Raster:
    def __init__(self, width, height):
        self.width, self.height = width, height
        self.pixels = bytearray(bytes((17, 24, 39)) * width * height)

    def pixel(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            i = (int(y)*self.width+int(x))*3
            self.pixels[i:i+3] = bytes(color)

    def line(self, a, b, color, clip=None):
        x0,y0 = (round(v) for v in a); x1,y1 = (round(v) for v in b)
        # Export uses fitted bounded geometry. Limit malformed/extreme line work.
        steps = max(abs(x1-x0), abs(y1-y0), 1)
        if steps > 10000:
            return
        for i in range(steps+1):
            t = i/steps
            x,y = round(x0+(x1-x0)*t), round(y0+(y1-y0)*t)
            if clip is None or clip[0] <= x < clip[2] and clip[1] <= y < clip[3]:
                self.pixel(x,y,color)

    def text(self, x, y, text, color=(225,232,245), scale=2):
        for char in text.upper():
            for row, bits in enumerate(FONT.get(char, FONT[' '])):
                for col, bit in enumerate(bits):
                    if bit == '1':
                        for dy in range(scale):
                            for dx in range(scale):
                                self.pixel(x+col*scale+dx, y+row*scale+dy, color)
            x += 4*scale

    def save(self, path):
        def chunk(name, payload):
            return struct.pack('>I',len(payload))+name+payload+struct.pack('>I',zlib.crc32(name+payload)&0xffffffff)
        rows = b''.join(b'\0'+self.pixels[y*self.width*3:(y+1)*self.width*3] for y in range(self.height))
        Path(path).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',self.width,self.height,8,2,0,0,0))+
                               chunk(b'IDAT',zlib.compress(rows,9))+chunk(b'IEND',b''))


def write_png(data, path, cell_index=0):
    r = Raster(1280, 620)
    fit = projection(data['polygons']+data['converted_polygons'], 600, 450)
    mismatch = set(comparison(data)['mismatch_indices'])
    cell = data.get('cells', [])[cell_index] if data.get('cells') else None
    active = set(cell['visible']) if cell else set(range(len(data['polygons'])))
    for panel, key in enumerate(('polygons','converted_polygons')):
        for i,p in enumerate(data[key]):
            color = ((86,165,255) if panel == 0 else (60,220,165)) if i in active else (48,63,82)
            if panel and i in mismatch:
                color = (255,76,97)
            vertices = [fit(v) for v in p['vertices']]
            vertices = [(x+20+panel*640,y+80) for x,y in vertices]
            for a,b in zip(vertices,vertices[1:]+vertices[:1]):
                r.line(a,b,color)
        if panel:
            for i in mismatch:
                if i < len(data['polygons']):
                    vertices = [(fit(v)[0]+660,fit(v)[1]+80) for v in data['polygons'][i]['vertices']]
                    for a,b in zip(vertices,vertices[1:]+vertices[:1]):
                        r.line(a,b,(255,76,97))
    # Same cell and synthetic camera path in both panels.
    if cell:
        bounds = cell['bounds']
        box = [[bounds[3 if i&1 else 0],bounds[4 if i&2 else 1],bounds[5 if i&4 else 2]] for i in range(8)]
        for panel in range(2):
            def point(v):
                x,y = fit(v)
                return x+20+panel*640,y+80
            for i in range(8):
                for bit in (1,2,4):
                    if not i&bit:
                        r.line(point(box[i]),point(box[i|bit]),(245,202,107),clip=(20+panel*640,80,620+panel*640,530))
            camera_points = data.get('camera_path',[])
            for a,b in zip(camera_points,camera_points[1:]):
                r.line(point(a['position']),point(b['position']),(215,148,255),clip=(20+panel*640,80,620+panel*640,530))
    if not data['polygons']:
        for panel in range(2):
            r.text(50+panel*640,270,'NO STATIC WMD 0X50 GEOMETRY')
            r.text(50+panel*640,295,'DYNAMIC BANKS ARE NOT PLACED')
    title = f"{data.get('area','AREA')} / {data.get('group',0)}"
    r.text(20,18,title+'  ORIGINAL')
    r.text(660,18,'CONVERTED  MISMATCHES: '+str(len(mismatch)))
    r.text(20,46,'STATIC CANDIDATES - SYNTHETIC CELLS')
    r.text(660,46,'SAME PROJECTION - RED MARKS DIFFERENCES')
    r.text(20,550,f"POLYGONS: {len(data['polygons'])}  CELL CANDIDATES: {len(active)}")
    if cell:
        r.text(20,575,f"TOTAL: {cell.get('resident_bytes',0)} B  PREFETCH INCL: {cell.get('prefetch_bytes',0)} B")
    r.text(660,550,'NO TEXTURES - NO OCCLUSION PROOF')
    r.text(660,575,'CAMERA PATH IS SYNTHETIC - NOT GAMEPLAY')
    r.save(path)


HTML = r'''<!doctype html><meta charset="utf-8"><title>Tombi geometry diagnostic</title>
<style>body{margin:0;background:#111827;color:#e5e7eb;font:15px system-ui}header{padding:16px}h1{font-size:20px;margin:0 0 8px}label{margin-right:15px}canvas{width:100%;height:64vh;display:block}button{padding:5px 12px}#info{white-space:pre-wrap}aside{padding:12px 16px;color:#cbd5e1}.legend{color:#fc8793}</style>
<header><h1 id="title"></h1><p>Orthographic wireframe. Original on the left, converted on the right. Camera path and cell selection are synthetic unless an imported trace explicitly says otherwise. Only static WMD candidates are pictured; unplaced dynamic banks are excluded.</p>
<label>Camera step <input id="step" type="range" min="0" value="0"></label><button id="play">Play synthetic path</button>
<label>Yaw <input id="yaw" type="range" min="-180" max="180" value="20"></label><label>Pitch <input id="pitch" type="range" min="-85" max="85" value="17"></label>
<label><input id="all" type="checkbox" checked>Fit whole section</label><label><input id="ghost" type="checkbox" checked>Show inactive geometry</label><label><input id="bounds" type="checkbox" checked>Cell bounds</label>
</header><canvas id="view"></canvas><aside id="info"></aside><aside class="legend">Red: changed or missing converted geometry. Amber: geometry intersecting the selected cell box but absent from its candidate set. Grey: outside the precomputed candidate set. Candidate counts do not measure raster-visible polygons.</aside><script>
const D=__DATA__, DIFF=__DIFF__;const $=x=>document.getElementById(x), c=$('view'), ctx=c.getContext('2d');
$('title').textContent=`${D.area}/${D.group} — geometry comparison`;
const path=D.camera_path||[],cells=D.cells||[];$('step').max=Math.max(0,path.length-1,cells.length-1);
function projected(v){let a=+$('yaw').value*Math.PI/180,b=+$('pitch').value*Math.PI/180;return [v[0]*Math.cos(a)+v[2]*Math.sin(a),v[1]*Math.cos(b)-(v[2]*Math.cos(a)-v[0]*Math.sin(a))*Math.sin(b)]}
function intersects(poly,b){return [0,1,2].every(k=>Math.min(...poly.vertices.map(v=>v[k]))<=b[k+3]&&Math.max(...poly.vertices.map(v=>v[k]))>=b[k])}
function draw(){c.width=Math.max(800,c.clientWidth*devicePixelRatio);c.height=Math.max(400,c.clientHeight*devicePixelRatio);ctx.clearRect(0,0,c.width,c.height);
let step=+$('step').value,cam=path[step],cell=cells.find(x=>x.id==cam?.cell)||cells[step%Math.max(1,cells.length)],active=new Set(cell?.visible||D.polygons.map((_,i)=>i)),mismatch=new Set(DIFF.mismatch_indices),
allPoints=[...D.polygons,...D.converted_polygons].flatMap(p=>p.vertices.map(projected));
if(!allPoints.length){ctx.font='20px system-ui';ctx.fillStyle='#fff';ctx.fillText('No static WMD geometry in this group; dynamic banks are not placed.',24,50);$('info').textContent=`${D.path_kind||'unknown'} | ${D.geometry_scope||'unknown scope'} | static polygons 0 | total resident ${cell?.resident_bytes??'unknown'} B, prefetch included ${cell?.prefetch_bytes??'unknown'} B`;return}
let lo=[Infinity,Infinity],hi=[-Infinity,-Infinity];for(let q of allPoints)for(let k=0;k<2;k++){lo[k]=Math.min(lo[k],q[k]);hi[k]=Math.max(hi[k],q[k])}let pw=c.width/2,h=c.height,
scale=Math.min((pw-60)/(Math.max(1,hi[0]-lo[0])),(h-80)/(Math.max(1,hi[1]-lo[1]))),center=lo.map((x,k)=>(x+hi[k])/2);
if(!$('all').checked&&cam){center=projected(cam.position);scale*=3}
const screen=(v,panel)=>{let q=projected(v);return [(q[0]-center[0])*scale+pw*(panel+.5),(q[1]-center[1])*scale+h/2]};
function line(vertices,color,panel,close=true){ctx.beginPath();vertices.forEach((v,i)=>{let [x,y]=screen(v,panel);i?ctx.lineTo(x,y):ctx.moveTo(x,y)});if(close)ctx.closePath();ctx.strokeStyle=color;ctx.stroke()}
let missingCandidates=cell?D.polygons.map((p,i)=>intersects(p,cell.bounds)&&!active.has(i)?i:-1).filter(x=>x>=0):[];
for(let panel=0;panel<2;panel++){ctx.save();ctx.beginPath();ctx.rect(panel*pw,0,pw,h);ctx.clip();ctx.lineWidth=1;
let polygons=panel?D.converted_polygons:D.polygons;
polygons.forEach((p,i)=>{if(active.has(i)||$('ghost').checked)line(p.vertices,panel&&mismatch.has(i)?'#ff4c61':active.has(i)?(panel?'#3cdca5':'#56a5ff'):'#303f52',panel)});
if(panel)mismatch.forEach(i=>{if(D.polygons[i])line(D.polygons[i].vertices,'#ff4c61',panel)});
missingCandidates.forEach(i=>line(D.polygons[i].vertices,'#ffb84d',panel));
if($('bounds').checked&&cell){let b=cell.bounds,v=[];for(let i=0;i<8;i++)v.push([b[i&1?3:0],b[i&2?4:1],b[i&4?5:2]]);for(let i=0;i<8;i++)for(let bit of [1,2,4])if(!(i&bit))line([v[i],v[i|bit]],'#f5ca6b',panel,false)}
if(path.length)line(path.map(x=>x.position),'#d794ff',panel,false);
if(cam){let [x,y]=screen(cam.position,panel);ctx.fillStyle='#f9a8d4';ctx.beginPath();ctx.arc(x,y,5,0,2*Math.PI);ctx.fill()}
ctx.font='16px system-ui';ctx.fillStyle='#fff';ctx.fillText(panel?'Converted':'Original',panel*pw+16,24);ctx.restore()}
ctx.strokeStyle='#64748b';ctx.beginPath();ctx.moveTo(pw,0);ctx.lineTo(pw,h);ctx.stroke();
$('info').textContent=`${D.path_kind||'unknown path provenance'} | cell ${cell?.id??'none'} | candidate polygons ${active.size}/${D.polygons.length}\nTotal resident ${cell?.resident_bytes??'unknown'} B, including prefetch ${cell?.prefetch_bytes??'unknown'} B and metadata. Record mismatches ${DIFF.mismatched_polygons}; cell-intersection omissions ${missingCandidates.length}.\nThis diagnostic has no textures, PS1 clipping, depth ordering or animation. Grey geometry is not proof of safe culling. Full scene mode exposes cell selection; disable it to follow the synthetic camera.`;
}
let timer=null;$('play').onclick=()=>{if(timer){clearInterval(timer);timer=null;$('play').textContent='Play synthetic path'}else{timer=setInterval(()=>{$('step').value=(+$('step').value+1)%(+$('step').max+1);draw()},250);$('play').textContent='Pause'}};
['step','yaw','pitch','all','ghost','bounds'].forEach(x=>$(x).oninput=draw);window.onresize=draw;draw();
</script>'''


def write_html(data, path):
    # Escape script delimiters even though normal converter data contains no strings
    # from resources; locally supplied viewer documents are still untrusted input.
    encoded = json.dumps(data, ensure_ascii=True).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    result = HTML.replace('__DIFF__', json.dumps(comparison(data))).replace('__DATA__', encoded)
    Path(path).write_text(result)


def export_one(source, output):
    source, output = Path(source).resolve(), Path(output).resolve()
    if output == ROOT or output.is_relative_to(ROOT):
        raise ValueError('geometry and images must be exported outside the repository')
    data = validate(json.loads(source.read_text()))
    output.mkdir(parents=True, exist_ok=True)
    write_html(data, output/'viewer.html')
    write_png(data, output/'comparison.png')
    comp = comparison(data)
    # Mismatch indices are safe metadata, but keeping only counts reduces report size.
    comp.pop('mismatch_indices')
    return {'area':data.get('area'), 'group':data.get('group'),
            'input_sha256':digest(source), 'comparison':comp,
            'path_kind':data.get('path_kind','unknown'), 'geometry_scope':data.get('geometry_scope','unknown'), 'camera_samples':len(data.get('camera_path',[])),
            'cells':len(data.get('cells',[])), 'artifacts':[{'path':str(output/name),'sha256':digest(output/name)} for name in ('viewer.html','comparison.png')],
            'evidence':'berechnet', 'image_mode':'orthographic_wireframe_same_projection_no_textures'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    selector=parser.add_mutually_exclusive_group(required=True)
    selector.add_argument('--input',type=Path)
    selector.add_argument('--root',type=Path,help='Find viewer.json recursively')
    parser.add_argument('--output',type=Path,required=True,help='Outside-repository artifact directory')
    parser.add_argument('--report',type=Path,help='Metadata-only report, may be in reports/geometry')
    args=parser.parse_args()
    sources=[args.input] if args.input else sorted(args.root.rglob('viewer.json'))
    if not sources: parser.error('no viewer.json inputs found')
    rows=[export_one(source,args.output/(source.parent.name if args.root else 'comparison')) for source in sources]
    cards=[]
    for row in rows:
        folder=Path(row['artifacts'][0]['path']).parent.name
        label=html.escape(f"{row['area']}/{row['group']}")
        cards.append(f'<a href="{html.escape(folder,quote=True)}/viewer.html"><h2>{label}</h2><img loading="lazy" src="{html.escape(folder,quote=True)}/comparison.png" alt="{label} Original und konvertiert"></a>')
    index=args.output/'index.html'
    index.write_text('<!doctype html><meta charset="utf-8"><title>Phase 0B Geometrievergleich</title><style>body{background:#111827;color:#eee;font:16px system-ui;margin:32px}a{color:#8cd3ff;text-decoration:none}img{width:100%;max-width:1280px}h2{font-size:20px}</style><h1>Phase 0B: Offline-Geometrievergleich</h1><p>Drahtgitter-Diagnose, künstliche Kamerafahrten, keine Gameplay-Traces. Klicken öffnet den interaktiven Viewer.</p>'+''.join(cards))
    report={'schema_version':1,'evidence':'berechnet','status':'offline_diagnostic_not_gameplay',
            'sections':rows,'index':{'path':str(index.resolve()),'sha256':digest(index)},'limitations':['Wireframe only; no texture, palette, PS1 clipping or draw ordering equivalence.',
                'Synthetic camera paths are not real gameplay traces.', 'Conservative cell candidates are not measured visible polygon counts.']}
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'exported_sections':len(rows),'record_mismatches':sum(x['comparison']['mismatched_polygons'] for x in rows),'output':str(args.output)},indent=2))


if __name__=='__main__':
    main()
