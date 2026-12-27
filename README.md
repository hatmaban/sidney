# Sidney's Parlor

A small Washington, D.C. parlor of the 1890s for the Quest 2, with Sidney Morris Davis in his armchair. Open the page in the headset's browser and press **Enter VR**.

You sit in a chair facing him, whether you are really sitting or standing. Hold the Meta button to recenter.

Sidney's face is a still picture, laid over a sculpted relief so that it has real depth, until you press **Talk with Sidney** on the card. That starts a live conversation: your voice goes to [Anam](https://anam.ai), which returns Sidney's voice and live video, and the video is lined up with the same relief. Visits are limited by the Anam plan. This Sidney is an AI character. **Test microphone** records four seconds and plays them back without sending anything.

## Files

- `index.html`, `main.js`: the visit, the card and the conversation
- `room.js`: loads the room, its lights, the fire and the mirror
- `sidney.js`: his head, made from the picture and `assets/relief.bin`, with the green background removed
- `live.js`: the microphone and the call to Anam. No secret key is needed: Anam only accepts calls from the web addresses allowed on the persona's Website widget page.
- `questions.json`: the "Things to ask" page of the card, in sections. Add questions here; no other change is needed.
- `poise.js`: his breathing and small shifts, and when they happen
- `fit.js`: finds his face in the live video so it lands on the relief
- `assets/`: the finished room (`parlor.glb`), its light (`light.jpg`, `light.json`), the portrait on green and its relief
- `build/`: the scripts that made the assets

To try it on a computer, run `python3 -m http.server` here and open `http://localhost:8000`.

## Rebuilding the room

Needs Python 3.13 with `bpy`, `numpy`, `scipy`, `pillow` and `onnxruntime`, Node with `@gltf-transform/core`, `@gltf-transform/extensions`, `@gltf-transform/functions`, `meshoptimizer` and `sharp`, 1k downloads of the Poly Haven models and textures named in the scripts, the `Business_Male_01` avatar from Microsoft Rocketbox, and the Depth Anything V2 Small and IS-Net models in ONNX form. Each script lists its arguments at the top. Run them in this order: `cutout.py`, `depth.py`, `textures.py`, `room.py`, `bake.py`, `pack.mjs`, `photo.py`.

## What is period and what is invented

The room is a typical middle-class parlor, not a record of Sidney's own home, which has not been traced. The handwriting on the manuscript pages is not readable text. The sketch over the settee shows the Capitol with its dome unfinished, as it was when the 6th U.S. Cavalry camped east of it.

## Sources

Furniture, ornaments, paintings, floor, wood, brick and damask textures: [Poly Haven](https://polyhaven.com) (CC0), some recolored. Wallpaper colors, frieze, rug, lace, tiles, sketch and the room itself were made for this project. Sidney's body and hands: [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) (MIT, see `LICENSE-rocketbox.md`), changed. Over that shape lies a picture of his body made by Rick with Google Gemini from a render of the model. The two old photographs, of his father John with his horn and of Sidney and Charlton in camp, are imagined: Rick made them with Google Gemini and `weather.py` aged them. The relief of his face was estimated from the portrait with Depth Anything V2 Small (Apache 2.0). The portrait was supplied by Rick. 3D by [Three.js](https://threejs.org) (MIT).
