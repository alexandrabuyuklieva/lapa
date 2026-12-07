from rest_framework import permissions


class IsOwnerOrModeratorOrReadOnly(permissions.BasePermission):
    message = "You can only change your own content."

    def has_object_permission(self, request, view, obj) -> bool:
        if request.method in permissions.SAFE_METHODS:
            return True
        if request.method == "DELETE":
            return obj.can_be_deleted_by(request.user)
        return obj.can_be_edited_by(request.user)


class CanVerifyReports(permissions.BasePermission):
    message = "Only shelter staff and moderators can verify reports."

    def has_permission(self, request, view) -> bool:
        return request.user.is_authenticated and request.user.has_perm("reports.verify_petreport")
