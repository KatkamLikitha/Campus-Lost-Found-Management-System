from django.contrib import auth, messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ClaimForm, ItemForm, LoginForm, StudentForm
from .models import Claim, Item, Student


def get_request_student(request):
    user = request.user
    if not user.is_authenticated or user.is_staff or user.is_superuser:
        return None
    return Student.objects.filter(user=user).first()


def home(request):
    query = request.GET.get('q', '').strip()
    recent_items = Item.objects.select_related('student').order_by('-reported_at')
    if query:
        recent_items = recent_items.filter(
            Q(item_name__icontains=query)
            | Q(category__icontains=query)
            | Q(description__icontains=query)
            | Q(location__icontains=query)
        )
    else:
        recent_items = recent_items[:6]

    context = {
        'total_items': Item.objects.count(),
        'lost_items': Item.objects.filter(item_type='Lost', status='Available').count(),
        'found_items': Item.objects.filter(item_type='Found', status='Available').count(),
        'total_students': Student.objects.count(),
        'recent_items': recent_items,
        'query': query,
    }
    return render(request, 'home.html', context)


def register_student(request):
    if request.method == 'POST':
        form = StudentForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('login')
    else:
        form = StudentForm()
    return render(request, 'register.html', {'form': form})


def login_student(request):
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            identifier = form.cleaned_data['username_or_email'].strip()
            password = form.cleaned_data['password']
            user = auth.authenticate(request, username=identifier, password=password)
            if user is None:
                user = auth.get_user_model().objects.filter(
                    Q(username__iexact=identifier) | Q(email__iexact=identifier)
                ).first()
                if user is not None and user.check_password(password):
                    auth.login(request, user)
            if user is not None and user.is_authenticated:
                auth.login(request, user)
                if user.is_staff or user.is_superuser:
                    return redirect('admin_dashboard')

                student = Student.objects.filter(user=user).first()
                if student is None:
                    return redirect('access_denied')

                next_url = request.GET.get('next') or reverse('dashboard')
                return redirect(next_url)
            messages.error(request, 'Invalid username/email or password.')
    else:
        form = LoginForm()
    return render(request, 'login.html', {'form': form})


def logout_student(request):
    if request.user.is_authenticated:
        auth.logout(request)
    return redirect('home')


@login_required(login_url='login')
def dashboard(request):
    student = get_request_student(request)
    if student is None:
        return redirect('access_denied')

    my_reports = Item.objects.filter(student=student).count()
    total_available = Item.objects.filter(status='Available').count()
    my_claims_count = Claim.objects.filter(student=student).count()
    approved_claims = Claim.objects.filter(student=student, status='Approved').count()
    returned_items = Item.objects.filter(student=student, status='Returned').count()

    context = {
        'student': student,
        'my_reports': my_reports,
        'total_available': total_available,
        'my_claims_count': my_claims_count,
        'approved_claims': approved_claims,
        'returned_items': returned_items,
    }
    return render(request, 'dashboard.html', context)


@login_required(login_url='login')
def profile(request):
    student = get_request_student(request)
    if student is None:
        return redirect('access_denied')
    return render(request, 'profile.html', {'student': student})


def report_item(request):
    student = get_request_student(request)
    if student is None:
        if request.user.is_authenticated:
            return redirect('access_denied')

        register_url = reverse('register_student')
        item_type = request.GET.get('type')
        if item_type in ('Lost', 'Found'):
            register_url = f'{register_url}?type={item_type}'
        return redirect(register_url)

    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES)
        if form.is_valid():
            item = form.save(commit=False)
            item.student = student
            item.save()
            messages.success(request, 'Item reported successfully!')
            return redirect('item_list')
    else:
        initial = {}
        item_type = request.GET.get('type')
        if item_type in ('Lost', 'Found'):
            initial['item_type'] = item_type
        form = ItemForm(initial=initial)

    return render(request, 'report_item.html', {'form': form})


def item_list(request):
    items = Item.objects.select_related('student').order_by('-reported_at')

    query = request.GET.get('q', '').strip()
    item_type = request.GET.get('type', '').strip()
    category = request.GET.get('category', '').strip()
    status = request.GET.get('status', '').strip()

    if query:
        items = items.filter(
            Q(item_name__icontains=query)
            | Q(category__icontains=query)
            | Q(description__icontains=query)
            | Q(location__icontains=query)
        )

    if item_type in ['Lost', 'Found']:
        items = items.filter(item_type=item_type)
    if category:
        items = items.filter(category=category)
    if status in ['Available', 'Claim Pending', 'Returned']:
        items = items.filter(status=status)

    context = {
        'items': items,
        'query': query,
        'selected_type': item_type,
        'selected_category': category,
        'selected_status': status,
        'categories': Item.CATEGORY_CHOICES,
        'can_submit_claims': get_request_student(request) is not None,
    }
    return render(request, 'item_list.html', context)


def search_items(request):
    return item_list(request)


def item_detail(request, item_id):
    item = get_object_or_404(Item.objects.select_related('student'), pk=item_id)
    return render(request, 'item_detail.html', {
        'item': item,
        'can_submit_claims': get_request_student(request) is not None,
    })


@login_required(login_url='login')
def edit_item(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    if item.student != get_request_student(request):
        return redirect('access_denied')

    if request.method == 'POST':
        form = ItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, 'Item updated successfully!')
            return redirect('item_detail', item_id=item.id)
    else:
        form = ItemForm(instance=item)
    return render(request, 'edit_item.html', {'form': form, 'item': item})


@login_required(login_url='login')
@require_POST
def delete_item(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    if item.student != get_request_student(request):
        return redirect('access_denied')
    if Claim.objects.filter(item=item, status='Pending').exists():
        messages.error(request, 'This item has active claims and cannot be deleted.')
        return redirect('item_detail', item_id=item.id)
    item.delete()
    messages.success(request, 'Item deleted successfully!')
    return redirect('item_list')


@login_required(login_url='login')
def claim_item(request, item_id):
    item = get_object_or_404(Item, pk=item_id)
    student = get_request_student(request)
    if student is None:
        return redirect('access_denied')

    if item.status == 'Returned':
        messages.error(request, 'This item has already been returned.')
        return redirect('item_detail', item_id=item.id)

    if request.method == 'POST':
        form = ClaimForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                item = Item.objects.select_for_update().get(pk=item.pk)
                if item.status != 'Available':
                    messages.error(request, 'This item is no longer available to claim.')
                    return redirect('item_detail', item_id=item.id)

                if Claim.objects.filter(student=student, item=item).exists():
                    messages.error(request, 'You already submitted a claim for this item.')
                    return redirect('my_claims')

                claim = form.save(commit=False)
                claim.student = student
                claim.item = item
                claim.save()
                item.status = 'Claim Pending'
                item.save(update_fields=['status'])
                messages.success(request, 'Claim submitted successfully. Await admin approval.')
                return redirect('my_claims')
    else:
        form = ClaimForm()
    return render(request, 'claim_item.html', {'form': form, 'item': item})


@login_required(login_url='login')
def my_claims(request):
    student = get_request_student(request)
    if student is None:
        return redirect('access_denied')
    claims = Claim.objects.filter(student=student).select_related('student', 'item').order_by('-created_at')
    return render(request, 'my_claims.html', {'claims': claims})


@staff_member_required(login_url='login')
def admin_claims(request):
    claims = Claim.objects.select_related('student', 'item').order_by('-created_at')
    return render(request, 'admin_claims.html', {'claims': claims})


@staff_member_required(login_url='login')
@require_POST
def update_claim(request, claim_id):
    action = request.POST.get('action')
    with transaction.atomic():
        claim = get_object_or_404(Claim.objects.select_for_update().select_related('item'), pk=claim_id)
        item = Item.objects.select_for_update().get(pk=claim.item_id)

        if claim.status != 'Pending':
            messages.warning(request, 'This claim has already been processed.')
        elif action == 'approve':
            if item.status == 'Returned':
                messages.error(request, 'This item has already been returned.')
            else:
                reviewed_at = timezone.now()
                claim.status = 'Approved'
                claim.reviewed_at = reviewed_at
                claim.save(update_fields=['status', 'reviewed_at'])
                item.status = 'Returned'
                item.save(update_fields=['status'])
                Claim.objects.filter(item=item, status='Pending').exclude(
                    pk=claim.pk
                ).update(status='Rejected', reviewed_at=reviewed_at)
                messages.success(request, 'Claim approved. Item marked returned.')
        elif action == 'reject':
            claim.status = 'Rejected'
            claim.reviewed_at = timezone.now()
            claim.save(update_fields=['status', 'reviewed_at'])
            if not Claim.objects.filter(item=item, status='Pending').exists():
                item.status = 'Available'
                item.save(update_fields=['status'])
            else:
                item.status = 'Claim Pending'
                item.save(update_fields=['status'])
            messages.success(request, 'Claim rejected.')
        else:
            messages.error(request, 'Invalid action.')
    return redirect('admin_claims')


def access_denied(request):
    return render(request, 'access_denied.html')