import csv
import io
import logging
from datetime import datetime
from decimal import Decimal
import json

from django.utils import timezone
from datetime import timedelta, datetime
from .models import PayrollHistory
from .forms import PayrollHistoryFilterForm
import pandas as pd
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect
from django.template.loader import get_template
from django.utils import timezone
from xhtml2pdf import pisa

from .decorators import hr_required, staff_required
from .forms import (AdminRegistrationForm, EmployeeEditForm,
                   EmployeeRegistrationForm, SiteSettingsForm,
                   StaffEditForm, StaffRegistrationForm)
from .models import CustomUser, Employee, SiteSettings

logger = logging.getLogger(__name__)


# ==================== CUSTOM JSON ENCODER FOR DECIMAL ====================

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return str(obj)  # Convert Decimal to string for JSON serialization
        return super().default(obj)


# ==================== SESSION HELPER FUNCTIONS ====================

def decimal_to_float(data):
    """Convert Decimal objects to float in a dictionary for session storage"""
    if isinstance(data, dict):
        return {k: float(v) if isinstance(v, Decimal) else v for k, v in data.items()}
    return data


def float_to_decimal(data):
    """Convert float values back to Decimal when retrieving from session"""
    if isinstance(data, dict):
        return {k: Decimal(str(v)) if isinstance(v, (int, float)) else v for k, v in data.items()}
    return data


# ==================== AUTHENTICATION VIEWS ====================

def home_view(request):
    return render(request, 'accounts/home.html')


def admin_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        # Check if input is email or employee_id
        user = None
        
        # Try to find user by email
        if '@' in username:
            try:
                user_obj = CustomUser.objects.get(email=username)
                user = authenticate(request, username=user_obj.username, password=password)
            except CustomUser.DoesNotExist:
                pass
        
        # Try to find user by employee_id
        if user is None:
            try:
                user_obj = CustomUser.objects.get(employee_id=username)
                user = authenticate(request, username=user_obj.username, password=password)
            except CustomUser.DoesNotExist:
                pass
        
        # Try regular username authentication
        if user is None:
            user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if user.is_hr or user.is_admin:
                login(request, user)
                messages.success(request, f"Welcome back, {user.get_full_name()}!")
                return redirect('accounts:hr_dashboard')
            else:
                messages.error(request, "Access denied. Admin/HR credentials required.")
        else:
            messages.error(request, "Invalid credentials. Please check your ID/Email and password.")
    
    return render(request, 'accounts/admin_login.html')


def staff_login(request):
    """Staff login with role-based authentication"""
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        station = request.POST.get('station', '')  # Will be empty for accountants
        role = request.POST.get('role', 'station_manager')  # Default to station manager
        
        if not all([username, password]):
            messages.error(request, "Please fill in all required fields.")
            return render(request, 'accounts/staff_login.html')
        
        # Check if input is email or employee_id
        user = None
        
        # Try to find user by email
        if '@' in username:
            try:
                user_obj = CustomUser.objects.get(email=username)
                user = authenticate(request, username=user_obj.username, password=password)
            except CustomUser.DoesNotExist:
                pass
        
        # Try to find user by employee_id
        if user is None:
            try:
                user_obj = CustomUser.objects.get(employee_id=username)
                user = authenticate(request, username=user_obj.username, password=password)
            except CustomUser.DoesNotExist:
                pass
        
        # Try regular username authentication
        if user is None:
            user = authenticate(request, username=username, password=password)
        
        if user is not None:
            # Check if user is staff (Station Manager or Accountant)
            if user.is_station_manager or user.is_accountant:
                # Verify role matches
                if role == 'station_manager' and not user.is_station_manager:
                    messages.error(request, "Invalid role selection. Please select Station Manager.")
                    return render(request, 'accounts/staff_login.html')
                
                if role == 'accountant' and not user.is_accountant:
                    messages.error(request, "Invalid role selection. Please select Accountant Officer.")
                    return render(request, 'accounts/staff_login.html')
                
                # Station verification for station managers only
                if user.is_station_manager:
                    if not station:
                        messages.error(request, "Station is required for Station Managers.")
                        return render(request, 'accounts/staff_login.html')
                    
                    if user.station != station:
                        messages.error(request, f"Access denied for {station} station. Your assigned station is {user.station}.")
                        return render(request, 'accounts/staff_login.html')
                
                # For accountants, skip station verification
                if user.is_active:
                    login(request, user)
                    messages.success(request, f"Welcome back, {user.get_full_name()}!")
                    
                    # Redirect to appropriate dashboard
                    if user.is_station_manager:
                        return redirect('accounts:staff_dashboard')
                    elif user.is_accountant:
                        return redirect('accounts:accountant_dashboard')
                else:
                    messages.error(request, "Your account has been deactivated. Please contact HR.")
            else:
                messages.error(request, "Access denied. Staff credentials required.")
        else:
            messages.error(request, "Invalid credentials. Please check your ID/Email and password.")
    
    return render(request, 'accounts/staff_login.html')


def workers_login(request):
    """Worker login with station verification"""
    if request.method == 'POST':
        employee_id = request.POST.get('employee_id')
        password = request.POST.get('password')
        station = request.POST.get('station')
        
        if not all([employee_id, password, station]):
            messages.error(request, "Please fill in all fields.")
            return render(request, 'accounts/workers_login.html')
        
        try:
            # Find employee by employee_id
            employee = Employee.objects.get(employee_id=employee_id)
            
            # Verify station
            if employee.station != station:
                messages.error(request, f"Access denied for {station} station. Your assigned station is {employee.station}.")
                return render(request, 'accounts/workers_login.html')
            
            # Verify password
            if not employee.check_password(password):
                messages.error(request, "Invalid password.")
                return render(request, 'accounts/workers_login.html')
            
            # Check if employee is active
            if not employee.is_active:
                messages.error(request, "Your account has been deactivated. Please contact HR.")
                return render(request, 'accounts:workers_login.html')
            
            # Login successful
            messages.success(request, f"Welcome back, {employee.get_full_name()}!")
            return redirect('accounts:worker_dashboard')  # You'll need to create this URL
            
        except Employee.DoesNotExist:
            messages.error(request, "Invalid employee ID.")
        except Exception as e:
            messages.error(request, "An error occurred during login.")
            logger.error(f"Worker login error: {str(e)}")
    
    return render(request, 'accounts/workers_login.html')


def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect('home')


# ==================== DASHBOARD VIEWS ====================

@login_required
def hr_dashboard(request):
    """Custom HR Dashboard"""
    if not request.user.is_hr and not request.user.is_admin:
        messages.error(request, "Access denied. HR/Admin access required.")
        return redirect('accounts:admin_login')
    
    # Get dashboard statistics
    total_users = CustomUser.objects.count()
    total_admins = CustomUser.objects.filter(user_type='ADMIN').count()
    total_staff = CustomUser.objects.filter(user_type='STAFF').count()
    total_workers = CustomUser.objects.filter(user_type='WORKER').count()
    
    context = {
        'total_users': total_users,
        'total_admins': total_admins,
        'total_staff': total_staff,
        'total_workers': total_workers,
        'user': request.user,
    }
    
    return render(request, 'admin/dashboard.html', context)


@login_required
@staff_required
def staff_dashboard(request):
    """Station Manager Dashboard"""
    if not request.user.is_station_manager:
        messages.error(request, "Access denied. Station Manager access required.")
        return redirect('accounts:staff_login')
    
    # Get data for the logged-in station manager's station only
    station = request.user.station
    
    # Get workers for this station only
    station_workers = Employee.objects.filter(station=station, is_active=True)
    total_workers = station_workers.count()
    active_workers = station_workers.count()
    recent_workers = station_workers.order_by('-created_at')[:5]
    
    context = {
        'total_workers': total_workers,
        'active_workers': active_workers,
        'present_today': 0,
        'pending_issues': 0,
        'recent_workers': recent_workers,
    }
    
    return render(request, 'staff/dashboard.html', context)


@login_required
@staff_required
def accountant_dashboard(request):
    """Accountant Dashboard"""
    if not request.user.is_accountant:
        messages.error(request, "Access denied. Accountant access required.")
        return redirect('accounts:staff_login')
    
    current_date = timezone.now()
    
    context = {
        'user': request.user,
        'station': request.user.station,
        'role': request.user.get_user_type_display(),
        'current_date': current_date,
    }
    return render(request, 'accountants/dashboard.html', context)


# ==================== STAFF MANAGEMENT VIEWS ====================

@login_required
@hr_required
def staff_management(request):
    """HR Staff Management Dashboard"""
    staff_members = CustomUser.objects.filter(
        user_type__in=['STATION_MANAGER', 'ACCOUNTANT']
    ).order_by('-created_at')
    
    station_managers = staff_members.filter(user_type='STATION_MANAGER')
    accountants = staff_members.filter(user_type='ACCOUNTANT')
    active_staff = staff_members.filter(is_active=True).count()
    
    context = {
        'staff_members': staff_members,
        'station_managers': station_managers,
        'accountants': accountants,
        'total_staff': staff_members.count(),
        'total_station_managers': station_managers.count(),
        'total_accountants': accountants.count(),
        'active_staff': active_staff,
    }
    
    return render(request, 'admin/staff_management.html', context)


@login_required
@hr_required
def add_staff(request):
    """HR Add New Staff Member"""
    if request.method == 'POST':
        form = StaffRegistrationForm(request.POST)
        if form.is_valid():
            try:
                user = form.save()
                
                # Send credentials email with error handling
                password = form.cleaned_data['password1']
                try:
                    user.send_credentials_email(password)
                    messages.success(
                        request, 
                        f"Staff member {user.get_full_name()} added successfully! "
                        f"Credentials have been sent to {user.email}."
                    )
                except Exception as e:
                    logger.error(f"Failed to send email: {str(e)}")
                    messages.warning(
                        request, 
                        f"Staff member {user.get_full_name()} added successfully, "
                        f"but failed to send email: {str(e)}"
                    )
                
                return redirect('accounts:staff_management')
                
            except Exception as e:
                logger.error(f"Error creating staff member: {str(e)}")
                messages.error(
                    request, 
                    f"Error creating staff member: {str(e)}"
                )
    else:
        form = StaffRegistrationForm()
    
    return render(request, 'admin/add_staff.html', {'form': form})


@login_required
@hr_required
def view_staff(request, staff_id):
    """View Staff Member Details"""
    try:
        staff_member = CustomUser.objects.get(employee_id=staff_id)
        context = {
            'staff_member': staff_member,
            'title': f'Staff Details - {staff_member.get_full_name()}'
        }
        return render(request, 'admin/view_staff.html', context)
    except CustomUser.DoesNotExist:
        messages.error(request, "Staff member not found.")
        return redirect('accounts:staff_management')


@login_required
@hr_required
def edit_staff(request, staff_id):
    """Edit Staff Member"""
    try:
        staff_member = CustomUser.objects.get(employee_id=staff_id)
        
        if request.method == 'POST':
            form = StaffEditForm(request.POST, instance=staff_member)
            if form.is_valid():
                user = form.save()
                messages.success(request, f"Staff member {user.get_full_name()} updated successfully!")
                return redirect('accounts:staff_management')
            else:
                messages.error(request, "Please correct the errors below.")
        else:
            form = StaffEditForm(instance=staff_member)
        
        context = {
            'form': form,
            'staff_member': staff_member,
            'title': f'Edit {staff_member.get_full_name()}'
        }
        return render(request, 'admin/edit_staff.html', context)
        
    except CustomUser.DoesNotExist:
        messages.error(request, "Staff member not found.")
        return redirect('accounts:staff_management')


@login_required
@hr_required
def delete_staff(request, staff_id):
    """Delete Staff Member"""
    if request.method == 'POST':
        try:
            staff_member = CustomUser.objects.get(employee_id=staff_id)
            staff_name = staff_member.get_full_name()
            staff_member.delete()
            messages.success(request, f"Staff member {staff_name} deleted successfully!")
        except CustomUser.DoesNotExist:
            messages.error(request, "Staff member not found.")
    
    return redirect('accounts:staff_management')


@login_required
@hr_required
def deactivate_staff(request, staff_id):
    """Deactivate/Activate Staff Member"""
    if request.method == 'POST':
        try:
            staff_member = CustomUser.objects.get(employee_id=staff_id)
            staff_member.is_active = not staff_member.is_active
            staff_member.save()
            
            action = "deactivated" if not staff_member.is_active else "activated"
            messages.success(request, f"Staff member {staff_member.get_full_name()} {action} successfully!")
            
        except CustomUser.DoesNotExist:
            messages.error(request, "Staff member not found.")
    
    return redirect('accounts:staff_management')


# ==================== EMPLOYEE MANAGEMENT VIEWS ====================

@login_required
@hr_required
def employee_management(request):
    """HR Employee Management Dashboard"""
    employees = Employee.objects.all().order_by('-created_at')
    
    # Statistics
    total_employees = employees.count()
    active_employees = employees.filter(is_active=True).count()
    
    # Filter by station
    station_filter = request.GET.get('station_filter')
    if station_filter:
        employees = employees.filter(station=station_filter)
    
    context = {
        'employees': employees,
        'total_employees': total_employees,
        'active_employees': active_employees,
    }
    
    return render(request, 'admin/employee_management.html', context)


@login_required
@hr_required
def add_employee(request):
    """Add New Employee with password and email notification"""
    if request.method == 'POST':
        form = EmployeeRegistrationForm(request.POST)
        if form.is_valid():
            try:
                employee = form.save()
                
                # Check if email was sent successfully
                try:
                    messages.success(
                        request, 
                        f"✅ Employee {employee.get_full_name()} added successfully! "
                        f"Credentials have been sent to {employee.email if employee.email else 'the provided email'}."
                    )
                except Exception as e:
                    messages.warning(
                        request, 
                        f"✅ Employee {employee.get_full_name()} added successfully, "
                        f"but failed to send email notification."
                    )
                
                return redirect('accounts:employee_management')
                
            except Exception as e:
                logger.error(f"Error creating employee: {str(e)}")
                messages.error(
                    request, 
                    f"❌ Error creating employee: {str(e)}"
                )
    else:
        form = EmployeeRegistrationForm()
    
    return render(request, 'admin/add_employee.html', {'form': form})


@login_required
@hr_required
def view_employee(request, employee_id):
    """View Employee Details"""
    try:
        employee = Employee.objects.get(employee_id=employee_id)
        context = {
            'employee': employee,
            'title': f'Employee Details - {employee.get_full_name()}'
        }
        return render(request, 'admin/view_employee.html', context)
    except Employee.DoesNotExist:
        messages.error(request, "Employee not found.")
        return redirect('accounts:employee_management')


@login_required
@hr_required
def edit_employee(request, employee_id):
    """Edit Employee"""
    try:
        employee = Employee.objects.get(employee_id=employee_id)
        
        if request.method == 'POST':
            form = EmployeeRegistrationForm(request.POST, instance=employee)
            if form.is_valid():
                employee = form.save()
                messages.success(request, f"Employee {employee.get_full_name()} updated successfully!")
                return redirect('accounts:employee_management')
            else:
                messages.error(request, "Please correct the errors below.")
        else:
            form = EmployeeRegistrationForm(instance=employee)
        
        context = {
            'form': form,
            'employee': employee,
            'title': f'Edit {employee.get_full_name()}'
        }
        return render(request, 'admin/edit_employee.html', context)
        
    except Employee.DoesNotExist:
        messages.error(request, "Employee not found.")
        return redirect('accounts:employee_management')


@login_required
@hr_required
def delete_employee(request, employee_id):
    """Delete Employee"""
    if request.method == 'POST':
        try:
            employee = Employee.objects.get(employee_id=employee_id)
            employee_name = employee.get_full_name()
            employee.delete()
            messages.success(request, f"Employee {employee_name} deleted successfully!")
        except Employee.DoesNotExist:
            messages.error(request, "Employee not found.")
    
    return redirect('accounts:employee_management')


@login_required
@hr_required
def toggle_employee_status(request, employee_id):
    """Activate/Deactivate Employee"""
    if request.method == 'POST':
        try:
            employee = Employee.objects.get(employee_id=employee_id)
            employee.is_active = not employee.is_active
            employee.save()
            
            action = "activated" if employee.is_active else "deactivated"
            messages.success(request, f"Employee {employee.get_full_name()} {action} successfully!")
            
        except Employee.DoesNotExist:
            messages.error(request, "Employee not found.")
    
    return redirect('accounts:employee_management')


# ==================== STATION MANAGER VIEWS ====================

@login_required
@staff_required
def station_workers(request):
    """View workers for the station manager's station"""
    if not request.user.is_station_manager:
        messages.error(request, "Access denied. Station Manager access required.")
        return redirect('accounts:staff_login')
    
    station = request.user.station
    workers = Employee.objects.filter(station=station).order_by('-created_at')
    
    context = {
        'workers': workers,
        'station': station,
    }
    return render(request, 'staff/station_workers.html', context)


@login_required
@staff_required
def add_station_worker(request):
    """Add worker to station manager's station"""
    if not request.user.is_station_manager:
        messages.error(request, "Access denied. Station Manager access required.")
        return redirect('accounts:staff_login')
    
    station = request.user.station
    
    if request.method == 'POST':
        form = EmployeeRegistrationForm(request.POST)
        if form.is_valid():
            try:
                employee = form.save(commit=False)
                # Force the station to be the manager's station
                employee.station = station
                employee.save()
                
                # Send credentials email
                password = form.cleaned_data['password1']
                try:
                    employee.send_credentials_email(password)
                    messages.success(
                        request, 
                        f"✅ Worker {employee.get_full_name()} added successfully to {station} station! "
                        f"Credentials have been sent to {employee.email if employee.email else 'the provided email'}."
                    )
                except Exception as e:
                    messages.warning(
                        request, 
                        f"✅ Worker {employee.get_full_name()} added successfully, "
                        f"but failed to send email notification."
                    )
                
                return redirect('accounts:station_workers')
                
            except Exception as e:
                logger.error(f"Error creating worker: {str(e)}")
                messages.error(
                    request, 
                    f"❌ Error creating worker: {str(e)}"
                )
    else:
        form = EmployeeRegistrationForm(initial={'station': station})
        # Make station field read-only for station managers
        form.fields['station'].widget.attrs['readonly'] = True
        form.fields['station'].widget.attrs['style'] = 'background-color: #f8f9fa;'
    
    context = {
        'form': form,
        'station': station,
    }
    return render(request, 'staff/add_station_worker.html', context)


@login_required
@staff_required
def view_station_worker(request, employee_id):
    """View worker details for station manager"""
    if not request.user.is_station_manager:
        messages.error(request, "Access denied. Station Manager access required.")
        return redirect('accounts:staff_login')
    
    try:
        # Only allow viewing workers from the manager's station
        worker = Employee.objects.get(employee_id=employee_id, station=request.user.station)
        
        context = {
            'worker': worker,
            'station': request.user.station,
        }
        return render(request, 'staff/view_station_worker.html', context)
        
    except Employee.DoesNotExist:
        messages.error(request, "Worker not found or access denied.")
        return redirect('accounts:station_workers')


@login_required
@staff_required
def edit_station_worker(request, employee_id):
    """Edit worker for station manager"""
    if not request.user.is_station_manager:
        messages.error(request, "Access denied. Station Manager access required.")
        return redirect('accounts:staff_login')
    
    try:
        # Only allow editing workers from the manager's station
        worker = Employee.objects.get(employee_id=employee_id, station=request.user.station)
        
        if request.method == 'POST':
            form = EmployeeEditForm(request.POST, instance=worker)
            if form.is_valid():
                # Ensure station remains the same (security measure)
                employee = form.save(commit=False)
                employee.station = request.user.station
                employee.save()
                
                messages.success(request, f"✅ Worker {employee.get_full_name()} updated successfully!")
                return redirect('accounts:station_workers')
            else:
                messages.error(request, "Please correct the errors below.")
        else:
            form = EmployeeEditForm(instance=worker)
            # Make station field read-only and set to manager's station
            form.fields['station'].widget.attrs['readonly'] = True
            form.fields['station'].widget.attrs['style'] = 'background-color: #f8f9fa;'
        
        context = {
            'form': form,
            'worker': worker,
            'station': request.user.station,
        }
        return render(request, 'staff/edit_station_worker.html', context)
        
    except Employee.DoesNotExist:
        messages.error(request, "Worker not found or access denied.")
        return redirect('accounts:station_workers')


def calculate_employee_data(employees, custom_days=None, custom_deductions=None):
    """Calculate employee data with salary information"""
    employee_data = []
    for employee in employees:
        # Use custom days/deductions if provided, otherwise use defaults
        total_days = custom_days.get(employee.employee_id, 30) if custom_days else 30
        deduction = custom_deductions.get(employee.employee_id, Decimal('0')) if custom_deductions else Decimal('0')
        
        # Determine which salary to use
        if employee.salary_monthly:
            gross_salary = employee.salary_monthly
            daily_salary = employee.salary_monthly / Decimal('30') if employee.salary_monthly else Decimal('0')
            total_salary = gross_salary  # Monthly salary doesn't depend on days
        else:
            daily_salary = employee.salary_daily or Decimal('0')
            gross_salary = daily_salary * Decimal(str(total_days))
            total_salary = gross_salary
        
        # Calculate net amount
        net_amount = total_salary - deduction
        
        employee_data.append({
            'no': len(employee_data) + 1,
            'full_name': employee.get_full_name(),
            'station_name': employee.station,
            'position': employee.get_position_display(),
            'gross_salary': gross_salary,
            'daily_salary': daily_salary,
            'total_days': total_days,
            'total_salary': total_salary,
            'deduction': deduction,
            'net_amount': net_amount,
            'employee_id': employee.employee_id,
            'salary_type': 'monthly' if employee.salary_monthly else 'daily'
            # REMOVED: 'employee': employee - This was causing the JSON serialization error
        })
    
    return employee_data


def calculate_totals(employee_data):
    """Calculate totals for all columns"""
    total_gross_salary = Decimal('0')
    total_daily_salary = Decimal('0')
    total_salary = Decimal('0')
    total_deduction = Decimal('0')
    total_net_amount = Decimal('0')
    total_days = 0
    
    for emp in employee_data:
        total_gross_salary += emp['gross_salary']
        total_daily_salary += emp['daily_salary']
        total_salary += emp['total_salary']
        total_deduction += emp['deduction']
        total_net_amount += emp['net_amount']
        total_days += emp['total_days']
    
    return {
        'total_gross_salary': total_gross_salary,
        'total_daily_salary': total_daily_salary,
        'total_days': total_days,
        'total_salary': total_salary,
        'total_deduction': total_deduction,
        'total_net_amount': total_net_amount,
        'total_employees': len(employee_data),
    }


def update_employee_data(request, employees, station_name):
    """Update employee days and deductions via AJAX"""
    try:
        employee_id = request.POST.get('employee_id')
        field = request.POST.get('field')
        value = request.POST.get('value')
        
        if not all([employee_id, field]):
            return JsonResponse({'success': False, 'error': 'Missing required fields'})
        
        employee = employees.get(employee_id=employee_id)
        
        # Store updated values in session for persistence
        session_key_days = f'employee_days_{station_name}'
        session_key_deductions = f'employee_deductions_{station_name}'
        
        days_data = request.session.get(session_key_days, {})
        deductions_data = request.session.get(session_key_deductions, {})
        
        # Convert session data back to proper types
        days_data = float_to_decimal(days_data)
        deductions_data = float_to_decimal(deductions_data)
        
        if field == 'total_days':
            days = int(value) if value and value.strip() != '' else 30
            if days < 0 or days > 31:
                return JsonResponse({'success': False, 'error': 'Days must be between 0 and 31'})
            days_data[employee_id] = days
            # Convert to float for session storage
            request.session[session_key_days] = decimal_to_float(days_data)
            request.session.modified = True
            
        elif field == 'deduction':
            try:
                deduction = Decimal(value) if value and value.strip() != '' else Decimal('0')
                if deduction < 0:
                    return JsonResponse({'success': False, 'error': 'Deduction cannot be negative'})
                deductions_data[employee_id] = deduction
                # Convert to float for session storage
                request.session[session_key_deductions] = decimal_to_float(deductions_data)
                request.session.modified = True
            except:
                return JsonResponse({'success': False, 'error': 'Invalid deduction amount'})
        
        # Recalculate employee data with updated values
        employee_data = calculate_employee_data(
            [employee], 
            custom_days=days_data,
            custom_deductions=deductions_data
        )[0]
        
        # Convert Decimal to float for JSON serialization
        return JsonResponse({
            'success': True,
            'gross_salary': float(employee_data['gross_salary']),
            'total_salary': float(employee_data['total_salary']),
            'net_amount': float(employee_data['net_amount']),
            'total_days': employee_data['total_days'],
            'deduction': float(employee_data['deduction']),
            'salary_type': employee_data['salary_type']
        })
        
    except Employee.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Employee not found'})
    except ValueError as e:
        return JsonResponse({'success': False, 'error': 'Invalid number format'})
    except Exception as e:
        logger.error(f"Error in update_employee_data: {str(e)}")
        return JsonResponse({'success': False, 'error': f'Server error: {str(e)}'})


@login_required
@hr_required
def station_employees(request, station_name):
    """Display employees for a specific station with salary details"""
    # Validate station name
    valid_stations = ['Musanze', 'Gisenyi', 'Mahoko', 'Mukamira', 'Kabaya', 'Ngororero', 'Kidaho', 'Pfunda']
    
    if station_name not in valid_stations:
        messages.error(request, "Invalid station name.")
        return redirect('accounts:all_stations')
    
    # Get employees for this station
    employees = Employee.objects.filter(station=station_name, is_active=True).order_by('first_name')
    
    # Handle POST request for updating days and deductions
    if request.method == 'POST':
        # Check if it's an AJAX request
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return update_employee_data(request, employees, station_name)
        else:
            # If it's a regular POST, redirect back
            return redirect('accounts:station_employees', station_name=station_name)
    
    # Get session data for days and deductions
    session_key_days = f'employee_days_{station_name}'
    session_key_deductions = f'employee_deductions_{station_name}'
    
    days_data = request.session.get(session_key_days, {})
    deductions_data = request.session.get(session_key_deductions, {})
    
    # Convert session data back to proper types
    days_data = float_to_decimal(days_data)
    deductions_data = float_to_decimal(deductions_data)
    
    # Calculate additional fields for each employee with session data
    employee_data = calculate_employee_data(employees, days_data, deductions_data)
    
    # Calculate totals
    totals = calculate_totals(employee_data)
    
    context = {
        'station_name': station_name,
        'employee_data': employee_data,
        'totals': totals,
        'current_date': datetime.now().strftime("%b %d %Y"),
    }
    
    return render(request, 'admin/station_employees.html', context)


@login_required
@hr_required
def update_employee_ajax(request, station_name):
    """Handle AJAX updates for employee days and deductions"""
    # Validate station name
    valid_stations = ['Musanze', 'Gisenyi', 'Mahoko', 'Mukamira', 'Kabaya', 'Ngororero', 'Kidaho', 'Pfunda']
    
    if station_name not in valid_stations:
        return JsonResponse({'success': False, 'error': 'Invalid station name'})
    
    # Get employees for this station
    employees = Employee.objects.filter(station=station_name, is_active=True)
    
    return update_employee_data(request, employees, station_name)


# ==================== EXPORT VIEWS ====================

@login_required
@hr_required
def export_pdf(request, station_name):
    """Export station employees to PDF"""
    # Get session data for days and deductions
    session_key_days = f'employee_days_{station_name}'
    session_key_deductions = f'employee_deductions_{station_name}'
    
    days_data = request.session.get(session_key_days, {})
    deductions_data = request.session.get(session_key_deductions, {})
    
    # Convert session data back to proper types
    days_data = float_to_decimal(days_data)
    deductions_data = float_to_decimal(deductions_data)
    
    employees = Employee.objects.filter(station=station_name, is_active=True).order_by('first_name')
    employee_data = calculate_employee_data(employees, days_data, deductions_data)
    totals = calculate_totals(employee_data)
    
    template_path = 'admin/station_employees_pdf.html'
    context = {
        'station_name': station_name,
        'employee_data': employee_data,
        'totals': totals,
        'current_date': datetime.now().strftime("%b %d %Y"),
        'export_date': datetime.now().strftime("%Y-%m-%d"),
    }
    
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{station_name}_payroll_{datetime.now().strftime("%Y%m%d")}.pdf"'
    
    template = get_template(template_path)
    html = template.render(context)
    
    # Create PDF
    pisa_status = pisa.CreatePDF(html, dest=response)
    
    if pisa_status.err:
        return HttpResponse('We had some errors <pre>' + html + '</pre>')
    return response


@login_required
@hr_required
def export_excel(request, station_name):
    """Export station employees to Excel"""
    # Get session data for days and deductions
    session_key_days = f'employee_days_{station_name}'
    session_key_deductions = f'employee_deductions_{station_name}'
    
    days_data = request.session.get(session_key_days, {})
    deductions_data = request.session.get(session_key_deductions, {})
    
    # Convert session data back to proper types
    days_data = float_to_decimal(days_data)
    deductions_data = float_to_decimal(deductions_data)
    
    employees = Employee.objects.filter(station=station_name, is_active=True).order_by('first_name')
    employee_data = calculate_employee_data(employees, days_data, deductions_data)
    totals = calculate_totals(employee_data)
    
    # Create DataFrame
    data = []
    for emp in employee_data:
        data.append({
            'No': emp['no'],
            'Full Name': emp['full_name'],
            'Station Name': emp['station_name'],
            'Position': emp['position'],
            'Gross Salary': float(emp['gross_salary']),
            'Daily Salary': float(emp['daily_salary']),
            'Total Days': emp['total_days'],
            'Total Salary': float(emp['total_salary']),
            'Deduction': float(emp['deduction']),
            'Net Amount': float(emp['net_amount']),
        })
    
    # Add totals row
    data.append({
        'No': '',
        'Full Name': 'TOTAL AMOUNT PAID',
        'Station Name': '0',
        'Position': '0',
        'Gross Salary': float(totals['total_gross_salary']),
        'Daily Salary': float(totals['total_daily_salary']),
        'Total Days': totals['total_days'],
        'Total Salary': float(totals['total_salary']),
        'Deduction': float(totals['total_deduction']),
        'Net Amount': float(totals['total_net_amount']),
    })
    
    df = pd.DataFrame(data)
    
    # Create response
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="{station_name}_payroll_{datetime.now().strftime("%Y%m%d")}.xlsx"'
    
    with pd.ExcelWriter(response, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Payroll', index=False)
        
        # Auto-adjust columns width
        worksheet = writer.sheets['Payroll']
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = (max_length + 2)
            worksheet.column_dimensions[column_letter].width = adjusted_width
    
    return response


@login_required
@hr_required
def export_csv(request, station_name):
    """Export station employees to CSV"""
    # Get session data for days and deductions
    session_key_days = f'employee_days_{station_name}'
    session_key_deductions = f'employee_deductions_{station_name}'
    
    days_data = request.session.get(session_key_days, {})
    deductions_data = request.session.get(session_key_deductions, {})
    
    # Convert session data back to proper types
    days_data = float_to_decimal(days_data)
    deductions_data = float_to_decimal(deductions_data)
    
    employees = Employee.objects.filter(station=station_name, is_active=True).order_by('first_name')
    employee_data = calculate_employee_data(employees, days_data, deductions_data)
    totals = calculate_totals(employee_data)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{station_name}_payroll_{datetime.now().strftime("%Y%m%d")}.csv"'
    
    writer = csv.writer(response)
    # Write header
    writer.writerow(['No', 'Full Name', 'Station Name', 'Position', 'Gross Salary', 'Daily Salary', 'Total Days', 'Total Salary', 'Deduction', 'Net Amount'])
    
    # Write data rows
    for emp in employee_data:
        writer.writerow([
            emp['no'],
            emp['full_name'],
            emp['station_name'],
            emp['position'],
            f"{emp['gross_salary']:.2f}",
            f"{emp['daily_salary']:.2f}",
            emp['total_days'],
            f"{emp['total_salary']:.2f}",
            f"{emp['deduction']:.2f}",
            f"{emp['net_amount']:.2f}",
        ])
    
    # Write totals row
    writer.writerow([
        '',
        'TOTAL AMOUNT PAID',
        '0',
        '0',
        f"{totals['total_gross_salary']:.2f}",
        f"{totals['total_daily_salary']:.2f}",
        totals['total_days'],
        f"{totals['total_salary']:.2f}",
        f"{totals['total_deduction']:.2f}",
        f"{totals['total_net_amount']:.2f}",
    ])
    
    return response

# ==================== OTHER VIEWS ====================

@login_required
@hr_required
def all_stations(request):
    """Display all stations with employee counts"""
    # Get employee counts for each station
    stations_data = {
        'musanze_count': Employee.objects.filter(station='Musanze', is_active=True).count(),
        'gisenyi_count': Employee.objects.filter(station='Gisenyi', is_active=True).count(),
        'mahoko_count': Employee.objects.filter(station='Mahoko', is_active=True).count(),
        'mukamira_count': Employee.objects.filter(station='Mukamira', is_active=True).count(),
        'kabaya_count': Employee.objects.filter(station='Kabaya', is_active=True).count(),
        'ngororero_count': Employee.objects.filter(station='Ngororero', is_active=True).count(),
        'kidaho_count': Employee.objects.filter(station='Kidaho', is_active=True).count(),
        'pfunda_count': Employee.objects.filter(station='Pfunda', is_active=True).count(),
    }
    
    # Calculate totals
    total_employees = Employee.objects.filter(is_active=True).count()
    total_stations = 8  # Fixed number of stations
    active_employees = total_employees
    average_per_station = total_employees // total_stations if total_stations > 0 else 0
    
    context = {
        **stations_data,
        'total_employees': total_employees,
        'total_stations': total_stations,
        'active_employees': active_employees,
        'average_per_station': average_per_station,
    }
    
    return render(request, 'admin/all_stations.html', context)


def admin_register(request):
    return render(request, 'staff_dashboard/admin_register.html')


@login_required
@hr_required
def site_settings(request):
    """Site settings management"""
    settings_obj = SiteSettings.load()
    
    if request.method == 'POST':
        form = SiteSettingsForm(request.POST, request.FILES, instance=settings_obj)
        if form.is_valid():
            form.save()
            messages.success(request, '✅ Site settings updated successfully!')
            return redirect('accounts:site_settings')
        else:
            messages.error(request, '❌ Please correct the errors below.')
    else:
        form = SiteSettingsForm(instance=settings_obj)
    
    context = {
        'form': form,
        'settings': settings_obj,
    }
    return render(request, 'admin/site_settings.html', context)


def site_settings_context(request):
    """Make site settings available to all templates"""
    try:
        settings_obj = SiteSettings.load()
        return {
            'site_settings': settings_obj
        }
    except:
        return {'site_settings': None}
    


@login_required
@hr_required
def save_to_history(request, station_name):
    """Save current payroll data to history"""
    if request.method == 'POST':
        try:
            # Get session data for days and deductions
            session_key_days = f'employee_days_{station_name}'
            session_key_deductions = f'employee_deductions_{station_name}'
            
            days_data = request.session.get(session_key_days, {})
            deductions_data = request.session.get(session_key_deductions, {})
            
            # Convert session data back to proper types
            days_data = float_to_decimal(days_data)
            deductions_data = float_to_decimal(deductions_data)
            
            # Get employees for this station
            employees = Employee.objects.filter(station=station_name, is_active=True).order_by('first_name')
            
            # Calculate employee data with current session values
            employee_data = calculate_employee_data(employees, days_data, deductions_data)
            totals = calculate_totals(employee_data)
            
            # Convert ALL Decimal objects to float for JSON serialization
            def convert_decimals_to_floats(obj):
                if isinstance(obj, Decimal):
                    return float(obj)
                elif isinstance(obj, dict):
                    return {k: convert_decimals_to_floats(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [convert_decimals_to_floats(item) for item in obj]
                return obj
            
            # Convert employee data
            employee_data_json = convert_decimals_to_floats(employee_data)
            
            # Convert totals
            totals_json = convert_decimals_to_floats(totals)
            
            # Create payroll history record
            payroll_history = PayrollHistory.objects.create(
                station_name=station_name,
                payroll_date=timezone.now().date(),
                employee_data=employee_data_json,
                totals=totals_json,
                created_by=request.user
            )
            
            messages.success(request, f'✅ Payroll data for {station_name} saved to history successfully!')
            
            # REDIRECT TO HISTORY PAGE INSTEAD OF STATION EMPLOYEES
            return redirect('accounts:payroll_history')
            
        except Exception as e:
            logger.error(f"Error saving to history: {str(e)}")
            messages.error(request, f'❌ Error saving payroll data to history: {str(e)}')
    
    # If there's an error or it's not a POST request, redirect back to station employees
    return redirect('accounts:station_employees', station_name=station_name)


@login_required
@hr_required
def payroll_history(request):
    """View and filter payroll history"""
    history_records = PayrollHistory.objects.all().order_by('-payroll_date', '-created_at')
    
    # Initialize filter form
    filter_form = PayrollHistoryFilterForm(request.GET or None)
    
    # Apply filters
    if filter_form.is_valid():
        date_filter = filter_form.cleaned_data.get('date_filter')
        start_date = filter_form.cleaned_data.get('start_date')
        end_date = filter_form.cleaned_data.get('end_date')
        station_filter = filter_form.cleaned_data.get('station_filter')
        
        today = timezone.now().date()
        
        # Date filtering
        if date_filter:
            if date_filter == 'today':
                history_records = history_records.filter(payroll_date=today)
            elif date_filter == 'yesterday':
                history_records = history_records.filter(payroll_date=today - timedelta(days=1))
            elif date_filter == 'this_week':
                start_of_week = today - timedelta(days=today.weekday())
                history_records = history_records.filter(payroll_date__gte=start_of_week)
            elif date_filter == 'last_week':
                start_of_last_week = today - timedelta(days=today.weekday() + 7)
                end_of_last_week = start_of_last_week + timedelta(days=6)
                history_records = history_records.filter(payroll_date__range=[start_of_last_week, end_of_last_week])
            elif date_filter == 'this_month':
                history_records = history_records.filter(
                    payroll_date__year=today.year,
                    payroll_date__month=today.month
                )
            elif date_filter == 'last_month':
                first_day_of_last_month = today.replace(day=1) - timedelta(days=1)
                first_day_of_last_month = first_day_of_last_month.replace(day=1)
                last_day_of_last_month = today.replace(day=1) - timedelta(days=1)
                history_records = history_records.filter(
                    payroll_date__range=[first_day_of_last_month, last_day_of_last_month]
                )
            elif date_filter == 'this_year':
                history_records = history_records.filter(payroll_date__year=today.year)
            elif date_filter == 'last_year':
                history_records = history_records.filter(payroll_date__year=today.year - 1)
        
        # Custom date range
        if start_date and end_date:
            history_records = history_records.filter(payroll_date__range=[start_date, end_date])
        elif start_date:
            history_records = history_records.filter(payroll_date__gte=start_date)
        elif end_date:
            history_records = history_records.filter(payroll_date__lte=end_date)
        
        # Station filtering
        if station_filter:
            history_records = history_records.filter(station_name=station_filter)
    
    # Calculate statistics
    total_records = history_records.count()
    total_amount = sum(record.get_total_amount() for record in history_records)
    total_employees = sum(record.get_employee_count() for record in history_records)
    
    context = {
        'history_records': history_records,
        'filter_form': filter_form,
        'total_records': total_records,
        'total_amount': total_amount,
        'total_employees': total_employees,
    }
    
    return render(request, 'admin/payroll_history.html', context)


@login_required
@hr_required
def view_payroll_history_detail(request, history_id):
    """View detailed payroll history record"""
    try:
        history_record = PayrollHistory.objects.get(id=history_id)
        
        context = {
            'history_record': history_record,
            'employee_data': history_record.employee_data,
            'totals': history_record.totals,
            'station_name': history_record.station_name,
            'payroll_date': history_record.payroll_date,
        }
        
        return render(request, 'admin/payroll_history_detail.html', context)
        
    except PayrollHistory.DoesNotExist:
        messages.error(request, "Payroll history record not found.")
        return redirect('accounts:payroll_history')


@login_required
@hr_required
def delete_payroll_history(request, history_id):
    """Delete payroll history record"""
    if request.method == 'POST':
        try:
            history_record = PayrollHistory.objects.get(id=history_id)
            station_name = history_record.station_name
            history_record.delete()
            messages.success(request, f'✅ Payroll history record deleted successfully!')
        except PayrollHistory.DoesNotExist:
            messages.error(request, "Payroll history record not found.")
    
    return redirect('accounts:payroll_history')


@login_required
@hr_required
def export_history_pdf(request, history_id):
    """Export payroll history to PDF"""
    try:
        history_record = PayrollHistory.objects.get(id=history_id)
        
        template_path = 'admin/payroll_history_pdf.html'
        context = {
            'station_name': history_record.station_name,
            'employee_data': history_record.employee_data,
            'totals': history_record.totals,
            'payroll_date': history_record.payroll_date,
            'export_date': datetime.now().strftime("%Y-%m-%d"),
        }
        
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{history_record.station_name}_payroll_history_{history_record.payroll_date}.pdf"'
        
        template = get_template(template_path)
        html = template.render(context)
        
        # Create PDF
        pisa_status = pisa.CreatePDF(html, dest=response)
        
        if pisa_status.err:
            return HttpResponse('We had some errors <pre>' + html + '</pre>')
        return response
        
    except PayrollHistory.DoesNotExist:
        messages.error(request, "Payroll history record not found.")
        return redirect('accounts:payroll_history')