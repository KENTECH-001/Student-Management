
from django.urls import path
from . import views


urlpatterns = [

    # PUBLIC WEBSITE

    path('', views.index, name='index'),
    path('role/', views.role, name='role'),
    path('school-application/', views.school_application, name='school_application'),
    path('about', views.about, name='about'),
    path('features', views.features, name='features'),
    path('pricing', views.pricing, name='pricing'),
    path('how_it_works', views.how_it_works, name='how_it_works'),
    path('contact', views.contact, name='contact'),
    path('schools/<slug:slug>/', views.school_website, name='school_website'),

    # PLATFORM OWNER AUTHENTICATION

    path('admin/register/', views.register_admin, name='register_admin'),
    path('platform-owner/login/', views.platform_owner_login, name='platform_owner_login'),
    path('logout/', views.logout, name='logout'),


    # LEGACY ADMIN DASHBOARD

    path('admin/dashboard/', views.admin_dashboard, name='admin_dashboard'),

    path('admin/register-teacher/', views.register_teacher, name='register_teacher'),
    path('admin/teachers/', views.list_teacher, name='list_teacher'),
    path('admin/teachers/update/', views.update_teacher, name='update_teacher'),
    path('admin/teachers/update-list/', views.list_update_teacher, name='list_update_teacher'),
    path('admin/teachers/delete-list/', views.list_delete_teacher, name='list_delete_teacher'),
    path('admin/teachers/delete/', views.delete_teacher, name='delete_teacher'),

    path('admin/students/new/', views.new_student, name='new_student'),
    path('admin/students/details/', views.student_details, name='student_details'),
    path('admin/students/update/', views.update_student, name='update_student'),
    path('admin/students/delete/', views.delete_student, name='delete_student'),
    path('admin/students/list/', views.list_students, name='list_students'),

    path('admin/classes/', views.student_class, name='student_class'),
    path('admin/classes/count/', views.count, name='count'),

    path('admin/classes/SS1/', views.SS1, name='SS1'),
    path('admin/classes/SS2/', views.SS2, name='SS2'),
    path('admin/classes/SS3/', views.SS3, name='SS3'),
    path('admin/classes/JSS1/', views.JSS1, name='JSS1'),
    path('admin/classes/JSS2/', views.JSS2, name='JSS2'),
    path('admin/classes/JSS3/', views.JSS3, name='JSS3'),

    path('admin/results/', views.admin_view_results, name='admin_view_results'),
    path('admin/timetable/upload/', views.upload_timetable, name='upload_timetable'),
    path('admin/settings/', views.admin_settings, name='admin_settings'),


    # STUDENT REGISTRATION AND LOGIN

    path('student/confirm-id/', views.confirm_student_id, name='confirm_student_id'),
    path('student/verify/', views.verify_student, name='verify_student'),
    path('student/register/', views.register_student, name='register_student'),
    path('student/login/', views.school_student_login, name='login_student'),


    # TEACHER LOGIN

    path(
    'teacher/login/',
    views.school_teacher_login,
    name='teacher_login'),


    # SCHOOL APPLICATION MANAGEMENT

    path('platform/applications/', views.manage_school_applications, name='manage_school_applications'),
    path('platform/applications/verify-payment/', views.verify_school_payment, name='verify_school_payment'),
    path('platform/applications/activate-school/', views.activate_school, name='activate_school'),
    path('platform/applications/<int:application_id>/details/', views.platform_owner_application_details, name='platform_owner_application_details'),
    path('platform-owner/domains/<int:domain_id>/action/', views.platform_owner_manage_domain_action, name='platform_owner_manage_domain_action'),


    # PLATFORM OWNER DASHBOARD

    path('platform/dashboard/', views.platform_owner_dashboard, name='platform_owner_dashboard'),
    path('platform/schools/', views.platform_owner_manage_schools, name='platform_owner_manage_schools'),
    path('platform/schools/<int:school_id>/', views.platform_owner_school_details, name='platform_owner_school_details'),
    path('platform/schools/<int:school_id>/toggle-status/', views.platform_owner_toggle_school_status, name='platform_owner_toggle_school_status'),

    path('platform/payments/', views.platform_owner_manage_payments, name='platform_owner_manage_payments'),
    path('platform/domains/', views.platform_owner_manage_domains, name='platform_owner_manage_domains'),

    path('platform/support/', views.platform_owner_manage_support, name='platform_owner_manage_support'),
    path('platform/support/<int:ticket_id>/', views.platform_owner_support_ticket_details, name='platform_owner_support_ticket_details'),
    path('platform/support/<int:ticket_id>/reply/', views.platform_owner_reply_support_ticket, name='platform_owner_reply_support_ticket'),
    path('platform/support/<int:ticket_id>/status/', views.platform_owner_update_support_status, name='platform_owner_update_support_status'),
    path('platform-owner/contact-messages/<int:message_id>/read/', views.platform_owner_mark_message_read, name='platform_owner_mark_message_read'),
    path('platform-owner/payments/<int:payment_id>/verify/', views.platform_owner_verify_payment, name='platform_owner_verify_payment'),
    path('platform-owner/school-admin/<int:admin_id>/manage/', views.platform_owner_manage_school_admin, name='platform_owner_manage_school_admin'),


    path('platform/activity-logs/', views.platform_owner_activity_logs, name='platform_owner_activity_logs'),
    path('platform-owner/contact-messages/', views.platform_owner_manage_contact_messages, name='platform_owner_manage_contact_messages'),
    path('platform/domains/add/', views.add_school_domain, name='add_school_domain'),
    path('platform/domains/verify/', views.verify_school_domain, name='verify_school_domain'),
    path('platform/domains/set-primary/', views.set_primary_domain, name='set_primary_domain'),
    path('platform-owner/schools/<int:school_id>/edit/', views.platform_owner_edit_school, name='platform_owner_edit_school'),

    path('platform/subscriptions/create/', views.create_school_subscription, name='create_school_subscription'),
    path('platform/subscriptions/<int:subscription_id>/renew/', views.platform_owner_renew_subscription, name='platform_owner_renew_subscription'),

    path('platform/school-admins/create/', views.create_school_admin, name='create_school_admin'),
    path('platform-owner/subscriptions/', views.platform_owner_manage_subscriptions, name='platform_owner_manage_subscriptions'),
    path('school-admin/change-password/', views.change_school_admin_password, name='change_school_admin_password'),

    #CREATING THE SCHOOL ADMIN 
    path('platform-owner/create-school-admin/', views.create_school_admin, name='create_school_admin'),
    path('school-admin/change-password/', views.change_school_admin_password, name='change_school_admin_password'),
    # SCHOOL ADMIN LOGIN

    path('school-admin/login/', views.school_admin_login, name='school_admin_login'),


    # SCHOOL ADMIN DASHBOARD

    path('school-admin/dashboard/', views.school_admin_dashboard, name='school_admin_dashboard'),

    # Students
    path('school-admin/students/add/', views.school_admin_add_student, name='school_admin_add_student'),
    path('school-admin/students/', views.school_admin_list_students, name='school_admin_list_students'),
    path('school-admin/students/<int:student_id>/update/', views.school_admin_update_student, name='school_admin_update_student'),
    path('school-admin/students/<int:student_id>/delete/', views.school_admin_delete_student, name='school_admin_delete_student'),

    # Teachers
    path('school-admin/teachers/add/', views.school_admin_add_teacher, name='school_admin_add_teacher'),
    path('school-admin/teachers/', views.school_admin_list_teachers, name='school_admin_list_teachers'),
    path('school-admin/teachers/<int:teacher_id>/update/', views.school_admin_update_teacher, name='school_admin_update_teacher'),
    path('school-admin/teachers/<int:teacher_id>/delete/', views.school_admin_delete_teacher, name='school_admin_delete_teacher'),

    # Classes
    path('school-admin/classes/add/', views.school_admin_add_class, name='school_admin_add_class'),
    path('school-admin/classes/', views.school_admin_list_classes, name='school_admin_list_classes'),
    path('school-admin/classes/<int:class_id>/update/', views.school_admin_update_class, name='school_admin_update_class'),
    path('school-admin/classes/<int:class_id>/delete/', views.school_admin_delete_class, name='school_admin_delete_class'),

    # Subjects
    path('school-admin/subjects/add/', views.school_admin_add_subject, name='school_admin_add_subject'),
    path('school-admin/subjects/', views.school_admin_list_subjects, name='school_admin_list_subjects'),
    path('school-admin/subjects/<int:subject_id>/update/', views.school_admin_update_subject, name='school_admin_update_subject'),
    path('school-admin/subjects/<int:subject_id>/delete/', views.school_admin_delete_subject, name='school_admin_delete_subject'),

    # Subject assignments
    path('school-admin/subjects/assign-class/', views.school_admin_assign_subject, name='school_admin_assign_subject'),
    path('school-admin/subjects/assign-teacher/', views.school_admin_assign_teacher_subject, name='school_admin_assign_teacher_subject'),
    path('school-admin/subjects/class/<int:assignment_id>/remove/', views.school_admin_remove_class_subject, name='school_admin_remove_class_subject'),
    path('school-admin/subjects/teacher/<int:assignment_id>/remove/', views.school_admin_remove_teacher_subject, name='school_admin_remove_teacher_subject'),

    # Academic sessions and terms
    path('school-admin/sessions/', views.school_admin_manage_sessions, name='school_admin_manage_sessions'),
    path('school-admin/sessions/<int:session_id>/delete/', views.school_admin_delete_session, name='school_admin_delete_session'),
    path('school-admin/terms/', views.school_admin_manage_terms, name='school_admin_manage_terms'),
    path('school-admin/terms/<int:term_id>/delete/', views.school_admin_delete_term, name='school_admin_delete_term'),

    # Settings
    path('school-admin/settings/', views.school_admin_settings, name='school_admin_settings'),

    # Timetable
    path('school-admin/timetable/', views.school_admin_upload_timetable, name='school_admin_upload_timetable'),
    path('school-admin/timetable/<int:timetable_id>/delete/', views.school_admin_delete_timetable, name='school_admin_delete_timetable'),

    # Attendance and results
    path('school-admin/attendance/', views.school_admin_attendance_overview, name='school_admin_attendance_overview'),
    path('school-admin/results/', views.school_admin_results_overview, name='school_admin_results_overview'),


    # TEACHER DASHBOARD

    path('teacher/dashboard/', views.teacher_dashboard, name='teacher_dashboard'),
    path('teacher/attendance/mark/', views.teacher_mark_attendance, name='teacher_mark_attendance'),
    path('teacher/attendance/history/', views.teacher_attendance_history, name='teacher_attendance_history'),
    path('teacher/results/upload/', views.teacher_upload_results, name='teacher_upload_results'),
    path('teacher/results/history/', views.teacher_result_history, name='teacher_result_history'),


    # STUDENT DASHBOARD

    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/profile/', views.student_profile, name='student_profile'),
    path('student/results/', views.student_view_results, name='student_view_results'),
    path('student/attendance/', views.student_view_attendance, name='student_view_attendance'),
    path('student/timetable/', views.student_view_timetable, name='student_view_timetable'),

]
