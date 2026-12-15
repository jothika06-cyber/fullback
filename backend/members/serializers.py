from django.contrib.auth import get_user_model, password_validation
from django.db import transaction
from rest_framework import serializers
from .models import Complaint, UserProfile


User = get_user_model()

class ComplaintSerializer(serializers.ModelSerializer):   #handling input and output for Complaint model
    resident = serializers.CharField(source="resident.username", read_only=True)
    status = serializers.CharField(read_only=True)
    priority = serializers.CharField(read_only=True)

    class Meta:
        model = Complaint
        fields = "__all__"

    def validate(self, attrs):
        latitude = attrs.get("latitude")
        longitude = attrs.get("longitude")
        if (latitude is None) != (longitude is None):
            raise serializers.ValidationError(
                "Provide both latitude and longitude, or leave both blank."
            )
        return attrs


class RegistrationSerializer(serializers.ModelSerializer): #handling input and output for User model during registration
    password = serializers.CharField(write_only=True, validators=[password_validation.validate_password])

    class Meta: 
        model = User
        fields = ("username", "email", "password")
        extra_kwargs = {"email": {"required": False, "allow_blank": True}}

    @transaction.atomic
    def create(self, validated_data):
        password = validated_data.pop("password")
        user = User.objects.create_user(password=password, **validated_data)
        UserProfile.objects.create(user=user, role="resident")
        return user
