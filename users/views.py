import json
from http import HTTPStatus
from urllib.parse import urlencode

from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from core.constants import (
    SKILL_SUGGESTION_LIMIT,
    ITEMS_PER_PAGE,
)
from .forms import LoginForm, ProfileForm, RegisterForm
from .models import User, Skill
from .serializers import AddSkillSerializer, SkillSerializer
from .service import paginate_queryset


# HTML

class UserListView(ListView):
    template_name = "users/participants.html"
    context_object_name = "participants"

    def get_queryset(self):
        queryset = User.objects.order_by("id").prefetch_related("skills")
        self.selected_skill = self.request.GET.get("skill", "").strip()
        if self.selected_skill:
            queryset = queryset.filter(skills__name=self.selected_skill)
        return queryset

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_obj"] = paginate_queryset(
            self.object_list, self.request.GET.get("page"), ITEMS_PER_PAGE
        )
        ctx["all_skills"] = Skill.objects.values_list("name", flat=True)
        ctx["active_skill"] = self.selected_skill
        ctx["query_prefix"] = (
            urlencode({"skill": self.selected_skill}) + "&"
            if self.selected_skill
            else ""
        )
        return ctx


class UserDetailView(DetailView):
    template_name = "users/user-details.html"
    context_object_name = "user"
    pk_url_kwarg = "user_id"

    def get_queryset(self):
        return User.objects.prefetch_related(
            "skills",
            "owned_projects__participants",
            "participated_projects",
        )


class RegisterView(CreateView):
    form_class = RegisterForm
    template_name = "users/register.html"

    def form_valid(self, form):
        account = form.save()
        login(self.request, account)
        return redirect("projects:list")


class UserLoginView(LoginView):
    template_name = "users/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy("projects:list")


class UserLogoutView(LogoutView):
    next_page = reverse_lazy("projects:list")

    http_method_names = ["get", "post", "options"]

    def get(self, request, *args, **kwargs):
        return self.post(request, *args, **kwargs)


class EditProfileView(LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = "users/edit_profile.html"

    def get_object(self, queryset=None):
        return self.request.user

    def get_success_url(self):
        return reverse_lazy(
            "users:detail", kwargs={"user_id": self.request.user.pk}
        )


class ChangePasswordView(LoginRequiredMixin, PasswordChangeView):
    template_name = "users/change_password.html"

    def get_success_url(self):
        return reverse_lazy(
            "users:detail", kwargs={"user_id": self.request.user.pk}
        )


# JSON API

class SkillSearchView(View):
    def get(self, request):
        prefix = request.GET.get("q", "").strip()
        matches = (
            Skill.objects.filter(name__istartswith=prefix)
            .order_by("name")[:SKILL_SUGGESTION_LIMIT]
        )
        return JsonResponse(
            list(SkillSerializer(matches, many=True).data), safe=False
        )


class AddSkillView(LoginRequiredMixin, View):
    def post(self, request, user_id):
        if request.user.pk != user_id:
            return JsonResponse(
                {"error": "Нет доступа"}, status=HTTPStatus.FORBIDDEN
            )
        try:
            payload = json.loads(request.body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse(
                {"error": "Некорректный запрос"},
                status=HTTPStatus.BAD_REQUEST,
            )
        if not isinstance(payload, dict):
            return JsonResponse(
                {"error": "Некорректный запрос"},
                status=HTTPStatus.BAD_REQUEST,
            )

        serializer = AddSkillSerializer(data=payload)
        if not serializer.is_valid():
            if "skill_id" in serializer.errors:
                return JsonResponse(
                    {"error": "Навык не найден"},
                    status=HTTPStatus.NOT_FOUND,
                )
            return JsonResponse(
                {"error": "Некорректное название"},
                status=HTTPStatus.BAD_REQUEST,
            )

        skill_id = serializer.validated_data.get("skill_id")
        if skill_id is not None:
            try:
                skill = Skill.objects.get(pk=skill_id)
            except Skill.DoesNotExist:
                return JsonResponse(
                    {"error": "Навык не найден"},
                    status=HTTPStatus.NOT_FOUND,
                )
            created = False
        else:
            skill, created = Skill.objects.get_or_create(
                name=serializer.validated_data["name"]
            )

        already_assigned = request.user.skills.filter(pk=skill.pk).exists()
        if not already_assigned:
            request.user.skills.add(skill)

        return JsonResponse(
            {
                "skill_id": skill.pk,
                "created": created,
                "added": not already_assigned,
                "id": skill.pk,
                "name": skill.name,
            }
        )


class RemoveSkillView(LoginRequiredMixin, View):
    def post(self, request, user_id, skill_id):
        if request.user.pk != user_id:
            return JsonResponse(
                {"error": "Нет доступа"}, status=HTTPStatus.FORBIDDEN
            )
        skill = request.user.skills.filter(pk=skill_id).first()
        if skill is None:
            return JsonResponse(
                {"error": "Навык не найден"},
                status=HTTPStatus.NOT_FOUND,
            )
        request.user.skills.remove(skill)
        return JsonResponse({"status": "ok"})