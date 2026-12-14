from datetime import date

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Claim, Item, Student


PAGE_SIZE = 15
CLAIM_STATUSES = ('Pending', 'Approved', 'Rejected')


def _activity_feed():
    activities = []
    for student in Student.objects.order_by('-created_at')[:5]:
        activities.append({
            'date': student.created_at,
            'title': f'{student.name} registered',
            'detail': f'Student · {student.roll_number}',
            'url': 'admin_student_detail',
            'pk': student.pk,
            'kind': 'student',
        })

    for item in Item.objects.order_by('-reported_at')[:8]:
        activities.append({
            'date': item.reported_at,
            'title': f'{item.item_type} item reported: {item.item_name}',
            'detail': f'{item.item_type} item · {item.category}',
            'url': 'admin_item_detail',
            'pk': item.pk,
            'kind': 'item',
        })

    pending_claims = (
        Claim.objects.filter(status='Pending')
        .select_related('item', 'student')
        .order_by('-created_at')[:5]
    )
    for claim in pending_claims:
        activities.append({
            'date': claim.created_at,
            'title': f'New claim submitted: {claim.item.item_name}',
            'detail': f'Pending review · {claim.student.name}',
            'url': 'admin_claim_detail',
            'pk': claim.pk,
            'kind': 'claim',
        })

    reviewed_claims = Claim.objects.filter(
        status__in=('Approved', 'Rejected'),
        reviewed_at__isnull=False,
    ).select_related('item', 'student').order_by('-reviewed_at')[:5]
    for claim in reviewed_claims:
        activities.append({
            'date': claim.reviewed_at,
            'title': f'Claim {claim.status.lower()}: {claim.item.item_name}',
            'detail': f'Reviewed · {claim.student.name}',
            'url': 'admin_claim_detail',
            'pk': claim.pk,
            'kind': 'claim',
        })

    return sorted(activities, key=lambda activity: activity['date'], reverse=True)[:12]


@staff_member_required(login_url='login')
def admin_dashboard(request):
    context = {
        'active_page': 'dashboard',
        'total_students': Student.objects.count(),
        'total_items': Item.objects.count(),
        'lost_items': Item.objects.filter(item_type='Lost').count(),
        'found_items': Item.objects.filter(item_type='Found').count(),
        'pending_claims': Claim.objects.filter(status='Pending').count(),
        'returned_items': Item.objects.filter(status='Returned').count(),
        'recent_activities': _activity_feed(),
    }
    return render(request, 'admin/dashboard.html', context)


@staff_member_required(login_url='login')
def admin_students(request):
    query = request.GET.get('q', '').strip()[:100]
    department = request.GET.get('department', '').strip()[:100]
    students = Student.objects.all().order_by('-created_at')
    if query:
        students = students.filter(
            Q(name__icontains=query) | Q(roll_number__icontains=query)
        )
    if department and Student.objects.filter(department=department).exists():
        students = students.filter(department=department)

    page_obj = Paginator(students, PAGE_SIZE).get_page(request.GET.get('page'))
    context = {
        'active_page': 'students',
        'students': page_obj,
        'page_obj': page_obj,
        'query': query,
        'selected_department': department,
        'departments': Student.objects.order_by('department')
        .values_list('department', flat=True).distinct(),
        'total_count': students.count(),
    }
    return render(request, 'admin/students.html', context)


@staff_member_required(login_url='login')
def admin_student_detail(request, student_id):
    student = get_object_or_404(Student, pk=student_id)
    context = {
        'active_page': 'students',
        'student': student,
        'items': Item.objects.filter(student=student).order_by('-reported_at')[:10],
        'claims': Claim.objects.filter(student=student)
        .select_related('item').order_by('-created_at')[:10],
    }
    return render(request, 'admin/student_detail.html', context)


@staff_member_required(login_url='login')
def admin_items(request):
    query = request.GET.get('q', '').strip()[:100]
    category = request.GET.get('category', '').strip()
    item_type = request.GET.get('type', '').strip()
    status = request.GET.get('status', '').strip()
    items = Item.objects.select_related('student').order_by('-reported_at')

    if query:
        items = items.filter(
            Q(item_name__icontains=query)
            | Q(description__icontains=query)
            | Q(student__name__icontains=query)
            | Q(student__roll_number__icontains=query)
        )
    category_values = {
        value
        for _, group in Item.CATEGORY_CHOICES
        for value, _ in group
    }
    if category in category_values:
        items = items.filter(category=category)
    else:
        category = ''
    if item_type in ('Lost', 'Found'):
        items = items.filter(item_type=item_type)
    else:
        item_type = ''
    if status in ('Available', 'Claim Pending', 'Returned'):
        items = items.filter(status=status)
    else:
        status = ''

    page_obj = Paginator(items, PAGE_SIZE).get_page(request.GET.get('page'))
    context = {
        'active_page': 'items',
        'items': page_obj,
        'page_obj': page_obj,
        'query': query,
        'selected_category': category,
        'selected_type': item_type,
        'selected_status': status,
        'categories': Item.CATEGORY_CHOICES,
        'total_count': items.count(),
        'returned_count': Item.objects.filter(status='Returned').count(),
    }
    return render(request, 'admin/items.html', context)


@staff_member_required(login_url='login')
def admin_item_detail(request, item_id):
    item = get_object_or_404(Item.objects.select_related('student'), pk=item_id)
    claims = item.claims.select_related('student').order_by('-created_at')
    return render(request, 'admin/item_detail.html', {
        'active_page': 'items',
        'item': item,
        'claims': claims,
    })


@staff_member_required(login_url='login')
@require_POST
def admin_delete_item(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    item_name = item.item_name
    item.delete()
    messages.success(request, f'"{item_name}" and its related claims were deleted.')
    return redirect('admin_items')


@staff_member_required(login_url='login')
def admin_claims(request, status=None):
    selected_status = status or request.GET.get('status', 'Pending')
    if selected_status not in CLAIM_STATUSES:
        raise Http404('Unknown claim status.')

    query = request.GET.get('q', '').strip()[:100]
    claims = Claim.objects.select_related('student', 'item').order_by('-created_at')
    claims = claims.filter(status=selected_status)
    if query:
        claims = claims.filter(
            Q(student__name__icontains=query)
            | Q(student__roll_number__icontains=query)
            | Q(item__item_name__icontains=query)
            | Q(item__category__icontains=query)
        )

    page_obj = Paginator(claims, PAGE_SIZE).get_page(request.GET.get('page'))
    context = {
        'active_page': 'claims',
        'claims': page_obj,
        'page_obj': page_obj,
        'query': query,
        'selected_status': selected_status,
        'status_counts': {
            value: Claim.objects.filter(status=value).count()
            for value in CLAIM_STATUSES
        },
        'total_count': claims.count(),
    }
    return render(request, 'admin/claims.html', context)


@staff_member_required(login_url='login')
def admin_claim_detail(request, claim_id):
    claim = get_object_or_404(
        Claim.objects.select_related('student', 'item'), pk=claim_id
    )
    return render(request, 'admin/claim_detail.html', {
        'active_page': 'claims',
        'claim': claim,
    })


@staff_member_required(login_url='login')
def admin_search(request):
    query = request.GET.get('q', '').strip()[:100]
    students = Student.objects.none()
    items = Item.objects.none()
    claims = Claim.objects.none()
    if query:
        students = Student.objects.filter(
            Q(name__icontains=query)
            | Q(roll_number__icontains=query)
            | Q(email__icontains=query)
        ).order_by('name')[:10]
        items = Item.objects.select_related('student').filter(
            Q(item_name__icontains=query)
            | Q(category__icontains=query)
            | Q(location__icontains=query)
            | Q(description__icontains=query)
        ).order_by('-reported_at')[:10]
        claims = Claim.objects.select_related('student', 'item').filter(
            Q(student__name__icontains=query)
            | Q(student__roll_number__icontains=query)
            | Q(item__item_name__icontains=query)
            | Q(claim_description__icontains=query)
        ).order_by('-created_at')[:10]
    return render(request, 'admin/search.html', {
        'active_page': '',
        'query': query,
        'students': students,
        'items': items,
        'claims': claims,
    })


@staff_member_required(login_url='login')
def admin_analytics(request):
    now = timezone.localdate()
    month_starts = []
    year, month = now.year, now.month
    for _ in range(6):
        month_starts.append(date(year, month, 1))
        month -= 1
        if month == 0:
            month, year = 12, year - 1
    month_starts.reverse()
    range_start = month_starts[0]
    item_months = {
        (entry['month'].date(), entry['item_type']): entry['count']
        for entry in Item.objects.filter(reported_at__date__gte=range_start)
        .annotate(month=TruncMonth('reported_at'))
        .values('month', 'item_type')
        .annotate(count=Count('id'))
    }
    item_counts = {
        entry['item_type']: entry['count']
        for entry in Item.objects.values('item_type').annotate(count=Count('id'))
    }
    lost_items = item_counts.get('Lost', 0)
    found_items = item_counts.get('Found', 0)
    total_items = lost_items + found_items
    lost_percentage = round(lost_items * 100 / total_items, 2) if total_items else 0

    claim_counts = {
        entry['status']: entry['count']
        for entry in Claim.objects.values('status').annotate(count=Count('id'))
    }
    claim_total = sum(claim_counts.values())
    claim_percentages = {
        status: round(claim_counts.get(status, 0) * 100 / claim_total, 2)
        if claim_total else 0
        for status in CLAIM_STATUSES
    }
    pending_approved_end = (
        claim_percentages['Pending'] + claim_percentages['Approved']
    )
    monthly_values = [
        {
            'date': month,
            'lost': item_months.get((month, 'Lost'), 0),
            'found': item_months.get((month, 'Found'), 0),
        }
        for month in month_starts
    ]
    monthly_max = max(
        (max(entry['lost'], entry['found']) for entry in monthly_values),
        default=0,
    )
    monthly_items = [
        {
            'label': entry['date'].strftime('%b'),
            'title': entry['date'].strftime('%B %Y'),
            'lost': entry['lost'],
            'found': entry['found'],
            'lost_height': round(entry['lost'] * 100 / monthly_max, 2) if monthly_max else 0,
            'found_height': round(entry['found'] * 100 / monthly_max, 2) if monthly_max else 0,
        }
        for entry in monthly_values
    ]
    return render(request, 'admin/analytics.html', {
        'active_page': 'analytics',
        'total_items': total_items,
        'lost_items': lost_items,
        'found_items': found_items,
        'lost_percentage': lost_percentage,
        'claim_total': claim_total,
        'claim_counts': claim_counts,
        'claim_percentages': claim_percentages,
        'pending_approved_end': pending_approved_end,
        'monthly_items': monthly_items,
        'returned_items': Item.objects.filter(status='Returned').count(),
    })
