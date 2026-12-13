import mimetypes

from django.http import FileResponse
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Complaint
from .serializers import ComplaintSerializer, RegistrationSerializer


def home(request):
    return HttpResponse("Members app is ready")


def is_manager(user):
    profile = getattr(user, "profile", None)
    return (
        user.is_staff
        or user.is_superuser
        or getattr(profile, "role", None) == "manager"
    )


class ComplaintListCreateView(generics.ListCreateAPIView):
    queryset = Complaint.objects.all().order_by("-created_at")
    serializer_class = ComplaintSerializer

    def get_queryset(self):
        user = self.request.user
        complaints = (
            Complaint.objects.all()
            if is_manager(user)
            else Complaint.objects.filter(resident=user)
        )
        return complaints.order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(resident=self.request.user)


class CurrentUserView(APIView):
    def get(self, request):
        profile = getattr(request.user, "profile", None)

        if is_manager(request.user):
            role = "manager"
        elif profile:
            role = profile.role
        else:
            role = "resident"

        return Response({
            "username": request.user.username,
            "role": role,
        })


class RegistrationView(generics.CreateAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [AllowAny]


class ComplaintPhotoView(APIView):
    def get(self, request, photo_path):
        photo_name = f"complaint_photos/{photo_path}"
        complaint = get_object_or_404(Complaint, photo=photo_name)
        if (
            complaint.resident_id != request.user.id
            and not is_manager(request.user)
        ):
            raise NotFound()

        content_type, _ = mimetypes.guess_type(complaint.photo.name)
        if not content_type or not content_type.startswith("image/"):
            content_type = "application/octet-stream"

        response = FileResponse(
            complaint.photo.open("rb"),
            content_type=content_type,
        )
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        return response


class ComplaintStatusUpdateView(APIView):
    def patch(self, request, complaint_id):
        if not is_manager(request.user):
            return Response(
                {"detail": "Only managers can update complaint status."},
                status=status.HTTP_403_FORBIDDEN,
            )

        complaint = get_object_or_404(Complaint, pk=complaint_id)
        new_status = request.data.get("status")

        if new_status not in dict(Complaint.STATUS_CHOICES):
            return Response(
                {"detail": "Choose a valid complaint status."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        complaint.status = new_status
        complaint.save()

        return Response(ComplaintSerializer(complaint).data)