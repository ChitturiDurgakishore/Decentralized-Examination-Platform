from .models import AuditLog

def log_action(request, action, exam=None):
    ip = request.META.get("REMOTE_ADDR")
    AuditLog.objects.create(
        user=request.user,
        action=action,
        exam=exam,
        ip_address=ip
    )
