from django.contrib import admin
from .models import OtpToken, DataFileUpload

class OtpTokenAdmin(admin.ModelAdmin):
    list_display = ("user", "otp_code")
    
admin.site.register(OtpToken, OtpTokenAdmin)
admin.site.register(DataFileUpload)