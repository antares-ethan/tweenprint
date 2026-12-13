"""Isolate PyAV's native video libraries from the OpenCV tracker on macOS."""
import json
from pathlib import Path
import sys

import av
import numpy as np


def read():
    path,start,end,stride,limit=sys.argv[1:]
    start,end,stride,limit=float(start),float(end),int(stride),int(limit)
    kind={".mp4":"mov",".mov":"mov",".m4v":"mov",".webm":"matroska",".gif":"gif"}
    path=Path(path)
    if path.suffix.lower() not in kind or not path.is_file():
        raise ValueError("Choose a local MP4, MOV, M4V, WebM or GIF file.")
    if path.stat().st_size>384*1024*1024:
        raise ValueError("Trim this file to a short local clip under 384 MiB.")
    with path.open("rb") as stream, av.open(stream,format=kind[path.suffix.lower()],
                                          options={"protocol_whitelist":"file,pipe"}) as clip:
        if not clip.streams.video:
            raise ValueError("The file contains no video.")
        video=clip.streams.video[0]
        if video.width*video.height>16_800_000:
            raise ValueError("Please crop the clip before measuring.")
        count=written=0
        origin=last=None
        for i,frame in enumerate(clip.decode(video=0)):
            if frame.time is None:
                raise ValueError("No presentation timestamps. Re-encode with timestamps.")
            if origin is None:
                origin=frame.time
            ms=round(1000*(frame.time-origin),5)
            if ms>end:
                break
            if i>5400:
                raise ValueError("Trim the source closer to the action.")
            if ms<start:
                continue
            count+=1
            if (count-1)%stride:
                continue
            if last is not None and ms<=last:
                raise ValueError("Non-increasing timestamps. Please re-encode.")
            if written>=limit or (ms-start>12000 and limit>1):
                raise ValueError("Choose a shorter range or increase --stride (360 samples, 12 s).")
            last=ms
            w,h=frame.width,frame.height
            if w*h>16_800_000:
                raise ValueError("Frame exceeds 16.8 MP.")
            ratio=min(1,1280/max(w,h))
            rgb=frame.reformat(width=max(1,round(w*ratio)),height=max(1,round(h*ratio)),format="rgb24").to_ndarray()
            rotation=getattr(frame,"rotation",0)
            if rotation%90:
                raise ValueError("Unsupported rotation. Export an upright clip.")
            turns=rotation//90
            if turns:
                rgb=np.rot90(rgb,turns)
                if turns%2:
                    w,h=h,w
            info={"ms":ms,"width":w,"height":h,"w":rgb.shape[1],"h":rgb.shape[0]}
            sys.stdout.buffer.write(json.dumps(info).encode()+b"\n")
            sys.stdout.buffer.write(rgb.tobytes())
            written+=1
            if limit==1:
                break
        if not written:
            raise ValueError("No video frames found within this time range.")


if __name__=="__main__":
    try:
        read()
    except BrokenPipeError:
        pass
    except (ValueError,OSError,RuntimeError,IndexError,av.error.FFmpegError) as exc:
        sys.exit(f"Video decode failed. {exc}")
