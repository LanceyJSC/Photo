"""Turns a photographed sky (CC0, Poly Haven) into the sky of the battlefield: python3 sky.py kloofendal_48d_partly_cloudy_puresky.jpg
Keeps the upper half, takes some blue out for late afternoon and fades the lowest degrees into the colour of the haze, so no line shows where ground and sky meet."""
import sys, os; import numpy as np; from PIL import Image
Image.MAX_IMAGE_PIXELS = None; HAZE = np.array((.335, .345, .350)); a = Image.open(sys.argv[1]).convert('RGB'); w, h = a.size; a = np.asarray(a.crop((0, 0, w, h // 2)), dtype=np.float32) / 255; a = np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
grey = a.mean(2, keepdims=True); a = (grey + (a - grey) * .62) * np.array((1.02, .97, .88)) * .86; el = np.linspace(90, 0, a.shape[0])[:, None, None]; t = np.clip((el - 1.2) / 11, 0, 1); t = t * t * (3 - 2 * t); a = HAZE * (1 - t) + a * t
a = np.clip(a, 0, 1); a = np.where(a < .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055); Image.fromarray((a * 255 + .5).astype(np.uint8)).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'Unreal', 'Import', 'Textures', 'T_Sky.jpg'), quality=90, subsampling=0)
