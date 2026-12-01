from datetime import timedelta, date
import requests

import secrets
import string
from django.utils.text import slugify
from django.core.mail import send_mail

from functools import wraps
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password


from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password


from django.core.paginator import Paginator
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.contrib import messages, auth
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.hashers import make_password, check_password
from django.utils import timezone
from django.conf import settings
from django.views.decorators.cache import never_cache
from django.core.exceptions import ValidationError
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from cloudinary import uploader
from django.db import transaction, IntegrityError
from .models import (
    Student,
    Teacher,
    Student_attendance,
    StudentLogin,
    SchoolClass,
    Subject,
    StudentResult,
    Timetable,
    SchoolSettings,
    SchoolInfo,
    SchoolApplication,
    SchoolDomain,
    SchoolSubscription,
    SchoolPayment,
    SchoolFeature,
    SchoolSupportTicket,
    SupportTicketReply,
    SchoolActivityLog,
    AcademicSession,
    Term,
    ClassSubject,
    TeacherSubject,
    SchoolAdmin,
    ContactMessage
)

from django.utils.dateparse import parse_date
from .serializers import StudentSerializer# Create your views here.


def index(request):
    return render(request, 'index.html')


def about(request):
    return render(request, 'about.html')


def features(request):
    return render(request, 'features.html')


def pricing(request):
    return render(request, 'pricing.html')


def how_it_works(request):
    return render(request, 'how_it_works.html')


def contact(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        subject = request.POST.get('subject')
        message = request.POST.get('message')

        ContactMessage.objects.create(
            name=name,
            email=email,
            subject=subject,
            message=message
        )

        messages.success(request, 'Your message has been sent successfully!')
        return redirect('contact')

    return render(request, 'contact.html')





def role(request):
    return render(request, 'role.html')





def school_role(request, slug):
    school = get_object_or_404(
        SchoolInfo,
        slug=slug,
        is_active=True
    )
    return render(request, 'role.html', {
        'school': school
    })






def log_school_activity(school, user, action, description=''):
    SchoolActivityLog.objects.create(
        school=school,
        user=user,
        action=action,
        description=description
    )




def logout(request):
    auth.logout(request)
    messages.success(request, 'You have successfully logged out!')
    return redirect('index')




def school_admin_password_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.user.is_authenticated:
            return redirect('school_admin_login')

        if not hasattr(request.user, 'school_admin'):
            messages.error(
                request,
                'You are not authorised to access this page.'
            )
            return redirect('school_admin_login')

        school_admin = request.user.school_admin

        if not request.user.is_active or not school_admin.is_active:
            auth.logout(request)
            messages.error(
                request,
                'Your administrator account is currently inactive.'
            )
            return redirect('school_admin_login')

        if not school_admin.school.is_active:
            auth.logout(request)
            messages.error(
                request,
                'This school account is currently inactive.'
            )
            return redirect('school_admin_login')

        if school_admin.must_change_password:
            return redirect('change_school_admin_password')

        return view_func(request, *args, **kwargs)

    return wrapper






def register_admin(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        full_name=request.POST.get('fullname')
        email=request.POST.get('email')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if User.objects.filter(is_superuser=True).exists():
            messages.error(request, 'The Admin is already created. Login instead.')
            return redirect('login_admin')

        if password != confirm_password:
            messages.error(request, 'Passwords do not match!')
            return redirect('register_admin')

        user = User.objects.create_superuser(
            username=username,
            first_name=full_name,
            email=email,
            password=password
        )
        messages.success(request, 'Admin account created successfully!')
        return redirect('login_admin')

    return render(request, 'register_admin.html')


def is_admin(user):
    return user.is_authenticated and user.is_superuser


def admin_required(view_func):
    return user_passes_test(
        is_admin,
        login_url='login_admin'
    )(view_func)





def platform_owner_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = auth.authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None and user.is_superuser and user.is_active:
            auth.login(request, user)
            return redirect('platform_owner_dashboard')

        messages.error(request, 'Invalid Credentials')

    return render(request, 'platform_owner_login.html')


@admin_required
@user_passes_test(is_admin)
def register_teacher(request):
    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        username = request.POST.get('username')
        email = request.POST.get('email')
        assigned_class = request.POST.get('assigned_class')
        gender = request.POST.get('gender')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, 'The passwords do not match!')
            return redirect('register_teacher')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists!')
            return redirect('register_teacher')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists!')
            return redirect('register_teacher')

        with transaction.atomic():
            user = User.objects.create_user(
            username=username,
            first_name=fullname,
            email=email,
            password=password
            )

        school_class = SchoolClass.objects.get(name=assigned_class)

        Teacher.objects.create(
        user=user,
        assigned_class=school_class,
        gender=gender
    )
        messages.success(request, 'Teacher successfully registered!')
        return redirect('admin_dashboard')

    return render(request, 'register_teacher.html')



@admin_required
@user_passes_test(is_admin)
def list_teacher(request):
    teachers=Teacher.objects.select_related('user', 'assigned_class').all()
    return render (request, 'list_teacher.html', {'teachers':teachers})




@admin_required
@user_passes_test(is_admin)
def update_teacher(request):
    if request.method == 'POST':
        username = request.POST.get('username')

        teacher = get_object_or_404(
            Teacher,
            user__username=username
        )

        teacher.user.first_name = request.POST.get('fullname')
        teacher.user.email = request.POST.get('email')
        teacher.gender = request.POST.get('gender')

        teacher.assigned_class = get_object_or_404(
            SchoolClass,
            id=request.POST.get('assigned_class')
        )

        teacher.user.save()
        teacher.save()

        messages.success(
            request,
            'Teacher record updated successfully!'
        )
        return redirect('admin_dashboard')

    username = request.GET.get('username')

    if not username:
        return redirect('admin_dashboard')

    teacher = get_object_or_404(
        Teacher,
        user__username=username
    )

    classes = SchoolClass.objects.all()

    return render(
        request,
        'update_teacher.html',
        {
            'details': teacher,
            'classes': classes
        }
    )

@admin_required
@user_passes_test(is_admin)
def list_update_teacher(request):
    teachers = Teacher.objects.select_related('user', 'assigned_class').all()
    return render(request, 'list_update_teacher.html', {'data':teachers})


@admin_required
@user_passes_test(is_admin)
def list_delete_teacher(request):
    teachers = Teacher.objects.select_related('user', 'assigned_class').all()
    return render(request, 'list_delete_teacher.html', {'data':teachers})



@admin_required
@user_passes_test(is_admin)
def delete_teacher(request):

    if request.method == 'POST':
        username = request.POST.get('username')

        teacher = get_object_or_404(
            Teacher,
            user__username=username
        )

        teacher.user.delete()

        messages.success(
            request,
            'Teacher deleted successfully!'
        )

        return redirect('admin_dashboard')

    username = request.GET.get('username')

    if username:
        teacher = get_object_or_404(
            Teacher,
            user__username=username
        )

        return render(
            request,
            'delete_teacher.html',
            {'details': teacher}
        )

    return redirect('admin_dashboard')



def confirm_student_id(request):
    if request.method == 'POST':
        student_id = request.POST.get('student_id')

        student = Student.objects.filter(
            student_id=student_id
        ).first()

        if not student:
            messages.error(request, 'Student ID does not exist!')
            return redirect('confirm_student_id')

        if StudentLogin.objects.filter(student=student).exists():
            messages.error(request, 'Account already exists!')
            return redirect('confirm_student_id')

        request.session['student_id'] = student.student_id
        request.session['verification_passed'] = False

        if test_mail(request, student):
            return redirect('verify_student')

        messages.error(
        request,
        'Unable to send verification email. Please try again later.')

        return redirect('confirm_student_id')
    return render(request, 'confirm_student_id.html')




def test_mail(request, student):
    email = student.email

    code = str(secrets.randbelow(900000) + 100000)

    url = "https://api.brevo.com/v3/smtp/email"

    headers = {
        "accept": "application/json",
        "api-key": settings.BREVO_API_KEY,
        "content-type": "application/json"
    }

    data = {
        "sender": {
            "name": "EduManage",
            "email": settings.DEFAULT_FROM_EMAIL
        },
        "to": [
            {"email": email}
        ],
        "subject": "Confirmation Of The Student",
        "textContent": f"Your confirmation code is {code}"
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=data,
            timeout=20
        )

        response.raise_for_status()

        request.session['verification_code'] = make_password(code)
        request.session['verification_expiry'] = (
            timezone.now() + timedelta(minutes=5)
        ).timestamp()

        return True

    except requests.RequestException as e:
        print("Brevo email error:", e)

    if e.response is not None:
            print("Brevo response:", e.response.text)

    return False



def verify_student(request):
    if request.method == 'POST':
        confirmation = request.POST.get('confirmation', '').strip()

        saved_code = request.session.get('verification_code')
        expiry = request.session.get('verification_expiry')

        if not saved_code or not expiry:
            messages.error(request, 'Request a new verification code.')
            return redirect('confirm_student_id')

        if timezone.now().timestamp() > expiry:
            messages.error(request, 'Verification code has expired.')
            return redirect('confirm_student_id')

        if check_password(confirmation, saved_code):
            request.session['verification_passed'] = True

            del request.session['verification_code']
            del request.session['verification_expiry']

            return redirect('register_student')

        messages.error(request, 'Incorrect verification code!')
        return redirect('verify_student')

    return render(request, 'verify_student.html')



def register_student(request):
    if not request.session.get('verification_passed'):
        return redirect('confirm_student_id')

    student_id = request.session.get('student_id')
    student = Student.objects.filter(student_id=student_id).first()

    if not student:
        return redirect('confirm_student_id')

    if StudentLogin.objects.filter(student=student).exists():
        messages.error(request, 'Account already exists!')
        return redirect('confirm_student_id')

    if User.objects.filter(username=student.student_id).exists():
        messages.error(request, 'An account with this Student ID already exists.')
        return redirect('confirm_student_id')

    if request.method == 'POST':
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, "Passwords don't match!")
            return redirect('register_student')

        with transaction.atomic():
            user = User.objects.create_user(
                username=student.student_id,
                password=password,
                email=student.email
            )

            StudentLogin.objects.create(
                student=student,
                user=user
            )

        request.session.pop('student_id', None)
        request.session.pop('verification_passed', None)

        messages.success(request, 'Account created successfully!')
        return redirect('student_login')

    return render(request, 'register_student.html')



def student_login(request, slug):
    school = get_object_or_404(
        SchoolInfo,
        slug=slug,
        is_active=True
    )

    if request.method == 'POST':
        username = request.POST.get('student_id')
        password = request.POST.get('password')

        user = auth.authenticate(
            username=username,
            password=password
        )

        if user is not None:

            if hasattr(user, 'student_login'):

                student = user.student_login.student

                if student.school_id != school.id:
                    messages.error(
                        request,
                        'This student account does not belong to this school.'
                    )
                    return redirect('student_login', slug=slug)

                auth.login(request, user)

                return redirect('student_dashboard')

            messages.error(
                request,
                'This account is not a student account!'
            )
            return redirect('student_login', slug=slug)

        messages.error(request, 'Invalid Credentials')
        return redirect('student_login', slug=slug)

    return render(request, 'student_login.html', {
        'school': school
    })





@admin_required
@user_passes_test(is_admin)
def new_student(request):
    if request.method == 'POST':
        student_ID = request.POST.get('student_ID')
        class_id = request.POST.get('student_class')

        if Student.objects.filter(student_id=student_ID).exists():
            messages.error(request, 'Student ID already exists!')
            return redirect('new_student')

        school_class = get_object_or_404(
            SchoolClass,
            id=class_id
        )

        Student.objects.create(
            student_id=student_ID,
            firstName=request.POST.get('student_firstName'),
            surname=request.POST.get('student_surname'),
            middleName=request.POST.get('student_middleName'),
            email=request.POST.get('student_email'),
            assigned_class=school_class,
            gender=request.POST.get('student_gender')
        )

        messages.success(
            request,
            'You have successfully added the student!'
        )
        return redirect('admin_dashboard')

    return render(request, 'new_student.html')




def teacher_login(request, slug):
    school = get_object_or_404(
        SchoolInfo,
        slug=slug,
        is_active=True
    )

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = auth.authenticate(
            username=username,
            password=password
        )

        if user is not None:

            if hasattr(user, 'teacher'):

                teacher = user.teacher

                if teacher.school_id != school.id:
                    messages.error(
                        request,
                        'This teacher account does not belong to this school.'
                    )
                    return redirect('teacher_login', slug=slug)

                auth.login(request, user)

                return redirect('teacher_dashboard')

            messages.error(
                request,
                'This account is not a teacher account!'
            )
            return redirect('teacher_login', slug=slug)

        messages.error(request, 'Invalid credentials!')
        return redirect('teacher_login', slug=slug)

    return render(request, 'teacher_login.html', {
        'school': school
    })





def logout(request):
    auth.logout(request)
    messages.success(request, 'You have successfully logged out!')
    return redirect('index')


@never_cache
@admin_required
def admin_dashboard(request):
    students = Student.objects.all()
    teachers = Teacher.objects.all()

    return render(
        request,
        'admin_dashboard.html',
        {'names': students, 'list': teachers})


@admin_required
def student_details(request):
    search = request.GET.get('search')
    search_data = Student.objects.filter(student_id=search)
    return render(request, 'student_details.html', {'details': search_data})


@admin_required
def update_student(request):
    if request.method == 'POST':
        student_id = request.POST.get('id')
        data = get_object_or_404(Student, student_id=student_id)
        data.firstName = request.POST.get('firstname')
        data.surname = request.POST.get('surname')
        data.middleName =request.POST.get('middlename')
        data.email = request.POST.get('email')
        data.studentClass = request.POST.get('class')
        data.gender = request.POST.get('gender')

        data.save()
        messages.success(request, 'Student Updated Successfully!')
        return redirect('admin_dashboard')
        

    student_id = request.GET.get('id')
    

    if student_id:
        if Student.objects.filter(student_id=student_id).exists():
            data = get_object_or_404(Student, student_id=student_id)
            return render(request, 'update_student.html', {'details': data})

        else:
            messages.error(request, 'Student Not Found')
            return redirect('update_student')

    return render(request, 'update_student.html')



@admin_required
def delete_student(request):
    if request.method =='POST':
        student_id = request.POST.get('id')
        data = get_object_or_404(Student, student_id=student_id)
        data.delete()
        messages.success(request, 'Student Deleted Successfully!')
        return redirect('admin_dashboard')

    student_id =  request.GET.get('id')

    if student_id:
        data = Student.objects.filter(student_id=student_id).first()
        return render(request, 'delete_student.html', {'detail':data})
    return render(request, 'delete_student.html')



@admin_required
def student_class(request):
    return render(request, 'student_class.html')



@admin_required
def SS1(request):
    tb1 = Student.objects.filter(assigned_class__name='SS1').values()
    return render(request, 'SS1.html', {'tb1': tb1})

@admin_required
def SS2(request):
    tb2 = Student.objects.filter(assigned_class_name='SS2').values()
    return render(request, 'SS2.html', {'tb2':tb2})


@admin_required
def SS3(request):
    tb3 = Student.objects.filter(assigned_class_name='SS3').values()
    return render(request, 'SS3.html', {'tb3':tb3})


@admin_required
def JSS1(request):
    tb4 = Student.objects.filter(assigned_class_name='JSS1').values()
    return render(request, 'JSS1.html', {'tb4':tb4})


@admin_required
def JSS2(request):
    tb5 = Student.objects.filter(assigned_class_name='JSS2').values()
    return render(request, 'JSS2.html', {'tb5':tb5})


@admin_required
def JSS3(request):
    tb6 = Student.objects.filter(assigned_class_name='JSS3').values()
    return render(request, 'JSS3.html', {'tb6':tb6})


@admin_required
def list_students(request):
    names = Student.objects.all().values()
    return render (request, 'list_students.html', {'names':names})

@admin_required
def count(request):
    count1 = Student.objects.filter(assigned_class__name='JSS1').count()
    count2 = Student.objects.filter(assigned_class__name='JSS2').count()
    count3 = Student.objects.filter(assigned_class__name='JSS3').count()
    count4 = Student.objects.filter(assigned_class__name='SS1').count()
    count5 = Student.objects.filter(assigned_class__name='SS2').count()
    count6 = Student.objects.filter(assigned_class__name='SS3').count()

    return render(request, 'count.html', {
        'count1': count1,'count2': count2,'count3': count3,'count4': count4,'count5': count5,'count6': count6
    })













@admin_required
def admin_view_results(request):

    results = StudentResult.objects.select_related(
        'student',
        'student__assigned_class',
        'subject'
    ).all().order_by(
        '-session', 'term', 'student__surname'
    )

    classes = SchoolClass.objects.all().order_by('name')

    sessions = StudentResult.objects.values_list(
        'session', flat=True
    ).distinct().order_by('-session')

    selected_class = request.GET.get('class')
    selected_student = request.GET.get('student')
    selected_session = request.GET.get('session')
    selected_term = request.GET.get('term')

    if selected_class:
        results = results.filter(
            student__assigned_class__id=selected_class
        )

    if selected_student:
        results = results.filter(
            student__student_id=selected_student
        )

    if selected_session:
        results = results.filter(session=selected_session)

    if selected_term:
        results = results.filter(term=selected_term)

    students = Student.objects.all().order_by('surname', 'firstName')

    return render(request, 'admin_view_results.html', {
        'results': results,
        'classes': classes,
        'students': students,
        'sessions': sessions,
        'terms': StudentResult.TERM_CHOICES,
        'selected_class': selected_class,
        'selected_student': selected_student,
        'selected_session': selected_session,
        'selected_term': selected_term,
    })








@admin_required
def upload_timetable(request):

    classes = SchoolClass.objects.all().order_by('name')

    if request.method == 'POST':
        class_id = request.POST.get('school_class')
        timetable_image = request.FILES.get('image')

        school_class = get_object_or_404(
            SchoolClass,
            id=class_id
        )

        if not timetable_image:
            messages.error(request, 'Please select a timetable image.')
            return redirect('upload_timetable')

        timetable, created = Timetable.objects.get_or_create(
            school_class=school_class,
            defaults={'image': timetable_image}
        )

        if not created:
            timetable.image = timetable_image
            timetable.save()

        messages.success(
            request,
            f'{school_class.name} timetable uploaded successfully!'
        )

        return redirect('upload_timetable')

    timetables = Timetable.objects.select_related(
        'school_class'
    ).all()

    return render(request, 'upload_timetable.html', {
        'classes': classes,
        'timetables': timetables
    })








@admin_required
def admin_settings(request):
    settings, created = SchoolSettings.objects.get_or_create(
        id=1,
        defaults={
            'school_name': 'My School',
            'current_session': '2026/2027',
            'current_term': 'First Term'
        }
    )

    if request.method == 'POST':

        settings.school_name = request.POST.get('school_name')
        settings.email = request.POST.get('email')
        settings.phone = request.POST.get('phone')
        settings.address = request.POST.get('address')
        settings.current_session = request.POST.get('current_session')
        settings.current_term = request.POST.get('current_term')

        if request.FILES.get('school_logo'):
            settings.school_logo = request.FILES.get('school_logo')

        settings.save()

        messages.success(request, 'School settings updated successfully!')
        return redirect('admin_settings')

    return render(request, 'admin_settings.html', {
        'settings': settings
    })






def upload_private_receipt(receipt_file):
    result = uploader.upload(
        receipt_file,
        folder='edumanage/payment_receipts',
        resource_type='image',
        type='authenticated'
    )
    return result




def upload_school_image(image_file, folder):
    result = uploader.upload(
        image_file,
        folder=folder,
        resource_type='image',
        type='upload'
    )

    return {
        'url': result['secure_url'],
        'public_id': result['public_id']
    }






def delete_private_receipt(public_id):
    if public_id:
        uploader.destroy(
            public_id,
            resource_type='image',
            type='authenticated',
            invalidate=True
        )



def delete_school_image(public_id):
    uploader.destroy(
        public_id,
        resource_type='image',
        type='upload'
    )





def school_application(request):
    if request.method == 'POST':
        application = SchoolApplication(
            # Applicant information
            school_name=request.POST.get('school_name'),
            contact_name=request.POST.get('contact_name'),
            email=request.POST.get('email'),
            whatsapp_number=request.POST.get('whatsapp_number'),

            # School information
            school_address=request.POST.get('school_address'),
            school_email=request.POST.get('school_email'),
            school_phone=request.POST.get('school_phone'),
            school_motto=request.POST.get('school_motto'),
            school_website=request.POST.get('school_website'),

            school_description=request.POST.get('school_description'),
            mission=request.POST.get('mission'),
            vision=request.POST.get('vision'),
            school_achievements=request.POST.get('school_achievements'),

            school_type=request.POST.get('school_type'),
            founded_year=request.POST.get('founded_year') or None,
            school_facilities=request.POST.get('school_facilities'),
            admission_information=request.POST.get('admission_information'),

            # Payment information
            payment_method=request.POST.get('payment_method'),
            quoted_amount=100000,
        )

        # Uploaded files
        receipt_file = request.FILES.get('receipt')
        school_logo_file = request.FILES.get('school_logo')
        school_image_file = request.FILES.get('school_image')

        # Track uploaded Cloudinary assets
        uploaded_public_id = None
        uploaded_images = []
        application_saved = False

        try:
            # Upload school logo
            if school_logo_file:
                logo_result = upload_school_image(
                    school_logo_file,
                    'edumanage/school_logos'
                )

                application.school_logo_url = logo_result['url']
                application.school_logo_public_id = logo_result['public_id']

                uploaded_images.append(logo_result['public_id'])

            # Upload school building image
            if school_image_file:
                image_result = upload_school_image(
                    school_image_file,
                    'edumanage/school_images'
                )

                application.school_image_url = image_result['url']
                application.school_image_public_id = image_result['public_id']

                uploaded_images.append(image_result['public_id'])

            # Validate application details
            application.receipt = receipt_file
            application.full_clean()

            # Upload payment receipt privately to Cloudinary
            if receipt_file:
                upload_result = upload_private_receipt(receipt_file)
                uploaded_public_id = upload_result['public_id']

                application.receipt_public_id = uploaded_public_id
                application.receipt_format = upload_result['format']

            # Prevent local receipt storage
            application.receipt = None

            # Save application and payment together
            with transaction.atomic():
                application.full_clean()
                application.save()

                payment = SchoolPayment(
                    application=application,
                    payment_method=application.payment_method,
                    payment_type='setup',
                    amount=application.quoted_amount,
                    status='pending'
                )

                payment.full_clean()
                payment.save()

            application_saved = True

            # Send notification after successful database save
            email_sent = send_school_application_email(application)

            if email_sent:
                print("School application notification email sent successfully.")
            else:
                print("Application saved, but email notification failed.")

            messages.success(
                request,
                'Your application has been submitted successfully!'
            )

            return redirect('index')

        except ValidationError as e:
            # Clean up Cloudinary assets only if application was not saved
            if not application_saved:
                if uploaded_public_id:
                    delete_private_receipt(uploaded_public_id)

                for public_id in uploaded_images:
                    delete_school_image(public_id)

            for error in e.messages:
                messages.error(request, error)

        except Exception as e:
            # Clean up Cloudinary assets only if application was not saved
            if not application_saved:
                if uploaded_public_id:
                    delete_private_receipt(uploaded_public_id)

                for public_id in uploaded_images:
                    delete_school_image(public_id)

            print("Application submission error:", e)

            messages.error(
                request,
                'Something went wrong while submitting your application. Please try again.'
            )

    return render(request, 'school_application.html')




def send_school_application_email(application):
    url = "https://api.brevo.com/v3/smtp/email"

    api_key = settings.BREVO_API_KEY
    sender_email = settings.DEFAULT_FROM_EMAIL
    recipient_email = settings.SCHOOL_APPLICATION_NOTIFICATION_EMAIL

    if not api_key or not sender_email or not recipient_email:
        print("School application email error: Missing email configuration.")
        return False

    headers = {
        "accept": "application/json",
        "api-key": api_key,
        "content-type": "application/json"
    }

    data = {
        "sender": {
            "name": "EduManage",
            "email": sender_email
        },
        "to": [
            {"email": recipient_email}
        ],
        "subject": f"New School Application - {application.school_name}",
        "textContent": f"""
        A new school application has been submitted.

        Application Reference: {application.pk}

        School Name: {application.school_name}
        Contact Person: {application.contact_name}
        Email: {application.email}
        WhatsApp Number: {application.whatsapp_number}
        School Address: {application.school_address}
        Payment Method: {application.payment_method}
        Quoted Amount: ₦{application.quoted_amount}

        Please log in to your EduManage Platform Owner dashboard to review this application.
        """
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=data,
            timeout=20
        )
        response.raise_for_status()

        print("School application notification email sent successfully.")
        return True

    except requests.RequestException as e:
        print("School application email error:", e)

        if e.response is not None:
            print("Brevo response:", e.response.text)

        return False





def send_school_application_email(application):
    url = "https://api.brevo.com/v3/smtp/email"

    headers = {
        "accept": "application/json",
        "api-key": settings.BREVO_API_KEY,
        "content-type": "application/json"
    }

    data = {
        "sender": {
            "name": "EduManage",
            "email": settings.DEFAULT_FROM_EMAIL
        },
        "to": [
            {"email": 'edumanage017@gmail.com'}
        ],
        "subject": "New School Application - EduManage",
        "textContent": f"""
A new school application has been submitted.

School Name: {application.school_name}
Contact Person: {application.contact_name}
Email: {application.email}
WhatsApp Number: {application.whatsapp_number}
School Address: {application.school_address}
Payment Method: {application.payment_method}
Quoted Amount: ₦{application.quoted_amount}

Please log in to your EduManage Platform Owner dashboard
to review this application.
"""
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=data,
            timeout=20
        )

        response.raise_for_status()
        return True

    except requests.RequestException as e:
        print("School application email error:", e)

        if e.response is not None:
            print("Brevo response:", e.response.text)

        return False





@admin_required
def manage_school_applications(request):
    applications = SchoolApplication.objects.all().order_by('-date_submitted')

    if request.method == 'POST':
        application_id = request.POST.get('application_id')
        action = request.POST.get('action')

        application = get_object_or_404(
            SchoolApplication,
            id=application_id
        )

        if action == 'approve':
            payment_confirmed = SchoolPayment.objects.filter(
                application=application,
                payment_type='setup',
                status='paid'
            ).exists()

            if not payment_confirmed:
                messages.error(
                    request,
                    'You must confirm the setup payment before approving this application.'
                )
                return redirect('manage_school_applications')

            application.status = 'approved'
            application.save(update_fields=['status'])

            messages.success(
                request,
                'Application approved. It is now ready for school registration.'
            )

        elif action == 'reject':
            application.status = 'rejected'
            application.save(update_fields=['status'])

            messages.success(request, 'Application rejected.')

        else:
            messages.error(request, 'Invalid action.')

        return redirect('manage_school_applications')

    return render(request, 'manage_school_applications.html', {
        'applications': applications
    })





@admin_required
def verify_school_payment(request):
    if request.method != 'POST':
        return redirect('manage_school_applications')

    application_id = request.POST.get('application_id')

    application = get_object_or_404(
        SchoolApplication,
        id=application_id
    )

    if application.status == 'rejected':
        messages.error(request, 'Rejected applications cannot receive payment verification.')
        return redirect('manage_school_applications')

    already_paid = SchoolPayment.objects.filter(
        application=application,
        payment_type='setup',
        status='paid'
    ).exists()

    if already_paid:
        messages.warning(request, 'This application already has a verified setup payment.')
        return redirect('manage_school_applications')

    payment = SchoolPayment(
        application=application,
        payment_method=application.payment_method,
        payment_type='setup',
        amount=application.quoted_amount,
        status='paid',
        payment_date=timezone.now()
    )

    try:
        payment.full_clean()
        payment.save()

        messages.success(
            request,
            'Payment successfully verified and recorded!'
        )

    except ValidationError as e:
        for error in e.messages:
            messages.error(request, error)

    return redirect('manage_school_applications')






@admin_required
def activate_school(request):
    if request.method != 'POST':
        return redirect('manage_school_applications')

    application_id = request.POST.get('application_id')

    try:
        with transaction.atomic():
            application = get_object_or_404(
                SchoolApplication.objects.select_for_update(),
                id=application_id
            )

            if application.status != 'approved':
                messages.error(
                    request,
                    'Only approved applications can be registered.'
                )
                return redirect('manage_school_applications')

            if application.school_id:
                messages.warning(
                    request,
                    'This application has already been registered.'
                )
                return redirect('manage_school_applications')

            # Verify setup payment
            payment_verified = SchoolPayment.objects.filter(
                application=application,
                payment_type='setup',
                status='paid'
            ).exists()

            if not payment_verified:
                messages.error(
                    request,
                    'Verify the setup payment before registering the school.'
                )
                return redirect('manage_school_applications')

            # Generate a unique school slug
            base_slug = slugify(application.school_name)
            slug = base_slug or 'school'
            counter = 1

            while SchoolInfo.objects.filter(slug=slug).exists():
                slug = f'{base_slug or "school"}-{counter}'
                counter += 1

            # Create school and transfer application information
            school = SchoolInfo(
                # Basic information
                school_name=application.school_name,
                slug=slug,
                is_active=True,

                # Contact information
                school_address=application.school_address,
                school_email=application.school_email,
                school_phone=application.school_phone,
                school_website=application.school_website,

                # School profile
                school_motto=application.school_motto,
                school_description=application.school_description,
                mission=application.mission,
                vision=application.vision,
                school_achievements=application.school_achievements,

                # Additional information
                school_type=application.school_type,
                founded_year=application.founded_year,
                school_facilities=application.school_facilities,
                admission_information=application.admission_information,

                # Cloudinary school logo
                school_logo_url=application.school_logo_url,
                school_logo_public_id=application.school_logo_public_id,

                # Cloudinary school building image
                school_image_url=application.school_image_url,
                school_image_public_id=application.school_image_public_id,
            )

            school.full_clean()
            school.save()

            # Mark application as registered
            application.school = school
            application.status = 'registered'
            application.save(update_fields=['school', 'status'])

            # Record activity
            log_school_activity(
                school=school,
                user=request.user,
                action='School Registered',
                description=(
                    f'{school.school_name} was registered from application '
                    f'#{application.id}. Setup payment had been verified.'
                )
            )

    except ValidationError as error:
        for message in error.messages:
            messages.error(request, message)

    except IntegrityError:
        messages.error(
            request,
            'This school could not be registered because a conflicting record already exists.'
        )

    else:
        messages.success(
            request,
            f'{school.school_name} has been registered successfully!'
        )

    return redirect('manage_school_applications')




def school_website(request, slug):
    school = get_object_or_404(
        SchoolInfo,
        slug=slug,
        is_active=True
    )

    return render(request, 'school_website.html', {
        'school': school
    })




@admin_required
def platform_owner_manage_domain_action(request, domain_id):
    if request.method != 'POST':
        return redirect('platform_owner_manage_domains')

    action = request.POST.get('action')

    domain = get_object_or_404(
        SchoolDomain.objects.select_related('school'),
        id=domain_id
    )

    try:
        with transaction.atomic():
            if action == 'verify':
                domain.is_verified = True
                domain.full_clean()
                domain.save(update_fields=['is_verified'])

                message = f'{domain.domain} has been verified.'

            elif action == 'unverify':
                if domain.is_primary:
                    messages.error(
                        request,
                        'Remove this domain as primary before unverifying it.'
                    )
                    return redirect('platform_owner_manage_domains')

                domain.is_verified = False
                domain.full_clean()
                domain.save(update_fields=['is_verified'])

                message = f'{domain.domain} is now unverified.'

            elif action == 'set_primary':
                if not domain.is_verified:
                    messages.error(
                        request,
                        'Verify this domain before setting it as primary.'
                    )
                    return redirect('platform_owner_manage_domains')

                SchoolDomain.objects.filter(
                    school=domain.school,
                    is_primary=True
                ).exclude(id=domain.id).update(is_primary=False)

                domain.is_primary = True
                domain.full_clean()
                domain.save(update_fields=['is_primary'])

                message = f'{domain.domain} is now the primary domain.'

            else:
                messages.error(request, 'Invalid domain action.')
                return redirect('platform_owner_manage_domains')

            log_school_activity(
                school=domain.school,
                user=request.user,
                action='Domain Updated',
                description=message
            )

        messages.success(request, message)

    except ValidationError as error:
        for message in error.messages:
            messages.error(request, message)

    return redirect('platform_owner_manage_domains')




@admin_required
def add_school_domain(request):
    schools = SchoolInfo.objects.all().order_by('school_name')

    if request.method == 'POST':
        school_id = request.POST.get('school')
        domain_name = request.POST.get('domain')

        school = get_object_or_404(
            SchoolInfo,
            id=school_id
        )

        domain = SchoolDomain(
            school=school,
            domain=domain_name,
            is_primary=False,
            is_verified=False
        )

        try:
            domain.full_clean()
            domain.save()

            messages.success(
                request,
                'School domain registered successfully!'
            )

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

        return redirect('add_school_domain')

    return render(request, 'add_school_domain.html', {
        'schools': schools
    })





@admin_required
def verify_school_domain(request):
    if request.method != 'POST':
        return redirect('add_school_domain')

    domain_id = request.POST.get('domain_id')

    domain = get_object_or_404(
        SchoolDomain,
        id=domain_id
    )

    if domain.is_verified:
        messages.info(request, 'This domain is already verified.')
        return redirect('add_school_domain')

    domain.is_verified = True

    try:
        domain.full_clean()
        domain.save()

        messages.success(
            request,
            f'{domain.domain} has been marked as verified!'
        )

    except ValidationError as e:
        domain.is_verified = False

        for error in e.messages:
            messages.error(request, error)

    return redirect('add_school_domain')




@admin_required
def set_primary_domain(request):
    if request.method != 'POST':
        return redirect('add_school_domain')

    domain_id = request.POST.get('domain_id')

    domain = get_object_or_404(
        SchoolDomain,
        id=domain_id
    )

    if not domain.is_verified:
        messages.error(
            request,
            'You must verify the domain before making it primary.'
        )
        return redirect('add_school_domain')

    try:
        with transaction.atomic():
            SchoolDomain.objects.filter(
                school=domain.school,
                is_primary=True
            ).update(is_primary=False)

            domain.is_primary = True
            domain.full_clean()
            domain.save()

        messages.success(
            request,
            f'{domain.domain} is now the primary domain.'
        )

    except ValidationError as e:
        for error in e.messages:
            messages.error(request, error)

    return redirect('add_school_domain')




@admin_required
def create_school_subscription(request):
    schools = SchoolInfo.objects.all().order_by('school_name')

    if request.method == 'POST':
        school_id = request.POST.get('school')
        start_date = request.POST.get('start_date')
        expiry_date = request.POST.get('expiry_date')
        hosting_fee = request.POST.get('hosting_fee')

        school = get_object_or_404(
            SchoolInfo,
            id=school_id
        )

        subscription = SchoolSubscription(
            school=school,
            start_date=start_date,
            expiry_date=expiry_date,
            hosting_fee=hosting_fee,
            status='active'
        )

        try:
            subscription.full_clean()
            subscription.save()

            messages.success(
                request,
                'School subscription created successfully!'
            )

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

        return redirect('create_school_subscription')

    return render(request, 'create_school_subscription.html', {
        'schools': schools
    })









@admin_required
def create_school_admin(request):
    schools = SchoolInfo.objects.filter(
        is_active=True
    ).order_by('school_name')

    selected_school_id = request.GET.get('school')

    if request.method == 'POST':
        school_id = request.POST.get('school')
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip().lower()

        if not school_id or not username or not email:
            messages.error(
                request,
                'Please complete all required fields.'
            )
            return redirect('create_school_admin')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists!')
            return redirect('create_school_admin')

        if User.objects.filter(email__iexact=email).exists():
            messages.error(request, 'Email already exists!')
            return redirect('create_school_admin')

        school = get_object_or_404(
            schools,
            id=school_id
        )

        temporary_password = secrets.token_urlsafe(12)

        user = None

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=temporary_password
                )

                school_admin = SchoolAdmin(
                    school=school,
                    user=user,
                    must_change_password=True
                )

                school_admin.full_clean()
                school_admin.save()

            # Send credentials through the existing Brevo API
            url = "https://api.brevo.com/v3/smtp/email"

            headers = {
                "accept": "application/json",
                "api-key": settings.BREVO_API_KEY,
                "content-type": "application/json"
            }

            data = {
                "sender": {
                    "name": school.school_name,
                    "email": settings.DEFAULT_FROM_EMAIL
                },
                "to": [
                    {"email": email}
                ],
                "subject": f"Your School Admin Account - {school.school_name}",
                "textContent": (
                    f"Hello,\n\n"
                    f"Your School Admin account has been created.\n\n"
                    f"School: {school.school_name}\n"
                    f"Username: {username}\n"
                    f"Temporary Password: {temporary_password}\n\n"
                    f"Please log in using these details and change "
                    f"your password before accessing your dashboard.\n\n"
                    f"Please keep your login details private."
                )
            }

            if not settings.BREVO_API_KEY or not settings.DEFAULT_FROM_EMAIL:
                raise ValueError("Email configuration is missing.")

            response = requests.post(
                url,
                headers=headers,
                json=data,
                timeout=20
            )

            response.raise_for_status()

            log_school_activity(
                school=school,
                user=request.user,
                action='School Administrator Created',
                description=(
                    f'An administrator account was created for '
                    f'{username} ({email}). Login details were sent.'
                )
            )

        except ValidationError as error:
            if user:
                user.delete()

            for message in error.messages:
                messages.error(request, message)

        except IntegrityError:
            messages.error(
                request,
                'This account could not be created because the username, '
                'email or school assignment conflicts with an existing record.'
            )

        except requests.RequestException as error:
            if user:
                user.delete()

            print("School Admin email error:", error)

            if error.response is not None:
                print("Brevo response:", error.response.text)

            messages.error(
                request,
                'The account email could not be delivered. '
                'Please try creating the account again.'
            )

        except Exception as error:
            if user:
                user.delete()

            print("School Admin creation error:", error)

            messages.error(
                request,
                'Account creation failed. Please try again.'
            )

        else:
            log_school_activity(
                school=school,
                user=request.user,
                action='School Administrator Created',
                description=(
                    f'An administrator account was created for '
                    f'{username} ({email}). Login details were sent.'
                )
            )

            messages.success(
                request,
                'School Admin account created and login details sent successfully!'
            )

        return redirect('create_school_admin')

    return render(request, 'create_school_admin.html', {
        'schools': schools,
        'selected_school_id': selected_school_id,
    })






def school_admin_login(request, slug):
    school = get_object_or_404(
        SchoolInfo,
        slug=slug,
        is_active=True
    )

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = auth.authenticate(
            username=username,
            password=password
        )

        if user is not None:

            # Platform Owner login
            if user.is_superuser:
                auth.login(request, user)
                return redirect('platform_owner_dashboard')

            # School Admin login
            if hasattr(user, 'school_admin'):
                school_admin = user.school_admin

                if not user.is_active or not school_admin.is_active:
                    messages.error(
                        request,
                        'Your administrator account is currently inactive. Please contact the platform owner.'
                    )
                    return redirect('school_admin_login', slug=slug)

                if not school_admin.school.is_active:
                    messages.error(
                        request,
                        'This school account is currently inactive.'
                    )
                    return redirect('school_admin_login', slug=slug)

                # Confirm the admin belongs to the selected school
                if school_admin.school_id != school.id:
                    messages.error(
                        request,
                        'This administrator account does not belong to this school.'
                    )
                    return redirect('school_admin_login', slug=slug)

                auth.login(request, user)

                if school_admin.must_change_password:
                    return redirect('change_school_admin_password')

                return redirect('school_admin_dashboard')

            messages.error(
                request,
                'This account is not a school administrator account.'
            )
            return redirect('school_admin_login', slug=slug)

        messages.error(request, 'Invalid credentials!')
        return redirect('school_admin_login', slug=slug)

    return render(request, 'school_admin_login.html', {
        'school': school
    })









@login_required
def change_school_admin_password(request):
    if not hasattr(request.user, 'school_admin'):
        messages.error(request, 'You are not authorised to access this page.')
        return redirect('school_admin_login')

    school_admin = request.user.school_admin

    if not school_admin.must_change_password:
        return redirect('school_admin_dashboard')

    if request.method == 'POST':
        current_password = request.POST.get('current_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')

        if not request.user.check_password(current_password):
            messages.error(request, 'Your temporary password is incorrect.')

        elif new_password != confirm_password:
            messages.error(request, 'The new passwords do not match.')

        else:
            try:
                validate_password(new_password, request.user)

                request.user.set_password(new_password)
                request.user.save(update_fields=['password'])

                school_admin.must_change_password = False
                school_admin.save(update_fields=['must_change_password'])

                update_session_auth_hash(request, request.user)

                messages.success(
                    request,
                    'Your password has been changed successfully.'
                )

                return redirect('school_admin_dashboard')

            except ValidationError as error:
                for message in error.messages:
                    messages.error(request, message)

    return render(request, 'change_school_admin_password.html')





def school_admin_required(view_func):
    return user_passes_test(
        lambda user: (
            user.is_authenticated
            and hasattr(user, 'school_admin')
            and user.school_admin.school.is_active
        ),
        login_url='school_admin_login'
    )(view_func)



def teacher_required(view_func):
    return user_passes_test(
        lambda user: (
            user.is_authenticated
            and hasattr(user, 'teacher')
            and user.teacher.school.is_active
        ),
        login_url='login_teacher'
    )(view_func)



def student_required(view_func):
    return user_passes_test(
        lambda user: (
            user.is_authenticated
            and hasattr(user, 'student_login')
            and user.student_login.student.school.is_active
        ),
        login_url='student_login'
    )(view_func)




@school_admin_password_required
@school_admin_required
def school_admin_dashboard(request):
    school_admin = request.user.school_admin
    school = school_admin.school

    students = Student.objects.filter(school=school).count()
    teachers = Teacher.objects.filter(school=school).count()
    classes = SchoolClass.objects.filter(school=school).count()

    recent_students = Student.objects.filter(
        school=school
    ).order_by('-id')[:5]

    return render(request, 'school_admin_dashboard.html', {
        'school': school,
        'school_admin': school_admin,
        'students_count': students,
        'teachers_count': teachers,
        'classes_count': classes,
        'recent_students': recent_students,
    })



@school_admin_password_required
@school_admin_required
def school_admin_add_student(request):
    school = request.user.school_admin.school

    classes = SchoolClass.objects.filter(
        school=school
    ).order_by('name')

    if request.method == 'POST':
        student_id = request.POST.get('student_ID')
        class_id = request.POST.get('student_class')

        if Student.objects.filter(
            school=school,
            student_id=student_id
        ).exists():
            messages.error(request, 'Student ID already exists!')
            return redirect('school_admin_add_student')

        school_class = get_object_or_404(
            classes,
            id=class_id
        )

        student = Student(
            school=school,
            student_id=student_id,
            firstName=request.POST.get('student_firstName'),
            surname=request.POST.get('student_surname'),
            middleName=request.POST.get('student_middleName'),
            email=request.POST.get('student_email'),
            assigned_class=school_class,
            gender=request.POST.get('student_gender')
        )

        try:
            student.full_clean()
            student.save()

            messages.success(
                request,
                'Student successfully registered!'
            )
            return redirect('school_admin_add_student')

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

    return render(request, 'school_admin_add_student.html', {
        'classes': classes,
        'school': school
    })




@school_admin_password_required
@school_admin_required
def school_admin_add_teacher(request):
    school = request.user.school_admin.school

    classes = SchoolClass.objects.filter(
        school=school
    ).order_by('name')

    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        username = request.POST.get('username')
        email = request.POST.get('email')
        class_id = request.POST.get('assigned_class')
        gender = request.POST.get('gender')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, 'Passwords do not match!')
            return redirect('school_admin_add_teacher')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists!')
            return redirect('school_admin_add_teacher')

        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists!')
            return redirect('school_admin_add_teacher')

        school_class = get_object_or_404(
            classes,
            id=class_id
        )

        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    username=username,
                    first_name=fullname,
                    email=email,
                    password=password
                )

                teacher = Teacher(
                    user=user,
                    school=school,
                    assigned_class=school_class,
                    gender=gender
                )

                teacher.full_clean()
                teacher.save()

            messages.success(
                request,
                'Teacher registered successfully!'
            )
            return redirect('school_admin_add_teacher')

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

    return render(request, 'school_admin_add_teacher.html', {
        'classes': classes,
        'school': school
    })





@admin_required
def platform_owner_manage_school_admin(request, admin_id):
    if request.method != 'POST':
        return redirect('platform_owner_manage_schools')

    school_admin = get_object_or_404(
        SchoolAdmin.objects.select_related('school', 'user'),
        id=admin_id
    )

    action = request.POST.get('action')
    school = school_admin.school
    admin_username = school_admin.user.username
    admin_email = school_admin.user.email

    try:
        if action == 'deactivate':
            school_admin.is_active = False
            school_admin.save(update_fields=['is_active'])

            log_school_activity(
                school=school,
                user=request.user,
                action='School Administrator Deactivated',
                description=f'{admin_username} ({admin_email}) was deactivated.'
            )

            messages.success(
                request,
                'School administrator deactivated successfully.'
            )

        elif action == 'activate':
            if not school.is_active:
                messages.error(
                    request,
                    'You cannot activate an administrator while the school is inactive.'
                )
            else:
                school_admin.is_active = True
                school_admin.save(update_fields=['is_active'])

                log_school_activity(
                    school=school,
                    user=request.user,
                    action='School Administrator Activated',
                    description=f'{admin_username} ({admin_email}) was activated.'
                )

                messages.success(
                    request,
                    'School administrator activated successfully.'
                )

        elif action == 'remove':
            school_admin.user.is_active = False
            school_admin.user.save(update_fields=['is_active'])
            school_admin.delete()

            log_school_activity(
                school=school,
                user=request.user,
                action='School Administrator Removed',
                description=f'{admin_username} ({admin_email}) was removed.'
            )

            messages.success(
                request,
                'School administrator removed successfully.'
            )

        else:
            messages.error(request, 'Invalid administrator action.')

    except Exception:
        messages.error(
            request,
            'Something went wrong. Please try again.'
        )

    return redirect(
        'platform_owner_school_details',
        school_id=school.id
    )





@school_admin_password_required
@school_admin_required
def school_admin_add_class(request):
    school = request.user.school_admin.school

    if request.method == 'POST':
        class_name = request.POST.get('class_name', '').strip()

        if not class_name:
            messages.error(request, 'Please enter a class name.')
            return redirect('school_admin_add_class')

        school_class = SchoolClass(
            name=class_name,
            school=school
        )

        try:
            school_class.full_clean()
            school_class.save()

            messages.success(
                request,
                f'{class_name} created successfully!'
            )

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

        return redirect('school_admin_add_class')

    classes = SchoolClass.objects.filter(
        school=school
    ).order_by('name')

    return render(request, 'school_admin_add_class.html', {
        'classes': classes,
        'school': school
    })




@school_admin_password_required
@school_admin_required
def school_admin_list_students(request):
    school = request.user.school_admin.school

    students = Student.objects.filter(
        school=school
    ).select_related(
        'assigned_class'
    ).order_by('surname', 'firstName')

    return render(request, 'school_admin_list_students.html', {
        'students': students,
        'school': school
    })




@school_admin_required
def school_admin_list_teachers(request):
    school = request.user.school_admin.school

    teachers = Teacher.objects.filter(
        school=school
    ).select_related(
        'user',
        'assigned_class'
    ).order_by('user__first_name')

    return render(request, 'school_admin_list_teachers.html', {
        'teachers': teachers,
        'school': school
    })






@school_admin_password_required
@school_admin_required
def school_admin_update_student(request, student_id):
    school = request.user.school_admin.school

    student = get_object_or_404(
        Student,
        id=student_id,
        school=school
    )

    classes = SchoolClass.objects.filter(
        school=school
    ).order_by('name')

    if request.method == 'POST':
        student.firstName = request.POST.get('firstName')
        student.surname = request.POST.get('surname')
        student.middleName = request.POST.get('middleName')
        student.email = request.POST.get('email')
        student.gender = request.POST.get('gender')

        class_id = request.POST.get('assigned_class')

        if class_id:
            student.assigned_class = get_object_or_404(
                classes,
                id=class_id
            )
        else:
            student.assigned_class = None

        try:
            student.full_clean()
            student.save()

            messages.success(
                request,
                'Student details updated successfully!'
            )
            return redirect('school_admin_list_students')

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

    return render(request, 'school_admin_update_student.html', {
        'student': student,
        'classes': classes,
        'school': school
    })





@school_admin_password_required
@school_admin_required
def school_admin_delete_student(request, student_id):
    if request.method != 'POST':
        return redirect('school_admin_list_students')

    school = request.user.school_admin.school

    student = get_object_or_404(
        Student,
        id=student_id,
        school=school
    )

    student.delete()

    messages.success(
        request,
        'Student deleted successfully!'
    )

    return redirect('school_admin_list_students')





@school_admin_password_required
@school_admin_required
def school_admin_update_teacher(request, teacher_id):
    school = request.user.school_admin.school

    teacher = get_object_or_404(
        Teacher,
        id=teacher_id,
        school=school
    )

    classes = SchoolClass.objects.filter(
        school=school
    ).order_by('name')

    if request.method == 'POST':
        fullname = request.POST.get('fullname')
        email = request.POST.get('email')
        gender = request.POST.get('gender')
        class_id = request.POST.get('assigned_class')

        try:
            if teacher.user:
                teacher.user.first_name = fullname
                teacher.user.email = email
                teacher.user.save()

            if class_id:
                teacher.assigned_class = get_object_or_404(
                    classes,
                    id=class_id
                )
            else:
                teacher.assigned_class = None

            teacher.gender = gender
            teacher.full_clean()
            teacher.save()

            messages.success(
                request,
                'Teacher details updated successfully!'
            )
            return redirect('school_admin_list_teachers')

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

    return render(request, 'school_admin_update_teacher.html', {
        'teacher': teacher,
        'classes': classes,
        'school': school
    })




@school_admin_password_required
@school_admin_required
def school_admin_delete_teacher(request, teacher_id):
    if request.method != 'POST':
        return redirect('school_admin_list_teachers')

    school = request.user.school_admin.school

    teacher = get_object_or_404(
        Teacher,
        id=teacher_id,
        school=school
    )

    user = teacher.user

    teacher.delete()

    # Delete the linked login account too.
    if user:
        user.delete()

    messages.success(
        request,
        'Teacher deleted successfully!'
    )

    return redirect('school_admin_list_teachers')





@school_admin_password_required
@school_admin_required
def school_admin_add_subject(request):
    school = request.user.school_admin.school

    if request.method == 'POST':
        subject_name = request.POST.get('name')
        school_level = request.POST.get('school_level')

        subject = Subject(
            name=subject_name,
            school_level=school_level,
            school=school
        )

        try:
            subject.full_clean()
            subject.save()

            messages.success(
                request,
                'Subject added successfully!'
            )
            return redirect('school_admin_add_subject')

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

    subjects = Subject.objects.filter(
        school=school
    ).order_by('school_level', 'name')

    return render(request, 'school_admin_add_subject.html', {
        'subjects': subjects,
        'school': school
    })




@school_admin_password_required
@school_admin_required
def school_admin_assign_subject(request):
    school = request.user.school_admin.school

    classes = SchoolClass.objects.filter(
        school=school
    ).order_by('name')

    subjects = Subject.objects.filter(
        school=school
    ).order_by('name')

    if request.method == 'POST':
        class_id = request.POST.get('school_class')
        subject_id = request.POST.get('subject')

        school_class = get_object_or_404(
            classes,
            id=class_id
        )

        subject = get_object_or_404(
            subjects,
            id=subject_id
        )

        assignment = ClassSubject(
            school_class=school_class,
            subject=subject
        )

        try:
            assignment.full_clean()
            assignment.save()

            messages.success(
                request,
                'Subject assigned to class successfully!'
            )

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

        return redirect('school_admin_assign_subject')

    assignments = ClassSubject.objects.filter(
        school_class__school=school
    ).select_related(
        'school_class',
        'subject'
    ).order_by('school_class__name', 'subject__name')

    return render(request, 'school_admin_assign_subject.html', {
        'classes': classes,
        'subjects': subjects,
        'assignments': assignments,
        'school': school
    })





@school_admin_password_required
@school_admin_required
def school_admin_assign_teacher_subject(request):
    school = request.user.school_admin.school

    teachers = Teacher.objects.filter(
        school=school
    ).select_related('user')

    subjects = Subject.objects.filter(
        school=school
    )

    if request.method == 'POST':
        teacher_id = request.POST.get('teacher')
        subject_id = request.POST.get('subject')

        teacher = get_object_or_404(
            teachers,
            id=teacher_id
        )

        subject = get_object_or_404(
            subjects,
            id=subject_id
        )

        assignment = TeacherSubject(
            teacher=teacher,
            subject=subject
        )

        try:
            assignment.full_clean()
            assignment.save()

            messages.success(
                request,
                'Subject assigned to teacher successfully!'
            )

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

        return redirect('school_admin_assign_teacher_subject')

    assignments = TeacherSubject.objects.filter(
        teacher__school=school
    ).select_related(
        'teacher__user',
        'subject'
    )

    return render(request, 'school_admin_assign_teacher_subject.html', {
        'teachers': teachers,
        'subjects': subjects,
        'assignments': assignments,
        'school': school
        })



    
@school_admin_password_required
@school_admin_required
def school_admin_remove_class_subject(request, assignment_id):
    if request.method != 'POST':
        return redirect('school_admin_assign_subject')

    school = request.user.school_admin.school

    assignment = get_object_or_404(
        ClassSubject,
        id=assignment_id,
        school_class__school=school
    )

    assignment.delete()

    messages.success(
        request,
        'Subject removed from class successfully!'
    )

    return redirect('school_admin_assign_subject')





@school_admin_password_required
@school_admin_required
def school_admin_remove_teacher_subject(request, assignment_id):
    if request.method != 'POST':
        return redirect('school_admin_assign_teacher_subject')

    school = request.user.school_admin.school

    assignment = get_object_or_404(
        TeacherSubject,
        id=assignment_id,
        teacher__school=school
    )

    assignment.delete()

    messages.success(
        request,
        'Subject removed from teacher successfully!'
    )

    return redirect('school_admin_assign_teacher_subject')




@school_admin_password_required
@school_admin_required
def school_admin_manage_sessions(request):
    school = request.user.school_admin.school

    if request.method == 'POST':
        session_name = request.POST.get('name', '').strip()
        is_current = request.POST.get('is_current') == 'on'

        try:
            with transaction.atomic():
                if is_current:
                    AcademicSession.objects.filter(
                        school=school,
                        is_current=True
                    ).update(is_current=False)

                session = AcademicSession(
                    school=school,
                    name=session_name,
                    is_current=is_current
                )

                session.full_clean()
                session.save()

            messages.success(
                request,
                'Academic session created successfully!'
            )

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

        return redirect('school_admin_manage_sessions')

    sessions = AcademicSession.objects.filter(
        school=school
    ).order_by('-name')

    return render(request, 'school_admin_manage_sessions.html', {
        'sessions': sessions,
        'school': school
    })





@school_admin_password_required
@school_admin_required
def school_admin_manage_terms(request):
    school = request.user.school_admin.school

    sessions = AcademicSession.objects.filter(
        school=school
    ).order_by('-name')

    if request.method == 'POST':
        session_id = request.POST.get('session')
        term_name = request.POST.get('name')
        is_current = request.POST.get('is_current') == 'on'

        session = get_object_or_404(
            sessions,
            id=session_id
        )

        try:
            with transaction.atomic():
                if is_current:
                    Term.objects.filter(
                        school=school,
                        is_current=True
                    ).update(is_current=False)

                term = Term(
                    school=school,
                    session=session,
                    name=term_name,
                    is_current=is_current
                )

                term.full_clean()
                term.save()

            messages.success(
                request,
                'Academic term created successfully!'
            )

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

        return redirect('school_admin_manage_terms')

    terms = Term.objects.filter(
        school=school
    ).select_related('session').order_by(
        '-session__name',
        'name'
    )

    return render(request, 'school_admin_manage_terms.html', {
        'sessions': sessions,
        'terms': terms,
        'school': school
    })





@school_admin_password_required
@school_admin_required
def school_admin_settings(request):
    school = request.user.school_admin.school

    sessions = AcademicSession.objects.filter(
        school=school,
        is_current=True
    )

    terms = Term.objects.filter(
        school=school,
        is_current=True,
        session__is_current=True
    )

    if not sessions.exists() or not terms.exists():
        messages.warning(
        request,
        'Create a current academic session and term before configuring school settings.')
        return redirect('school_admin_manage_terms')

    settings, created = SchoolSettings.objects.get_or_create(
    school=school,
    defaults={
        'school_name': school.school_name,
        'email': '',
        'phone': '',
        'address': '',
        'current_session': sessions.first(),
        'current_term': terms.first(),
    }
)

    if request.method == 'POST':
        settings.school_name = request.POST.get('school_name')
        settings.email = request.POST.get('email')
        settings.phone = request.POST.get('phone')
        settings.address = request.POST.get('address')

        session_id = request.POST.get('current_session')
        term_id = request.POST.get('current_term')

        settings.current_session = get_object_or_404(
            sessions,
            id=session_id
        )

        settings.current_term = get_object_or_404(
            terms,
            id=term_id
        )

        if request.FILES.get('school_logo'):
            settings.school_logo = request.FILES['school_logo']

        try:
            settings.full_clean()
            settings.save()

            messages.success(
                request,
                'School settings updated successfully!'
            )
            return redirect('school_admin_settings')

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

    return render(request, 'school_admin_settings.html', {
        'settings': settings,
        'sessions': sessions,
        'terms': terms,
        'school': school
    })







@teacher_required
def teacher_dashboard(request):
    teacher = request.user.teacher
    school = teacher.school

    assigned_class = teacher.assigned_class

    students_count = Student.objects.filter(
        school=school,
        assigned_class=assigned_class
    ).count() if assigned_class else 0

    subjects_count = TeacherSubject.objects.filter(
        teacher=teacher
    ).count()

    context = {
        'teacher': teacher,
        'school': school,
        'assigned_class': assigned_class,
        'students_count': students_count,
        'subjects_count': subjects_count,
    }

    return render(request, 'teacher_dashboard.html', context)




@teacher_required
def teacher_mark_attendance(request):
    teacher = request.user.teacher
    school = teacher.school
    assigned_class = teacher.assigned_class

    if not assigned_class:
        messages.error(
            request,
            'You have not been assigned a class yet.'
        )
        return redirect('teacher_dashboard')

    students = Student.objects.filter(
        school=school,
        assigned_class=assigned_class
    ).order_by('surname', 'firstName')

    if request.method == 'POST':
        attendance_date = parse_date(
            request.POST.get('attendance_date', '')
        )

        if not attendance_date:
            messages.error(request, 'Please select a valid date.')
            return redirect('teacher_mark_attendance')

        try:
            with transaction.atomic():
                for student in students:
                    status = request.POST.get(
                        f'attendance_{student.id}'
                    )

                    if status not in ['present', 'absent']:
                        continue

                    attendance, created = Student_attendance.objects.get_or_create(
                        student=student,
                        date=attendance_date,
                        defaults={'status': status}
                    )

                    if not created:
                        attendance.status = status
                        attendance.full_clean()
                        attendance.save()

                    else:
                        attendance.full_clean()
                        attendance.save()

            messages.success(
                request,
                'Attendance recorded successfully!'
            )

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

        return redirect('teacher_mark_attendance')

    return render(request, 'teacher_mark_attendance.html', {
        'students': students,
        'school': school,
        'teacher': teacher,
        'assigned_class': assigned_class,
    })




@teacher_required
def teacher_attendance_history(request):
    teacher = request.user.teacher
    school = teacher.school
    assigned_class = teacher.assigned_class

    if not assigned_class:
        messages.error(
            request,
            'You have not been assigned a class yet.'
        )
        return redirect('teacher_dashboard')

    attendance_records = Student_attendance.objects.filter(
        student__school=school,
        student__assigned_class=assigned_class
    ).select_related(
        'student'
    ).order_by('-date', 'student__surname')

    return render(request, 'teacher_attendance_history.html', {
        'attendance_records': attendance_records,
        'school': school,
        'teacher': teacher,
        'assigned_class': assigned_class,
    })




@teacher_required
def teacher_upload_results(request):
    teacher = request.user.teacher
    school = teacher.school
    assigned_class = teacher.assigned_class

    if not assigned_class:
        messages.error(request, 'You have not been assigned a class.')
        return redirect('teacher_dashboard')

    subjects = Subject.objects.filter(
        school=school,
        teachersubject__teacher=teacher,
        classsubject__school_class=assigned_class
    ).distinct().order_by('name')

    current_terms = Term.objects.filter(
        school=school,
        is_current=True,
        session__is_current=True
    )

    students = Student.objects.filter(
        school=school,
        assigned_class=assigned_class
    ).order_by('surname', 'firstName')

    if request.method == 'POST':
        subject_id = request.POST.get('subject')
        term_id = request.POST.get('term')

        subject = get_object_or_404(subjects, id=subject_id)
        term = get_object_or_404(current_terms, id=term_id)

        try:
            with transaction.atomic():
                for student in students:
                    test = int(request.POST.get(
                        f'test_{student.id}', 0
                    ))
                    exam = int(request.POST.get(
                        f'exam_{student.id}', 0
                    ))
                    grade = request.POST.get(
                        f'grade_{student.id}', ''
                    ).strip()

                    result, created = StudentResult.objects.get_or_create(
                        student=student,
                        subject=subject,
                        academic_term=term,
                        defaults={
                            'test': test,
                            'exam': exam,
                            'total': test + exam,
                            'grade': grade
                        }
                    )

                    if not created:
                        result.test = test
                        result.exam = exam
                        result.total = test + exam
                        result.grade = grade

                    result.full_clean()
                    result.save()

            messages.success(
                request,
                'Student results uploaded successfully!'
            )

        except (ValueError, ValidationError) as e:
            messages.error(
                request,
                f'Unable to upload results: {e}'
            )

        return redirect('teacher_upload_results')

    return render(request, 'teacher_upload_results.html', {
        'teacher': teacher,
        'school': school,
        'assigned_class': assigned_class,
        'subjects': subjects,
        'terms': current_terms,
        'students': students,
    })




@teacher_required
def teacher_result_history(request):
    teacher = request.user.teacher
    school = teacher.school
    assigned_class = teacher.assigned_class

    if not assigned_class:
        messages.error(
            request,
            'You have not been assigned a class.'
        )
        return redirect('teacher_dashboard')

    results = StudentResult.objects.filter(
        student__school=school,
        student__assigned_class=assigned_class,
        subject__teachersubject__teacher=teacher
    ).select_related(
        'student',
        'subject',
        'academic_term',
        'academic_term__session'
    ).order_by(
        '-academic_term__session__name',
        'student__surname',
        'subject__name'
    )

    return render(request, 'teacher_result_history.html', {
        'results': results,
        'teacher': teacher,
        'school': school,
        'assigned_class': assigned_class,
    })





@student_required
def student_dashboard(request):
    student = request.user.student_login.student
    school = student.school

    results_count = StudentResult.objects.filter(
        student=student
    ).count()

    attendance_count = Student_attendance.objects.filter(
        student=student
    ).count()

    context = {
        'student': student,
        'school': school,
        'results_count': results_count,
        'attendance_count': attendance_count,
    }

    return render(request, 'student_dashboard.html', context)




@student_required
def student_profile(request):
    student = request.user.student_login.student

    return render(request, 'student_profile.html', {
        'student': student,
        'school': student.school,
    })





@student_required
def student_view_results(request):
    student = request.user.student_login.student

    results = StudentResult.objects.filter(
        student=student
    ).select_related(
        'subject',
        'academic_term',
        'academic_term__session'
    ).order_by(
        '-academic_term__session__name',
        'academic_term__name',
        'subject__name'
    )

    return render(request, 'student_view_results.html', {
        'student': student,
        'school': student.school,
        'results': results,
    })





@student_required
def student_view_attendance(request):
    student = request.user.student_login.student

    attendance_records = Student_attendance.objects.filter(
        student=student
    ).order_by('-date')

    total_days = attendance_records.count()

    present_days = attendance_records.filter(
        status='present'
    ).count()

    absent_days = attendance_records.filter(
        status='absent'
    ).count()

    return render(request, 'student_view_attendance.html', {
        'student': student,
        'school': student.school,
        'attendance_records': attendance_records,
        'total_days': total_days,
        'present_days': present_days,
        'absent_days': absent_days,
    })





@student_required
def student_view_timetable(request):
    student = request.user.student_login.student

    if not student.assigned_class:
        messages.warning(
            request,
            'You have not been assigned to a class yet.'
        )
        return redirect('student_dashboard')

    timetable = Timetable.objects.filter(
        school_class=student.assigned_class
    ).first()

    return render(request, 'student_view_timetable.html', {
        'student': student,
        'school': student.school,
        'timetable': timetable,
    })





@school_admin_required
def school_admin_upload_timetable(request):
    school = request.user.school_admin.school

    classes = SchoolClass.objects.filter(
        school=school
    ).order_by('name')

    if request.method == 'POST':
        class_id = request.POST.get('school_class')
        timetable_image = request.FILES.get('image')

        school_class = get_object_or_404(
            classes,
            id=class_id
        )

        if not timetable_image:
            messages.error(request, 'Please select a timetable image.')
            return redirect('school_admin_upload_timetable')

        timetable, created = Timetable.objects.get_or_create(
        school_class=school_class,
        defaults={'image': timetable_image}
)

        if not created:
            timetable.image = timetable_image

        try:
            timetable.full_clean()
            timetable.save()

            messages.success(
                request,
                'Timetable uploaded successfully!'
            )

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

        return redirect('school_admin_upload_timetable')

    timetables = Timetable.objects.filter(
        school_class__school=school
    ).select_related(
        'school_class'
    )

    return render(request, 'school_admin_upload_timetable.html', {
        'classes': classes,
        'timetables': timetables,
        'school': school
    })





@school_admin_required
def school_admin_delete_timetable(request, timetable_id):
    if request.method != 'POST':
        return redirect('school_admin_upload_timetable')

    school = request.user.school_admin.school

    timetable = get_object_or_404(
        Timetable,
        id=timetable_id,
        school_class__school=school
    )

    timetable.delete()

    messages.success(
        request,
        'Timetable deleted successfully!'
    )

    return redirect('school_admin_upload_timetable')





@school_admin_required
def school_admin_attendance_overview(request):
    school = request.user.school_admin.school

    attendance_records = Student_attendance.objects.filter(
        student__school=school
    ).select_related(
        'student',
        'student__assigned_class'
    ).order_by('-date', 'student__surname')

    total_records = attendance_records.count()

    present_count = attendance_records.filter(
        status='present'
    ).count()

    absent_count = attendance_records.filter(
        status='absent'
    ).count()

    return render(request, 'school_admin_attendance_overview.html', {
        'attendance_records': attendance_records,
        'total_records': total_records,
        'present_count': present_count,
        'absent_count': absent_count,
        'school': school,
    })





@school_admin_required
def school_admin_results_overview(request):
    school = request.user.school_admin.school

    results = StudentResult.objects.filter(
        student__school=school
    ).select_related(
        'student',
        'student__assigned_class',
        'subject',
        'academic_term',
        'academic_term__session'
    ).order_by(
        '-academic_term__session__name',
        'student__surname',
        'subject__name'
    )

    total_results = results.count()

    return render(request, 'school_admin_results_overview.html', {
        'results': results,
        'total_results': total_results,
        'school': school,
    })






@school_admin_required
def school_admin_list_classes(request):
    school = request.user.school_admin.school

    classes = SchoolClass.objects.filter(
        school=school
    ).order_by('name')

    for school_class in classes:
        school_class.students_count = Student.objects.filter(
            school=school,
            assigned_class=school_class
        ).count()

        school_class.subjects_count = ClassSubject.objects.filter(
            school_class=school_class
        ).count()

        school_class.class_teacher = Teacher.objects.filter(
            school=school,
            assigned_class=school_class
        ).select_related('user').first()

    return render(request, 'school_admin_list_classes.html', {
        'classes': classes,
        'school': school,
    })





@school_admin_required
def school_admin_update_class(request, class_id):
    school = request.user.school_admin.school

    school_class = get_object_or_404(
        SchoolClass,
        id=class_id,
        school=school
    )

    if request.method == 'POST':
        school_class.name = request.POST.get('name', '').strip()

        try:
            school_class.full_clean()
            school_class.save()

            messages.success(
                request,
                'Class updated successfully!'
            )
            return redirect('school_admin_list_classes')

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

    return render(request, 'school_admin_update_class.html', {
        'school_class': school_class,
        'school': school,
    })




@school_admin_required
def school_admin_delete_class(request, class_id):
    if request.method != 'POST':
        return redirect('school_admin_list_classes')

    school = request.user.school_admin.school

    school_class = get_object_or_404(
        SchoolClass,
        id=class_id,
        school=school
    )

    if Student.objects.filter(
        school=school,
        assigned_class=school_class
    ).exists():
        messages.error(
            request,
            'You cannot delete this class while students are assigned to it.'
        )
        return redirect('school_admin_list_classes')

    school_class.delete()

    messages.success(
        request,
        'Class deleted successfully!'
    )

    return redirect('school_admin_list_classes')






@school_admin_required
def school_admin_list_subjects(request):
    school = request.user.school_admin.school

    subjects = Subject.objects.filter(
        school=school
    ).order_by('school_level', 'name')

    for subject in subjects:
        subject.classes_count = ClassSubject.objects.filter(
            subject=subject
        ).count()

        subject.teachers_count = TeacherSubject.objects.filter(
            subject=subject
        ).count()

    return render(request, 'school_admin_list_subjects.html', {
        'subjects': subjects,
        'school': school,
    })




@school_admin_required
def school_admin_update_subject(request, subject_id):
    school = request.user.school_admin.school

    subject = get_object_or_404(
        Subject,
        id=subject_id,
        school=school
    )

    if request.method == 'POST':
        subject.name = request.POST.get('name', '').strip()
        subject.school_level = request.POST.get('school_level')

        try:
            subject.full_clean()
            subject.save()

            messages.success(
                request,
                'Subject updated successfully!'
            )
            return redirect('school_admin_list_subjects')

        except ValidationError as e:
            for error in e.messages:
                messages.error(request, error)

    return render(request, 'school_admin_update_subject.html', {
        'subject': subject,
        'school': school,
    })






@school_admin_required
def school_admin_delete_subject(request, subject_id):
    if request.method != 'POST':
        return redirect('school_admin_list_subjects')

    school = request.user.school_admin.school

    subject = get_object_or_404(
        Subject,
        id=subject_id,
        school=school
    )

    if StudentResult.objects.filter(subject=subject).exists():
        messages.error(
            request,
            'You cannot delete this subject because student results already exist for it.'
        )
        return redirect('school_admin_list_subjects')

    subject.delete()

    messages.success(
        request,
        'Subject deleted successfully!'
    )

    return redirect('school_admin_list_subjects')





@school_admin_required
def school_admin_delete_term(request, term_id):
    if request.method != 'POST':
        return redirect('school_admin_manage_terms')

    school = request.user.school_admin.school

    term = get_object_or_404(
        Term,
        id=term_id,
        school=school
    )

    if StudentResult.objects.filter(
        academic_term=term
    ).exists():
        messages.error(
            request,
            'You cannot delete this term because student results already exist for it.'
        )
        return redirect('school_admin_manage_terms')

    term.delete()

    messages.success(
        request,
        'Academic term deleted successfully!'
    )

    return redirect('school_admin_manage_terms')





@school_admin_required
def school_admin_delete_session(request, session_id):
    if request.method != 'POST':
        return redirect('school_admin_manage_sessions')

    school = request.user.school_admin.school

    session = get_object_or_404(
        AcademicSession,
        id=session_id,
        school=school
    )

    if Term.objects.filter(session=session).exists():
        messages.error(
            request,
            'You cannot delete this session while academic terms are attached to it.'
        )
        return redirect('school_admin_manage_sessions')

    if SchoolSettings.objects.filter(
        current_session=session
    ).exists():
        messages.error(
            request,
            'You cannot delete the session currently selected in school settings.'
        )
        return redirect('school_admin_manage_sessions')

    session.delete()

    messages.success(
        request,
        'Academic session deleted successfully!'
    )

    return redirect('school_admin_manage_sessions')





@admin_required
def platform_owner_dashboard(request):
    total_schools = SchoolInfo.objects.count()

    active_schools = SchoolInfo.objects.filter(
        is_active=True
    ).count()

    inactive_schools = SchoolInfo.objects.filter(
        is_active=False
    ).count()

    pending_applications = SchoolApplication.objects.filter(
        status='pending'
    ).count()

    pending_payments = SchoolPayment.objects.filter(
        status='pending'
    ).count()

    active_subscriptions = SchoolSubscription.objects.filter(
        status='active'
    ).count()

    recent_applications = SchoolApplication.objects.order_by(
        '-date_submitted'
    )[:5]

    recent_activities = SchoolActivityLog.objects.select_related(
        'school',
        'user'
    ).order_by('-date_created')[:5]

    context = {
        'total_schools': total_schools,
        'active_schools': active_schools,
        'inactive_schools': inactive_schools,
        'pending_applications': pending_applications,
        'pending_payments': pending_payments,
        'active_subscriptions': active_subscriptions,
        'recent_applications': recent_applications,
        'recent_activities': recent_activities,
    }

    return render(
        request,
        'platform_owner_dashboard.html',
        context
    )






@admin_required
def platform_owner_manage_schools(request):
    schools = SchoolInfo.objects.all().order_by('-date_registered')

    return render(request, 'platform_owner_manage_schools.html', {
        'schools': schools,
    })






@admin_required
def platform_owner_edit_school(request, school_id):
    school = get_object_or_404(SchoolInfo, id=school_id)

    if request.method == 'POST':
        old_school_name = school.school_name

        school_name = request.POST.get('school_name', '').strip()

        if not school_name:
            messages.error(request, 'School name is required.')
            return redirect(
                'platform_owner_edit_school',
                school_id=school.id
            )

        school.school_name = school_name

        if request.FILES.get('school_logo'):
            school.school_logo = request.FILES.get('school_logo')

        if request.FILES.get('school_image'):
            school.school_image = request.FILES.get('school_image')

        try:
            school.full_clean()
            school.save()

        except ValidationError as error:
            for message in error.messages:
                messages.error(request, message)

        except IntegrityError:
            messages.error(
                request,
                'A school with this name already exists.'
            )

        else:
            log_school_activity(
                school=school,
                user=request.user,
                action='School Information Updated',
                description=(
                    f'School information was updated. '
                    f'Previous name: {old_school_name}. '
                    f'Current name: {school.school_name}.'
                )
            )

            messages.success(
                request,
                'School information updated successfully!'
            )

            return redirect(
                'platform_owner_school_details',
                school_id=school.id
            )

    return render(request, 'platform_owner_edit_school.html', {
        'school': school,
    })







@admin_required
def platform_owner_school_details(request, school_id):
    school = get_object_or_404(
        SchoolInfo,
        id=school_id
    )

    domains = SchoolDomain.objects.filter(
        school=school
    )

    subscriptions = SchoolSubscription.objects.filter(
        school=school
    ).order_by('-start_date')

    payments = SchoolPayment.objects.filter(
        school=school
    ).order_by('-payment_date')

    school_admins = SchoolAdmin.objects.filter(
        school=school
    ).select_related('user')

    return render(request, 'platform_owner_school_details.html', {
        'school': school,
        'domains': domains,
        'subscriptions': subscriptions,
        'payments': payments,
        'school_admins': school_admins,
    })






@admin_required
def platform_owner_toggle_school_status(request, school_id):
    if request.method != 'POST':
        return redirect('platform_owner_manage_schools')

    school = get_object_or_404(
        SchoolInfo,
        id=school_id
    )

    school.is_active = not school.is_active
    school.save(update_fields=['is_active'])

    if school.is_active:
        action = 'School Activated'
        description = f'{school.school_name} was activated.'
        messages.success(
            request,
            f'{school.school_name} has been activated.'
        )
    else:
        action = 'School Suspended'
        description = f'{school.school_name} was suspended.'
        messages.warning(
            request,
            f'{school.school_name} has been suspended.'
        )

    log_school_activity(
        school=school,
        user=request.user,
        action=action,
        description=description
    )

    return redirect(
        'platform_owner_school_details',
        school_id=school.id
    )





@admin_required
def platform_owner_manage_payments(request):
    payments = SchoolPayment.objects.select_related(
        'school',
        'application'
    ).order_by('-payment_date')

    paid_payments = payments.filter(status='paid')
    pending_payments = payments.filter(status='pending')
    failed_payments = payments.filter(status='failed')

    return render(request, 'platform_owner_manage_payments.html', {
        'payments': payments,
        'paid_payments_count': paid_payments.count(),
        'pending_payments_count': pending_payments.count(),
        'failed_payments_count': failed_payments.count(),
    })






@admin_required
def platform_owner_verify_payment(request, payment_id):

    if request.method == 'POST':
        payment = get_object_or_404(
            SchoolPayment,
            id=payment_id
        )

        action = request.POST.get('action')

        if payment.status != 'pending':
            messages.error(request, 'This payment has already been processed.')
            return redirect('platform_owner_manage_payments')

        if action == 'mark_paid':
            payment.status = 'paid'
            payment.payment_date = timezone.now()
            payment.full_clean()
            payment.save()

            log_action = 'Payment Verified'
            description = f'Payment of {payment.amount} was verified as paid.'

            messages.success(request, 'Payment successfully verified.')

        elif action == 'mark_failed':
            payment.status = 'failed'
            payment.full_clean()
            payment.save()

            log_action = 'Payment Marked Failed'
            description = f'Payment of {payment.amount} was marked as failed.'

            messages.success(request, 'Payment marked as failed.')

        else:
            messages.error(request, 'Invalid payment action.')
            return redirect('platform_owner_manage_payments')

        # Find the school associated with this payment.
        school = payment.school

        if not school and payment.application_id:
            school = payment.application.school

        if school:
            log_school_activity(
                school=school,
                user=request.user,
                action=log_action,
                description=description
            )

    return redirect('platform_owner_manage_payments')






@admin_required
def platform_owner_manage_domains(request):
    domains = SchoolDomain.objects.select_related(
        'school'
    ).order_by('school__school_name', 'domain')

    schools = SchoolInfo.objects.filter(
        is_active=True
    ).order_by('school_name')

    school_websites = SchoolInfo.objects.filter(
        is_active=True
    ).order_by('school_name')

    # Keep your existing POST handling here.

    verified_domains = domains.filter(is_verified=True)
    unverified_domains = domains.filter(is_verified=False)

    return render(request, 'platform_owner_manage_domains.html', {
        'domains': domains,
        'schools': schools,
        'school_websites': school_websites,
        'verified_domains_count': verified_domains.count(),
        'unverified_domains_count': unverified_domains.count(),
    })




@admin_required
def platform_owner_manage_domains(request):
    domains = SchoolDomain.objects.select_related(
        'school'
    ).order_by('school__school_name', 'domain')

    schools = SchoolInfo.objects.filter(
        is_active=True
    ).order_by('school_name')

    school_websites = SchoolInfo.objects.filter(
        is_active=True
    ).order_by('school_name')

    if request.method == 'POST':
        school_id = request.POST.get('school')
        domain_name = request.POST.get('domain', '').strip().lower()

        if not school_id or not domain_name:
            messages.error(
                request,
                'Please select a school and enter a domain.'
            )
            return redirect('platform_owner_manage_domains')

        try:
            school = get_object_or_404(
                SchoolInfo,
                id=school_id,
                is_active=True
            )

            with transaction.atomic():
                new_domain = SchoolDomain(
                    school=school,
                    domain=domain_name,
                    is_verified=False,
                    is_primary=False
                )

                new_domain.full_clean()
                new_domain.save()

                log_school_activity(
                    school=school,
                    user=request.user,
                    action='Domain Added',
                    description=(
                        f'The domain {domain_name} was added. '
                        f'It is currently unverified.'
                    )
                )

            messages.success(
                request,
                f'{domain_name} has been added successfully. '
                'It is currently unverified.'
            )

        except ValidationError as error:
            for message in error.messages:
                messages.error(request, message)

        except IntegrityError:
            messages.error(
                request,
                'This domain has already been registered.'
            )

        return redirect('platform_owner_manage_domains')

    verified_domains = domains.filter(is_verified=True)
    unverified_domains = domains.filter(is_verified=False)

    return render(request, 'platform_owner_manage_domains.html', {
        'domains': domains,
        'schools': schools,
        'school_websites': school_websites,
        'verified_domains_count': verified_domains.count(),
        'unverified_domains_count': unverified_domains.count(),
    })





@admin_required
def platform_owner_manage_support(request):
    tickets = SchoolSupportTicket.objects.select_related(
        'school'
    ).order_by('-date_created')

    open_tickets = tickets.filter(status='open')
    in_progress_tickets = tickets.filter(status='in_progress')
    resolved_tickets = tickets.filter(status='resolved')

    return render(request, 'platform_owner_manage_support.html', {
        'tickets': tickets,
        'open_tickets_count': open_tickets.count(),
        'in_progress_tickets_count': in_progress_tickets.count(),
        'resolved_tickets_count': resolved_tickets.count(),
    })






@admin_required
def platform_owner_support_ticket_details(request, ticket_id):
    ticket = get_object_or_404(
        SchoolSupportTicket.objects.select_related('school'),
        id=ticket_id
    )

    replies = SupportTicketReply.objects.filter(
        ticket=ticket
    ).select_related('sender').order_by('date_created')

    return render(request, 'platform_owner_support_ticket_details.html', {
        'ticket': ticket,
        'replies': replies,
    })






@admin_required
def platform_owner_reply_support_ticket(request, ticket_id):
    ticket = get_object_or_404(
        SchoolSupportTicket,
        id=ticket_id
    )

    if request.method == 'POST':
        message = request.POST.get('message', '').strip()

        if not message:
            messages.error(request, 'Reply message cannot be empty.')
        else:
            try:
                with transaction.atomic():
                    reply = SupportTicketReply(
                        ticket=ticket,
                        sender=request.user,
                        message=message,
                        is_from_platform=True
                    )

                    reply.full_clean()
                    reply.save()

                    ticket.status = 'in_progress'
                    ticket.full_clean()
                    ticket.save(update_fields=['status'])

                    log_school_activity(
                        school=ticket.school,
                        user=request.user,
                        action='Support Ticket Replied',
                        description=(
                            f'A reply was sent to support ticket '
                            f'#{ticket.id}: {ticket.subject}'
                        )
                    )

                messages.success(request, 'Your reply has been sent.')

            except ValidationError as error:
                messages.error(request, error)

    return redirect(
        'platform_owner_support_ticket_details',
        ticket_id=ticket.id
    )






@admin_required
def platform_owner_update_support_status(request, ticket_id):
    if request.method != 'POST':
        return redirect(
            'platform_owner_support_ticket_details',
            ticket_id=ticket_id
        )

    ticket = get_object_or_404(
        SchoolSupportTicket,
        id=ticket_id
    )

    new_status = request.POST.get('status')

    allowed_statuses = [
        'open',
        'in_progress',
        'resolved',
    ]

    if new_status not in allowed_statuses:
        messages.error(request, 'Invalid ticket status.')

    else:
        old_status = ticket.status

        if old_status == new_status:
            messages.info(request, 'The ticket already has this status.')
        else:
            try:
                with transaction.atomic():
                    ticket.status = new_status
                    ticket.full_clean()
                    ticket.save(update_fields=['status'])

                    log_school_activity(
                        school=ticket.school,
                        user=request.user,
                        action='Support Ticket Status Updated',
                        description=(
                            f'Ticket #{ticket.id} ({ticket.subject}) '
                            f'status changed from {old_status} to {new_status}.'
                        )
                    )

                messages.success(
                    request,
                    'Support ticket status updated.'
                )

            except ValidationError as error:
                messages.error(request, error)

    return redirect(
        'platform_owner_support_ticket_details',
        ticket_id=ticket.id
    )






@admin_required
def platform_owner_activity_logs(request):
    logs = SchoolActivityLog.objects.select_related(
        'school',
        'user'
    ).order_by('-date_created')

    paginator = Paginator(logs, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'platform_owner_activity_logs.html', {
        'logs': page_obj,
        'page_obj': page_obj,
    })





@admin_required
def platform_owner_application_details(request, application_id):
    application = get_object_or_404(
        SchoolApplication,
        id=application_id
    )

    setup_payments = SchoolPayment.objects.filter(
        application=application
    ).order_by('-payment_date')

    return render(request, 'platform_owner_application_details.html', {
        'application': application,
        'setup_payments': setup_payments,
    })






@admin_required
def platform_owner_renew_subscription(request, subscription_id):
    if request.method != 'POST':
        return redirect('platform_owner_manage_subscriptions')

    new_expiry_date = request.POST.get('expiry_date')
    expiry_date = parse_date(new_expiry_date) if new_expiry_date else None

    if not expiry_date:
        messages.error(request, 'Please provide a valid expiry date.')
        return redirect('platform_owner_manage_subscriptions')

    try:
        with transaction.atomic():
            subscription = get_object_or_404(
                SchoolSubscription.objects.select_for_update(),
                id=subscription_id
            )

            old_expiry_date = subscription.expiry_date

            if expiry_date <= subscription.expiry_date:
                messages.error(
                    request,
                    'The new expiry date must be later than the current expiry date.'
                )
                return redirect('platform_owner_manage_subscriptions')

            payment = SchoolPayment.objects.select_for_update().filter(
                school=subscription.school,
                payment_type='hosting',
                status='paid',
                used_for_renewal=False
            ).order_by('-payment_date').first()

            if not payment:
                messages.error(
                    request,
                    'No unused confirmed hosting payment is available for this school.'
                )
                return redirect('platform_owner_manage_subscriptions')

            payment.used_for_renewal = True
            payment.full_clean()
            payment.save(update_fields=['used_for_renewal'])

            subscription.expiry_date = expiry_date
            subscription.status = 'active'
            subscription.full_clean()
            subscription.save(update_fields=['expiry_date', 'status'])

            log_school_activity(
                school=subscription.school,
                user=request.user,
                action='Subscription Renewed',
                description=(
                    f'Hosting subscription renewed. '
                    f'Previous expiry date: {old_expiry_date}. '
                    f'New expiry date: {expiry_date}. '
                    f'Payment reference: {payment.reference or "Not provided"}.'
                )
            )

    except ValidationError as error:
        messages.error(request, error)

    else:
        messages.success(request, 'Subscription renewed successfully.')

    return redirect('platform_owner_manage_subscriptions')




@admin_required
def platform_owner_manage_subscriptions(request):
    today = date.today()
    warning_date = today + timedelta(days=30)

    subscriptions = SchoolSubscription.objects.select_related(
        'school'
    ).order_by('expiry_date')

    active_subscriptions = subscriptions.filter(
        status='active',
        expiry_date__gte=today
    )

    expired_subscriptions = subscriptions.filter(
        expiry_date__lt=today
    )

    expiring_soon = subscriptions.filter(
        status='active',
        expiry_date__gte=today,
        expiry_date__lte=warning_date
    )

    return render(request, 'platform_owner_manage_subscriptions.html', {
        'subscriptions': subscriptions,
        'active_subscriptions_count': active_subscriptions.count(),
        'expired_subscriptions_count': expired_subscriptions.count(),
        'expiring_soon_count': expiring_soon.count(),
        'today': today,
        'warning_date': warning_date,
    })



@admin_required
def platform_owner_manage_contact_messages(request):
    contact_messages = ContactMessage.objects.all().order_by('-date_sent')

    unread_messages_count = contact_messages.filter(is_read=False).count()
    read_messages_count = contact_messages.filter(is_read=True).count()

    return render(request, 'platform_owner_manage_contact_messages.html', {
        'contact_messages': contact_messages,
        'unread_messages_count': unread_messages_count,
        'read_messages_count': read_messages_count,
    })




@admin_required
def platform_owner_mark_message_read(request, message_id):
    if request.method == 'POST':
        contact_message = get_object_or_404(
            ContactMessage,
            id=message_id
        )

        contact_message.is_read = True
        contact_message.save(update_fields=['is_read'])

    return redirect('platform_owner_manage_contact_messages')

    


    

    













    


    
