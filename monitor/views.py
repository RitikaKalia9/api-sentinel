from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .chart import build_chart
from .checker import run_check
from .forms import EndpointForm
from .models import Endpoint


def private(view):
    """Login needed, and the browser must not keep a copy of the page."""
    return wraps(view)(login_required(never_cache(view)))


def own_endpoint(request, pk):
    # Another user's endpoint gives "404 Not found".
    return get_object_or_404(Endpoint, pk=pk, owner=request.user)


@private
def dashboard(request):
    endpoints = list(Endpoint.objects.filter(owner=request.user))
    health = {e.pk: e.health() for e in endpoints}
    failing = [e for e in endpoints if health[e.pk] in ("Failing", "Flagged")]
    failing.sort(key=lambda e: not e.is_flagged)  # flagged first
    counts = {
        "total": len(endpoints),
        "passing": list(health.values()).count("Passing"),
        "failing": len(failing),
        "flagged": list(health.values()).count("Flagged"),
        "unchecked": list(health.values()).count("Not checked"),
    }
    return render(request, "monitor/dashboard.html", {"counts": counts, "failing": failing})


@private
def endpoint_list(request):
    endpoints = Endpoint.objects.filter(owner=request.user)
    return render(request, "monitor/endpoint_list.html", {"endpoints": endpoints})


@private
def endpoint_form(request, pk=None):
    endpoint = own_endpoint(request, pk) if pk else Endpoint(owner=request.user)
    form = EndpointForm(request.POST or None, instance=endpoint)
    if request.method == "POST" and form.is_valid():
        saved = form.save(commit=False)
        # New URL or expected results: old failures no longer count.
        if set(form.changed_data) - {"name"}:
            saved.failure_count = 0
            saved.is_flagged = False
        saved.save()
        messages.success(request, "Endpoint saved.")
        return redirect("endpoint_list")
    title = "Edit endpoint" if pk else "Add endpoint"
    return render(request, "monitor/endpoint_form.html", {"form": form, "title": title})


@private
def endpoint_delete(request, pk):
    endpoint = own_endpoint(request, pk)
    if request.method == "POST":
        endpoint.delete()
        messages.success(request, "Endpoint deleted.")
        return redirect("endpoint_list")
    return render(request, "monitor/endpoint_delete.html", {"endpoint": endpoint})


@private
@require_POST
def endpoint_run(request, pk):
    result = run_check(own_endpoint(request, pk))
    # "Run all" asks for JSON. The normal Run button gets a page.
    wants_json = request.headers.get("Accept") == "application/json"
    if result is None:  # deleted while the check was running
        if wants_json:
            return JsonResponse({"deleted": True})
        messages.error(request, "That endpoint was deleted while it was being checked.")
        return redirect("endpoint_list")
    if wants_json:
        return JsonResponse({"passed": result.passed, "reason": result.failure_reason})
    if result.passed:
        messages.success(
            request,
            f"{result.endpoint.name}: Pass (status {result.status_code}, {result.response_ms} ms)",
        )
    else:
        messages.error(request, f"{result.endpoint.name}: Fail. {result.failure_reason}")
    return redirect("endpoint_history", pk=pk)


@private
def endpoint_history(request, pk):
    endpoint = own_endpoint(request, pk)
    results = endpoint.results.all()[:100]
    context = {"endpoint": endpoint, "results": results, "chart": build_chart(results)}
    return render(request, "monitor/history.html", context)
