from django.contrib import admin
from . import models
from myapp.models import Teacher, Student, SchoolClass, SchoolSettings, SchoolInfo, Subject

# Register your models here.
admin.site.register(Teacher)
admin.site.register(Student)
admin.site.register(SchoolClass)
admin.site.register(SchoolSettings)
admin.site.register(SchoolInfo)
admin.site.register(Subject)


