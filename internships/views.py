from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.decorators import group_required

from .forms import InternshipRequestForm
from .models import InternshipRequest


def requests_visible_to_lecturer(user):
    """Lecturers review requests from their own faculty (department).

    Superusers/Admins, and lecturers with no faculty set, see every request.
    """
    qs = InternshipRequest.objects.select_related('student', 'reviewed_by')
    if user.is_superuser or user.groups.filter(name='Admin').exists() or not user.faculty:
        return qs
    return qs.filter(student__faculty=user.faculty)


# ---------------------------------------------------------------------------
# Student side
# ---------------------------------------------------------------------------

@group_required('Student', allow_superuser=False)
def my_requests(request):
    requests = InternshipRequest.objects.filter(student=request.user).select_related('reviewed_by')
    return render(request, 'internships/my_requests.html', {'requests': requests})


@group_required('Student', allow_superuser=False)
def request_create(request):
    if request.method == 'POST':
        form = InternshipRequestForm(request.POST)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.student = request.user
            obj.save()
            messages.success(request, f"Request for {obj.position} at {obj.company_name} submitted.")
            return redirect('my_requests')
    else:
        form = InternshipRequestForm()
    return render(request, 'internships/request_form.html', {'form': form})


# ---------------------------------------------------------------------------
# Lecturer side
# ---------------------------------------------------------------------------

@group_required('Lecturer')
def review_queue(request):
    qs = requests_visible_to_lecturer(request.user)
    return render(request, 'internships/review_queue.html', {
        'pending': qs.filter(status=InternshipRequest.Status.PENDING),
        'reviewed': qs.exclude(status=InternshipRequest.Status.PENDING),
    })


@require_POST
@group_required('Lecturer')
def request_decide(request, pk):
    obj = get_object_or_404(requests_visible_to_lecturer(request.user), pk=pk)
    decision = request.POST.get('decision')
    if decision not in ('approve', 'reject'):
        messages.error(request, "Unknown decision.")
        return redirect('review_queue')

    obj.status = InternshipRequest.Status.APPROVED if decision == 'approve' else InternshipRequest.Status.REJECTED
    obj.reviewed_by = request.user
    obj.review_comment = request.POST.get('comment', '').strip()
    obj.save()
    messages.success(request, f"Request #{obj.pk} {obj.get_status_display().lower()}.")
    next_url = request.POST.get('next', '')
    if next_url.startswith('/') and not next_url.startswith('//'):
        return redirect(next_url)
    return redirect('review_queue')
