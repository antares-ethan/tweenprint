"""Encode the locally authored browser frames at their recorded times."""
import av
from PIL import Image
from pathlib import Path
from fractions import Fraction

def encode(files, filename, rate, times=None):
    with av.open(str(filename), "w") as movie:
        track = movie.add_stream("libx264",rate=rate)
        with Image.open(files[0]) as first:
            track.width,track.height = first.size
        track.pix_fmt="yuv420p"
        track.options={"crf":"15", "preset":"veryfast"}
        for i,path in enumerate(files):
            with Image.open(path) as img:
                frame=av.VideoFrame.from_image(img)
            frame.pts=times[i] if times else i
            frame.time_base=Fraction(1,rate)
            for packet in track.encode(frame):
                movie.mux(packet)
        for packet in track.encode(None):
            movie.mux(packet)


if __name__ == "__main__":
    files=sorted(Path("artifacts/orbit-frames").glob("*.png"))
    assert len(files)==61
    encode(files,"skills/tweenprint/assets/orbit.mp4",60)
    encode(files[::5],"artifacts/slow.mov",60,[0,2,7,12,20,25,33,41,49,53,58,60,63])
