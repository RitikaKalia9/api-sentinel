"""Works out where to draw each bar of the response time chart."""
from django.utils import timezone

WIDTH = 800
HEIGHT = 200
TOP_SPACE = 20  # room for the cross above a failed run
MIN_SLOTS = 20  # so that a few runs do not become very wide bars


def build_chart(results):
    """results: newest first. Returns data for the SVG, or None."""
    runs = list(reversed(results))  # draw the oldest on the left
    if not runs:
        return None
    times = [run.response_ms for run in runs if run.response_ms is not None]
    highest = max(times, default=0)
    slot = WIDTH / max(len(runs), MIN_SLOTS)

    bars = []
    for number, run in enumerate(runs):
        height = 0  # no response: only the cross is drawn
        if run.response_ms is not None:
            height = max(2, round(run.response_ms / max(highest, 1) * (HEIGHT - TOP_SPACE)))
        when = timezone.localtime(run.checked_at).strftime("%d %b %H:%M:%S")
        took = "no response" if run.response_ms is None else f"{run.response_ms} ms"
        result = "Pass" if run.passed else "Fail: " + run.failure_reason
        bars.append({
            "x": round(number * slot + slot * 0.1, 1),
            "middle": round(number * slot + slot / 2, 1),
            "width": round(slot * 0.8, 1),
            "y": HEIGHT - height,
            "height": height,
            "cross_y": HEIGHT - height - 4,
            "passed": run.passed,
            "label": f"{when}, {took}, {result}",
        })
    return {"bars": bars, "width": WIDTH, "height": HEIGHT, "highest": highest if times else None}
