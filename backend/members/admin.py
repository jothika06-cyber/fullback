from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Complaint,UserProfile

admin.site.register(Complaint)
admin.site.register(UserProfile)