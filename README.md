# Sidney's Parlor

A small Washington, D.C. parlor of the 1890s for the Quest 2, with Sidney Morris Davis in his armchair. Open the page in the headset's browser and press **Enter VR**.

Sidney is a still picture for now. **Test live video** on the card sends his portrait through a practice video call inside the page, to show that the headset can receive and draw live video. **Test microphone** records four seconds and plays them back. Nothing is sent anywhere.

## Files

- `index.html`, `main.js`: the visit, walking, the card and the two tests
- `room.js`: loads the room, its lights, the fire and the mirror
- `sidney.js`: his picture in the chair, with the green background removed
- `live.js`: the microphone and the video call. This is the file to change when a video service is chosen.
- `assets/`: the finished room (`parlor.glb`), its light (`light.jpg`, `light.json`) and the portrait on green
- `build/`: the scripts that made the assets

To try it on a computer, run `python3 -m http.server` here and open `http://localhost:8000`.

## Rebuilding the room

Needs Python 3.13 with `bpy`, `numpy`, `scipy`, `pillow` and `onnxruntime`, Node with `@gltf-transform/core`, `@gltf-transform/extensions`, `@gltf-transform/functions`, `meshoptimizer` and `sharp`, and 1k downloads of the Poly Haven models and textures named in the scripts. Each script lists its arguments at the top. Run them in this order: `cutout.py`, `textures.py`, `room.py`, `bake.py`, `pack.mjs`.

## What is period and what is invented

The room is a typical middle-class parlor, not a record of Sidney's own home, which has not been traced. The handwriting on the manuscript pages is not readable text. The sketch over the settee shows the Capitol with its dome unfinished, as it was when the 6th U.S. Cavalry camped east of it.

## Sources

Furniture, ornaments, paintings, floor, wood, brick and damask textures: [Poly Haven](https://polyhaven.com) (CC0), some recolored. Wallpaper colors, frieze, rug, lace, tiles, sketch and the room itself were made for this project. The portrait was supplied by Rick. 3D by [Three.js](https://threejs.org) (MIT).
