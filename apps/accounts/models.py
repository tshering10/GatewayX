from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Custom user model.

    Extends Django's AbstractUser so that project-specific fields (e.g.
    merchant profile details) can be added later without swapping the
    user model again.
    """

    class Meta:
        db_table = "users"
