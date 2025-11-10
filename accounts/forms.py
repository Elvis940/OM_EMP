from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
import re

from accounts.models import CustomUser, Employee, SiteSettings
User = get_user_model()

class AdminRegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(required=True, max_length=30)
    last_name = forms.CharField(required=True, max_length=30)
    employee_id = forms.CharField(required=True, max_length=20)
    station = forms.ChoiceField(choices=[
        ('', 'Select station'),
        ('Musanze', 'Musanze'),
        ('Gisenyi', 'Gisenyi'),
        ('Mahoko', 'Mahoko'),
        ('Mukamira', 'Mukamira'),
        ('Kabaya', 'Kabaya'),
        ('Ngororero', 'Ngororero'),
        ('Kidaho', 'Kidaho'),
        ('Pfunda', 'Pfunda'),
    ], required=True)
    position = forms.ChoiceField(choices=[
        ('', 'Select position'),
        ('HR', 'HR Manager'),
        ('General Manager', 'General Manager'),
        ('Operations Manager', 'Operations Manager'),
        ('Station Manager', 'Station Manager'),
    ], required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'employee_id', 
                 'station', 'position', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.employee_id = self.cleaned_data['employee_id']
        user.station = self.cleaned_data['station']
        user.user_type = 'ADMIN'  # Set as admin
        user.is_staff = True
        if commit:
            user.save()
        return user


# In forms.py - update StaffRegistrationForm
class StaffRegistrationForm(UserCreationForm):
    # Personal Information
    first_name = forms.CharField(
        required=True,
        max_length=30,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter first name'
        })
    )
    last_name = forms.CharField(
        required=True,
        max_length=30,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter last name'
        })
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter email address'
        })
    )
    
    # Staff Information
    employee_id = forms.CharField(
        required=True,
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter staff ID'
        })
    )
    
    # Contact Information
    phone_number = forms.CharField(
        required=True,
        max_length=15,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter phone number (e.g., +2507XXXXXXXX)'
        })
    )
    
    # Personal Details
    gender = forms.ChoiceField(
        required=True,
        choices=User.GENDER_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    home_location = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Enter home address/location',
            'rows': 3
        })
    )
    
    # UPDATED: New Salary Fields
    salary_daily = forms.DecimalField(
        required=False,
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control salary-field',
            'placeholder': 'Enter daily salary in Rwandan Francs',
            'min': '0',
            'step': '1000'
        })
    )
    
    salary_monthly = forms.DecimalField(
        required=False,
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control salary-field',
            'placeholder': 'Enter monthly salary in Rwandan Francs',
            'min': '0',
            'step': '1000'
        })
    )
    
    # Station and Role Information
    station = forms.ChoiceField(
        required=False,  # Changed to not required initially
        choices=[
            ('', 'Select station'),
            ('Musanze', 'Musanze'),
            ('Gisenyi', 'Gisenyi'),
            ('Mahoko', 'Mahoko'),
            ('Mukamira', 'Mukamira'),
            ('Kabaya', 'Kabaya'),
            ('Ngororero', 'Ngororero'),
            ('Kidaho', 'Kidaho'),
            ('Pfunda', 'Pfunda'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control station-field',
            'disabled': 'disabled'  # Initially disabled
        })
    )
    
    user_type = forms.ChoiceField(
        required=True,
        choices=[
            ('STATION_MANAGER', 'Station Manager'),
            ('ACCOUNTANT', 'Accountant Officer'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control',
            'id': 'user_type_select'  # Added ID for JavaScript
        })
    )

    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'email', 'employee_id',
            'phone_number', 'gender', 'home_location', 
            'salary_daily', 'salary_monthly',  # Updated fields
            'station', 'user_type', 'password1', 'password2'
        ]

    def clean(self):
        cleaned_data = super().clean()
        user_type = cleaned_data.get('user_type')
        station = cleaned_data.get('station')
        salary_daily = cleaned_data.get('salary_daily')
        salary_monthly = cleaned_data.get('salary_monthly')
        
        # Station validation based on user type
        if user_type == 'STATION_MANAGER' and not station:
            self.add_error('station', "Station is required for Station Managers.")
        
        if user_type == 'ACCOUNTANT' and station:
            # Clear station for accountants
            cleaned_data['station'] = None
        
        # Salary validation - at least one salary field should be provided
        if not salary_daily and not salary_monthly:
            raise forms.ValidationError("Please provide either daily or monthly salary.")
        
        # Ensure salary values are positive if provided
        if salary_daily and salary_daily < 0:
            self.add_error('salary_daily', "Daily salary cannot be negative.")
        
        if salary_monthly and salary_monthly < 0:
            self.add_error('salary_monthly', "Monthly salary cannot be negative.")
        
        return cleaned_data

    def clean_user_type(self):
        user_type = self.cleaned_data.get('user_type')
        
        # Check if accountant already exists
        if user_type == 'ACCOUNTANT' and User.objects.filter(user_type='ACCOUNTANT', is_active=True).exists():
            raise forms.ValidationError("An active Accountant Officer already exists. Only one accountant is allowed.")
        
        return user_type

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['employee_id']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']
        user.employee_id = self.cleaned_data['employee_id']
        user.phone_number = self.cleaned_data['phone_number']
        user.gender = self.cleaned_data['gender']
        user.home_location = self.cleaned_data['home_location']
        user.salary_daily = self.cleaned_data['salary_daily']
        user.salary_monthly = self.cleaned_data['salary_monthly']
        user.station = self.cleaned_data['station'] if self.cleaned_data['user_type'] == 'STATION_MANAGER' else None
        user.user_type = self.cleaned_data['user_type']
        user.is_staff = True
        
        if commit:
            user.save()
        return user

# In forms.py - update StaffEditForm
class StaffEditForm(forms.ModelForm):
    """Form for editing staff members (without password)"""
    
    # ADD THE SAME SALARY FIELDS AND LOGIC AS ABOVE
    salary_daily = forms.DecimalField(
        required=False,
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control salary-field',
            'placeholder': 'Enter daily salary in Rwandan Francs',
            'min': '0',
            'step': '1000'
        })
    )
    
    salary_monthly = forms.DecimalField(
        required=False,
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control salary-field',
            'placeholder': 'Enter monthly salary in Rwandan Francs',
            'min': '0',
            'step': '1000'
        })
    )
    
    station = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'Select station'),
            ('Musanze', 'Musanze'),
            ('Gisenyi', 'Gisenyi'),
            ('Mahoko', 'Mahoko'),
            ('Mukamira', 'Mukamira'),
            ('Kabaya', 'Kabaya'),
            ('Ngororero', 'Ngororero'),
            ('Kidaho', 'Kidaho'),
            ('Pfunda', 'Pfunda'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control station-field'
        })
    )

    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'email', 'employee_id',
            'phone_number', 'gender', 'home_location', 
            'salary_daily', 'salary_monthly',  # Updated fields
            'station', 'user_type', 'is_active'
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter first name'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter last name'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter email address'
            }),
            'employee_id': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter staff ID'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter phone number (e.g., +2507XXXXXXXX)'
            }),
            'gender': forms.Select(attrs={
                'class': 'form-control'
            }),
            'home_location': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter home address/location',
                'rows': 3
            }),
            'user_type': forms.Select(attrs={
                'class': 'form-control',
                'id': 'user_type_select'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        user_type = cleaned_data.get('user_type')
        station = cleaned_data.get('station')
        salary_daily = cleaned_data.get('salary_daily')
        salary_monthly = cleaned_data.get('salary_monthly')
        
        # Station validation based on user type
        if user_type == 'STATION_MANAGER' and not station:
            self.add_error('station', "Station is required for Station Managers.")
        
        if user_type == 'ACCOUNTANT' and station:
            # Clear station for accountants
            cleaned_data['station'] = None
        
        # Salary validation
        if not salary_daily and not salary_monthly:
            raise forms.ValidationError("Please provide either daily or monthly salary.")
        
        if salary_daily and salary_daily < 0:
            self.add_error('salary_daily', "Daily salary cannot be negative.")
        
        if salary_monthly and salary_monthly < 0:
            self.add_error('salary_monthly', "Monthly salary cannot be negative.")
        
        return cleaned_data

    def clean_user_type(self):
        user_type = self.cleaned_data.get('user_type')
        current_user_type = self.instance.user_type
        
        # If changing to accountant, check if one already exists
        if (user_type == 'ACCOUNTANT' and current_user_type != 'ACCOUNTANT' and 
            User.objects.filter(user_type='ACCOUNTANT', is_active=True).exclude(pk=self.instance.pk).exists()):
            raise forms.ValidationError("An active Accountant Officer already exists. Only one accountant is allowed.")
        
        return user_type


class StaffPasswordResetForm(forms.Form):
    """Form for resetting staff password"""
    new_password1 = forms.CharField(
        label="New password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter new password'
        }),
        help_text="Your password must contain at least 8 characters."
    )
    new_password2 = forms.CharField(
        label="Confirm new password",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm new password'
        })
    )

    def clean_new_password2(self):
        password1 = self.cleaned_data.get('new_password1')
        password2 = self.cleaned_data.get('new_password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("The two password fields didn't match.")
        return password2


class StaffSearchForm(forms.Form):
    """Form for searching staff members"""
    search_query = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search by name, staff ID, email, or phone...'
        })
    )
    station_filter = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'All Stations'),
            ('Musanze', 'Musanze'),
            ('Gisenyi', 'Gisenyi'),
            ('Mahoko', 'Mahoko'),
            ('Mukamira', 'Mukamira'),
            ('Kabaya', 'Kabaya'),
            ('Ngororero', 'Ngororero'),
            ('Kidaho', 'Kidaho'),
            ('Pfunda', 'Pfunda'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    role_filter = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'All Roles'),
            ('STATION_MANAGER', 'Station Manager'),
            ('ACCOUNTANT', 'Accountant Officer'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    status_filter = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'All Status'),
            ('active', 'Active'),
            ('inactive', 'Inactive'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

class EmployeeRegistrationForm(forms.ModelForm):
    # Personal Information
    first_name = forms.CharField(
        required=True,
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter first name'
        })
    )
    
    last_name = forms.CharField(
        required=True,
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter last name'
        })
    )
    
    gender = forms.ChoiceField(
        required=True,
        choices=[
            ('', 'Select gender'),
            ('M', 'Male'),
            ('F', 'Female'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    # Position Information
    position = forms.ChoiceField(
        required=True,
        choices=[
            ('', 'Select Position'),
            ('HR', 'HR Manager'),
            ('General Manager', 'General Manager'),
            ('Operations Manager', 'Operations Manager'),
            ('Station Manager', 'Station Manager'),
            ('Accountant Officer', 'Accountant Officer'),
            ('Pump Attendant', 'Pump Attendant'),
            ('Technician', 'Technician'),
            ('Fuel Attendant', 'Fuel Attendant'),
            ('Driver', 'Driver'),
            ('Security', 'Security'),
            ('Cleaner', 'Cleaner'),
            ('Other', 'Other'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    # Station Information
    station = forms.ChoiceField(
        required=True,
        choices=[
            ('', 'Select station'),
            ('Musanze', 'Musanze'),
            ('Gisenyi', 'Gisenyi'),
            ('Mahoko', 'Mahoko'),
            ('Mukamira', 'Mukamira'),
            ('Kabaya', 'Kabaya'),
            ('Ngororero', 'Ngororero'),
            ('Kidaho', 'Kidaho'),
            ('Pfunda', 'Pfunda'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    # Salary Information
    salary_daily = forms.DecimalField(
        required=False,
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter daily salary (RWF)',
            'min': '0',
            'step': '100'
        })
    )
    
    salary_monthly = forms.DecimalField(
        required=False,
        max_digits=10,
        decimal_places=2,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter monthly salary (RWF)',
            'min': '0',
            'step': '1000'
        })
    )
    
    # Contact Information
    phone_number = forms.CharField(
        required=True,
        max_length=15,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter phone number (e.g., +2507XXXXXXXX)'
        })
    )
    
    email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter email address (optional)'
        })
    )
    
    whatsapp_number = forms.CharField(
        required=False,
        max_length=15,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter WhatsApp number (optional)'
        })
    )
    
    # Location Information
    home_location = forms.CharField(
        required=True,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'placeholder': 'Enter home address/location',
            'rows': 3
        })
    )
    
    # Uniform Information
    uniform_details = forms.ChoiceField(
        required=True,
        choices=[
            ('', 'Select uniform status'),
            ('YES', 'Yes'),
            ('NO', 'No'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    # Shoes Information
    shoes_details = forms.ChoiceField(
        required=True,
        choices=[
            ('', 'Select shoes status'),
            ('YES', 'Yes'),
            ('NO', 'No'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )
    
    # Employee ID
    employee_id = forms.CharField(
        required=True,
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter employee ID'
        })
    )

    # Password Fields
    password1 = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter password',
            'minlength': '8'
        }),
        help_text="Password must be at least 8 characters long."
    )
    
    password2 = forms.CharField(
        required=True,
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Confirm password'
        })
    )

    class Meta:
        model = Employee
        fields = [
            'first_name', 'last_name', 'gender', 'position', 'station',
            'salary_daily', 'salary_monthly', 'phone_number',
            'email', 'whatsapp_number', 'home_location',
            'uniform_details', 'shoes_details', 'employee_id',
            'password1', 'password2'
        ]

    def clean_phone_number(self):
        phone_number = self.cleaned_data.get('phone_number')
        
        if not phone_number:
            raise forms.ValidationError("Phone number is required.")
        
        # Remove spaces and special characters
        clean_phone = re.sub(r'[\s\-\(\)]', '', phone_number)
        
        # Check if it starts with +250
        if not clean_phone.startswith('+250'):
            raise forms.ValidationError("Phone number must start with +250")
        
        # Check total length: +250 (4 chars) + 9 digits = 13 characters
        if len(clean_phone) != 13:
            raise forms.ValidationError("Phone number must be exactly 13 characters (e.g., +2507XXXXXXXX)")
        
        # Check that the part after +250 contains only digits and is exactly 9 digits
        digits_part = clean_phone[4:]  # Remove +250
        if not digits_part.isdigit():
            raise forms.ValidationError("Phone number must contain only digits after +250")
        
        if len(digits_part) != 9:
            raise forms.ValidationError("Phone number must have exactly 9 digits after +250")
        
        # Check uniqueness - exclude current instance when editing
        if hasattr(self, 'instance') and self.instance.pk:
            # Editing existing employee
            if Employee.objects.filter(phone_number=clean_phone).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError("This phone number is already registered.")
        else:
            # Creating new employee
            if Employee.objects.filter(phone_number=clean_phone).exists():
                raise forms.ValidationError("This phone number is already registered.")
        
        return clean_phone

    def clean_employee_id(self):
        employee_id = self.cleaned_data.get('employee_id')
        
        # Check uniqueness - exclude current instance when editing
        if hasattr(self, 'instance') and self.instance.pk:
            # Editing existing employee
            if Employee.objects.filter(employee_id=employee_id).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError("This employee ID is already taken.")
        else:
            # Creating new employee
            if Employee.objects.filter(employee_id=employee_id).exists():
                raise forms.ValidationError("This employee ID is already taken.")
        
        return employee_id

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            # Check uniqueness - exclude current instance when editing
            if hasattr(self, 'instance') and self.instance.pk:
                # Editing existing employee
                if Employee.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
                    raise forms.ValidationError("This email is already registered.")
            else:
                # Creating new employee
                if Employee.objects.filter(email=email).exists():
                    raise forms.ValidationError("This email is already registered.")
        return email

    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError("The two password fields didn't match.")
        
        if len(password1) < 8:
            raise forms.ValidationError("Password must be at least 8 characters long.")
        
        return password2

    def clean(self):
        cleaned_data = super().clean()
        salary_daily = cleaned_data.get('salary_daily')
        salary_monthly = cleaned_data.get('salary_monthly')
        
        # Ensure at least one salary field is provided
        if not salary_daily and not salary_monthly:
            raise forms.ValidationError("Please provide either daily or monthly salary.")
        
        # Ensure salary values are positive if provided
        if salary_daily and salary_daily < 0:
            self.add_error('salary_daily', "Daily salary cannot be negative.")
        
        if salary_monthly and salary_monthly < 0:
            self.add_error('salary_monthly', "Monthly salary cannot be negative.")
        
        return cleaned_data

    def save(self, commit=True):
        employee = super().save(commit=False)
        password = self.cleaned_data['password1']
        
        # Set the password (it will be hashed in the save method)
        employee.password = password
        
        if commit:
            employee.save()
            
            # Send credentials email
            try:
                email_sent = employee.send_credentials_email(password)
                if not email_sent:
                    # Log the error but don't prevent employee creation
                    import logging
                    logger = logging.getLogger(__name__)
                    logger.warning(f"Failed to send email to employee {employee.employee_id}")
            except Exception as e:
                # Log the error but don't prevent employee creation
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"Error sending email to employee {employee.employee_id}: {str(e)}")
        
        return employee
    
class EmployeeEditForm(forms.ModelForm):
    """Form for editing employees (without password fields)"""
    
    class Meta:
        model = Employee
        fields = [
            'first_name', 'last_name', 'gender', 'position', 'station',
            'salary_daily', 'salary_monthly', 'phone_number',
            'email', 'whatsapp_number', 'home_location',
            'uniform_details', 'shoes_details', 'employee_id', 'is_active'
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter first name'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter last name'
            }),
            'gender': forms.Select(attrs={
                'class': 'form-control'
            }),
            'position': forms.Select(attrs={
                'class': 'form-control'
            }),
            'station': forms.Select(attrs={
                'class': 'form-control'
            }),
            'salary_daily': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter daily salary (RWF)',
                'min': '0',
                'step': '100'
            }),
            'salary_monthly': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter monthly salary (RWF)',
                'min': '0',
                'step': '1000'
            }),
            'phone_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter phone number (e.g., +2507XXXXXXXX)'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter email address (optional)'
            }),
            'whatsapp_number': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter WhatsApp number (optional)'
            }),
            'home_location': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter home address/location',
                'rows': 3
            }),
            'uniform_details': forms.Select(attrs={
                'class': 'form-control'
            }),
            'shoes_details': forms.Select(attrs={
                'class': 'form-control'
            }),
            'employee_id': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter employee ID'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }

    def clean_phone_number(self):
        phone_number = self.cleaned_data.get('phone_number')
        
        if not phone_number:
            raise forms.ValidationError("Phone number is required.")
        
        # Remove spaces and special characters
        clean_phone = re.sub(r'[\s\-\(\)]', '', phone_number)
        
        # Check if it starts with +250
        if not clean_phone.startswith('+250'):
            raise forms.ValidationError("Phone number must start with +250")
        
        # Check total length: +250 (4 chars) + 9 digits = 13 characters
        if len(clean_phone) != 13:
            raise forms.ValidationError("Phone number must be exactly 13 characters (e.g., +2507XXXXXXXX)")
        
        # Check that the part after +250 contains only digits and is exactly 9 digits
        digits_part = clean_phone[4:]  # Remove +250
        if not digits_part.isdigit():
            raise forms.ValidationError("Phone number must contain only digits after +250")
        
        if len(digits_part) != 9:
            raise forms.ValidationError("Phone number must have exactly 9 digits after +250")
        
        # Check uniqueness excluding current instance
        if Employee.objects.filter(phone_number=clean_phone).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This phone number is already registered.")
        
        return clean_phone

    def clean_employee_id(self):
        employee_id = self.cleaned_data.get('employee_id')
        
        # Check uniqueness excluding current instance
        if Employee.objects.filter(employee_id=employee_id).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("This employee ID is already taken.")
        
        return employee_id

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            # Check uniqueness excluding current instance
            if Employee.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
                raise forms.ValidationError("This email is already registered.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        salary_daily = cleaned_data.get('salary_daily')
        salary_monthly = cleaned_data.get('salary_monthly')
        
        # Ensure at least one salary field is provided
        if not salary_daily and not salary_monthly:
            raise forms.ValidationError("Please provide either daily or monthly salary.")
        
        # Ensure salary values are positive if provided
        if salary_daily and salary_daily < 0:
            self.add_error('salary_daily', "Daily salary cannot be negative.")
        
        if salary_monthly and salary_monthly < 0:
            self.add_error('salary_monthly', "Monthly salary cannot be negative.")
        
        return cleaned_data

class SiteSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = '__all__'
        widgets = {
            'site_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter site name'
            }),
            'site_description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter site description',
                'rows': 3
            }),
            'hero_title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter hero title'
            }),
            'hero_subtitle': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter hero subtitle',
                'rows': 3
            }),
            'hero_button_text': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter button text'
            }),
            'hero_button_link': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter button link'
            }),
            'about_title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter about title'
            }),
            'about_content': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter about content',
                'rows': 4
            }),
            'services_title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter services title'
            }),
            'services_subtitle': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter services subtitle',
                'rows': 3
            }),
            'contact_phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter contact phone'
            }),
            'contact_email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter contact email'
            }),
            'contact_address': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter contact address',
                'rows': 2
            }),
            'facebook_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter Facebook URL'
            }),
            'twitter_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter Twitter URL'
            }),
            'instagram_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter Instagram URL'
            }),
            'linkedin_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter LinkedIn URL'
            }),
            'meta_title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter meta title'
            }),
            'meta_description': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter meta description',
                'rows': 3
            }),
            'meta_keywords': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter meta keywords',
                'rows': 2
            }),
            'maintenance_message': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Enter maintenance message',
                'rows': 3
            }),
            'maintenance_mode': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        
class PayrollHistoryFilterForm(forms.Form):
    """Form for filtering payroll history"""
    DATE_FILTER_CHOICES = [
        ('today', 'Today'),
        ('yesterday', 'Yesterday'),
        ('this_week', 'This Week'),
        ('last_week', 'Last Week'),
        ('this_month', 'This Month'),
        ('last_month', 'Last Month'),
        ('this_year', 'This Year'),
        ('last_year', 'Last Year'),
        ('custom', 'Custom Date Range'),
    ]
    
    date_filter = forms.ChoiceField(
        choices=DATE_FILTER_CHOICES,
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control',
            'id': 'date_filter'
        })
    )
    
    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'id': 'start_date'
        })
    )
    
    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date',
            'id': 'end_date'
        })
    )
    
    station_filter = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'All Stations'),
            ('Musanze', 'Musanze'),
            ('Gisenyi', 'Gisenyi'),
            ('Mahoko', 'Mahoko'),
            ('Mukamira', 'Mukamira'),
            ('Kabaya', 'Kabaya'),
            ('Ngororero', 'Ngororero'),
            ('Kidaho', 'Kidaho'),
            ('Pfunda', 'Pfunda'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )