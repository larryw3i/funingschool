from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect


class CanteenManagerRequiredMixin(LoginRequiredMixin):

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        if not hasattr(request.user, "canteen_manager_profile"):
            return redirect("education:edit_canteen_manager_profile")

        return super().dispatch(request, *args, **kwargs)


# The end.
