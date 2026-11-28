from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from internships.models import InternshipRequest
from internships.views import requests_visible_to_lecturer

from .forms import CustomUserCreationForm


# ---------------------------------------------------------------------------
# Part 4: Session Authentication
# ---------------------------------------------------------------------------

def user_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            next_url = request.GET.get('next')
            if next_url and next_url.startswith('/') and not next_url.startswith('//'):
                return redirect(next_url)
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})


@require_POST
def user_logout(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')


@login_required
def dashboard(request):
    """Challenge C: dashboard content switches on the active user's role."""
    user = request.user
    context = {'user': user}

    if user.is_student:
        my_requests = InternshipRequest.objects.filter(student=user)
        context['my_requests'] = my_requests[:5]
        context['my_counts'] = {
            s: my_requests.filter(status=s).count() for s in InternshipRequest.Status.values
        }

    if user.is_lecturer or user.is_superuser:
        queue = requests_visible_to_lecturer(user).filter(status=InternshipRequest.Status.PENDING)
        context['review_queue'] = queue[:5]
        context['review_queue_count'] = queue.count()

    if user.is_admin_role:
        User = get_user_model()
        context['user_stats'] = {
            'total': User.objects.count(),
            'students': User.objects.filter(groups__name='Student').count(),
            'lecturers': User.objects.filter(groups__name='Lecturer').count(),
            'requests': InternshipRequest.objects.count(),
        }
        context['recent_users'] = User.objects.order_by('-date_joined')[:5]

    return render(request, 'accounts/dashboard.html', context)


# ---------------------------------------------------------------------------
# Part 5: Role-Based Access Control
# ---------------------------------------------------------------------------

@login_required
def lecturer_dashboard(request):
    # Check if user belongs to 'Lecturer' group or is superuser
    if not (request.user.groups.filter(name='Lecturer').exists() or request.user.is_superuser):
        raise PermissionDenied  # Triggers 403 Forbidden Response
    queue = requests_visible_to_lecturer(request.user)
    return render(request, 'accounts/lecturer_dashboard.html', {
        'pending': queue.filter(status=InternshipRequest.Status.PENDING),
        'reviewed': queue.exclude(status=InternshipRequest.Status.PENDING)[:10],
    })


# ---------------------------------------------------------------------------
# Challenge A: Profile Page
# ---------------------------------------------------------------------------

@login_required
def profile(request):
    groups = request.user.groups.values_list('name', flat=True)
    return render(request, 'accounts/profile.html', {'groups': list(groups)})


# ---------------------------------------------------------------------------
# Challenge B: Registration Page
# ---------------------------------------------------------------------------

def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # Every self-registered account is a Student; staff assign other roles.
            student_group, _ = Group.objects.get_or_create(name='Student')
            user.groups.add(student_group)
            messages.success(request, "Account created. Please log in.")
            return redirect('login')
    else:
        form = CustomUserCreationForm()
    return render(request, 'accounts/register.html', {'form': form})
