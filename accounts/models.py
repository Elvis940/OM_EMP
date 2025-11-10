from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.mail import send_mail
from django.conf import settings
from django.conf import settings
import logging
from django.contrib.auth.hashers import make_password, check_password

logger = logging.getLogger(__name__)

# In models.py - update CustomUser model
class CustomUser(AbstractUser):
    USER_TYPE_CHOICES = (
        ('HR', 'HR Manager'),
        ('ADMIN', 'Administrator'),
        ('STATION_MANAGER', 'Station Manager'),
        ('ACCOUNTANT', 'Accountant Officer'),
        ('STAFF', 'Staff Member'),
        ('WORKER', 'Worker'),
    )
    
    GENDER_CHOICES = (
        ('M', 'Male'),
        ('F', 'Female'),
        ('O', 'Other'),
    )
    
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES, default='WORKER')
    employee_id = models.CharField(max_length=20, unique=True, blank=True, null=True)
    station = models.CharField(max_length=50, blank=True, null=True)  # Keep this for station managers
    phone_number = models.CharField(max_length=15, unique=True, blank=True, null=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, blank=True, null=True)
    home_location = models.TextField(blank=True, null=True)
    
    # ADD THESE NEW SALARY FIELDS
    salary_daily = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    salary_monthly = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # ... rest of your model methods ...
    
    @property
    def is_hr(self):
        return self.user_type == 'HR'
    
    @property
    def is_admin(self):
        return self.user_type == 'ADMIN'
    
    @property
    def is_station_manager(self):
        return self.user_type == 'STATION_MANAGER'
    
    @property
    def is_accountant(self):
        return self.user_type == 'ACCOUNTANT'
    
    @property
    def is_staff_member(self):
        return self.user_type == 'STAFF'
    
    @property
    def is_worker(self):
        return self.user_type == 'WORKER'

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    def send_credentials_email(self, password):
        """Send email with login credentials to staff"""
        try:
            subject = 'Your OMStation Staff Account Credentials'
            
            # Use try-except for SITE_URL with fallback
            try:
                site_url = settings.SITE_URL
            except AttributeError:
                site_url = 'http://localhost:8000'  # Fallback URL
                logger.warning("SITE_URL not found in settings, using fallback")
            
            # Customize message based on user type
            if self.user_type == 'ACCOUNTANT':
                message = f"""
Dear {self.get_full_name()},

Your staff account has been created successfully.

Here are your login credentials:
- Staff ID: {self.employee_id}
- Email: {self.email}
- Password: {password}
- Role: {self.get_user_type_display()}

You can login using either your Staff ID or Email along with the password.

Login URL: {site_url}/accounts/staff/login/

IMPORTANT: As an Accountant Officer, you don't need to select a station when logging in.

Please change your password after first login for security.

Best regards,
OMStation HR Team
"""
            else:
                # Station Manager message
                message = f"""
Dear {self.get_full_name()},

Your staff account has been created successfully.

Here are your login credentials:
- Staff ID: {self.employee_id}
- Email: {self.email}
- Password: {password}
- Role: {self.get_user_type_display()}
- Station: {self.station}

You can login using either your Staff ID or Email along with the password.

Login URL: {site_url}/accounts/staff/login/

Please change your password after first login for security.

Best regards,
OMStation HR Team
"""
            
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [self.email],
                fail_silently=False,
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send credentials email: {str(e)}")
            return False
        
from django.db import models

class Employee(models.Model):
    STATION_CHOICES = [
        ('Musanze', 'Musanze'),
        ('Gisenyi', 'Gisenyi'),
        ('Mahoko', 'Mahoko'),
        ('Mukamira', 'Mukamira'),
        ('Kabaya', 'Kabaya'),
        ('Ngororero', 'Ngororero'),
        ('Kidaho', 'Kidaho'),
        ('Pfunda', 'Pfunda'),
    ]
    
    GENDER_CHOICES = [
        ('M', 'Male'),
        ('F', 'Female'),
    ]
    
    UNIFORM_CHOICES = [
        ('YES', 'Yes'),
        ('NO', 'No'),
    ]
    
    SHOES_CHOICES = [
        ('YES', 'Yes'),
        ('NO', 'No'),
    ]
    
    POSITION_CHOICES = [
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
    ]

    # Personal Information
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES)
    
    # Position Information
    position = models.CharField(max_length=50, choices=POSITION_CHOICES, blank=True, null=True)
    
    # Station Information
    station = models.CharField(max_length=20, choices=STATION_CHOICES)
    
    # Salary Information
    salary_daily = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    salary_monthly = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    # Contact Information
    phone_number = models.CharField(max_length=15, unique=True)
    email = models.EmailField(blank=True, null=True)
    whatsapp_number = models.CharField(max_length=15, blank=True, null=True)
    
    # Location Information
    home_location = models.TextField()
    
    # Uniform Information
    uniform_details = models.CharField(max_length=3, choices=UNIFORM_CHOICES, default='NO')
    shoes_details = models.CharField(max_length=3, choices=SHOES_CHOICES, default='NO')
    
    # System Fields
    employee_id = models.CharField(max_length=20, unique=True)
    password = models.CharField(max_length=128, blank=True, null=True)  # New password field
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'employees'
        ordering = ['-created_at']
        verbose_name = 'Employee'
        verbose_name_plural = 'Employees'

    def __str__(self):
        return f"{self.employee_id} - {self.first_name} {self.last_name}"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}"

    def get_current_salary(self):
        """Return the primary salary (monthly if available, otherwise daily)"""
        if self.salary_monthly:
            return self.salary_monthly
        return self.salary_daily

    def get_salary_type(self):
        """Return the type of salary being used"""
        if self.salary_monthly:
            return "Monthly"
        elif self.salary_daily:
            return "Daily"
        return "Not set"

    def set_password(self, raw_password):
        """Hash and set the password"""
        self.password = make_password(raw_password)
        self.save()

    def get_position_display(self):
        """Get display name for position"""
        for choice in self.POSITION_CHOICES:
            if choice[0] == self.position:
                return choice[1]
        return self.position

    def check_password(self, raw_password):
        """Check if the password is correct"""
        if not self.password:
            return False
        return check_password(raw_password, self.password)

    def send_credentials_email(self, password):
        """Send email with login credentials to employee"""
        try:
            subject = 'Your OMStation Worker Account Credentials'
            
            try:
                site_url = settings.SITE_URL
            except AttributeError:
                site_url = 'http://localhost:8000'
                logger.warning("SITE_URL not found in settings, using fallback")
            
            message = f"""
Dear {self.get_full_name()},

Your worker account has been created successfully.

Here are your login credentials:
- Employee ID: {self.employee_id}
- Station: {self.station}
- Password: {password}

You can login using your Employee ID and password.

Login URL: {site_url}/accounts/workers/login/

Please change your password after first login for security.

Best regards,
OMStation HR Team
"""
            # Determine recipient email
            recipient_email = self.email if self.email else settings.DEFAULT_FROM_EMAIL
            
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [recipient_email],
                fail_silently=False,
            )
            return True
        except Exception as e:
            logger.error(f"Failed to send credentials email to employee {self.employee_id}: {str(e)}")
            return False

    def save(self, *args, **kwargs):
        # If password is set and not already hashed, hash it
        if self.password and not self.password.startswith('pbkdf2_sha256$'):
            self.password = make_password(self.password)
        super().save(*args, **kwargs)


class SiteSettings(models.Model):
    """Model to store site-wide settings and home page content"""
    
    # Home Page Settings
    site_name = models.CharField(max_length=100, default='OMStation')
    site_description = models.TextField(default='Your trusted fuel station partner')
    
    # Hero Section
    hero_title = models.CharField(max_length=200, default='Welcome to OMStation')
    hero_subtitle = models.TextField(default='Your trusted partner for quality fuel and excellent service')
    hero_background_image = models.ImageField(upload_to='home_images/', null=True, blank=True)
    hero_button_text = models.CharField(max_length=50, default='Get Started')
    hero_button_link = models.CharField(max_length=200, default='#services')
    
    # About Section
    about_title = models.CharField(max_length=200, default='About OMStation')
    about_content = models.TextField(default='We are committed to providing quality fuel and excellent service to our customers.')
    about_image = models.ImageField(upload_to='home_images/', null=True, blank=True)
    
    # Services Section
    services_title = models.CharField(max_length=200, default='Our Services')
    services_subtitle = models.TextField(default='We offer a wide range of fuel and automotive services')
    
    # Contact Information
    contact_phone = models.CharField(max_length=20, default='+250 788 123 456')
    contact_email = models.EmailField(default='info@omstation.com')
    contact_address = models.TextField(default='Kigali, Rwanda')
    
    # Social Media
    facebook_url = models.URLField(blank=True, default='')
    twitter_url = models.URLField(blank=True, default='')
    instagram_url = models.URLField(blank=True, default='')
    linkedin_url = models.URLField(blank=True, default='')
    
    # SEO Settings
    meta_title = models.CharField(max_length=200, default='OMStation - Quality Fuel Services')
    meta_description = models.TextField(default='OMStation provides quality fuel and automotive services in Rwanda')
    meta_keywords = models.TextField(default='fuel, station, petrol, diesel, Rwanda')
    
    # Maintenance Mode
    maintenance_mode = models.BooleanField(default=False)
    maintenance_message = models.TextField(default='Site is under maintenance. Please check back later.')
    
    # System
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Site Settings'
        verbose_name_plural = 'Site Settings'
    
    def __str__(self):
        return 'Site Settings'
    
    def save(self, *args, **kwargs):
        # Ensure only one settings instance exists
        self.pk = 1
        super().save(*args, **kwargs)
    
    @classmethod
    def load(cls):
        """Load or create the single settings instance"""
        obj, created = cls.objects.get_or_create(pk=1)
        return obj

class PayrollHistory(models.Model):
    """Model to store payroll history for each station"""
    station_name = models.CharField(max_length=50)
    payroll_date = models.DateField()
    employee_data = models.JSONField()  # Store the complete employee data
    totals = models.JSONField()  # Store the totals
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'payroll_history'
        ordering = ['-payroll_date', '-created_at']
        verbose_name = 'Payroll History'
        verbose_name_plural = 'Payroll Histories'
    
    def __str__(self):
        return f"{self.station_name} - {self.payroll_date}"
    
    def get_employee_count(self):
        return len(self.employee_data) if self.employee_data else 0
    
    def get_total_amount(self):
        return self.totals.get('total_net_amount', 0) if self.totals else 0