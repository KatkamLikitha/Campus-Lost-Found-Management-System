from django.conf import settings
from django.db import models


class Student(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='student_profile'
    )
    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    mobile = models.CharField(max_length=15)
    department = models.CharField(max_length=100)
    roll_number = models.CharField(max_length=30, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def student_name(self):
        return self.name

    @student_name.setter
    def student_name(self, value):
        self.name = value

    @property
    def mobile_number(self):
        return self.mobile

    @mobile_number.setter
    def mobile_number(self, value):
        self.mobile = value

    def __str__(self):
        return f"{self.name} ({self.roll_number})"


class Item(models.Model):
    CATEGORY_CHOICES = [
        ('Devices', [
            ('Electronics', 'Electronics'),
            ('Headphones', 'Headphones'),
            ('Laptop', 'Laptop'),
            ('Mobile', 'Mobile'),
        ]),
        ('Books & Stationery', [
            ('Books', 'Books'),
            ('Stationery', 'Stationery'),
        ]),
        ('Personal Items', [
            ('ID Card', 'ID Card'),
            ('Keys', 'Keys'),
            ('Wallet', 'Wallet'),
            ('Watch', 'Watch'),
        ]),
        ('Other', [
            ('Other', 'Other'),
        ]),
    ]

    TYPE_CHOICES = [
        ('Lost', 'Lost'),
        ('Found', 'Found'),
    ]

    STATUS_CHOICES = [
        ('Available', 'Available'),
        ('Claim Pending', 'Claim Pending'),
        ('Returned', 'Returned'),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='items'
    )
    item_name = models.CharField(max_length=100)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    description = models.TextField()
    image = models.ImageField(upload_to='items/', blank=True)
    location = models.CharField(max_length=150)
    item_date = models.DateField()
    item_type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Available'
    )
    reported_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    color = models.CharField(max_length=50, blank=True)
    brand = models.CharField(max_length=100, blank=True)
    condition = models.CharField(
        max_length=20,
        choices=[
            ('New', 'New'),
            ('Good', 'Good'),
            ('Used', 'Used'),
            ('Damaged', 'Damaged'),
        ],
        blank=True
    )
    identifying_features = models.CharField(max_length=255, blank=True)
    exact_spot = models.CharField(max_length=150, blank=True)
    additional_notes = models.CharField(max_length=255, blank=True)

    @property
    def date(self):
        return self.item_date

    @date.setter
    def date(self, value):
        self.item_date = value

    @property
    def created_at(self):
        return self.reported_at

    def __str__(self):
        return f"{self.item_name} - {self.item_type}"


class Claim(models.Model):
    CLAIM_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='claims'
    )
    item = models.ForeignKey(
        Item,
        on_delete=models.CASCADE,
        related_name='claims'
    )
    claim_description = models.TextField()
    contact_number = models.CharField(max_length=15)
    status = models.CharField(
        max_length=20,
        choices=CLAIM_STATUS_CHOICES,
        default='Pending'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    @property
    def claim_status(self):
        return self.status

    @claim_status.setter
    def claim_status(self, value):
        self.status = value

    @property
    def submitted_at(self):
        return self.created_at

    @submitted_at.setter
    def submitted_at(self, value):
        self.created_at = value

    def __str__(self):
        return f"{self.student.name} - {self.item.item_name}"