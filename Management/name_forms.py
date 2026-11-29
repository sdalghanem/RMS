from django import forms


class FullNameMixin:
    """Split the submitted name before existing model-field validation."""
    grandfather_field = "grand_name"

    def __init__(self, data=None, *args, **kwargs):
        if data is not None:
            data = data.copy()
            parts = data.get("full_name", "").split()
            names = ("first_name", "father_name", self.grandfather_field, "last_name")
            values = ["", "", "", ""]
            if 2 <= len(parts) <= 4:
                values = [parts[0], parts[1] if len(parts) >= 3 else "",
                          parts[2] if len(parts) == 4 else "", parts[-1]]
            for name, value in zip(names, values):
                data[name] = value
        super().__init__(data, *args, **kwargs)
        for name in ("first_name", "father_name", self.grandfather_field, "last_name"):
            self.fields[name].widget = forms.HiddenInput()

    def clean_full_name(self):
        parts = self.cleaned_data["full_name"].split()
        if not 2 <= len(parts) <= 4:
            raise forms.ValidationError("أدخل اسمًا من جزأين إلى أربعة أجزاء.")
        return " ".join(parts)

    def clean(self):
        data = super().clean()
        for name in ("first_name", "father_name", self.grandfather_field, "last_name"):
            if name in self.errors:
                self.add_error("full_name", self.errors.pop(name))
        return data
