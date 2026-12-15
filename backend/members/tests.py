import io
import tempfile

from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APITestCase

from .models import Complaint, UserProfile


User = get_user_model()


class AccountAndComplaintFlowTests(APITestCase):
    def test_complaint_photos_are_private_to_resident_and_managers(self):
        image_buffer = io.BytesIO()
        Image.new("RGB", (1, 1), color="red").save(image_buffer, format="PNG")
        image_data = image_buffer.getvalue()

        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                resident = User.objects.create_user(
                    username="photoowner",
                    password="ResidentPassword!83",
                )
                other_resident = User.objects.create_user(
                    username="photoother",
                    password="OtherPassword!83",
                )
                complaint = Complaint.objects.create(
                    resident=resident,
                    title="Broken streetlight",
                    description="The light has been out for a week.",
                    category="lighting",
                    address="12 Main Street",
                    photo=SimpleUploadedFile(
                        "streetlight.png",
                        image_data,
                        content_type="image/png",
                    ),
                )
                photo_path = complaint.photo.name.split("/", 1)[1]
                photo_url = reverse("complaint-photo", args=[photo_path])

                self.client.force_authenticate(user=None)
                self.assertEqual(self.client.get(photo_url).status_code, 401)

                self.client.force_authenticate(user=other_resident)
                self.assertEqual(self.client.get(photo_url).status_code, 404)

                self.client.force_authenticate(user=resident)
                owner_response = self.client.get(photo_url)
                self.assertEqual(owner_response.status_code, 200)
                self.assertEqual(owner_response["Content-Type"], "image/png")
                self.assertIn("private", owner_response["Cache-Control"])
                self.assertEqual(
                    b"".join(owner_response.streaming_content),
                    image_data,
                )
                owner_response.close()

                manager = User.objects.create_user(
                    username="photomanager",
                    password="ManagerPassword!83",
                )
                UserProfile.objects.create(user=manager, role="manager")
                self.client.force_authenticate(user=manager)
                manager_response = self.client.get(photo_url)
                self.assertEqual(manager_response.status_code, 200)
                manager_response.close()

    def test_registration_creates_resident_and_login_works(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "newresident",
                "email": "resident@example.com",
                "password": "LongUniquePassphrase!83",
                "role": "manager",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        user = User.objects.get(username="newresident")
        self.assertTrue(user.check_password("LongUniquePassphrase!83"))
        self.assertEqual(user.profile.role, "resident")

        login = self.client.post(
            reverse("token_obtain_pair"),
            {"username": "newresident", "password": "LongUniquePassphrase!83"},
            format="json",
        )
        self.assertEqual(login.status_code, 200)

    def test_admin_can_review_all_complaints_and_update_status(self):
        admin = User.objects.create_user(username="civicadmin", password="AdminPassword!83")
        UserProfile.objects.create(user=admin, role="manager")
        resident = User.objects.create_user(username="resident", password="ResidentPassword!83")
        complaint = Complaint.objects.create(
            resident=resident,
            title="Broken streetlight",
            description="The light has been out for a week.",
            category="lighting",
            address="12 Main Street",
        )
        self.client.force_authenticate(user=admin)

        listing = self.client.get(reverse("complaint-list-create"))
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.data["results"][0]["resident"], "resident")
        self.assertEqual(
            listing.data["results"][0]["description"],
            "The light has been out for a week.",
        )

        status_response = self.client.patch(
            reverse("complaint-status-update", args=[complaint.id]),
            {"status": "review"},
            format="json",
        )
        self.assertEqual(status_response.status_code, 200)
        complaint.refresh_from_db()
        self.assertEqual(complaint.status, "review")

    def test_complaint_list_supports_search_filters_and_pagination(self):
        manager = User.objects.create_user(username="filtermanager", password="ManagerPassword!83")
        UserProfile.objects.create(user=manager, role="manager")
        Complaint.objects.create(
            resident=manager,
            title="Broken streetlight",
            description="The lamp is dark.",
            category="lighting",
            address="Oak Street",
        )
        Complaint.objects.create(
            resident=manager,
            title="Overflowing bin",
            description="Needs collection.",
            category="waste",
            address="Central Park",
        )
        self.client.force_authenticate(user=manager)

        response = self.client.get(
            reverse("complaint-list-create"),
            {"search": "lamp", "category": "lighting", "page_size": 1},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["title"], "Broken streetlight")

    def test_complaint_summary_is_manager_only_and_counts_categories(self):
        resident = User.objects.create_user(username="summaryresident", password="ResidentPassword!83")
        Complaint.objects.create(
            resident=resident,
            title="Broken streetlight",
            description="The lamp is dark.",
            category="lighting",
            address="Oak Street",
            latitude="40.712800",
            longitude="-74.006000",
        )

        self.client.force_authenticate(user=resident)
        self.assertEqual(
            self.client.get(reverse("complaint-summary")).status_code,
            403,
        )

        manager = User.objects.create_user(username="summarymanager", password="ManagerPassword!83")
        UserProfile.objects.create(user=manager, role="manager")
        self.client.force_authenticate(user=manager)
        response = self.client.get(reverse("complaint-summary"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["total"], 1)
        self.assertEqual(response.data["by_status"], {"new": 1})
        self.assertEqual(response.data["by_category"], {"lighting": 1})

    def test_complaint_coordinates_must_be_submitted_as_a_pair(self):
        resident = User.objects.create_user(username="locationresident", password="ResidentPassword!83")
        self.client.force_authenticate(user=resident)

        response = self.client.post(
            reverse("complaint-list-create"),
            {
                "title": "Damaged sidewalk",
                "description": "A paving stone is loose.",
                "category": "roads",
                "address": "Oak Street",
                "latitude": "40.712800",
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Provide both latitude and longitude", str(response.data))

    def test_staff_account_is_recognized_as_admin_with_resident_profile(self):
        admin = User.objects.create_user(
            username="staffadmin",
            password="AdminPassword!83",
            is_staff=True,
        )
        UserProfile.objects.create(user=admin, role="resident")
        self.client.force_authenticate(user=admin)

        response = self.client.get(reverse("current-user"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["role"], "manager")

    def test_resident_only_sees_own_complaints_and_cannot_change_status(self):
        resident = User.objects.create_user(username="resident", password="ResidentPassword!83")
        another_resident = User.objects.create_user(username="another", password="AnotherPassword!83")
        complaint = Complaint.objects.create(
            resident=another_resident,
            title="Overflowing bin",
            description="The public bin is full.",
            category="waste",
            address="Park entrance",
        )
        self.client.force_authenticate(user=resident)
        listing = self.client.get(reverse("complaint-list-create"))
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(len(listing.data["results"]), 0)

        status_response = self.client.patch(
            reverse("complaint-status-update", args=[complaint.id]),
            {"status": "resolved"},
            format="json",
        )
        self.assertEqual(status_response.status_code, 403)
