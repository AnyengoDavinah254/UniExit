
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin


class UserManager(BaseUserManager):

    def create_user(self, username, email, password=None, **extra_fields):

        if not username:
            raise ValueError("A username is required.")

        if not email:
            raise ValueError("An email address is required.")

        email = self.normalize_email(email)

        user = self.model(
            username=username,
            email=email,
            **extra_fields
        )

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, username, email, password=None, **extra_fields):

        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError("A superuser must have is_staff=True.")

        if extra_fields.get('is_superuser') is not True:
            raise ValueError("A superuser must have is_superuser=True.")

        return self.create_user(username, email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):

    user_id = models.AutoField(primary_key=True)

    username = models.CharField(
        max_length=100,
        unique=True
    )

    email = models.EmailField(
        max_length=150,
        unique=True
    )

    is_active = models.BooleanField(default=True)

    is_staff = models.BooleanField(default=False)

    date_joined = models.DateTimeField(auto_now_add=True)

    password = models.CharField(max_length=255)

    objects = UserManager()

    USERNAME_FIELD = 'username'

    REQUIRED_FIELDS = ['email']

    class Meta:
        db_table = 'USER'

    def __str__(self):
        return self.username




class StaffProfile(models.Model):

    staff_id = models.AutoField(primary_key=True)

    user = models.OneToOneField(
        User,
        on_delete=models.PROTECT,
        db_column='user_id',
        related_name='staff_profile'
    )

    staff_number = models.CharField(
        max_length=50,
        unique=True
    )

    first_name = models.CharField(max_length=100)

    last_name = models.CharField(max_length=100)

    phone_number = models.CharField(max_length=20)

    employment_status = models.CharField(max_length=30)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'STAFF_PROFILE'

    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.staff_number})"



class StudentProfile(models.Model):

    student_id = models.AutoField(primary_key=True)

    user = models.OneToOneField(
        User,
        on_delete=models.PROTECT,
        db_column='user_id',
        related_name='student_profile'
    )

    registration_number = models.CharField(
        max_length=50,
        unique=True
    )

    first_name = models.CharField(max_length=100)

    last_name = models.CharField(max_length=100)

    programme = models.ForeignKey(
        'academics.Programme',
        on_delete=models.PROTECT,
        db_column='programme_id',
        related_name='students'
    )

    admission_year = models.PositiveSmallIntegerField()

    study_status = models.CharField(max_length=30)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'STUDENT_PROFILE'

    def __str__(self):
        return f"{self.registration_number} - {self.first_name} {self.last_name}"




