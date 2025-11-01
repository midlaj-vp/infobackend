from rest_framework.decorators import api_view, parser_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from rest_framework import status
from .models import LiveFrame
from .serializers import LiveFrameSerializer
from PIL import Image
import numpy as np
import io

def heuristic_predict(pil_img):
    """Heuristic weather prediction using brightness/color."""
    img = pil_img.convert("RGB").resize((224, 224))
    arr = np.array(img).astype(np.float32)
    brightness = arr.mean()
    r, g, b = arr[..., 0].mean(), arr[..., 1].mean(), arr[..., 2].mean()

    if brightness > 180:
        return "Sunny", "☀️"
    elif brightness < 80:
        return "Rainy", "🌧️"
    elif b > r and b > g:
        return "Cloudy", "⛅"
    else:
        return "Foggy", "🌫️"

@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
def live_prediction(request):
    frame = request.FILES.get("frame")
    if not frame:
        return Response({"error": "No frame uploaded"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        file_bytes = frame.read()
        pil_img = Image.open(io.BytesIO(file_bytes))
        label, icon = heuristic_predict(pil_img)

        from django.core.files.base import ContentFile
        saved_frame = LiveFrame.objects.create(
            frame=ContentFile(file_bytes, name=frame.name),
            prediction_label=label,
        )

        return Response({
            "label": label,
            "icon": icon,
            "frame_url": request.build_absolute_uri(saved_frame.frame.url),
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
