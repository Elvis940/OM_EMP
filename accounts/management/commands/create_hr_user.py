from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

class Command(BaseCommand):
    help = 'Creates the initial HR user'

    def handle(self, *args, **options):
        User = get_user_model()
        
        # Check if HR user already exists
        if User.objects.filter(user_type='HR').exists():
            self.stdout.write(
                self.style.WARNING('HR user already exists!')
            )
            return

        # Create HR user
        try:
            hr_user = User.objects.create_user(
                username='harmonelvis78',
                email='harmonelvis78@gmail.com',
                password='Godiswilling231@',
                first_name='Elvis',
                last_name='Harmon',
                employee_id='10001',
                user_type='HR',
                is_staff=True,
                is_superuser=True,  # Give full access initially
                station='Musanze'  # Default station
            )
            
            self.stdout.write(
                self.style.SUCCESS('✅ HR user created successfully!')
            )
            self.stdout.write(
                self.style.SUCCESS(f'📧 Email: harmonelvis78@gmail.com')
            )
            self.stdout.write(
                self.style.SUCCESS(f'🆔 Employee ID: 10001')
            )
            self.stdout.write(
                self.style.SUCCESS(f'🔑 Password: Godiswilling231@')
            )
            self.stdout.write(
                self.style.SUCCESS(f'👤 Username: harmonelvis78')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Error creating HR user: {e}')
            )