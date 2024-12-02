from .models import UserSchool


def get_all_sponsors(self, school):
    sponsors = UserSchool.objects.filter(school=school, role="sponsor")
    return sponsors

def get_student_sponsored(self, sponsor):
    sponsored_students = UserSchool.objects.get(user=sponsor, role="sponsor").sponsored_students.all()
    return sponsored_students