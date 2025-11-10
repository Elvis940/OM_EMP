from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

app_name = 'accounts'

urlpatterns = [
    # ==================== AUTHENTICATION URLs ====================
    path('admin/login/', views.admin_login, name='admin_login'),
    path('staff/login/', views.staff_login, name='staff_login'),
    path('workers/login/', views.workers_login, name='workers_login'),
    path('logout/', views.logout_view, name='logout'),
    
    # ==================== DASHBOARD URLs ====================
    path('hr/dashboard/', views.hr_dashboard, name='hr_dashboard'),
    path('staff/dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path('accountant-dashboard/', views.accountant_dashboard, name='accountant_dashboard'),
    
    # ==================== HR MANAGEMENT URLs ====================
    # Admin Registration
    path('admin/register/', views.admin_register, name='admin_register'),
    
    # Staff Management
    path('hr/staff/', views.staff_management, name='staff_management'),
    path('hr/staff/add/', views.add_staff, name='add_staff'),
    path('hr/staff/<str:staff_id>/view/', views.view_staff, name='view_staff'),
    path('hr/staff/<str:staff_id>/edit/', views.edit_staff, name='edit_staff'),
    path('hr/staff/<str:staff_id>/delete/', views.delete_staff, name='delete_staff'),
    path('hr/staff/<str:staff_id>/deactivate/', views.deactivate_staff, name='deactivate_staff'),
    
    # Employee Management
    path('employees/', views.employee_management, name='employee_management'),
    path('employees/add/', views.add_employee, name='add_employee'),
    path('employees/<str:employee_id>/', views.view_employee, name='view_employee'),
    path('employees/<str:employee_id>/edit/', views.edit_employee, name='edit_employee'),
    path('employees/<str:employee_id>/delete/', views.delete_employee, name='delete_employee'),
    path('employees/<str:employee_id>/toggle-status/', views.toggle_employee_status, name='toggle_employee_status'),
    
    # Site Settings
    path('admin/settings/', views.site_settings, name='site_settings'),
    
    # ==================== STATION MANAGER URLs ====================
    path('staff/workers/', views.station_workers, name='station_workers'),
    path('staff/workers/add/', views.add_station_worker, name='add_station_worker'),
    path('staff/workers/<str:employee_id>/', views.view_station_worker, name='view_station_worker'),
    path('staff/workers/<str:employee_id>/edit/', views.edit_station_worker, name='edit_station_worker'),
    
    # ==================== STATION EMPLOYEES & SALARY URLs ====================
    path('all-stations/', views.all_stations, name='all_stations'),
    path('station-employees/<str:station_name>/', views.station_employees, name='station_employees'),
    path('station-employees/<str:station_name>/update/', views.update_employee_ajax, name='update_employee_ajax'),
    
    # ==================== EXPORT URLs ====================
    path('station-employees/<str:station_name>/pdf/', views.export_pdf, name='export_pdf'),
    path('station-employees/<str:station_name>/excel/', views.export_excel, name='export_excel'),
    path('station-employees/<str:station_name>/csv/', views.export_csv, name='export_csv'),
    
    
    # Payroll History URLs
path('payroll-history/', views.payroll_history, name='payroll_history'),
path('payroll-history/<int:history_id>/', views.view_payroll_history_detail, name='view_payroll_history_detail'),
path('payroll-history/<int:history_id>/delete/', views.delete_payroll_history, name='delete_payroll_history'),
path('payroll-history/<int:history_id>/export-pdf/', views.export_history_pdf, name='export_history_pdf'),
path('station-employees/<str:station_name>/save-history/', views.save_to_history, name='save_to_history'),
]