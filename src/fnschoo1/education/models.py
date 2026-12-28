import re
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator

# students/models.py
# Create your models here.
from django.db import models
from django.db.models import Q
from django.utils.translation import gettext_lazy as _
from fnprofile.models import Fnuser

# Create your models here.


class StudentProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
        null=True,
    )

    name = models.CharField(
        _("Student Name"),
        max_length=64,
        null=True,
        blank=True,
        help_text=_("Student's Name"),
    )

    name_i18n = models.JSONField(
        _("Name"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Student's name."),
    )

    alias_i18n = models.JSONField(
        _("Alias"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Student's alias."),
    )

    student_id = models.CharField(
        _("Student ID"),
        max_length=64,
        unique=True,
        help_text=_("Unique student identification number"),
    )
    grade = models.CharField(
        _("Grade"),
        max_length=32,
        help_text=_("Grade level, e.g. 2024"),
    )
    class_name = models.CharField(
        _("Class"),
        max_length=32,
        help_text=_("Class name, e.g. Class 3"),
    )

    enrollment_date = models.DateField(
        _("Enrollment Date"),
        blank=True,
        null=True,
        help_text=_("Date of enrollment"),
    )

    nationality_i18n = models.JSONField(
        _("Nationality"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Nationality of the user"),
    )

    administrative_level_1_i18n = models.JSONField(
        _("Administrative Level 1"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 1 administrative division (e.g. province)"),
    )
    administrative_level_2_i18n = models.JSONField(
        _("Administrative Level 2"),
        default=dict,
        blank=True,
        null=True,
        help_text=_(
            "Level 2 administrative division (e.g. state / prefecture)"
        ),
    )
    administrative_level_3_i18n = models.JSONField(
        _("Administrative Level 3"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 3 administrative division (e.g. county / city)"),
    )
    administrative_level_4_i18n = models.JSONField(
        _("Administrative Level 4"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 4 administrative division (e.g. township)"),
    )
    administrative_level_5_i18n = models.JSONField(
        _("Administrative Level 5"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 5 administrative division (e.g. village group)"),
    )
    administrative_level_6_i18n = models.JSONField(
        _("Administrative Level 6 (Reserved)"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 6 administrative division (reserved)"),
    )

    household_note = models.TextField(
        _("Household Note"),
        max_length=512,
        blank=True,
        null=True,
        help_text=_("Household registration note"),
    )

    created_at = models.DateTimeField(
        _("Created At"),
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        _("Updated At"),
        auto_now=True,
    )

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = _("Student")
        verbose_name_plural = _("Students")

    def __str__(self):
        return f"{self.username} ({self.grade} {self.class_name})"


class TeacherProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="teacher_profile",
        null=True,
    )

    name = models.CharField(
        _("Teacher Name"),
        max_length=64,
        null=True,
        blank=True,
        help_text=_("Teacher's Name"),
    )

    name_i18n = models.JSONField(
        _("I18n Teacher Name"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Teacher's name (i18n) ."),
    )

    alias_i18n = models.JSONField(
        _("I18n Alias"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Teacher's alias. (i18n) ."),
    )

    school = models.ForeignKey(
        "School",
        on_delete=models.SET_NULL,
        verbose_name=_("Affiliated School"),
        related_name="teachers",
        blank=True,
        null=True,
        help_text=_("The school this teacher belongs to"),
    )
    teacher_certificate_number = models.CharField(
        _("Teacher Certificate Number"),
        max_length=64,
        blank=True,
        null=True,
        help_text=_("Teacher qualification certificate number"),
    )
    teacher_certificate_image = models.ImageField(
        _("Teacher Certificate Image"),
        upload_to="teacher_certificates/",
        blank=True,
        null=True,
        help_text=_("Upload teacher qualification certificate image"),
    )
    graduation_date = models.DateField(
        _("Graduation Date"),
        blank=True,
        null=True,
        help_text=_("Date of graduation"),
    )
    graduated_from = models.CharField(
        _("Graduated From"),
        max_length=512,
        blank=True,
        null=True,
        help_text=_("University or college graduated from"),
    )
    degree_certificate_number = models.CharField(
        _("Degree Certificate Number"),
        max_length=64,
        blank=True,
        null=True,
        unique=True,
        help_text=_("Degree certificate serial number"),
    )
    degree_certificate_image = models.ImageField(
        _("Degree Certificate Image"),
        upload_to="degree_certificates/",
        blank=True,
        null=True,
        help_text=_("Upload degree certificate image"),
    )
    graduation_certificate_number = models.CharField(
        _("Graduation Certificate Number"),
        max_length=64,
        blank=True,
        null=True,
        unique=True,
        help_text=_("Graduation certificate serial number"),
    )
    graduation_certificate_image = models.ImageField(
        _("Graduation Certificate Image"),
        upload_to="graduation_certificates/",
        blank=True,
        null=True,
        help_text=_("Upload graduation certificate image"),
    )
    major_category = models.CharField(
        _("Major Category"),
        max_length=128,
        blank=True,
        null=True,
        help_text=_("Broad major category, e.g. Science, Engineering"),
    )
    major_subcategory = models.CharField(
        _("Major Subcategory"),
        max_length=128,
        blank=True,
        null=True,
        help_text=_("Specific major, e.g. Computer Science"),
    )
    employment_date = models.DateField(
        _("Employment Date"),
        blank=True,
        null=True,
        help_text=_("Date when the teacher was employed"),
    )

    nationality_i18n = models.JSONField(
        _("Nationality"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Nationality of the user"),
    )

    administrative_level_1_i18n = models.JSONField(
        _("Administrative Level 1"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 1 administrative division (e.g. province)"),
    )
    administrative_level_2_i18n = models.JSONField(
        _("Administrative Level 2"),
        default=dict,
        blank=True,
        null=True,
        help_text=_(
            "Level 2 administrative division (e.g. state / prefecture)"
        ),
    )
    administrative_level_3_i18n = models.JSONField(
        _("Administrative Level 3"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 3 administrative division (e.g. county / city)"),
    )
    administrative_level_4_i18n = models.JSONField(
        _("Administrative Level 4"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 4 administrative division (e.g. township)"),
    )
    administrative_level_5_i18n = models.JSONField(
        _("Administrative Level 5"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 5 administrative division (e.g. village group)"),
    )
    administrative_level_6_i18n = models.JSONField(
        _("Administrative Level 6 (Reserved)"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 6 administrative division (reserved)"),
    )

    household_note = models.TextField(
        _("Household Note"),
        max_length=512,
        blank=True,
        null=True,
        help_text=_("Household registration note"),
    )

    created_at = models.DateTimeField(
        _("Created At"),
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        _("Updated At"),
        auto_now=True,
    )

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = _("Teacher")
        verbose_name_plural = _("Teachers")

    def __str__(self):
        return self.name or self.user.username

    def get_full_name(self, request):
        language_code = getattr(request, "LANGUAGE_CODE", "en-us")
        full_name = None

        if self.name_i18n:
            full_name = self.name_i18n.get(language_code)
        elif self.name:
            full_name = name
        else:
            full_name = self.user.get_full_name(request)

        return full_name


class Course(models.Model):
    teacher_profile = models.ForeignKey(
        TeacherProfile,
        on_delete=models.CASCADE,
        verbose_name=_("Teacher"),
        related_name="courses",
        help_text=_("Teacher who teaches this course"),
    )
    grade = models.CharField(
        _("Grade"),
        max_length=32,
        help_text=_("Target grade level, e.g. 2024"),
    )
    subject = models.CharField(
        _("Subject"),
        max_length=128,
        help_text=_("Subject name, e.g. Mathematics, Chinese"),
    )
    semester = models.CharField(
        _("Semester"),
        max_length=16,
        blank=True,
        null=True,
        help_text=_("Semester, e.g. 2024-2025-1 or 2024 Fall"),
    )
    topic = models.CharField(
        _("Topic"),
        max_length=256,
        help_text=_("Lesson topic or title"),
    )
    lesson_plan_file = models.FileField(
        _("Lesson Plan File"),
        upload_to="lesson_plans/%Y/%m/",
        blank=True,
        null=True,
        help_text=_("Upload lesson plan file (PDF, Word, etc.)"),
    )
    presentation_file = models.FileField(
        _("Presentation File"),
        upload_to="presentations/%Y/%m/",
        blank=True,
        null=True,
        help_text=_("Upload presentation file (PPT, PDF, etc.)"),
    )
    teaching_material_file = models.FileField(
        _("Teaching Material File"),
        upload_to="teaching_materials/%Y/%m/",
        blank=True,
        null=True,
        help_text=_("Upload other teaching materials"),
    )

    created_at = models.DateTimeField(
        null=True, auto_now_add=True, verbose_name=_("Time of creating.")
    )

    updated_at = models.DateTimeField(
        null=True, auto_now=True, verbose_name=_("Time of updating.")
    )

    remark = models.TextField(
        _("Remark"),
        blank=True,
        null=True,
        help_text=_("Course remarks or notes"),
    )

    class Meta:
        verbose_name = _("Course")
        verbose_name_plural = _("Courses")
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.subject} - {self.topic} ({self.grade})"


class TeacherLeave(models.Model):
    STATUS_CHOICES = (
        ("pending", _("Pending")),
        ("approved", _("Approved")),
        ("rejected", _("Rejected")),
    )

    teacher_profile = models.ForeignKey(
        TeacherProfile,
        on_delete=models.CASCADE,
        verbose_name=_("Teacher"),
        related_name="leaves",
        help_text=_("Teacher requesting leave"),
    )

    start_datetime = models.DateTimeField(
        _("Start Time"),
        help_text=_("Leave start date and time"),
    )
    end_datetime = models.DateTimeField(
        _("End Time"),
        help_text=_("Leave end date and time"),
    )

    reason = models.TextField(
        _("Reason"),
        help_text=_("Reason for leave"),
    )
    approver_profile = models.ForeignKey(
        TeacherProfile,
        on_delete=models.SET_NULL,
        verbose_name=_("Approver"),
        related_name="approved_leaves",
        blank=True,
        null=True,
        help_text=_("Teacher who approves this leave"),
    )
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
        help_text=_("Leave approval status"),
    )
    remark = models.TextField(
        _("Remark"),
        blank=True,
        null=True,
        help_text=_("Additional remarks or notes"),
    )

    created_at = models.DateTimeField(
        _("Created At"),
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        _("Updated At"),
        auto_now=True,
    )

    class Meta:
        verbose_name = _("Teacher's Leave")
        verbose_name_plural = _("Teachers' Leaves")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.teacher} - {self.start_datetime.date()} to {self.end_datetime.date()}"


class TeacherTraining(models.Model):
    teacher_profile = models.ForeignKey(
        TeacherProfile,
        on_delete=models.CASCADE,
        verbose_name=_("Teacher"),
        related_name="trainings",
        help_text=_("Teacher participating in training"),
    )
    training_notice_file = models.FileField(
        _("Training Notice File"),
        upload_to="training_notices/%Y/%m/",
        blank=True,
        null=True,
        help_text=_("Upload training notice file (PDF, Word, etc.)"),
    )
    start_datetime = models.DateTimeField(
        _("Start Time"),
        help_text=_("Training start date and time"),
    )
    end_datetime = models.DateTimeField(
        _("End Time"),
        help_text=_("Training end date and time"),
    )
    training_image = models.ImageField(
        _("Training Image"),
        upload_to="training_images/%Y/%m/",
        blank=True,
        null=True,
        help_text=_("Upload training participation photo"),
    )
    training_hours = models.DecimalField(
        _("Training Hours"),
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text=_("Total training hours"),
    )
    remark = models.TextField(
        _("Remark"),
        blank=True,
        null=True,
        help_text=_("Additional remarks or notes"),
    )
    created_at = models.DateTimeField(
        _("Created At"),
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        _("Updated At"),
        auto_now=True,
    )

    class Meta:
        verbose_name = _("Teacher Training")
        verbose_name_plural = _("Teacher Trainings")
        ordering = ["-start_datetime"]

    def __str__(self):
        return f"{self.teacher_profile} - {self.start_datetime.date()}"


class School(models.Model):
    name = models.CharField(
        _("School Name"),
        max_length=256,
        help_text=_("School name"),
    )

    creator = models.ForeignKey(
        TeacherProfile,
        on_delete=models.CASCADE,
        verbose_name=_("Creator"),
        related_name="created_schools",
        help_text=_("Teacher who created this school record"),
    )

    name_i18n = models.JSONField(
        _("Public Name"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("School Public Name."),
    )

    principal = models.ForeignKey(
        TeacherProfile,
        on_delete=models.SET_NULL,
        verbose_name=_("Principal"),
        related_name="principaled_school",
        blank=True,
        null=True,
        help_text=_("Headmaster / principal of the school"),
    )
    party_secretary = models.ForeignKey(
        TeacherProfile,
        on_delete=models.SET_NULL,
        verbose_name=_("Party Secretary"),
        related_name="secretary_school",
        blank=True,
        null=True,
        help_text=_("Party secretary of the school"),
    )

    vice_principal_academics = models.ForeignKey(
        TeacherProfile,
        on_delete=models.SET_NULL,
        verbose_name=_("Vice Principal of Academics"),
        related_name="vp_academics_school",
        blank=True,
        null=True,
        help_text=_(
            "In charge of curriculum, teaching research, teaching quality"
        ),
    )
    vice_principal_student_affairs = models.ForeignKey(
        TeacherProfile,
        on_delete=models.SET_NULL,
        verbose_name=_("Vice Principal of Student Affairs"),
        related_name="vp_student_affairs_school",
        blank=True,
        null=True,
        help_text=_(
            "In charge of student moral education, discipline, class advisor management"
        ),
    )
    vice_principal_logistics = models.ForeignKey(
        TeacherProfile,
        on_delete=models.SET_NULL,
        verbose_name=_("Vice Principal of Logistics"),
        related_name="vp_logistics_school",
        blank=True,
        null=True,
        help_text=_("In charge of cafeteria, dormitory, security, maintenance"),
    )
    vice_principal_administration = models.ForeignKey(
        TeacherProfile,
        on_delete=models.SET_NULL,
        verbose_name=_("Vice Principal of Administration"),
        related_name="vp_administration_school",
        blank=True,
        null=True,
        help_text=_("In charge of HR, office, archives, attendance"),
    )
    vice_principal_research = models.ForeignKey(
        TeacherProfile,
        on_delete=models.SET_NULL,
        verbose_name=_("Vice Principal of Research"),
        related_name="vp_research_school",
        blank=True,
        null=True,
        help_text=_("In charge of research projects, teacher training"),
    )
    director_of_information_center = models.ForeignKey(
        TeacherProfile,
        on_delete=models.SET_NULL,
        verbose_name=_("Director of Information Center"),
        related_name="directed_info_center_school",
        blank=True,
        null=True,
        help_text=_("Director of the school's information center"),
    )
    established_date = models.DateField(
        _("Established Date"),
        help_text=_("Date when the school was founded"),
    )
    abolished_date = models.DateField(
        _("Abolished Date"),
        blank=True,
        null=True,
        help_text=_("Date when the school was abolished, if applicable"),
    )
    description = models.TextField(
        _("Description"),
        blank=True,
        null=True,
        help_text=_("Brief introduction of the school"),
    )

    emblem = models.ImageField(
        _("Emblem"),
        upload_to="school_emblems/",
        blank=True,
        null=True,
        help_text=_("School emblem or badge image"),
    )

    school_motto = models.CharField(
        _("School Motto"),
        max_length=512,
        blank=True,
        null=True,
        help_text=_("School motto or teaching philosophy"),
    )
    learning_motto = models.CharField(
        _("Learning Motto"),
        max_length=512,
        blank=True,
        null=True,
        help_text=_("Learning motto or academic atmosphere"),
    )

    superior_organization = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        verbose_name=_("Superior Organization"),
        related_name="subordinate_schools",
        blank=True,
        null=True,
        help_text=_("Higher-level school or education department"),
    )

    nationality_i18n = models.JSONField(
        _("Nationality"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Nationality of the user"),
    )

    administrative_level_1_i18n = models.JSONField(
        _("Administrative Level 1"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 1 administrative division (e.g. province)"),
    )
    administrative_level_2_i18n = models.JSONField(
        _("Administrative Level 2"),
        default=dict,
        blank=True,
        null=True,
        help_text=_(
            "Level 2 administrative division (e.g. state / prefecture)"
        ),
    )
    administrative_level_3_i18n = models.JSONField(
        _("Administrative Level 3"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 3 administrative division (e.g. county / city)"),
    )
    administrative_level_4_i18n = models.JSONField(
        _("Administrative Level 4"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 4 administrative division (e.g. township)"),
    )
    administrative_level_5_i18n = models.JSONField(
        _("Administrative Level 5"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 5 administrative division (e.g. village group)"),
    )
    administrative_level_6_i18n = models.JSONField(
        _("Administrative Level 6 (Reserved)"),
        default=dict,
        blank=True,
        null=True,
        help_text=_("Level 6 administrative division (reserved)"),
    )

    household_note = models.TextField(
        _("Household Note"),
        max_length=512,
        blank=True,
        null=True,
        help_text=_("Household registration note"),
    )

    is_active = models.BooleanField(
        _("Active"),
        default=True,
        help_text=_("Whether this school is active"),
    )
    activation_status_remark = models.TextField(
        _("Activation Remark"),
        blank=True,
        null=True,
        help_text=_(
            "Remark explaining why the school's active status was changed"
        ),
    )
    created_at = models.DateTimeField(
        _("Created At"),
        auto_now_add=True,
    )
    updated_at = models.DateTimeField(
        _("Updated At"),
        auto_now=True,
    )

    class Meta:
        ordering = ["updated_at"]
        verbose_name = _("School")
        verbose_name_plural = _("Schools")

    def __str__(self):
        return self.name

    def get_managers(self):
        managers = [
            self.creator,
            self.principal,
            self.party_secretary,
            self.vice_principal_academics,
            self.vice_principal_student_affairs,
            self.vice_principal_logistics,
            self.vice_principal_administration,
            self.vice_principal_research,
            self.director_of_information_center,
        ]
        _managers = []
        for manager in managers:
            _user = getattr(manager, "user", None)
            if _user:
                _managers.append((manager, _user))
        managers = _managers
        return managers


# The end.
