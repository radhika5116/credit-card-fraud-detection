import pickle
from django.db import models
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split

from django.db import models
from django.conf import settings
import secrets

class OtpToken(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="otps")
    otp_code = models.CharField(max_length=6, default=secrets.token_hex(3))
    otp_created_at = models.DateTimeField(auto_now_add=True)
    otp_expires_at = models.DateTimeField(blank=True, null=True)
    
    
    def __str__(self):
        return self.user.username
    
    


# Create your models here.
class DataFileUpload(models.Model):
    file_name = models.CharField(max_length=50)
    actual_file = models.FileField(upload_to ='uploads/')
    trained_model_data = models.BinaryField()
    x_test_data = models.BinaryField(null=True, blank=True)  # Serialized X_test data
    y_test_data = models.BinaryField(null=True, blank=True)  # Serialized y_test data


    
    def __str__(self):
        return self.file_name
    