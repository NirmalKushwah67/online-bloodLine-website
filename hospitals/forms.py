from django import forms
from users.models import BLOOD_GROUP_CHOICES


def stock_field_name(blood_group):
    """Map a blood group code like 'AB+' to a safe HTML/form field name."""
    suffix = 'pos' if blood_group.endswith('+') else 'neg'
    return f"units_{blood_group[:-1]}_{suffix}"


class BloodStockBulkUpdateForm(forms.Form):
    def __init__(self, *args, stocks_by_group=None, **kwargs):
        super().__init__(*args, **kwargs)
        stocks_by_group = stocks_by_group or {}
        for code, label in BLOOD_GROUP_CHOICES:
            field_name = stock_field_name(code)
            initial_units = stocks_by_group[code].units_available if code in stocks_by_group else 0
            self.fields[field_name] = forms.IntegerField(
                min_value=0,
                required=True,
                initial=initial_units,
                label=code,
                widget=forms.NumberInput(
                    attrs={
                        'class': 'form-control',
                        'min': 0,
                        'step': 1,
                        'style': 'text-align: center; font-weight: 700; font-size: 1.1rem;',
                    }
                ),
                error_messages={
                    'required': f'Enter a whole number for {code}.',
                    'invalid': f'Units for {code} must be a whole number.',
                    'min_value': f'Units for {code} cannot be negative.',
                },
            )
            self.fields[field_name].blood_group = code
            self.fields[field_name].last_updated = (
                stocks_by_group[code].last_updated if code in stocks_by_group else None
            )

    def cleaned_units_by_group(self):
        return {
            code: self.cleaned_data[stock_field_name(code)]
            for code, _ in BLOOD_GROUP_CHOICES
        }
