TARGET_CITIES = [
    'Indore',
    'Khargone',
    'Mhow (Dr. Ambedkar Nagar)',
    'Pithampur',
    'Dewas',
    'Ujjain',
    'Dhar',
]

CITY_CHOICES = [(city, city) for city in TARGET_CITIES]

# Compatible red cell (PRBC) donor blood groups for each recipient blood group
COMPATIBLE_DONOR_GROUPS = {
    'O-': {'O-'},
    'O+': {'O-', 'O+'},
    'A-': {'O-', 'A-'},
    'A+': {'O-', 'O+', 'A-', 'A+'},
    'B-': {'O-', 'B-'},
    'B+': {'O-', 'O+', 'B-', 'B+'},
    'AB-': {'O-', 'A-', 'B-', 'AB-'},
    'AB+': {'O-', 'O+', 'A-', 'A+', 'B-', 'B+', 'AB-', 'AB+'},
}


def is_blood_group_compatible(donor_blood_group, recipient_blood_group):
    """Return True if donor_blood_group red cells can be transfused to recipient_blood_group."""
    if not donor_blood_group or not recipient_blood_group:
        return False
    allowed = COMPATIBLE_DONOR_GROUPS.get(recipient_blood_group, set())
    return donor_blood_group in allowed


def build_city_choices(current_city=None, include_blank=False):
    """Return target city choices, preserving an existing legacy city when editing."""
    choices = list(CITY_CHOICES)
    if current_city and current_city not in TARGET_CITIES:
        choices.insert(0, (current_city, f"{current_city} (Existing)"))
    if include_blank:
        choices.insert(0, ('', 'Select City'))
    return choices
