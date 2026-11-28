from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.utils import timezone
from django.core.validators import MinValueValidator
from decimal import Decimal


def _user_school_ids(user):
    """Return every school linked to this user through the project's school roles."""
    school_ids = set()

    if not user or not user.pk:
        return school_ids

    school_admin = getattr(user, "school_admin", None)
    if school_admin:
        school_ids.add(school_admin.school_id)

    teacher = getattr(user, "teacher", None)
    if teacher:
        school_ids.add(teacher.school_id)

    student_login = getattr(user, "student_login", None)
    if student_login:
        school_ids.add(student_login.student.school_id)

    return school_ids


def _validate_user_school(user, school_id, field="user"):
    """A school user must not be linked to a different school's account."""
    linked_school_ids = _user_school_ids(user)
    if school_id and any(linked_id != school_id for linked_id in linked_school_ids):
        raise ValidationError({
            field: "This user is already associated with another school."
        })



class SchoolInfo(models.Model):
    # Basic information
    school_name = models.CharField(max_length=200, unique=True)
    school_address = models.TextField(blank=True, null=True)
    school_email = models.EmailField(blank=True, null=True)
    school_phone = models.CharField(max_length=20, blank=True, null=True)
    school_motto = models.CharField(max_length=255, blank=True, null=True)
    school_website = models.URLField(blank=True, null=True)

    # School images
    school_logo_url = models.URLField(
        blank=True,
        null=True
    )

    school_logo_public_id = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    school_image_url = models.URLField(
        blank=True,
        null=True
    )

    school_image_public_id = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )
    # School profile
    school_description = models.TextField(blank=True, null=True)
    mission = models.TextField(blank=True, null=True)
    vision = models.TextField(blank=True, null=True)
    school_achievements = models.TextField(blank=True, null=True)

    # Additional details
    school_type = models.CharField(max_length=50, blank=True, null=True)
    founded_year = models.PositiveIntegerField(blank=True, null=True)
    school_facilities = models.TextField(blank=True, null=True)
    admission_information = models.TextField(blank=True, null=True)

    # System information
    is_active = models.BooleanField(default=True)
    date_registered = models.DateTimeField(auto_now_add=True)
    slug = models.SlugField(
        max_length=220,
        unique=True,
        null=True,
        blank=True
    )

    def clean(self):
        if self.school_name:
            self.school_name = self.school_name.strip()

            if not self.school_name:
                raise ValidationError({
                    "school_name": "School name cannot be empty."
                })

        if self.founded_year and self.founded_year > timezone.now().year:
            raise ValidationError({
                "founded_year": "Founded year cannot be in the future."
            })

    def __str__(self):
        return self.school_name





class SchoolApplication(models.Model):

    PAYMENT_METHODS = [
        ('whatsapp', 'WhatsApp'),
        ('bank_transfer', 'Bank Transfer'),
    ]

    APPLICATION_STATUS = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('registered', 'Registered'),
    ]

    school = models.OneToOneField(
    SchoolInfo,
    on_delete=models.PROTECT,
    null=True,
    blank=True,
    related_name='application'
)

    school_name = models.CharField(max_length=200)
    contact_name = models.CharField(max_length=150)
    email = models.EmailField()
    whatsapp_number = models.CharField(max_length=20)
    school_address = models.TextField()

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHODS
    )
    # Official school contact information
    school_email = models.EmailField(blank=True, null=True)
    school_phone = models.CharField(max_length=20, blank=True, null=True)
    school_motto = models.CharField(max_length=255, blank=True, null=True)
    school_website = models.URLField(blank=True, null=True)

    #School Image

    school_logo_url = models.URLField(
        blank=True,
        null=True
    )

    school_logo_public_id = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    school_image_url = models.URLField(
        blank=True,
        null=True
    )

    school_image_public_id = models.CharField(
        max_length=255,
        blank=True,
        null=True
    )

    # School profile
    school_description = models.TextField(blank=True, null=True)
    mission = models.TextField(blank=True, null=True)
    vision = models.TextField(blank=True, null=True)
    school_achievements = models.TextField(blank=True, null=True)

    # Additional school information
    school_type = models.CharField(max_length=50, blank=True, null=True)
    founded_year = models.PositiveIntegerField(blank=True, null=True)
    school_facilities = models.TextField(blank=True, null=True)
    admission_information = models.TextField(blank=True, null=True)

    quoted_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    receipt = models.ImageField(
        upload_to='payment_receipts/',
        null=True,
        blank=True
    )

    receipt_public_id = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )

    receipt_format = models.CharField(
    max_length=10,
    null=True,
    blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=APPLICATION_STATUS,
        default='pending'
    )

    date_submitted = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()

        self.school_name = self.school_name.strip()
        self.contact_name = self.contact_name.strip()
        self.whatsapp_number = self.whatsapp_number.strip()

        if not self.school_name:
            raise ValidationError("School name is required.")

        if not self.contact_name:
            raise ValidationError("Contact name is required.")

        if not self.whatsapp_number:
            raise ValidationError("WhatsApp number is required.")

        if self.quoted_amount is not None and self.quoted_amount <= 0:
            raise ValidationError(
                "The quoted amount must be greater than zero."
            )

        if (
            self.payment_method == 'bank_transfer'
            and not self.receipt
            and not self.receipt_public_id
        ):
            raise ValidationError(
                "Please upload your bank transfer receipt."
            )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quoted_amount__gt=0),
                name='application_quoted_amount_positive'
            )
        ]

    def __str__(self):
        return self.school_name






class SchoolAdmin(models.Model):
    school = models.ForeignKey(
        SchoolInfo,
        on_delete=models.CASCADE,
        related_name="admins"
    )
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="school_admin"
    )
    must_change_password = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    date_added = models.DateTimeField(auto_now_add=True)

    def clean(self):
        if self.user_id:
            if self.user.is_superuser or self.user.is_staff:
                raise ValidationError({
                    "user": "A platform staff/superuser account cannot be assigned as a school administrator."
                })
            _validate_user_school(self.user, self.school_id)

        if self.school_id and not self.school.is_active:
            raise ValidationError({
                "school": "An inactive school cannot receive a new administrator."
            })

    def __str__(self):
        return f"{self.user.username} - {self.school.school_name}"




class SchoolDomain(models.Model):
    school = models.ForeignKey(SchoolInfo, on_delete=models.CASCADE, related_name="domains")
    domain = models.CharField(max_length=255, unique=True)
    is_primary = models.BooleanField(default=False)
    is_verified = models.BooleanField(default=False)
    date_added = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school"],
                condition=models.Q(is_primary=True),
                name="one_primary_domain_per_school",
            )
        ]

    def clean(self):
        if self.domain:
            self.domain = self.domain.strip().lower().rstrip(".")
            if self.domain.startswith(("http://", "https://")):
                raise ValidationError({"domain": "Enter a domain without http:// or https://."})
            if "/" in self.domain or ":" in self.domain or " " in self.domain:
                raise ValidationError({"domain": "Enter a hostname only, without paths, ports or spaces."})
            validator = RegexValidator(
                regex=r"^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(?:\.(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?))+$",                message="Enter a valid domain name, such as school.example.com.",
            )
            validator(self.domain)

        if self.is_primary and not self.is_verified:
            raise ValidationError({
                "is_primary": "A domain must be verified before becoming primary."
            })

    def __str__(self):
        return self.domain


class SchoolSubscription(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("active", "Active"),
        ("expired", "Expired"),
        ("suspended", "Suspended"),
        ("cancelled", "Cancelled"),
    ]

    school = models.ForeignKey(SchoolInfo, on_delete=models.CASCADE, related_name="subscriptions")
    start_date = models.DateField()
    expiry_date = models.DateField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    hosting_fee = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.00"))])
    date_created = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(expiry_date__gt=models.F("start_date")),
                name="subscription_expiry_after_start",
            ),
            models.CheckConstraint(
                condition=models.Q(hosting_fee__gte=0),
                name="subscription_fee_non_negative",
            ),
            models.UniqueConstraint(
                fields=["school"],
                condition=models.Q(status="active"),
                name="one_active_subscription_per_school",
            ),
        ]

    def clean(self):
        if self.start_date and self.expiry_date and self.expiry_date <= self.start_date:
            raise ValidationError({"expiry_date": "Expiry date must be after the start date."})
        if self.hosting_fee is not None and self.hosting_fee < 0:
            raise ValidationError({"hosting_fee": "Hosting fee cannot be negative."})

    def __str__(self):
        return f"{self.school.school_name} - {self.status}"





class SchoolPayment(models.Model):

    PAYMENT_TYPES = [
        ('setup', 'Website Setup'),
        ('hosting', 'Hosting'),
        ('domain', 'Domain Renewal'),
        ('extra', 'Extra Feature'),
    ]

    PAYMENT_STATUS = [
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
        ('refunded', 'Refunded'),
    ]

    PAYMENT_METHODS = [
        ('whatsapp', 'WhatsApp'),
        ('bank_transfer', 'Bank Transfer'),
    ]

    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHODS
    )

    application = models.ForeignKey(
        SchoolApplication,
        on_delete=models.PROTECT,
        related_name='payments',
        null=True,
        blank=True
    )

    school = models.ForeignKey(
        SchoolInfo,
        on_delete=models.PROTECT,
        related_name='payments',
        null=True,
        blank=True
    )

    payment_type = models.CharField(
        max_length=20,
        choices=PAYMENT_TYPES
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS,
        default='pending'
    )

    reference = models.CharField(
        max_length=100,
        unique=True,
        null=True,
        blank=True
    )

    payment_date = models.DateTimeField(
        null=True,
        blank=True
    )
    used_for_renewal = models.BooleanField(default=False)

    
    
    def clean(self):
        super().clean()

        if not self.application and not self.school:
            raise ValidationError(
                "A payment must belong to an application or a school."
            )

        if self.application and self.school:
            raise ValidationError(
                "A payment cannot belong to both an application and a school."
            )

        if self.amount is not None and self.amount <= 0:
            raise ValidationError(
                "Payment amount must be greater than zero."
            )

        if self.status == 'paid' and not self.payment_date:
            raise ValidationError(
                "Paid payments must have a payment date."
            )

        # Application payments
        if self.application:
            if self.payment_method != self.application.payment_method:
                raise ValidationError({
                    "payment_method": "Payment method must match the application."
                })

            if self.payment_type != 'setup':
                raise ValidationError({
                    "payment_type": "Application payments must be setup payments."
                })

            if self.amount != self.application.quoted_amount:
                raise ValidationError({
                    "amount": "Payment amount must match the application's quoted amount."
                })

        # Subscription renewal payments
        if self.used_for_renewal:
            if self.payment_type != 'hosting':
                raise ValidationError({
                    'used_for_renewal': 'Only hosting payments can be used for subscription renewal.'
                })

            if self.status != 'paid':
                raise ValidationError({
                    'used_for_renewal': 'Only confirmed payments can be used for renewal.'
                })

            if not self.school:
                raise ValidationError({
                    'school': 'A renewal payment must belong to a registered school.'
                })

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        application__isnull=False,
                        school__isnull=True
                    )
                    |
                    models.Q(
                        application__isnull=True,
                        school__isnull=False
                    )
                ),
                name='payment_application_or_school_only'
            ),

            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name='payment_amount_positive'
            ),
        ]


    def __str__(self):
        return f"{self.payment_type} - {self.amount}"







class SchoolFeature(models.Model):
    school = models.ForeignKey(SchoolInfo, on_delete=models.CASCADE, related_name="features")
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_enabled = models.BooleanField(default=True)
    date_added = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["school", "name"], name="unique_feature_per_school")
        ]

    def clean(self):
        if self.name:
            self.name = self.name.strip()
        if not self.name:
            raise ValidationError({"name": "Feature name cannot be empty."})

    def __str__(self):
        return f"{self.school.school_name} - {self.name}"


class SchoolSupportTicket(models.Model):
    PRIORITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("urgent", "Urgent"),
    ]
    STATUS_CHOICES = [
        ("open", "Open"),
        ("in_progress", "In Progress"),
        ("resolved", "Resolved"),
        ("closed", "Closed"),
    ]

    school = models.ForeignKey(SchoolInfo, on_delete=models.CASCADE, related_name="support_tickets")
    subject = models.CharField(max_length=200)
    message = models.TextField()
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default="medium")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="open")
    date_created = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date_created"]

    def clean(self):
        if not self.subject or not self.subject.strip():
            raise ValidationError({"subject": "Support ticket subject cannot be empty."})
        if not self.message or not self.message.strip():
            raise ValidationError({"message": "Support ticket message cannot be empty."})

    def __str__(self):
        return f"{self.school.school_name} - {self.subject}"


class SupportTicketReply(models.Model):
    ticket = models.ForeignKey(SchoolSupportTicket, on_delete=models.CASCADE, related_name="replies")
    sender = models.ForeignKey(User, on_delete=models.PROTECT, related_name="support_replies")
    message = models.TextField()
    is_from_platform = models.BooleanField(default=False)
    date_created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date_created"]

    def clean(self):
        if not self.message or not self.message.strip():
            raise ValidationError({"message": "Reply message cannot be empty."})

        if not self.sender_id or not self.ticket_id:
            return

        sender_is_platform = self.sender.is_staff or self.sender.is_superuser
        if self.is_from_platform and not sender_is_platform:
            raise ValidationError({
                "is_from_platform": "Only platform staff can send a platform reply."
            })
        if not self.is_from_platform:
            if sender_is_platform:
                raise ValidationError({
                    "is_from_platform": "Platform staff replies must be marked as platform replies."
                })
            _validate_user_school(self.sender, self.ticket.school_id, field="sender")
            if self.ticket.school_id not in _user_school_ids(self.sender):
                raise ValidationError({
                    "sender": "The sender must belong to the school that owns this ticket."
                })

    def __str__(self):
        return f"Reply to {self.ticket.subject}"


class SchoolActivityLog(models.Model):
    school = models.ForeignKey(SchoolInfo, on_delete=models.CASCADE, related_name="activity_logs")
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="school_activity_logs"
    )
    action = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    date_created = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date_created"]

    def clean(self):
        if not self.action or not self.action.strip():
            raise ValidationError({"action": "Activity action cannot be empty."})
        if self.user_id and self.school_id:
            if not (self.user.is_staff or self.user.is_superuser):
                _validate_user_school(self.user, self.school_id)
                if self.school_id not in _user_school_ids(self.user):
                    raise ValidationError({
                        "user": "The user must belong to this school to create its activity log."
                    })

    def __str__(self):
        return f"{self.school.school_name} - {self.action}"


class AcademicSession(models.Model):
    school = models.ForeignKey(SchoolInfo, on_delete=models.CASCADE, related_name="academic_sessions")
    name = models.CharField(max_length=9)
    is_current = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["school", "name"], name="unique_session_per_school"),
            models.UniqueConstraint(
                fields=["school"],
                condition=models.Q(is_current=True),
                name="one_current_session_per_school",
            ),
        ]

    def clean(self):
        if self.name:
            self.name = self.name.strip()
        if not self.name:
            raise ValidationError({"name": "Academic session name cannot be empty."})
        # Expected format: 2025/2026
        RegexValidator(
            regex=r"^\d{4}/\d{4}$",
            message="Enter the session in YYYY/YYYY format, for example 2025/2026.",
        )(self.name)

    def __str__(self):
        return self.name


class Term(models.Model):
    TERM_CHOICES = [
        ("First", "First Term"),
        ("Second", "Second Term"),
        ("Third", "Third Term"),
    ]

    school = models.ForeignKey(SchoolInfo, on_delete=models.CASCADE, related_name="terms")
    session = models.ForeignKey(AcademicSession, on_delete=models.CASCADE, related_name="terms")
    name = models.CharField(max_length=10, choices=TERM_CHOICES)
    is_current = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["session", "name"], name="unique_term_per_session"),
            models.UniqueConstraint(
                fields=["school"],
                condition=models.Q(is_current=True),
                name="one_current_term_per_school",
            ),
        ]

    def clean(self):
        if self.session_id and self.school_id:
            if self.session.school_id != self.school_id:
                raise ValidationError({"session": "This academic session does not belong to this school."})
        if self.is_current and self.session_id and not self.session.is_current:
            raise ValidationError({
                "session": "A term can only be current if its academic session is current."
            })

    def __str__(self):
        return f"{self.name} Term - {self.session.name}"


class SchoolClass(models.Model):
    name = models.CharField(max_length=100)
    school = models.ForeignKey(SchoolInfo, on_delete=models.CASCADE, related_name="classes")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["school", "name"], name="unique_class_per_school")
        ]

    def clean(self):
        if self.name:
            self.name = self.name.strip()
        if not self.name:
            raise ValidationError({"name": "Class name cannot be empty."})

    def __str__(self):
        return self.name


class Teacher(models.Model):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="teacher", null=True, blank=True
    )
    school = models.ForeignKey(SchoolInfo, on_delete=models.CASCADE, related_name="teachers")
    assigned_class = models.OneToOneField(
        SchoolClass,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="class_teacher",
    )
    gender = models.CharField(max_length=10, blank=True, default="")

    class Meta:
        db_table = "myapp_teacher"

    def clean(self):
        if self.assigned_class_id and self.school_id:
            if self.assigned_class.school_id != self.school_id:
                raise ValidationError({
                    "assigned_class": "This class does not belong to this teacher's school."
                })
        if self.user_id:
            if self.user.is_staff or self.user.is_superuser:
                raise ValidationError({"user": "Platform staff cannot be assigned as a school teacher."})
            _validate_user_school(self.user, self.school_id)

    def __str__(self):
        return self.user.get_username() if self.user_id else f"Teacher {self.pk or 'New'}"


class Student(models.Model):
    student_id = models.CharField(max_length=200)
    school = models.ForeignKey(SchoolInfo, on_delete=models.CASCADE, related_name="students")
    firstName = models.CharField(max_length=200)
    surname = models.CharField(max_length=200)
    middleName = models.CharField(max_length=200)
    email = models.EmailField(max_length=100)
    gender = models.CharField(max_length=10)
    attendance = models.BooleanField(default=True)
    assigned_class = models.ForeignKey(
        SchoolClass, on_delete=models.PROTECT, null=True, blank=True, related_name="students"
    )
    registrationDate = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "myapp_student"
        constraints = [
            models.UniqueConstraint(fields=["school", "student_id"], name="unique_student_id_per_school")
        ]

    def clean(self):
        for field in ("student_id", "firstName", "surname", "middleName", "gender"):
            value = getattr(self, field, None)
            if isinstance(value, str):
                setattr(self, field, value.strip())
        if not self.student_id:
            raise ValidationError({"student_id": "Student ID cannot be empty."})
        if self.assigned_class_id and self.school_id:
            if self.assigned_class.school_id != self.school_id:
                raise ValidationError({
                    "assigned_class": "This class does not belong to this student's school."
                })

    def __str__(self):
        return f"{self.firstName} {self.surname} ({self.student_id})"


class StudentLogin(models.Model):
    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name="login")
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_login")

    class Meta:
        db_table = "myapp_studentLogin"

    def clean(self):
        if self.user_id and self.student_id:
            if self.user.is_staff or self.user.is_superuser:
                raise ValidationError({"user": "Platform staff cannot be assigned as a student account."})
            _validate_user_school(self.user, self.student.school_id)
            if self.user_id and self.student_id:
                existing_teacher = getattr(self.user, "teacher", None)
                existing_admin = getattr(self.user, "school_admin", None)
                if existing_teacher or existing_admin:
                    raise ValidationError({
                        "user": "A school administrator or teacher account cannot also be a student account."
                    })

    def __str__(self):
        return f"Login for {self.student}"


class Subject(models.Model):
    SCHOOL_LEVEL_CHOICES = [
        ("Junior", "Junior"),
        ("Senior", "Senior"),
    ]

    name = models.CharField(max_length=100)
    school = models.ForeignKey(SchoolInfo, on_delete=models.CASCADE, related_name="subjects")
    school_level = models.CharField(max_length=10, choices=SCHOOL_LEVEL_CHOICES)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["school", "name", "school_level"],
                name="unique_subject_per_school_level",
            )
        ]

    def clean(self):
        if self.name:
            self.name = self.name.strip()
        if not self.name:
            raise ValidationError({"name": "Subject name cannot be empty."})

    def __str__(self):
        return self.name


class ClassSubject(models.Model):
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="class_subjects")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="class_subjects")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["school_class", "subject"], name="unique_subject_per_class")
        ]

    def clean(self):
        if self.school_class_id and self.subject_id:
            if self.school_class.school_id != self.subject.school_id:
                raise ValidationError({
                    "subject": "This subject does not belong to this class's school."
                })

    def __str__(self):
        return f"{self.school_class.name} - {self.subject.name}"


class TeacherSubject(models.Model):
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE, related_name="teacher_subjects")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE, related_name="teacher_subjects")

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["teacher", "subject"], name="unique_subject_per_teacher")
        ]

    def clean(self):
        if self.teacher_id and self.subject_id:
            if self.teacher.school_id != self.subject.school_id:
                raise ValidationError({
                    "subject": "This subject does not belong to the teacher's school."
                })

    def __str__(self):
        teacher_name = self.teacher.user.get_username() if self.teacher.user_id else f"Teacher {self.teacher_id}"
        return f"{teacher_name} - {self.subject.name}"


class StudentResult(models.Model):
    academic_term = models.ForeignKey(
    Term,
    on_delete=models.PROTECT,
    related_name="results",
    null=True,
    blank=True,)
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="results")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT)
    test = models.PositiveIntegerField(validators=[MinValueValidator(0)])
    exam = models.PositiveIntegerField(validators=[MinValueValidator(0)])
    total = models.PositiveIntegerField(validators=[MinValueValidator(0)])
    grade = models.CharField(max_length=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "subject", "academic_term"],
                name="unique_student_subject_result",
            )
        ]

    def clean(self):
        if self.student_id and self.subject_id:
            if self.student.school_id != self.subject.school_id:
                raise ValidationError({"subject": "This subject does not belong to the student's school."})
        if self.student_id and self.academic_term_id:
            if self.student.school_id != self.academic_term.school_id:
                raise ValidationError({
                    "academic_term": "This academic term does not belong to the student's school."
                })
        if self.subject_id and self.student_id and self.student.assigned_class_id:
            if not ClassSubject.objects.filter(
                school_class_id=self.student.assigned_class_id,
                subject_id=self.subject_id,
            ).exists():
                raise ValidationError({
                    "subject": "This subject is not assigned to the student's class."
                })
        if self.test is not None and self.exam is not None and self.total is not None:
            if self.total != self.test + self.exam:
                raise ValidationError({
                    "total": "Total must equal the test score plus the exam score."
                })
        if self.grade and self.grade.strip() != self.grade:
            self.grade = self.grade.strip()

    def __str__(self):
        return f"{self.student} - {self.subject} - {self.academic_term}"


class Student_attendance(models.Model):
    STATUS_CHOICES = [
        ("present", "Present"),
        ("absent", "Absent"),
    ]

    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name="Student_attendance"
    )
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "date"],
                name="unique_student_daily_attendance",
            )
        ]

    def clean(self):
        if self.status not in dict(self.STATUS_CHOICES):
            raise ValidationError({"status": "Choose a valid attendance status."})

    def __str__(self):
        return f"{self.student} - {self.date} - {self.status}"


class Timetable(models.Model):
    school_class = models.OneToOneField(
        SchoolClass, on_delete=models.CASCADE, related_name="timetable"
    )
    image = models.ImageField(upload_to="timetables/")
    uploaded_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.school_class.name} Timetable"


class SchoolSettings(models.Model):
    # Kept separately from SchoolInfo intentionally: these can be display/settings values.
    school_name = models.CharField(max_length=200)
    school_logo = models.ImageField(upload_to="school_logo/", blank=True, null=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    current_session = models.ForeignKey(
        AcademicSession, on_delete=models.PROTECT, related_name="school_settings"
    )
    current_term = models.ForeignKey(Term, on_delete=models.PROTECT, related_name="school_settings")
    school = models.OneToOneField(SchoolInfo, on_delete=models.CASCADE, related_name="settings")

    def clean(self):
        if self.school_name:
            self.school_name = self.school_name.strip()
        if not self.school_name:
            raise ValidationError({"school_name": "School settings name cannot be empty."})

        if self.school_id and self.current_session_id:
            if self.current_session.school_id != self.school_id:
                raise ValidationError({
                    "current_session": "This session does not belong to this school."
                })
            if not self.current_session.is_current:
                raise ValidationError({
                    "current_session": "Please select the current academic session."
                })

        if self.school_id and self.current_term_id:
            if self.current_term.school_id != self.school_id:
                raise ValidationError({"current_term": "This term does not belong to this school."})
            if not self.current_term.is_current:
                raise ValidationError({"current_term": "Please select the current academic term."})

        if self.current_session_id and self.current_term_id:
            if self.current_term.session_id != self.current_session_id:
                raise ValidationError({
                    "current_term": "This term does not belong to the selected session."
                })

    def __str__(self):
        return self.school_name





class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    date_sent = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    def __str__(self):
        return self.subject    