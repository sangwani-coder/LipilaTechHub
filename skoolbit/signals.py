# signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import GuardianProfile, GuardianAssignment, SchoolProfile

User = get_user_model()

@receiver(post_save, sender=User)
def create_guardian_profile_and_assignment(sender, instance, created, **kwargs):
    """
    When a guardian-type User is created:
      1. Auto-create a GuardianProfile.
      2. If created within a school context, also create GuardianAssignment.
    """
    if not created or instance.role != "guardian":
        return

    # Step 1: Create the global GuardianProfile
    guardian_profile, _ = GuardianProfile.objects.get_or_create(user=instance)

    # Step 2: Handle optional auto-assignment if a school context is available
    school_id = getattr(instance, "_school_context", None)
    pupil = getattr(instance, "_pupil_context", None)

    if school_id:
        try:
            school = SchoolProfile.objects.get(id=school_id)
        except SchoolProfile.DoesNotExist:
            school = None

        if school:
            GuardianAssignment.objects.get_or_create(
                guardian=guardian_profile,
                school=school,
                student=pupil,  # can be None if not assigned to a specific pupil yet
            )


@receiver(post_save, sender=GuardianAssignment)
def generate_school_unique_code(sender, instance, created, **kwargs):
    if created and not instance.unique_code:
        instance.unique_code = f"{instance.school.id}-{instance.guardian.unique_code}"
        instance.save(update_fields=["unique_code"])
