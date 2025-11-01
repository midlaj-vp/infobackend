from django.db import models

class UploadedImage(models.Model):
    image = models.ImageField(upload_to='uploads/')
    prediction_label = models.CharField(max_length=50, blank=True, null=True)
    prediction_icon = models.CharField(max_length=10, blank=True, null=True)
    image_hash = models.CharField(max_length=64, blank=True, null=True, db_index=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.prediction_label or "Unpredicted"
