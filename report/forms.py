from django import forms
from django.contrib.auth import get_user_model
from .models import Student, Item, Claim

User = get_user_model()


class StudentForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        required=True,
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        required=True,
    )

    class Meta:
        model = Student
        fields = [
            'name',
            'email',
            'mobile',
            'department',
            'roll_number',
        ]

    def clean(self):
        cleaned = super().clean()
        password = cleaned.get('password')
        confirm_password = cleaned.get('confirm_password')
        if password or confirm_password:
            if password != confirm_password:
                self.add_error('confirm_password', 'Passwords do not match.')
        return cleaned

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if Student.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_roll_number(self):
        roll_number = self.cleaned_data.get('roll_number', '').strip()
        if Student.objects.filter(roll_number__iexact=roll_number).exists():
            raise forms.ValidationError('This roll number is already registered.')
        return roll_number

    def save(self, commit=True):
        student = super().save(commit=False)
        password = self.cleaned_data.get('password')

        if password:
            base_username = student.email.split('@')[0].strip().replace('.', '_') or 'student'
            username = base_username
            counter = 1
            while User.objects.filter(username__iexact=username).exists():
                username = f'{base_username}{counter}'
                counter += 1

            user = User.objects.create_user(
                username=username,
                email=student.email,
                password=password,
            )
            student.user = user

        if commit:
            student.save()
        return student


class LoginForm(forms.Form):
    username_or_email = forms.CharField(label='Email or Username')
    password = forms.CharField(widget=forms.PasswordInput)


class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = [
            'item_name',
            'image',
            'description',
            'category',
            'color',
            'brand',
            'condition',
            'identifying_features',
            'location',
            'exact_spot',
            'item_date',
            'item_type',
            'additional_notes',
        ]
        widgets = {
            'item_name': forms.TextInput(attrs={
                'placeholder': 'e.g., Samsung Galaxy Phone'
            }),
            'description': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Describe the item and any distinguishing details.'
            }),
            'color': forms.TextInput(attrs={
                'placeholder': 'e.g., Black'
            }),
            'brand': forms.TextInput(attrs={
                'placeholder': 'e.g., Samsung, Apple, Nike'
            }),
            'condition': forms.Select(),
            'identifying_features': forms.TextInput(attrs={
                'placeholder': 'e.g., Blue cover, small scratch'
            }),
            'location': forms.TextInput(attrs={
                'placeholder': 'e.g., College Library'
            }),
            'exact_spot': forms.TextInput(attrs={
                'placeholder': 'e.g., Second floor, near entrance'
            }),
            'item_date': forms.DateInput(attrs={
                'type': 'date'
            }),
            'additional_notes': forms.TextInput(attrs={
                'placeholder': 'Any other useful information (optional)'
            }),
        }


class ClaimForm(forms.ModelForm):
    class Meta:
        model = Claim
        fields = [
            'claim_description',
            'contact_number',
        ]
        widgets = {
            'claim_description': forms.Textarea(
                attrs={
                    'rows': 4,
                    'placeholder': 'Explain why this item belongs to you.',
                }
            ),
        }