# app2/views.py (or app3/views.py)
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.core.files.base import ContentFile
from django.conf import settings
from .models import UploadedImage
import io, hashlib, random, traceback

from PIL import Image
import numpy as np
import cv2  # optional; only if installed

def heuristic_predict_pil(pil_img):
    """
    Improved heuristic:
      - convert to HSV and compute sky (blue) percentage
      - brightness (V mean)
      - saturation mean
      - contrast (mean difference between max/min)
      - white_ratio (snow/white)
    Returns: (label, icon, debug)
    """
    # normalize size
    img = pil_img.convert("RGB").resize((320, 240))
    arr = np.array(img).astype(np.float32)

    # RGB stats
    r_mean = arr[..., 0].mean()
    g_mean = arr[..., 1].mean()
    b_mean = arr[..., 2].mean()
    brightness = arr.mean()  # 0-255
    contrast = (arr.max(axis=2) - arr.min(axis=2)).mean()
    white_ratio = float(np.mean(np.all(arr > 240, axis=2)))  # very white pixels

    # convert to HSV (manual)
    # avoid using cv2 if not installed; compute HSV approximately
    # use colorsys? but vectorized conversion with numpy:
    # quick approximate hsv via OpenCV-like transformation if cv2 present
    try:
        import cv2
        hsv = cv2.cvtColor(arr.astype(np.uint8), cv2.COLOR_RGB2HSV)
        h = hsv[..., 0].astype(np.float32)
        s = hsv[..., 1].astype(np.float32)
        v = hsv[..., 2].astype(np.float32)
        sat_mean = s.mean()
        val_mean = v.mean()
        # sky color: hue between ~85-140 (blue-cyan) in OpenCV scale 0-179
        sky_mask = ((h >= 85) & (h <= 140) & (s > 40) & (v > 60))
        sky_ratio = float(sky_mask.mean())
    except Exception:
        # fallback approximate: blue channel dominance + saturation proxy
        sat_mean = (arr.max(axis=2) - arr.min(axis=2)).mean()
        val_mean = brightness
        sky_ratio = float(np.mean((b_mean > r_mean * 1.05) & (b_mean > g_mean * 1.05)))

    blue_ratio = b_mean / (r_mean + g_mean + 1e-6)

    debug = {
        "brightness": round(float(brightness), 2),
        "contrast": round(float(contrast), 2),
        "white_ratio": round(float(white_ratio), 4),
        "r_mean": round(float(r_mean), 2),
        "g_mean": round(float(g_mean), 2),
        "b_mean": round(float(b_mean), 2),
        "blue_ratio": round(float(blue_ratio), 4),
        "sat_mean": round(float(sat_mean), 2),
        "val_mean": round(float(val_mean), 2),
        "sky_ratio": round(float(sky_ratio), 4),
    }

    # Heuristics (tweak these thresholds by checking debug values)
    # Snowy: many white pixels and bright
    if debug["white_ratio"] > 0.08 and debug["brightness"] > 200:
        return "Snowy", "❄️", debug

    # Sunny: high brightness and strong sky ratio OR high contrast
    if (debug["brightness"] > 170 and debug["sky_ratio"] > 0.08) or debug["contrast"] > 40:
        return "Sunny", "☀️", debug

    # Rainy: dark, blue-dominant sky ratio low but blue channel relatively strong
    if debug["brightness"] < 110 and debug["blue_ratio"] > 1.05:
        return "Rainy", "🌧️", debug

    # Foggy: low contrast and low saturation/val
    if debug["contrast"] < 18 and debug["val_mean"] < 140:
        return "Foggy", "🌫️", debug

    # Cloudy: moderate brightness & moderate sky_ratio small
    if debug["brightness"] > 120 and debug["sky_ratio"] < 0.12:
        return "Cloudy", "⛅", debug

    # fallback
    return "Cloudy", "⛅", debug


@api_view(['POST'])
def predict_weather(request):
    """
    Accepts multipart with 'image' (or 'frame' for live). Returns deterministic label + debug.
    """
    try:
        # check both possible field names
        file_field = request.FILES.get('image') or request.FILES.get('frame')
        if not file_field:
            return Response({"error": "No image uploaded (field 'image' or 'frame')"}, status=status.HTTP_400_BAD_REQUEST)

        # read bytes first
        bytes_data = file_field.read()
        if not bytes_data:
            return Response({"error": "Uploaded file is empty"}, status=status.HTTP_400_BAD_REQUEST)

        # open PIL
        pil = Image.open(io.BytesIO(bytes_data)).convert("RGB")

        # deterministic hash (use for stable seeding if you want a seeded random)
        hash_val = hashlib.md5(bytes_data).hexdigest()

        # run heuristic
        label, icon, debug = heuristic_predict_pil(pil)

        # save file using ContentFile (prevent empty reads)
        name = f"{hash_val[:12]}_{file_field.name}"
        saved = UploadedImage.objects.create(
            image=ContentFile(bytes_data, name=name),
            prediction_label=label,
            prediction_icon=icon
        )

        # build URL
        image_url = request.build_absolute_uri(saved.image.url)

        # return debug and prediction
        return Response({
            "label": label,
            "icon": icon,
            "image_url": image_url,
            "debug": debug,
            "hash": hash_val
        }, status=status.HTTP_200_OK)

    except Exception as e:
        traceback.print_exc()
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
