from django.db import models

class UploadedImage(models.Model):
    image = models.ImageField(upload_to='uploads/')
    prediction_label = models.CharField(max_length=50, blank=True, null=True)
    prediction_icon = models.CharField(max_length=5, blank=True, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.id} - {self.prediction_label or 'Pending'}"

