from django.conf import settings
from django.contrib.auth.mixins import UserPassesTestMixin
from django.utils.http import url_has_allowed_host_and_scheme


class CEORequiredMixin(UserPassesTestMixin):
    """Only users with the CEO role may open the view (others get HTTP 403)."""

    permission_denied_message = "Only users with the CEO role can do this."

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and user.is_ceo


class PaginatedListMixin:
    """List page with an optional GET filter form and a selectable page size.

    The page size comes from ``?page_size=`` and must be one of
    settings.VACATION_PAGE_SIZES (10, 25 or 50); anything else falls back to
    the first value. An out-of-range ``?page=`` shows the nearest valid page.
    """

    filter_form_class = None
    page_size_param = "page_size"

    def get_page_sizes(self):
        return tuple(settings.VACATION_PAGE_SIZES)

    def get_paginate_by(self, queryset):
        sizes = self.get_page_sizes()
        try:
            size = int(self.request.GET.get(self.page_size_param, sizes[0]))
        except (TypeError, ValueError):
            return sizes[0]
        return size if size in sizes else sizes[0]

    def paginate_queryset(self, queryset, page_size):
        paginator = self.get_paginator(
            queryset,
            page_size,
            orphans=self.get_paginate_orphans(),
            allow_empty_first_page=self.get_allow_empty(),
        )
        page = paginator.get_page(self.request.GET.get(self.page_kwarg))
        return paginator, page, page.object_list, page.has_other_pages()

    def get_filter_data(self):
        return self.request.GET or None

    def get_filter_form(self):
        if self.filter_form_class is None:
            return None
        if not hasattr(self, "_filter_form"):
            self._filter_form = self.filter_form_class(self.get_filter_data())
        return self._filter_form

    def get_queryset(self):
        queryset = super().get_queryset()
        form = self.get_filter_form()
        if form is not None and form.is_bound and form.is_valid():
            queryset = self.filter_queryset(queryset, form.cleaned_data)
        return queryset

    def filter_queryset(self, queryset, data):
        return queryset

    def is_filtered(self):
        """True when the visitor narrowed the list (status tabs do not count)."""
        form = self.get_filter_form()
        if form is None or not form.is_bound or not form.is_valid():
            return False
        return any(
            value not in (None, "") for name, value in form.cleaned_data.items() if name != "status"
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        page = context.get("page_obj")
        context.update(
            filter_form=self.get_filter_form(),
            is_filtered=self.is_filtered(),
            page_sizes=self.get_page_sizes(),
            page_size=self.get_paginate_by(None),
            page_range=(
                page.paginator.get_elided_page_range(page.number, on_each_side=2, on_ends=1)
                if page is not None
                else []
            ),
        )
        return context


class FormPageMixin:
    """Context for the shared templates/form_page.html."""

    page_title = ""
    page_intro = ""
    submit_label = "Save"
    cancel_url = None

    def get_page_title(self):
        return self.page_title

    def get_cancel_url(self):
        return self.cancel_url

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.setdefault("page_title", self.get_page_title())
        context.setdefault("page_intro", self.page_intro)
        context.setdefault("submit_label", self.submit_label)
        context.setdefault("cancel_url", self.get_cancel_url())
        return context


class DeletePageMixin:
    """Context for the shared templates/confirm_delete.html."""

    template_name = "confirm_delete.html"
    object_label = "item"

    def get_cancel_url(self):
        return self.object.get_absolute_url()

    def get_delete_warnings(self):
        return []

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(
            object_label=self.object_label,
            cancel_url=self.get_cancel_url(),
            delete_warnings=self.get_delete_warnings(),
        )
        return context


def url_with_query(request, **changes):
    """The current URL with some query parameters set (or removed with None)."""
    params = request.GET.copy()
    for key, value in changes.items():
        if value is None:
            params.pop(key, None)
        else:
            params[key] = value
    query = params.urlencode()
    return f"{request.path}?{query}" if query else request.path


def safe_next_url(request, fallback):
    """Return ?next= / POST next if it points to this site, else ``fallback``."""
    candidate = request.POST.get("next") or request.GET.get("next")
    if candidate and url_has_allowed_host_and_scheme(
        candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return candidate
    return fallback
