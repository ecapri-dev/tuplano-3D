"""Encode the rendered film frames (simulab-arqui-out/casa1/film/f_0001.png ...) into one high-quality H.264 file with
Blender's own FFmpeg, so nothing else needs to be installed.

Run: blender -b --factory-startup -P kit/encode.py -- --frames <frames folder> --out <film.mp4> [--fps 30]
"""
import glob
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
opts = {argv[i][2:]: argv[i + 1] for i in range(0, len(argv) - 1, 2) if argv[i].startswith("--")}
root = os.environ.get("SIMULAB_ARQUI_OUT") or os.environ.get("BLUEPRINT_OUT") or "simulab-arqui-out"
frames_dir = opts.get("frames", os.path.join(root, "casa1", "film"))
out = opts.get("out", os.path.join(root, "casa1", "casa1_film_master.mp4"))
files = sorted(f for f in glob.glob(os.path.join(frames_dir, "f_*.png")) if os.path.getsize(f) > 0)
if not files:
    raise SystemExit(f"no frames in {frames_dir}")
scene = bpy.context.scene
scene.sequence_editor_create()
seqs = scene.sequence_editor.strips if hasattr(scene.sequence_editor, "strips") else scene.sequence_editor.sequences
st = seqs.new_image("frames", files[0], channel=1, frame_start=1)
for f in files[1:]:
    st.elements.append(os.path.basename(f))
scene.frame_start, scene.frame_end = 1, len(files)
scene.render.fps = int(opts.get("fps", 30))
scene.render.resolution_x, scene.render.resolution_y = bpy.data.images.load(files[0]).size[:]
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "Standard"
if hasattr(scene.render.image_settings, "media_type"):  # Blender 5: video is its own media type
    scene.render.image_settings.media_type = "VIDEO"
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "LOSSLESS" if opts.get("lossless") else "HIGH"
scene.render.ffmpeg.ffmpeg_preset = "GOOD"
scene.render.ffmpeg.audio_codec = "NONE"
scene.render.filepath = out
bpy.ops.render.render(animation=True)
print("encoded", len(files), "frames ->", out)
