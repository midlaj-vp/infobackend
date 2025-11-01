from django.db import models

class LiveFrame(models.Model):
    frame = models.ImageField(upload_to='live_frames/')
    prediction_label = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.prediction_label or 'Unlabeled'} ({self.created_at.strftime('%Y-%m-%d %H:%M:%S')})"
