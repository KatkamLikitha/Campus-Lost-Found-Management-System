from django.contrib import admin

from .models import Student, Item, Claim


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'name',
        'email',
        'mobile',
        'department',
        'roll_number',
    )
    search_fields = ('name', 'email', 'roll_number')
    list_filter = ('department',)


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'item_name',
        'category',
        'item_type',
        'status',
        'student',
        'reported_at',
    )
    search_fields = ('item_name', 'description', 'location')
    list_filter = ('category', 'item_type', 'status')
    readonly_fields = ('status',)


@admin.register(Claim)
class ClaimAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'student',
        'item',
        'contact_number',
        'status',
        'created_at',
    )
    search_fields = (
        'student__name',
        'item__item_name',
        'contact_number',
    )
    list_filter = ('status',)
    readonly_fields = ('status', 'reviewed_at')