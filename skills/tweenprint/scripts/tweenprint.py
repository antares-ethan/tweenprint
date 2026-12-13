#!/usr/bin/env python3
"""Measure translation of one stable local UI element and export a CSS replay."""
import argparse
import base64
from contextlib import contextmanager
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"


@contextmanager
def frames(args):
    """Stream RGB frames. The decoder and tracker intentionally use separate processes."""
    cmd=[sys.executable,str(HERE/"decode.py"),str(args.clip.resolve()),str(args.start_ms),
         str(args.end_ms),str(args.stride),"1" if args.action=="inspect" and not args.overview else "360"]
    with tempfile.TemporaryFile() as log:
        proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=log)

        def read():
            for header in iter(proc.stdout.readline,b""):
                meta=json.loads(header)
                shape=(meta["h"],meta["w"],3)
                size=math.prod(shape)
                raw=proc.stdout.read(size)
                if len(raw)!=size:
                    raise ValueError("Incomplete video frame.")
                yield meta,np.frombuffer(raw,dtype=np.uint8).reshape(shape)
            if proc.wait():
                log.seek(0)
                raise ValueError(log.read(800).decode("utf-8","replace").strip() or "Decoder stopped.")

        try:
            yield read()
        finally:
            proc.stdout.close()
            if proc.poll() is None:
                proc.terminate()
            proc.wait()


def tile(meta,rgb):
    h,w=rgb.shape[:2]
    scale=min(320/w,184/h)
    target=(max(1,round(w*scale)),max(1,round(h*scale)))
    frame=cv2.resize(rgb,target,interpolation=cv2.INTER_AREA)
    panel=np.full((228,336,3),22,dtype=np.uint8)
    x,y=(336-target[0])//2,(196-target[1])//2
    panel[y:y+target[1],x:x+target[0]]=cv2.cvtColor(frame,cv2.COLOR_RGB2BGR)
    cv2.putText(panel,f"{meta['ms']:.1f} ms",(12,216),cv2.FONT_HERSHEY_SIMPLEX,0.51,
                (191,235,225),1,cv2.LINE_AA)
    return panel


def inspect(args):
    with frames(args) as items:
        meta,rgb=next(items)
        contact=[]
        if args.overview:
            contact=[(meta["ms"],tile(meta,rgb))]
            contact.extend((m["ms"],tile(m,img)) for m,img in items)
        else:
            list(items)  # collect any decoder error
    args.out.mkdir(parents=True,mode=0o700)
    file=args.out/"first.png"
    try:
        if not cv2.imwrite(str(file),cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR)):
            raise ValueError("Could not write the first frame.")
        result=dict(**meta,file=str(file),box="x,y,width,height in first.png pixels")
        if contact:
            picks=sorted(set(np.linspace(0,len(contact)-1,6).round().astype(int)))
            sheet=np.full((456,1008,3),22,dtype=np.uint8)
            for i,k in enumerate(picks):
                x,y=(i%3)*336,(i//3)*228
                sheet[y:y+228,x:x+336]=contact[k][1]
            if not cv2.imwrite(str(args.out/"overview.jpg"),sheet):
                raise ValueError("Could not write the contact sheet.")
            result["overview_ms"]=[contact[k][0] for k in picks]
        return result
    except (ValueError,OSError,cv2.error):
        shutil.rmtree(args.out,ignore_errors=True)
        raise


def box_from(text):
    try:
        box=list(map(int,text.split(",")))
        if len(box)!=4:
            raise ValueError()
        return box
    except ValueError:
        raise argparse.ArgumentTypeError("Use x,y,width,height in the inspection frame.") from None


class Tracker:
    def __init__(self,rgb,box):
        x,y,w,h=box
        if min(x,y)<0 or min(w,h)<10 or x+w>rgb.shape[1] or y+h>rgb.shape[0]:
            raise ValueError("The box must fit first.png and measure at least 10 × 10 px.")
        self.template=rgb[y:y+h,x:x+w].copy()
        self.gray=cv2.cvtColor(self.template,cv2.COLOR_RGB2GRAY)
        if self.gray.std()<9:
            raise ValueError("Low detail. Include a distinctive edge or icon in the box.")
        self.left=x
        self.top=y
        self.w=w
        self.h=h

    def locate(self,rgb,ms):
        gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
        scores=cv2.matchTemplate(gray,self.gray,cv2.TM_CCOEFF_NORMED)
        _,score,_,(x,y)=cv2.minMaxLoc(scores)
        if not math.isfinite(score) or score<0.79:
            raise ValueError(f"Lost the target at {ms:g} ms. Shorten the clip or select a stable detail.")
        radius_x,radius_y=max(4,self.w//2),max(4,self.h//2)
        scores[max(0,y-radius_y):y+radius_y+1,max(0,x-radius_x):x+radius_x+1]=-1
        if cv2.minMaxLoc(scores)[1]>score-0.06:
            raise ValueError(f"Ambiguous match at {ms:g} ms. Select a more distinctive detail.")
        patch=rgb[y:y+self.h,x:x+self.w]
        if np.mean(cv2.absdiff(patch,self.template))>30:
            raise ValueError(f"Target appearance changed at {ms:g} ms. Check the selected box.")
        return x-self.left,y-self.top,float(score)


def interpolate(points,a,b,i):
    f=(points[i]["t"]-points[a]["t"])/(points[b]["t"]-points[a]["t"])
    dx,dy=(points[i][key]-(points[a][key]+f*(points[b][key]-points[a][key]))
           for key in ("x","y"))
    return math.hypot(dx,dy)


def simplify(points,tolerance):
    """Subdivide at the worst time-aligned error, including slow starts and overshoot."""
    indices={0,len(points)-1}
    pending=[(0,len(points)-1)]
    maximum=0
    while pending:
        a,b=pending.pop()
        error,index=max(((interpolate(points,a,b,i),i) for i in range(a+1,b)),default=(0,a))
        if error>tolerance:
            indices.add(index)
            pending.extend(((a,index),(index,b)))
        else:
            maximum=max(maximum,error)
    return [points[i] for i in sorted(indices)],round(maximum,5)


def num(v):
    return f"{v:.6f}".rstrip("0").rstrip(".")


def transform(sample):
    return f"translate3d({num(sample['x'])}px, {num(sample['y'])}px, 0)"


def styles(report):
    lines=["/* Apply to an untransformed wrapper at the initial position. */",
           "@keyframes tweenprint-move {"]
    for step in report["keys"]:
        offset=num(step["t"]/report["duration"]*100)
        lines.append(f"  {offset}% {{ transform: {transform(step)}; }}")
    end=transform(report["keys"][-1])
    lines.extend(["}",".tweenprint {",f"  animation: tweenprint-move {num(report['duration'])}ms linear both;",
                  "}","@media (prefers-reduced-motion: reduce) {",
                  f"  .tweenprint {{ animation: none; transform: {end}; }}","}",""])
    return "\n".join(lines)


def thumbnail(rgb):
    width=min(rgb.shape[1],640)
    height=max(1,round(rgb.shape[0]*width/rgb.shape[1]))
    small=cv2.resize(rgb,(width,height),interpolation=cv2.INTER_AREA)
    ok,result=cv2.imencode(".jpg",cv2.cvtColor(small,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,82])
    if not ok:
        raise ValueError("Preview encoding failed.")
    return "data:image/jpeg;base64,"+base64.b64encode(result).decode()


def measure(args):
    points,previews=[],[]
    total=0
    with frames(args) as items:
        for meta,rgb in items:
            if not points:
                first=meta
                tracker=Tracker(rgb,args.box)
                sx=meta["width"]/meta["w"]/args.dpr
                sy=meta["height"]/meta["h"]/args.dpr
            if any(first[k]!=meta[k] for k in ("width","height","w","h")):
                raise ValueError("Clip dimensions changed. Measure one orientation at a time.")
            x,y,score=tracker.locate(rgb,meta["ms"])
            if not points and (x or y):
                raise ValueError("The best match is outside the reference box.")
            points.append(dict(t=round(meta["ms"]-first["ms"],5),x=round(x*sx,5),
                               y=round(y*sy,5),score=round(score,5)))
            if args.with_frames:
                previews.append(thumbnail(rgb))
                total+=len(previews[-1])
                if total>16*1024*1024:
                    raise ValueError("Preview exceeds 16 MiB. Shorten the clip or omit --with-frames.")
    if len(points)<3:
        raise ValueError("At least three distinct frames are required.")
    if max(math.hypot(p["x"],p["y"]) for p in points)<1:
        raise ValueError("No measurable movement. Select the moving object or adjust the interval.")
    keys,error=simplify(points,args.tolerance)
    dx,dy=points[-1]["x"],points[-1]["y"]
    length=math.hypot(dx,dy)
    overshoot=None
    if length>=2:
        beyond=max((p["x"]*dx+p["y"]*dy)/length-length for p in points)
        overshoot=round(max(0,beyond),3)
    x,y,w,h=args.box
    report=dict(demo=args.action=="demo",samples=points,keys=keys,error=error,duration=points[-1]["t"],overshoot=overshoot,
                dpr=args.dpr,start=first["ms"],width=first["width"]/args.dpr,
                height=first["height"]/args.dpr,box=[x*sx,y*sy,w*sx,h*sy],
                tolerance=args.tolerance,lang=args.lang)
    return report,previews


def track(args):
    report,previews=measure(args)
    css=styles(report)
    data=json.dumps(dict(**report,previews=previews,css=css),separators=(",",":"))
    html=(ASSETS/"report.html").read_text(encoding="utf-8").replace("@@DATA@@",data.replace("<","\\u003c"))
    args.out.mkdir(parents=True,mode=0o700)
    try:
        (args.out/"motion.css").write_text(css,encoding="utf-8")
        (args.out/"motion.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        (args.out/"index.html").write_text(html,encoding="utf-8")
    except OSError:
        shutil.rmtree(args.out,ignore_errors=True)
        raise
    return dict(samples=len(report["samples"]),keys=len(report["keys"]),duration_ms=report["duration"],
                max_interpolation_error_px=report["error"],overshoot_px=report["overshoot"],
                previews=bool(previews),directory=str(args.out))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version",action="version",version="0.1.0")
    sub=parser.add_subparsers(dest="action",required=True)
    for action in ("inspect","track","demo"):
        cmd=sub.add_parser(action)
        cmd.add_argument("--out",type=Path,required=True,help="New local directory")
        cmd.add_argument("--lang",choices=("en","zh"),default="en")
        if action!="demo":
            cmd.add_argument("clip",type=Path)
        else:
            cmd.set_defaults(clip=ASSETS/"orbit.mp4",box=[80,193,64,64],with_frames=True)
        cmd.add_argument("--start-ms",type=float,default=0)
        cmd.add_argument("--end-ms",type=float,default=1e12)
        cmd.add_argument("--stride",type=int,default=1,help="Use every Nth frame")
        if action=="inspect":
            cmd.add_argument("--overview",action="store_true",help="Make a local six-frame contact sheet")
        if action=="track":
            cmd.add_argument("--box",type=box_from,required=True,help="x,y,width,height in first.png pixels")
            cmd.add_argument("--with-frames",action="store_true",help="Embed unredacted frame previews in HTML")
        if action!="inspect":
            cmd.add_argument("--dpr",type=float,default=1,help="Recording pixels per CSS pixel")
            cmd.add_argument("--tolerance",type=float,default=1.25,help="Maximum sampled error in CSS px")
    args=parser.parse_args()
    if args.out.exists() or args.out.is_symlink():
        parser.error("Choose a new output folder.")
    if not 0<=args.start_ms<args.end_ms or not 1<=args.stride<=120:
        parser.error("Check clip range and stride (1..120).")
    if args.action!="inspect" and (not 0.1<=args.dpr<=16 or not 0<=args.tolerance<=25):
        parser.error("DPR must be in [0.1,16] and tolerance in [0,25].")
    result=inspect(args) if args.action=="inspect" else track(args)
    print(json.dumps(result))


if __name__=="__main__":
    try:
        main()
    except (ValueError,OSError,cv2.error) as error:
        print(f"tweenprint: {error}",file=sys.stderr)
        sys.exit(2)
