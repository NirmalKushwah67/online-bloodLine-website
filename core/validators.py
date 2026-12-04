from django.core.exceptions import ValidationError
from django.utils import timezone


def validate_adult_dob(dob):
    """Ensure a donor date of birth is not in the future and age is at least 18."""
    if not dob:
        return dob
    today = timezone.localdate()
    if dob > today:
        raise ValidationError("Date of birth cannot be in the future.")
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    if age < 18:
        raise ValidationError("You must be at least 18 years old to register as a blood donor.")
    return dob
