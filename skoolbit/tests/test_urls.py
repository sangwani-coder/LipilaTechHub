from django.test import SimpleTestCase
from django.urls import reverse, resolve


class SkoolbitURLsTest(SimpleTestCase):
    def test_static_and_list_routes_resolve(self):
        routes = [
            ("event_list", {}),
            ("event_create", {}),
            ("teacher_list", {}),
            ("teacher_create", {}),
            ("user_list", {}),
            ("user_create", {}),
            ("student_list", {}),
            ("subject_list", {}),
            ("fee_list", {}),
            ("session_list", {}),
            ("term_list", {}),
            ("classlevel_list", {}),
            ("index", {}),
            ("dashboard", {}),
            ("role_selection", {}),
            ("teacher_dashboard", {}),
            ("student_dashboard", {}),
            ("guardian_dashboard", {}),
        ]

        for name, kwargs in routes:
            url = reverse(name, kwargs=kwargs or None)
            resolver = resolve(url)
            self.assertEqual(resolver.url_name, name, f"{name} did not resolve correctly")

    def test_detail_edit_delete_routes_resolve_with_pk(self):
        # supply a sample pk for routes that require it
        pk_kwargs = {"pk": 1}
        routes_with_pk = [
            "events:".replace("events:", "") , # placeholder (not used)
            "event_update",
            "event_delete",
            "teacher_update",
            "teacher_delete",
            "teacher_detail",
            "user_detail",
            "user_update",
            "user_delete",
            "student_detail",
            "student_update",
            "student_delete",
            "subjects:".replace("subjects:", ""), # placeholder (not used)
            "subject_update",
            "fees:create".replace("fees:create", "fee_list"), # placeholder to avoid NoReverseMatch
            "fee_update",
            "sessions:create".replace("sessions:create", "session_list"), # placeholder
            "session_update",
            "terms:create".replace("terms:create", "term_list"), # placeholder
            "term_update",
            "classlevel_create".replace("classlevel_create", "classlevel_create"), # keep name
            "classlevel_update",
            "school_profile_update",
        ]

        # clean the list to only valid names present in skoolbit/urls.py
        valid_names = [
            "event_update", "event_delete",
            "teacher_update", "teacher_delete", "teacher_detail",
            "user_detail", "user_update", "user_delete",
            "student_detail", "student_update", "student_delete",
            "subject_update",
            "fee_update",
            "session_update",
            "term_update",
            "classlevel_create", "classlevel_update",
            "school_profile_update",
        ]

        for name in valid_names:
            url = reverse(name, kwargs=pk_kwargs)
            resolver = resolve(url)
            self.assertEqual(resolver.url_name, name, f"{name} with pk did not resolve correctly")