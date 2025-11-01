from rest_framework import serializers
from .models import LiveFrame

class LiveFrameSerializer(serializers.ModelSerializer):
    class Meta:
        model = LiveFrame
        fields = '__all__'
