import re
from decimal import Decimal, InvalidOperation
from datetime import date
from .automation_engine import execute_automations
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.core.exceptions import PermissionDenied
import json

from django.db.models import Q
from django.db.models import Max
from .models import (
    SmartModule,
    SmartTable,
    SmartField,
    SmartRecord,
    SmartAutomation,
    SmartAutomationLog,
    SmartDashboard,
    SmartDashboardWidget,
    SmartDashboardLayout,
    SmartReport,
    SmartReportLog,
    SmartModuleMember,
    SmartWorkspaceSettings,
)
# =====================================================
# SmartOps Permissions Helpers
# =====================================================

def get_module_membership(user, module):
    """
    جلب عضوية المستخدم النشطة داخل الوحدة.
    مالك الوحدة لا يحتاج إلى عضوية منفصلة.
    """

    if module.owner_id == user.id:
        return None

    return SmartModuleMember.objects.filter(
        module=module,
        user=user,
        is_active=True,
    ).first()


def has_module_permission(user, module, permission):
    """
    التحقق من صلاحية المستخدم داخل الوحدة.
    """

    if module.owner_id == user.id:
        return True

    membership = get_module_membership(user, module)

    if not membership:
        return False

    return bool(getattr(membership, permission, False))
# =====================================================
# SmartOps Users Management
# =====================================================

@login_required
def users_list(request):
    modules = SmartModule.objects.filter(
        owner=request.user
    ).prefetch_related("members", "members__user")

    memberships = SmartModuleMember.objects.filter(
        module__owner=request.user
    ).select_related(
        "user",
        "module",
    ).order_by("-created_at")

    context = {
        "modules": modules,
        "memberships": memberships,
        "modules_count": modules.count(),
        "members_count": memberships.count(),
        "active_members_count": memberships.filter(
            is_active=True
        ).count(),
        "inactive_members_count": memberships.filter(
            is_active=False
        ).count(),
        "all_modules": modules,
    }

    return render(
        request,
        "smartops/users/list.html",
        context,
    )
# =====================================================
# SmartOps Members CRUD
# =====================================================

from django.contrib.auth import get_user_model
from django.contrib import messages
from django.views.decorators.http import require_POST

User = get_user_model()


@login_required
def member_add(request, module_id):
    module = get_object_or_404(
        SmartModule,
        id=module_id,
        owner=request.user,
    )

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        role = request.POST.get("role", "viewer")

        user = User.objects.filter(username=username).first()

        if not user:
            messages.error(request, "المستخدم غير موجود.")
            return redirect("smartops:users")

        if user == request.user:
            messages.error(request, "أنت مالك الوحدة بالفعل.")
            return redirect("smartops:users")

        if role not in dict(SmartModuleMember.ROLE_CHOICES):
            messages.error(request, "الدور المحدد غير صالح.")
            return redirect("smartops:users")

        member, created = SmartModuleMember.objects.get_or_create(
            module=module,
            user=user,
            defaults={"role": role},
        )

        if not created:
            member.role = role
            member.is_active = True
            member.save()

        messages.success(request, "تمت إضافة العضو بنجاح.")

    return redirect("smartops:users")


@login_required
def member_edit(request, member_id):
    member = get_object_or_404(
        SmartModuleMember.objects.select_related("module"),
        id=member_id,
        module__owner=request.user,
    )

    if request.method == "POST":
        role = request.POST.get("role", "viewer")

        if role not in dict(SmartModuleMember.ROLE_CHOICES):
            messages.error(request, "الدور المحدد غير صالح.")
            return redirect("smartops:users")

        member.role = role

        if role == "custom":
            permissions = [
                "can_view",
                "can_create",
                "can_edit",
                "can_delete",
                "can_manage_tables",
                "can_manage_automations",
            ]

            for permission in permissions:
                setattr(
                    member,
                    permission,
                    request.POST.get(permission) == "on",
                )

        member.save()

        messages.success(request, "تم تحديث صلاحيات العضو.")

    return redirect("smartops:users")


@login_required
@require_POST
def member_toggle(request, member_id):
    member = get_object_or_404(
        SmartModuleMember,
        id=member_id,
        module__owner=request.user,
    )

    member.is_active = not member.is_active
    member.save(update_fields=["is_active", "updated_at"])

    messages.success(request, "تم تحديث حالة العضوية.")
    return redirect("smartops:users")


@login_required
@require_POST
def member_delete(request, member_id):
    member = get_object_or_404(
        SmartModuleMember,
        id=member_id,
        module__owner=request.user,
    )

    member.delete()

    messages.success(request, "تم حذف العضو من الوحدة.")
    return redirect("smartops:users")
# =====================================================
# أدوات مساعدة لمحرر الحقول
# =====================================================

def validate_field_data(request):
    name = request.POST.get("name", "").strip()
    key = request.POST.get("key", "").strip().lower()
    field_type = request.POST.get("field_type", "text").strip()
    default_value = request.POST.get("default_value", "").strip()
    is_required = request.POST.get("is_required") == "on"
    choices_text = request.POST.get("choices", "")

    allowed_types = dict(SmartField.FIELD_TYPES)
    errors = []

    if not name:
        errors.append("اكتب اسم الحقل.")
    elif len(name) > 100:
        errors.append("اسم الحقل طويل جداً.")

    if not key:
        errors.append("اكتب المعرّف البرمجي للحقل.")
    elif len(key) > 100 or not re.fullmatch(r"[a-z][a-z0-9_]*", key):
        errors.append(
            "المعرّف البرمجي يجب أن يبدأ بحرف إنجليزي صغير "
            "ويحتوي على حروف وأرقام وشرطة سفلية فقط."
        )

    if field_type not in allowed_types:
        errors.append("نوع الحقل غير صحيح.")

    if len(default_value) > 500:
        errors.append("القيمة الافتراضية طويلة جداً.")

    choices = []

    if field_type == "choice":
        choices = [
            item.strip()
            for item in choices_text.splitlines()
            if item.strip()
        ]

        if not choices:
            errors.append("أضف اختياراً واحداً على الأقل.")
        elif len(choices) > 100:
            errors.append("لا يمكن إضافة أكثر من 100 اختيار.")
        elif len(choices) != len(set(choices)):
            errors.append("لا يمكن تكرار الاختيارات.")
        elif any(len(item) > 150 for item in choices):
            errors.append("كل اختيار يجب ألا يتجاوز 150 حرفاً.")

        if default_value and default_value not in choices:
            errors.append(
                "القيمة الافتراضية يجب أن تكون ضمن الاختيارات."
            )

    return {
        "name": name,
        "key": key,
        "field_type": field_type,
        "default_value": default_value,
        "is_required": is_required,
        "choices": choices,
        "errors": errors,
    }


def get_owned_table(request, module_id, table_id):
    module = get_object_or_404(
        SmartModule,
        id=module_id,
        owner=request.user,
    )

    table = get_object_or_404(
        SmartTable,
        id=table_id,
        module=module,
    )

    return module, table


# =====================================================
# أدوات مساعدة لسجلات البيانات
# =====================================================

def validate_record_data(request, fields):
    data = {}
    errors = []

    for field in fields:
        raw_value = request.POST.get(field.key, "").strip()

        if not raw_value:
            if field.is_required:
                errors.append(f"الحقل «{field.name}» مطلوب.")
                continue

            if field.default_value:
                raw_value = field.default_value
            else:
                data[field.key] = None
                continue

        try:
            if field.field_type in ("text", "long_text", "email"):
                if len(raw_value) > 5000:
                    errors.append(
                        f"قيمة الحقل «{field.name}» طويلة جداً."
                    )
                    continue

                if field.field_type == "email":
                    if not re.fullmatch(
                        r"[^@\s]+@[^@\s]+\.[^@\s]+",
                        raw_value,
                    ):
                        errors.append(
                            f"أدخل بريداً إلكترونياً صحيحاً في «{field.name}»."
                        )
                        continue

                data[field.key] = raw_value

            elif field.field_type == "integer":
                value = int(raw_value)

                if len(raw_value) > 30:
                    raise ValueError

                data[field.key] = value

            elif field.field_type == "decimal":
                if len(raw_value) > 50:
                    raise ValueError

                value = Decimal(raw_value)

                if not value.is_finite():
                    raise ValueError

                data[field.key] = str(value)

            elif field.field_type == "date":
                data[field.key] = date.fromisoformat(raw_value).isoformat()

            elif field.field_type == "boolean":
                if raw_value not in ("true", "false", "1", "0"):
                    raise ValueError

                data[field.key] = raw_value in ("true", "1")

            elif field.field_type == "choice":
                if raw_value not in field.choices:
                    errors.append(
                        f"القيمة المختارة في «{field.name}» غير صحيحة."
                    )
                    continue

                data[field.key] = raw_value

        except (ValueError, InvalidOperation, TypeError):
            errors.append(
                f"القيمة المدخلة في «{field.name}» غير صحيحة."
            )

    return data, errors


def get_record_form_context(table, record=None, form_data=None):
    initial_data = {}

    if record:
        initial_data = record.data or {}

    return {
        "table": table,
        "fields": table.fields.all(),
        "record": record,
        "form_data": form_data,
        "initial_data": initial_data,
        "page_title": "تعديل سجل" if record else "إضافة سجل جديد",
    }


# =====================================================
# Dashboard
# =====================================================
# =====================================================
# Dashboard
# =====================================================

@login_required
def dashboard(request):
    from django.contrib.auth import get_user_model
    from django.db.models import Count

    User = get_user_model()

    modules = SmartModule.objects.filter(
        owner=request.user
    )

    automations = SmartAutomation.objects.filter(
        owner=request.user
    )

    tables = SmartTable.objects.filter(
        module__owner=request.user
    )

    records_count = SmartRecord.objects.filter(
        table__module__owner=request.user
    ).count()

    context = {
        # Modules
        "modules_count": modules.count(),
        "active_modules_count": modules.filter(is_active=True).count(),
        "inactive_modules_count": modules.filter(is_active=False).count(),
        "modules": modules.order_by("-id")[:5],

        # Users
        "users_count": User.objects.filter(
            smartops_modules__owner=request.user
        ).distinct().count() + 1,

        # Automations
        "automations_count": automations.count(),
        "active_automations_count": automations.filter(
            is_active=True
        ).count(),

        # Data
        "tables_count": tables.count(),
        "records_count": records_count,
    }

    return render(
        request,
        "smartops/dashboard.html",
        context,
    )
# =====================================================
# دليل SmartOps Hub
# =====================================================

@login_required
def guide(request):
    return render(
        request,
        "smartops/guide.html",
        {
            "page_title": "دليل استخدام SmartOps Hub",
        },
    )

# =====================================================
# الوحدات
# =====================================================

@login_required
def modules_list(request):
    modules = SmartModule.objects.filter(owner=request.user)

    context = {
        "modules": modules,
        "modules_count": modules.count(),
        "active_modules_count": modules.filter(is_active=True).count(),
        "inactive_modules_count": modules.filter(is_active=False).count(),
    }

    return render(request, "smartops/modules/list.html", context)


@login_required
def module_create(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()
        color = request.POST.get("color", "blue")
        icon = request.POST.get("icon", "grid")

        if not name:
            messages.error(request, "اكتب اسم الوحدة أولاً.")
            return redirect("smartops:module_create")

        if len(name) > 150:
            messages.error(request, "اسم الوحدة طويل جداً.")
            return redirect("smartops:module_create")

        allowed_colors = {
            "blue", "purple", "green",
            "orange", "cyan", "red",
        }

        if color not in allowed_colors:
            color = "blue"

        SmartModule.objects.create(
            owner=request.user,
            name=name,
            description=description,
            color=color,
            icon=icon[:50],
        )

        messages.success(request, "تم إنشاء الوحدة بنجاح.")
        return redirect("smartops:modules")

    return render(request, "smartops/modules/create.html")


@login_required
def module_detail(request, module_id):

    module = get_object_or_404(
        SmartModule,
        id=module_id,
    )

    # التحقق من صلاحية عرض الوحدة
    if not has_module_permission(
        request.user,
        module,
        "can_view",
    ):
        raise PermissionDenied(
            "ليس لديك صلاحية لعرض هذه الوحدة."
        )

    tables = module.tables.all()

    context = {
        "module": module,
        "tables": tables,
        "tables_count": tables.count(),
    }

    return render(
        request,
        "smartops/modules/detail.html",
        context,
    )


@login_required
def module_tables(request, module_id):
    module = get_object_or_404(
        SmartModule,
        id=module_id,
    )

    if not has_module_permission(
        request.user,
        module,
        "can_view",
    ):
        raise PermissionDenied(
            "ليس لديك صلاحية لعرض جداول هذه الوحدة."
        )

    tables = module.tables.prefetch_related(
        "fields",
        "records",
    )

    context = {
        "module": module,
        "tables": tables,
        "tables_count": tables.count(),
        "total_fields": sum(
            table.fields.count() for table in tables
        ),
        "total_records": sum(
            table.records.count() for table in tables
        ),
    }

    return render(
        request,
        "smartops/modules/tables.html",
        context,
    )


@login_required
def table_create(request, module_id):
    module = get_object_or_404(SmartModule, id=module_id)

    if not has_module_permission(request.user, module, "can_manage_tables"):
        raise PermissionDenied("ليس لديك صلاحية إدارة الجداول.")

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()
        icon = request.POST.get("icon", "table").strip()

        if not name:
            messages.error(request, "اكتب اسم الجدول.")
            return redirect("smartops:table_create", module_id=module.id)

        if len(name) > 150:
            messages.error(request, "اسم الجدول طويل جداً.")
            return redirect("smartops:table_create", module_id=module.id)

        try:
            SmartTable.objects.create(
                module=module,
                name=name,
                description=description,
                icon=icon[:50] or "table",
            )
        except IntegrityError:
            messages.error(request, "يوجد جدول بهذا الاسم داخل هذه الوحدة بالفعل.")
            return redirect("smartops:table_create", module_id=module.id)

        messages.success(request, "تم إنشاء الجدول بنجاح.")
        return redirect("smartops:module_tables", module_id=module.id)

    return render(
        request,
        "smartops/modules/table_create.html",
        {"module": module},
    )


# =====================================================
# فتح الجدول
# =====================================================

@login_required
def table_detail(request, module_id, table_id):
    module = get_object_or_404(
        SmartModule,
        id=module_id,
    )

    if not has_module_permission(
        request.user,
        module,
        "can_view",
    ):
        raise PermissionDenied(
            "ليس لديك صلاحية لعرض هذه الوحدة."
        )

    table = get_object_or_404(
        SmartTable,
        id=table_id,
        module=module,
    )

    fields = table.fields.all()
    records = table.records.all()

    context = {
        "module": module,
        "table": table,
        "fields": fields,
        "fields_count": fields.count(),
        "records_count": records.count(),
        "records": records[:20],
    }

    return render(
        request,
        "smartops/modules/table_detail.html",
        context,
    )


# =====================================================
# إضافة حقل
# =====================================================

@login_required
def field_create(request, module_id, table_id):
    module = get_object_or_404(SmartModule, id=module_id)

    if not has_module_permission(request.user, module, "can_manage_tables"):
        raise PermissionDenied("ليس لديك صلاحية إدارة الحقول.")

    table = get_object_or_404(SmartTable, id=table_id, module=module)

    if request.method == "POST":
        data = validate_field_data(request)

        if data["errors"]:
            for error in data["errors"]:
                messages.error(request, error)

            return render(
                request,
                "smartops/modules/field_form.html",
                {
                    "module": module,
                    "table": table,
                    "form_data": request.POST,
                    "field_types": SmartField.FIELD_TYPES,
                    "page_title": "إضافة حقل جديد",
                },
            )

        try:
            SmartField.objects.create(
                table=table,
                name=data["name"],
                key=data["key"],
                field_type=data["field_type"],
                is_required=data["is_required"],
                default_value=data["default_value"],
                choices=data["choices"],
                position=table.fields.count(),
            )
        except IntegrityError:
            messages.error(request, "هذا المعرّف البرمجي مستخدم بالفعل داخل الجدول.")
            return render(
                request,
                "smartops/modules/field_form.html",
                {
                    "module": module,
                    "table": table,
                    "form_data": request.POST,
                    "field_types": SmartField.FIELD_TYPES,
                    "page_title": "إضافة حقل جديد",
                },
            )

        messages.success(request, "تمت إضافة الحقل بنجاح.")
        return redirect("smartops:table_detail", module_id=module.id, table_id=table.id)

    return render(
        request,
        "smartops/modules/field_form.html",
        {
            "module": module,
            "table": table,
            "field_types": SmartField.FIELD_TYPES,
            "page_title": "إضافة حقل جديد",
        },
    )


# =====================================================
# تعديل حقل
# =====================================================

@login_required
def field_edit(request, module_id, table_id, field_id):
    module = get_object_or_404(SmartModule, id=module_id)

    if not has_module_permission(request.user, module, "can_manage_tables"):
        raise PermissionDenied("ليس لديك صلاحية إدارة الحقول.")

    table = get_object_or_404(SmartTable, id=table_id, module=module)
    field = get_object_or_404(SmartField, id=field_id, table=table)

    if request.method == "POST":
        data = validate_field_data(request)

        if data["errors"]:
            for error in data["errors"]:
                messages.error(request, error)

            return render(
                request,
                "smartops/modules/field_form.html",
                {
                    "module": module,
                    "table": table,
                    "field": field,
                    "form_data": request.POST,
                    "field_types": SmartField.FIELD_TYPES,
                    "page_title": "تعديل الحقل",
                },
            )

        try:
            field.name = data["name"]
            field.key = data["key"]
            field.field_type = data["field_type"]
            field.is_required = data["is_required"]
            field.default_value = data["default_value"]
            field.choices = data["choices"]
            field.save()

        except IntegrityError:
            messages.error(request, "هذا المعرّف البرمجي مستخدم بالفعل داخل الجدول.")
            return render(
                request,
                "smartops/modules/field_form.html",
                {
                    "module": module,
                    "table": table,
                    "field": field,
                    "form_data": request.POST,
                    "field_types": SmartField.FIELD_TYPES,
                    "page_title": "تعديل الحقل",
                },
            )

        messages.success(request, "تم تعديل الحقل بنجاح.")
        return redirect("smartops:table_detail", module_id=module.id, table_id=table.id)

    return render(
        request,
        "smartops/modules/field_form.html",
        {
            "module": module,
            "table": table,
            "field": field,
            "field_types": SmartField.FIELD_TYPES,
            "page_title": "تعديل الحقل",
        },
    )


# =====================================================
# حذف حقل
# =====================================================

@login_required
@require_POST
def field_delete(request, module_id, table_id, field_id):
    module = get_object_or_404(SmartModule, id=module_id)

    if not has_module_permission(request.user, module, "can_manage_tables"):
        raise PermissionDenied("ليس لديك صلاحية إدارة الحقول.")

    table = get_object_or_404(SmartTable, id=table_id, module=module)
    field = get_object_or_404(SmartField, id=field_id, table=table)

    field.delete()

    messages.success(request, "تم حذف الحقل بنجاح.")

    return redirect(
        "smartops:table_detail",
        module_id=module.id,
        table_id=table.id,
    )

# =====================================================
# إضافة سجل
# =====================================================

@login_required
def record_create(request, module_id, table_id):
    module = get_object_or_404(
        SmartModule,
        id=module_id,
    )

    if not has_module_permission(request.user, module, "can_create"):
        raise PermissionDenied("ليس لديك صلاحية إضافة السجلات.")

    table = get_object_or_404(
        SmartTable,
        id=table_id,
        module=module,
    )

    fields = list(table.fields.all())

    if request.method == "POST":
        data, errors = validate_record_data(request, fields)

        if errors:
            for error in errors:
                messages.error(request, error)

            return render(
                request,
                "smartops/modules/record_form.html",
                {
                    "module": module,
                    **get_record_form_context(
                        table,
                        form_data=request.POST,
                    ),
                },
            )

        record = SmartRecord.objects.create(
            table=table,
            data=data,
        )

        execute_automations(
            table=table,
            trigger="record_created",
            record_id=record.pk,
        )

        messages.success(request, "تمت إضافة السجل بنجاح.")

        return redirect(
            "smartops:table_detail",
            module_id=module.id,
            table_id=table.id,
        )

    return render(
        request,
        "smartops/modules/record_form.html",
        {
            "module": module,
            **get_record_form_context(table),
        },
    )


# =====================================================
# تعديل سجل
# =====================================================

@login_required
def record_edit(request, module_id, table_id, record_id):
    module = get_object_or_404(
        SmartModule,
        id=module_id,
    )

    if not has_module_permission(request.user, module, "can_edit"):
        raise PermissionDenied("ليس لديك صلاحية تعديل السجلات.")

    table = get_object_or_404(
        SmartTable,
        id=table_id,
        module=module,
    )

    record = get_object_or_404(
        SmartRecord,
        id=record_id,
        table=table,
    )

    fields = list(table.fields.all())

    if request.method == "POST":
        data, errors = validate_record_data(request, fields)

        if errors:
            for error in errors:
                messages.error(request, error)

            return render(
                request,
                "smartops/modules/record_form.html",
                {
                    "module": module,
                    **get_record_form_context(
                        table,
                        record=record,
                        form_data=request.POST,
                    ),
                },
            )

        record.data = data
        record.save(update_fields=["data", "updated_at"])

        execute_automations(
            table=table,
            trigger="record_updated",
            record_id=record.pk,
        )

        messages.success(request, "تم تعديل السجل بنجاح.")

        return redirect(
            "smartops:table_detail",
            module_id=module.id,
            table_id=table.id,
        )

    return render(
        request,
        "smartops/modules/record_form.html",
        {
            "module": module,
            **get_record_form_context(
                table,
                record=record,
            ),
        },
    )


# =====================================================
# حذف سجل
# =====================================================

@login_required
@require_POST
def record_delete(request, module_id, table_id, record_id):
    module = get_object_or_404(
        SmartModule,
        id=module_id,
    )

    if not has_module_permission(request.user, module, "can_delete"):
        raise PermissionDenied("ليس لديك صلاحية حذف السجلات.")

    table = get_object_or_404(
        SmartTable,
        id=table_id,
        module=module,
    )

    record = get_object_or_404(
        SmartRecord,
        id=record_id,
        table=table,
    )

    saved_record_id = record.pk
    record.delete()

    execute_automations(
        table=table,
        trigger="record_deleted",
        record_id=saved_record_id,
    )

    messages.success(request, "تم حذف السجل بنجاح.")

    return redirect(
        "smartops:table_detail",
        module_id=module.id,
        table_id=table.id,
    )
# =====================================================
# إجراءات الوحدات
# =====================================================

@login_required
@require_POST
def module_delete(request, module_id):
    module = get_object_or_404(
        SmartModule,
        id=module_id,
        owner=request.user,
    )

    module.delete()

    messages.success(request, "تم حذف الوحدة بنجاح.")

    return redirect("smartops:modules")


@login_required
@require_POST
def module_toggle(request, module_id):
    module = get_object_or_404(
        SmartModule,
        id=module_id,
        owner=request.user,
    )

    module.is_active = not module.is_active
    module.save(update_fields=["is_active", "updated_at"])

    messages.success(request, "تم تحديث حالة الوحدة.")

    return redirect("smartops:modules")
# =====================================================
# صفحات SmartOps الإضافية
# =====================================================

@login_required
def guide(request):
    return render(
        request,
        "smartops/guide.html",
        {
            "page_title": "دليل استخدام SmartOps",
        },
    )


@login_required
def coming_soon(request, section):
    sections = {
        "automation": {
            "title": "العمليات التلقائية",
            "description": "أنشئ قواعد تنفذ إجراءات تلقائية عند حدوث أحداث معينة داخل نظامك.",
            "icon": "workflow",
        },
        "reports": {
            "title": "التقارير والتحليلات",
            "description": "تابع بيانات نظامك وأنشئ تقارير تساعدك على فهم أداء أعمالك.",
            "icon": "chart-no-axes-combined",
        },
        "users": {
            "title": "المستخدمون والصلاحيات",
            "description": "أدر المستخدمين وحدد ما يمكن لكل مستخدم رؤيته وتنفيذه داخل النظام.",
            "icon": "users",
        },
        "settings": {
            "title": "إعدادات النظام",
            "description": "خصص إعدادات مساحة العمل وطريقة تشغيل نظامك.",
            "icon": "settings",
        },
        "plans": {
            "title": "باقات SmartOps",
            "description": "تعرف على إمكانيات الباقات والخصائص المتاحة لكل منها.",
            "icon": "layers",
        },
    }

    page = sections.get(section)

    if not page:
        from django.http import Http404
        raise Http404("الصفحة غير موجودة")

    return render(
        request,
        "smartops/coming_soon.html",
        {
            "page_title": page["title"],
            "page_description": page["description"],
            "page_icon": page["icon"],
        },
    )
# =====================================================
# SmartOps Automations
# =====================================================

@login_required
def automation_list(request):
    automations = SmartAutomation.objects.filter(
        owner=request.user
    ).select_related("module", "table")

    context = {
        "automations": automations,
        "automations_count": automations.count(),
        "active_count": automations.filter(is_active=True).count(),
        "inactive_count": automations.filter(is_active=False).count(),
        "page_title": "العمليات التلقائية",
    }

    return render(
        request,
        "smartops/automation/list.html",
        context,
    )


@login_required
def automation_create(request):
    modules = SmartModule.objects.filter(owner=request.user)

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()
        module_id = request.POST.get("module")
        table_id = request.POST.get("table")
        trigger = request.POST.get("trigger")
        action = request.POST.get("action")

        errors = []

        if not name:
            errors.append("اكتب اسم قاعدة الأتمتة.")
        elif len(name) > 150:
            errors.append("اسم القاعدة طويل جداً.")

        module = modules.filter(id=module_id).first()
        if not module:
            errors.append("اختر وحدة صحيحة.")

        table = None
        if module:
            table = module.tables.filter(id=table_id).first()

        if not table:
            errors.append("اختر جدولاً تابعاً للوحدة المحددة.")

        if trigger not in dict(SmartAutomation.TRIGGER_CHOICES):
            errors.append("حدث التشغيل غير صحيح.")

        if action not in dict(SmartAutomation.ACTION_CHOICES):
            errors.append("الإجراء المحدد غير صحيح.")

        if errors:
            for error in errors:
                messages.error(request, error)

            return render(
                request,
                "smartops/automation/form.html",
                {
                    "modules": modules,
                    "selected_module": module_id,
                    "selected_table": table_id,
                    "form_data": request.POST,
                    "trigger_choices": SmartAutomation.TRIGGER_CHOICES,
                    "action_choices": SmartAutomation.ACTION_CHOICES,
                    "page_title": "إنشاء عملية تلقائية",
                },
            )

        SmartAutomation.objects.create(
            owner=request.user,
            module=module,
            table=table,
            name=name,
            description=description,
            trigger=trigger,
            action=action,
        )

        messages.success(request, "تم إنشاء قاعدة الأتمتة بنجاح.")

        return redirect("smartops:automation")

    return render(
        request,
        "smartops/automation/form.html",
        {
            "modules": modules,
            "trigger_choices": SmartAutomation.TRIGGER_CHOICES,
            "action_choices": SmartAutomation.ACTION_CHOICES,
            "page_title": "إنشاء عملية تلقائية",
        },
    )


@login_required
def automation_edit(request, automation_id):
    automation = get_object_or_404(
        SmartAutomation,
        id=automation_id,
        owner=request.user,
    )

    modules = SmartModule.objects.filter(owner=request.user)

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()
        module_id = request.POST.get("module")
        table_id = request.POST.get("table")
        trigger = request.POST.get("trigger")
        action = request.POST.get("action")

        errors = []

        if not name:
            errors.append("اكتب اسم قاعدة الأتمتة.")
        elif len(name) > 150:
            errors.append("اسم القاعدة طويل جداً.")

        module = modules.filter(id=module_id).first()

        if not module:
            errors.append("اختر وحدة صحيحة.")

        table = None
        if module:
            table = module.tables.filter(id=table_id).first()

        if not table:
            errors.append("اختر جدولاً تابعاً للوحدة المحددة.")

        if trigger not in dict(SmartAutomation.TRIGGER_CHOICES):
            errors.append("حدث التشغيل غير صحيح.")

        if action not in dict(SmartAutomation.ACTION_CHOICES):
            errors.append("الإجراء المحدد غير صحيح.")

        if errors:
            for error in errors:
                messages.error(request, error)

            return render(
                request,
                "smartops/automation/form.html",
                {
                    "automation": automation,
                    "modules": modules,
                    "selected_module": module_id,
                    "selected_table": table_id,
                    "form_data": request.POST,
                    "trigger_choices": SmartAutomation.TRIGGER_CHOICES,
                    "action_choices": SmartAutomation.ACTION_CHOICES,
                    "page_title": "تعديل عملية تلقائية",
                },
            )

        automation.name = name
        automation.description = description
        automation.module = module
        automation.table = table
        automation.trigger = trigger
        automation.action = action

        automation.save()

        messages.success(request, "تم تعديل قاعدة الأتمتة بنجاح.")

        return redirect("smartops:automation")

    return render(
        request,
        "smartops/automation/form.html",
        {
            "automation": automation,
            "modules": modules,
            "selected_module": automation.module_id,
            "selected_table": automation.table_id,
            "trigger_choices": SmartAutomation.TRIGGER_CHOICES,
            "action_choices": SmartAutomation.ACTION_CHOICES,
            "page_title": "تعديل عملية تلقائية",
        },
    )


@login_required
@require_POST
def automation_toggle(request, automation_id):
    automation = get_object_or_404(
        SmartAutomation,
        id=automation_id,
        owner=request.user,
    )

    automation.is_active = not automation.is_active
    automation.save(update_fields=["is_active", "updated_at"])

    messages.success(
        request,
        "تم تحديث حالة قاعدة الأتمتة.",
    )

    return redirect("smartops:automation")


@login_required
@require_POST
def automation_delete(request, automation_id):
    automation = get_object_or_404(
        SmartAutomation,
        id=automation_id,
        owner=request.user,
    )

    automation.delete()

    messages.success(request, "تم حذف قاعدة الأتمتة.")

    return redirect("smartops:automation")


@login_required
def automation_logs(request, automation_id):
    automation = get_object_or_404(
        SmartAutomation,
        id=automation_id,
        owner=request.user,
    )

    logs = automation.logs.all()

    context = {
        "automation": automation,
        "logs": logs,
        "logs_count": logs.count(),
        "page_title": "سجل تنفيذ الأتمتة",
    }

    return render(
        request,
        "smartops/automation/logs.html",
        context,
    )
# =====================================================
# SmartOps Dashboard Builder
# =====================================================

@login_required
def dashboard_builder(request):
    dashboards = SmartDashboard.objects.filter(
        owner=request.user
    ).prefetch_related("widgets")

    dashboards_count = dashboards.count()
    active_dashboards_count = dashboards.filter(is_active=True).count()

    context = {
        "dashboards": dashboards,
        "dashboards_count": dashboards_count,
        "active_dashboards_count": active_dashboards_count,
        "inactive_dashboards_count": dashboards_count - active_dashboards_count,
    }

    return render(
        request,
        "smartops/dashboards/list.html",
        context
    )


@login_required
def dashboard_create(request):
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()
        icon = request.POST.get("icon", "layout-dashboard").strip()

        if not name:
            messages.error(request, "يرجى إدخال اسم لوحة التحكم.")
            return redirect("smartops:dashboard_builder")

        if len(name) > 150:
            messages.error(request, "اسم لوحة التحكم طويل جدًا.")
            return redirect("smartops:dashboard_builder")

        dashboard = SmartDashboard.objects.create(
            owner=request.user,
            name=name,
            description=description,
            icon=icon or "layout-dashboard",
        )

        SmartDashboardLayout.objects.create(
            dashboard=dashboard
        )

        messages.success(
            request,
            "تم إنشاء لوحة التحكم بنجاح.",
        )

        return redirect(
            "smartops:dashboard_detail",
            dashboard_id=dashboard.id,
        )

    return render(
        request,
        "smartops/dashboards/form.html",
        {"page_title": "إنشاء لوحة تحكم"},
    )




# =====================================================
# SmartOps Custom Dashboard
# =====================================================

@login_required
def dashboard_detail(request, dashboard_id):
    dashboard = get_object_or_404(
        SmartDashboard.objects.prefetch_related(
            "widgets__table__fields",
            "widgets__field",
        ),
        id=dashboard_id,
        owner=request.user,
    )

    tables = SmartTable.objects.filter(
        module__owner=request.user,
        module__is_active=True,
        is_active=True,
    ).select_related(
        "module"
    ).prefetch_related("fields")

    widgets = list(
        dashboard.widgets.filter(is_active=True).select_related(
            "table",
            "field",
        ).order_by("position", "id")
    )

    chart_types = {"bar_chart", "line_chart", "pie_chart"}

    for widget in widgets:
        records = list(
            widget.table.records.all().order_by("-created_at")[:5000]
        )

        # -----------------------------------------
        # 1. حساب قيمة الإحصائية
        # -----------------------------------------

        numeric_values = []

        if widget.field:
            for record in records:
                raw_value = record.data.get(widget.field.key)

                if raw_value in (None, ""):
                    continue

                try:
                    numeric_values.append(Decimal(str(raw_value)))
                except (InvalidOperation, TypeError, ValueError):
                    continue

        if widget.aggregation == "count":
            widget.display_value = len(records)

        elif not widget.field:
            widget.display_value = "اختر حقل الحساب"

        elif not numeric_values:
            widget.display_value = "لا توجد بيانات رقمية"

        elif widget.aggregation == "sum":
            widget.display_value = sum(numeric_values)

        elif widget.aggregation == "average":
            widget.display_value = round(
                sum(numeric_values) / len(numeric_values), 2
            )

        elif widget.aggregation == "maximum":
            widget.display_value = max(numeric_values)

        elif widget.aggregation == "minimum":
            widget.display_value = min(numeric_values)

        else:
            widget.display_value = "—"

        # -----------------------------------------
        # 2. تجهيز بيانات الجدول
        # -----------------------------------------

        widget.table_headers = []
        widget.table_rows = []

        if widget.widget_type == "table":
            fields = list(widget.table.fields.all())

            widget.table_headers = [
                {
                    "id": field.id,
                    "name": field.name,
                    "key": field.key,
                }
                for field in fields
            ]

            for record in records[:20]:
                row = []

                for field in fields:
                    value = record.data.get(field.key, "")
                    if isinstance(value, (dict, list)):
                        value = json.dumps(value, ensure_ascii=False)

                    row.append({
                        "value": value if value is not None else "",
                    })

                widget.table_rows.append(row)

            widget.table_total_records = widget.table.records.count()

        # -----------------------------------------
        # 3. تجهيز بيانات الرسوم البيانية
        # -----------------------------------------

        widget.chart_data = None

        if widget.widget_type not in chart_types:
            continue

        settings = widget.settings if isinstance(widget.settings, dict) else {}
        group_by_id = settings.get("group_by")

        group_field = None

        if group_by_id:
            group_field = SmartField.objects.filter(
                id=group_by_id,
                table=widget.table,
            ).first()

        if not group_field:
            widget.chart_error = "لم يتم تحديد حقل التصنيف لهذا الرسم."
            continue

        grouped_values = {}

        for record in records:
            raw_label = record.data.get(group_field.key)

            if raw_label in (None, ""):
                label = "غير محدد"
            elif isinstance(raw_label, (dict, list)):
                label = json.dumps(raw_label, ensure_ascii=False)
            else:
                label = str(raw_label).strip()

            if label not in grouped_values:
                grouped_values[label] = []

            if widget.aggregation == "count":
                grouped_values[label].append(1)

            elif widget.field:
                raw_value = record.data.get(widget.field.key)

                if raw_value in (None, ""):
                    continue

                try:
                    grouped_values[label].append(Decimal(str(raw_value)))
                except (InvalidOperation, TypeError, ValueError):
                    continue

        labels = []
        values = []

        for label, group_values in grouped_values.items():
            if widget.aggregation == "count":
                result = len(group_values)

            elif not group_values:
                result = 0

            elif widget.aggregation == "sum":
                result = sum(group_values)

            elif widget.aggregation == "average":
                result = sum(group_values) / len(group_values)

            elif widget.aggregation == "maximum":
                result = max(group_values)

            elif widget.aggregation == "minimum":
                result = min(group_values)

            else:
                result = len(group_values)

            labels.append(label)
            values.append(float(result))

        widget.chart_data = json.dumps(
            {
                "labels": labels,
                "values": values,
            },
            ensure_ascii=False,
        )

        widget.chart_error = None

    context = {
        "dashboard": dashboard,
        "widgets": widgets,
        "tables": tables,
        "widget_types": SmartDashboardWidget.WIDGET_TYPES,
        "aggregation_choices": SmartDashboardWidget.AGGREGATION_CHOICES,
    }

    return render(
        request,
        "smartops/dashboards/detail.html",
        context,
    )


# =====================================================
# Dashboard Delete / Toggle
# =====================================================

@login_required
@require_POST
def dashboard_delete(request, dashboard_id):
    dashboard = get_object_or_404(
        SmartDashboard,
        id=dashboard_id,
        owner=request.user,
    )

    dashboard.delete()

    messages.success(request, "تم حذف لوحة التحكم بنجاح.")

    return redirect("smartops:dashboard_builder")


@login_required
@require_POST
def dashboard_toggle(request, dashboard_id):
    dashboard = get_object_or_404(
        SmartDashboard,
        id=dashboard_id,
        owner=request.user,
    )

    dashboard.is_active = not dashboard.is_active
    dashboard.save(update_fields=["is_active", "updated_at"])

    messages.success(request, "تم تحديث حالة لوحة التحكم.")

    return redirect("smartops:dashboard_builder")


# =====================================================
# Dashboard Widget Validation and Save
# =====================================================

def _save_dashboard_widget(request, dashboard, widget=None):
    title = request.POST.get("title", "").strip()
    table_id = request.POST.get("table")
    widget_type = request.POST.get("widget_type", "number")
    aggregation = request.POST.get("aggregation", "count")
    field_id = request.POST.get("field") or None
    group_by_id = request.POST.get("group_by") or None
    width = request.POST.get("width", "6")

    if not title:
        return None, "يرجى إدخال عنوان العنصر."

    if len(title) > 150:
        return None, "عنوان العنصر طويل جدًا."

    table = SmartTable.objects.filter(
        id=table_id,
        module__owner=request.user,
        module__is_active=True,
        is_active=True,
    ).first()

    if not table:
        return None, "جدول البيانات غير موجود أو غير متاح."

    valid_types = dict(SmartDashboardWidget.WIDGET_TYPES)
    valid_aggregations = dict(SmartDashboardWidget.AGGREGATION_CHOICES)

    if widget_type not in valid_types:
        return None, "نوع العنصر غير صالح."

    if aggregation not in valid_aggregations:
        return None, "طريقة الحساب غير صالحة."

    try:
        width = int(width)
    except (TypeError, ValueError):
        width = 6

    width = max(1, min(width, 12))

    # الجدول يعرض السجلات ولا يحتاج حقل حساب
    if widget_type == "table":
        aggregation = "count"
        field = None

    else:
        field = None

        if field_id:
            field = SmartField.objects.filter(
                id=field_id,
                table=table,
            ).first()

            if not field:
                return None, "حقل الحساب غير صحيح."

        if aggregation != "count":
            if not field:
                return None, "يرجى اختيار حقل الحساب."

            if field.field_type not in ("integer", "decimal"):
                return None, "الحسابات الرقمية تتطلب حقلًا رقميًا."

    chart_types = ("bar_chart", "line_chart", "pie_chart")
    group_by_field = None

    if widget_type in chart_types:
        if not group_by_id:
            return None, "يرجى اختيار حقل التصنيف للرسم البياني."

        group_by_field = SmartField.objects.filter(
            id=group_by_id,
            table=table,
        ).first()

        if not group_by_field:
            return None, "حقل التصنيف غير صحيح."

    settings = {}

    if group_by_field:
        settings["group_by"] = group_by_field.id

    if widget:
        widget.table = table
        widget.title = title
        widget.widget_type = widget_type
        widget.aggregation = aggregation
        widget.field = field
        widget.width = width
        widget.settings = settings
        widget.save()

    else:
        last_position = dashboard.widgets.aggregate(
            max_position=Max("position")
        )["max_position"]

        widget = SmartDashboardWidget.objects.create(
            dashboard=dashboard,
            table=table,
            title=title,
            widget_type=widget_type,
            aggregation=aggregation,
            field=field,
            width=width,
            position=(last_position + 1) if last_position is not None else 0,
            settings=settings,
        )

    return widget, None


# =====================================================
# Create Widget
# =====================================================

@login_required
@require_POST
def dashboard_widget_create(request, dashboard_id):
    dashboard = get_object_or_404(
        SmartDashboard,
        id=dashboard_id,
        owner=request.user,
    )

    widget, error = _save_dashboard_widget(
        request,
        dashboard,
    )

    if error:
        messages.error(request, error)
    else:
        messages.success(request, "تمت إضافة العنصر إلى لوحة التحكم.")

    return redirect(
        "smartops:dashboard_detail",
        dashboard_id=dashboard.id,
    )


# =====================================================
# Edit Widget
# =====================================================

@login_required
@require_POST
def dashboard_widget_edit(request, dashboard_id, widget_id):
    dashboard = get_object_or_404(
        SmartDashboard,
        id=dashboard_id,
        owner=request.user,
    )

    widget = get_object_or_404(
        SmartDashboardWidget,
        id=widget_id,
        dashboard=dashboard,
    )

    updated_widget, error = _save_dashboard_widget(
        request,
        dashboard,
        widget=widget,
    )

    if error:
        messages.error(request, error)
    else:
        messages.success(request, "تم تعديل العنصر بنجاح.")

    return redirect(
        "smartops:dashboard_detail",
        dashboard_id=dashboard.id,
    )


# =====================================================
# Delete Widget
# =====================================================

@login_required
@require_POST
def dashboard_widget_delete(request, dashboard_id, widget_id):
    dashboard = get_object_or_404(
        SmartDashboard,
        id=dashboard_id,
        owner=request.user,
    )

    widget = get_object_or_404(
        SmartDashboardWidget,
        id=widget_id,
        dashboard=dashboard,
    )

    widget.delete()

    messages.success(request, "تم حذف العنصر بنجاح.")

    return redirect(
        "smartops:dashboard_detail",
        dashboard_id=dashboard.id,
    )


# =====================================================
# Move Widget Up / Down
# =====================================================

@login_required
@require_POST
def dashboard_widget_move(request, dashboard_id, widget_id):
    dashboard = get_object_or_404(
        SmartDashboard,
        id=dashboard_id,
        owner=request.user,
    )

    widget = get_object_or_404(
        SmartDashboardWidget,
        id=widget_id,
        dashboard=dashboard,
    )

    direction = request.POST.get("direction")

    widgets = list(
        dashboard.widgets.order_by("position", "id")
    )

    current_index = next(
        (index for index, item in enumerate(widgets) if item.id == widget.id),
        None,
    )

    if current_index is None:
        messages.error(request, "تعذر العثور على العنصر.")
        return redirect("smartops:dashboard_detail", dashboard_id=dashboard.id)

    if direction == "up" and current_index > 0:
        other = widgets[current_index - 1]

    elif direction == "down" and current_index < len(widgets) - 1:
        other = widgets[current_index + 1]

    else:
        return redirect("smartops:dashboard_detail", dashboard_id=dashboard.id)

    old_position = widget.position
    widget.position = other.position
    other.position = old_position

    widget.save(update_fields=["position"])
    other.save(update_fields=["position"])

    messages.success(request, "تم تغيير ترتيب العناصر.")

    return redirect(
        "smartops:dashboard_detail",
        dashboard_id=dashboard.id,
    )
# =====================================================
# SmartOps Reports Builder
# =====================================================

@login_required
def reports(request):

    reports_list = SmartReport.objects.filter(
        owner=request.user
    ).select_related(
        "module", "table"
    )

    context = {
        "reports": reports_list,
        "reports_count": reports_list.count(),
        "active_reports_count": reports_list.filter(
            is_active=True
        ).count(),
        "inactive_reports_count": reports_list.filter(
            is_active=False
        ).count(),
    }

    return render(
        request,
        "smartops/reports/list.html",
        context,
    )


@login_required
def report_create(request):

    modules = SmartModule.objects.filter(
        owner=request.user,
        is_active=True,
    ).prefetch_related("tables")

    if request.method == "POST":

        module_id = request.POST.get("module")
        table_id = request.POST.get("table")
        name = request.POST.get("name", "").strip()
        description = request.POST.get("description", "").strip()
        report_type = request.POST.get("report_type", "table")

        module = get_object_or_404(
            SmartModule,
            id=module_id,
            owner=request.user,
            is_active=True,
        )

        table = get_object_or_404(
            SmartTable,
            id=table_id,
            module=module,
            is_active=True,
        )

        fields = list(table.fields.all())

        fields_by_id = {
            str(field.id): field
            for field in fields
        }

        valid_field_keys = {
            field.key for field in fields
        }

        if not name:
            messages.error(request, "يرجى إدخال اسم التقرير.")

        elif report_type not in dict(SmartReport.REPORT_TYPES):
            messages.error(request, "نوع التقرير غير صالح.")

        else:

            # الحقول المختارة
            selected_fields = [
                key for key in request.POST.getlist("selected_fields")
                if key in valid_field_keys
            ]

            if not selected_fields:
                selected_fields = [
                    field.key for field in fields
                ]

            # اختيار إعدادات النوع
            if report_type == "grouped":
                group_by_id = request.POST.get("group_by") or None
                aggregation = request.POST.get(
                    "aggregation", "count"
                )
                value_field_id = (
                    request.POST.get("value_field") or None
                )

            elif report_type == "summary":
                group_by_id = None
                aggregation = request.POST.get(
                    "summary_aggregation", "count"
                )
                value_field_id = (
                    request.POST.get("summary_value_field") or None
                )

            elif report_type == "chart":
                group_by_id = (
                    request.POST.get("chart_group_by") or None
                )
                aggregation = request.POST.get(
                    "chart_aggregation", "count"
                )
                value_field_id = (
                    request.POST.get("chart_value_field") or None
                )

            else:
                group_by_id = None
                aggregation = "count"
                value_field_id = None

            # التحقق من الحقول المختارة
            if group_by_id and group_by_id not in fields_by_id:
                group_by_id = None

            if value_field_id and value_field_id not in fields_by_id:
                value_field_id = None

            allowed_aggregations = {
                "count", "sum", "avg", "min", "max"
            }

            if aggregation not in allowed_aggregations:
                aggregation = "count"

            # الرسم البياني
            chart_type = request.POST.get("chart_type", "bar")

            if chart_type not in ["bar", "line", "pie"]:
                chart_type = "bar"

            # الترتيب
            sort_field_id = request.POST.get("sort_field") or None

            if sort_field_id and sort_field_id not in fields_by_id:
                sort_field_id = None

            sort_direction = request.POST.get(
                "sort_direction", "desc"
            )

            if sort_direction not in ["asc", "desc"]:
                sort_direction = "desc"

            # التصفية
            filter_field_id = request.POST.get(
                "filter_field", ""
            )

            if filter_field_id not in fields_by_id:
                filter_field_id = ""

            filter_operator = request.POST.get(
                "filter_operator", "equals"
            )

            allowed_operators = {
                "equals",
                "not_equals",
                "contains",
                "gt",
                "lt",
                "gte",
                "lte",
            }

            if filter_operator not in allowed_operators:
                filter_operator = "equals"

            filter_value = request.POST.get(
                "filter_value", ""
            ).strip()

            # حفظ التقرير
            report = SmartReport.objects.create(
                owner=request.user,
                module=module,
                table=table,
                name=name,
                description=description,
                report_type=report_type,
                selected_fields=selected_fields,
                group_by_id=group_by_id,
                sort_field_id=sort_field_id,
                sort_direction=sort_direction,
                chart_type=chart_type,
                filters={
                    "aggregation": aggregation,
                    "value_field": value_field_id,
                    "filter_field": filter_field_id,
                    "filter_operator": filter_operator,
                    "filter_value": filter_value,
                },
            )

            messages.success(
                request,
                "تم إنشاء التقرير وحفظ جميع إعداداته بنجاح.",
            )

            return redirect(
                "smartops:report_detail",
                report_id=report.id,
            )

    # تجهيز بيانات الوحدات والجداول والحقول للـ JavaScript
    modules_data = []

    for module in modules:

        module_tables = []

        for table in module.tables.all():

            if not table.is_active:
                continue

            module_tables.append({
                "id": table.id,
                "name": table.name,
                "fields": [
                    {
                        "id": field.id,
                        "key": field.key,
                        "name": field.name,
                        "type": field.field_type,
                    }
                    for field in table.fields.all()
                ],
            })

        modules_data.append({
            "id": module.id,
            "name": module.name,
            "tables": module_tables,
        })

    return render(
        request,
        "smartops/reports/form.html",
        {
            "modules": modules,
            "modules_data": modules_data,
            "report_types": SmartReport.REPORT_TYPES,
        },
    )


@login_required
def report_detail(request, report_id):

    report = get_object_or_404(
        SmartReport.objects.select_related(
            "module",
            "table",
            "group_by",
            "sort_field",
        ),
        id=report_id,
        owner=request.user,
    )

    fields = list(report.table.fields.all())

    records = list(
        report.table.records.all()
    )

    settings_data = report.filters or {}

    if not isinstance(settings_data, dict):
        settings_data = {}

    # إعدادات التقرير
    selected_fields = report.selected_fields or []

    if not selected_fields:
        selected_fields = [
            field.key for field in fields
        ]

    selected_field_objects = [
        field for field in fields
        if field.key in selected_fields
    ]

    if not selected_field_objects:
        selected_field_objects = fields

    aggregation = settings_data.get(
        "aggregation",
        "count",
    )

    value_field_id = settings_data.get("value_field", "")

    value_field_object = next(
        (
            field for field in fields
            if str(field.id) == str(value_field_id)
        ),
        None,
    )

    value_field_key = (
        value_field_object.key
        if value_field_object else ""
    )

    filter_field_key = settings_data.get(
        "filter_field",
        "",
    )

    filter_operator = settings_data.get(
        "filter_operator",
        "equals",
    )

    filter_value = settings_data.get(
        "filter_value",
        "",
    )

    # تصفية البيانات
    filtered_records = []

    for record in records:

        data = record.data or {}

        if filter_field_key and filter_value:

            current_value = data.get(
                next(
                    (
                        field.key
                        for field in fields
                        if str(field.id) == str(filter_field_key)
                    ),
                    "",
                ),
                "",
            )

            current_text = str(current_value).lower()
            target_text = str(filter_value).lower()

            matched = True

            try:
                current_number = Decimal(str(current_value))
                target_number = Decimal(str(filter_value))

                if filter_operator == "gt":
                    matched = current_number > target_number

                elif filter_operator == "lt":
                    matched = current_number < target_number

                elif filter_operator == "gte":
                    matched = current_number >= target_number

                elif filter_operator == "lte":
                    matched = current_number <= target_number

                elif filter_operator == "equals":
                    matched = current_number == target_number

                elif filter_operator == "not_equals":
                    matched = current_number != target_number

            except (InvalidOperation, TypeError, ValueError):

                if filter_operator == "equals":
                    matched = current_text == target_text

                elif filter_operator == "not_equals":
                    matched = current_text != target_text

                elif filter_operator == "contains":
                    matched = target_text in current_text

                elif filter_operator in ["gt", "gte", "lt", "lte"]:
                    matched = False

            if not matched:
                continue

        filtered_records.append(record)

    # الترتيب
    if report.sort_field:

        sort_key = report.sort_field.key

        def sort_value(record):

            value = (record.data or {}).get(sort_key, "")

            try:
                return (0, Decimal(str(value)))
            except (InvalidOperation, TypeError, ValueError):
                return (1, str(value).lower())

        filtered_records.sort(
            key=sort_value,
            reverse=report.sort_direction == "desc",
        )

    # تجهيز بيانات الجدول
    table_headers = [
        {
            "key": field.key,
            "name": field.name,
        }
        for field in selected_field_objects
    ]

    table_rows = []

    for record in filtered_records:

        data = record.data or {}

        cells = []

        for field in selected_field_objects:

            value = data.get(field.key, "")

            if isinstance(value, bool):
                value = "نعم" if value else "لا"

            elif value is None:
                value = ""

            elif isinstance(value, (dict, list)):
                value = json.dumps(
                    value,
                    ensure_ascii=False,
                )

            cells.append(value)

        table_rows.append({
            "id": record.id,
            "cells": cells,
            "created_at": record.created_at,
        })

    # الإحصائيات
    records_count = len(filtered_records)

    numeric_values = []

    if value_field_key:

        value_field = next(
            (
                field for field in fields
                if str(field.id) == str(value_field_key)
            ),
            None,
        )

        if value_field:

            for record in filtered_records:

                value = (record.data or {}).get(
                    value_field.key
                )

                try:
                    numeric_values.append(
                        Decimal(str(value))
                    )
                except (InvalidOperation, TypeError, ValueError):
                    continue

    summary_value = records_count

    if aggregation == "sum":
        summary_value = sum(numeric_values, Decimal("0"))

    elif aggregation == "avg":
        summary_value = (
            sum(numeric_values, Decimal("0")) / len(numeric_values)
            if numeric_values else 0
        )

    elif aggregation == "min":
        summary_value = min(numeric_values) if numeric_values else 0

    elif aggregation == "max":
        summary_value = max(numeric_values) if numeric_values else 0

    # التجميع
    grouped_data = []

    if report.group_by:

        group_key = report.group_by.key
        groups = {}

        for record in filtered_records:

            data = record.data or {}

            group_name = data.get(
                group_key,
                "غير محدد",
            )

            group_name = str(group_name)

            if group_name not in groups:
                groups[group_name] = []

            groups[group_name].append(record)

        for group_name, group_records in groups.items():

            group_numbers = []

            if value_field_key:

                value_field = next(
                    (
                        field for field in fields
                        if str(field.id) == str(value_field_key)
                    ),
                    None,
                )

                if value_field:

                    for record in group_records:

                        value = (record.data or {}).get(
                            value_field.key
                        )

                        try:
                            group_numbers.append(
                                Decimal(str(value))
                            )
                        except (InvalidOperation, TypeError, ValueError):
                            continue

            result = len(group_records)

            if aggregation == "sum":
                result = sum(group_numbers, Decimal("0"))

            elif aggregation == "avg":
                result = (
                    sum(group_numbers, Decimal("0")) / len(group_numbers)
                    if group_numbers else 0
                )

            elif aggregation == "min":
                result = min(group_numbers) if group_numbers else 0

            elif aggregation == "max":
                result = max(group_numbers) if group_numbers else 0

            grouped_data.append({
                "label": group_name,
                "count": len(group_records),
                "value": float(result),
            })

    # بيانات الرسم البياني
    chart_labels = []
    chart_values = []

    if grouped_data:

        chart_labels = [
            item["label"] for item in grouped_data
        ]

        chart_values = [
            item["value"] for item in grouped_data
        ]

    elif report.group_by is None and filtered_records:

        chart_labels = ["إجمالي السجلات"]
        chart_values = [records_count]

    chart_data = {
        "labels": chart_labels,
        "values": chart_values,
        "type": report.chart_type,
    }

    # سجل التشغيل
    SmartReportLog.objects.create(
        report=report,
        status="success",
        records_count=records_count,
        message="تم تجهيز بيانات التقرير بنجاح.",
    )

    context = {
        "report": report,
        "fields": fields,
        "selected_fields": selected_field_objects,
        "records": filtered_records,
        "table_headers": table_headers,
        "table_rows": table_rows,
        "records_count": records_count,
        "summary_value": summary_value,
        "aggregation": aggregation,
        "grouped_data": grouped_data,
        "chart_data": chart_data,
        "chart_data_json": json.dumps(
            chart_data,
            ensure_ascii=False,
            default=str,
        ),
        "logs": report.logs.all()[:20],
    }

    return render(
        request,
        "smartops/reports/detail.html",
        context,
    )


@login_required
@require_POST
def report_delete(request, report_id):

    report = get_object_or_404(
        SmartReport,
        id=report_id,
        owner=request.user,
    )

    report.delete()

    messages.success(
        request,
        "تم حذف التقرير بنجاح.",
    )

    return redirect("smartops:reports")


@login_required
@require_POST
def report_toggle(request, report_id):

    report = get_object_or_404(
        SmartReport,
        id=report_id,
        owner=request.user,
    )

    report.is_active = not report.is_active

    report.save(
        update_fields=[
            "is_active",
            "updated_at",
        ]
    )

    messages.success(
        request,
        "تم تحديث حالة التقرير.",
    )

    return redirect("smartops:reports")
@login_required
def workspace_settings(request):

    settings_obj, created = SmartWorkspaceSettings.objects.get_or_create(
        owner=request.user
    )

    if request.method == "POST":

        settings_obj.workspace_name = request.POST.get(
            "workspace_name", ""
        ).strip()

        settings_obj.description = request.POST.get(
            "description", ""
        ).strip()

        currency = request.POST.get("currency", "EGP")
        allowed_currencies = ["EGP", "USD", "SAR", "AED"]

        if currency in allowed_currencies:
            settings_obj.currency = currency

        timezone = request.POST.get("timezone", "Africa/Cairo")
        allowed_timezones = [
            "Africa/Cairo",
            "Asia/Riyadh",
            "Asia/Dubai",
            "Europe/London",
        ]

        if timezone in allowed_timezones:
            settings_obj.timezone = timezone

        settings_obj.show_statistics = (
            request.POST.get("show_statistics") == "on"
        )

        settings_obj.email_notifications = (
            request.POST.get("email_notifications") == "on"
        )

        settings_obj.save()

        return redirect("smartops:settings")

    return render(
        request,
        "smartops/settings.html",
        {
            "settings_obj": settings_obj,
        },
    )
@login_required
def plans(request):

    current_plan = "free"

    context = {
        "current_plan": current_plan,
        "plans": [
            {
                "code": "free",
                "name": "Free",
                "price": 0,
                "period": "مجانًا دائمًا",
                "description": "ابدأ في تنظيم وإدارة أعمالك بدون تكلفة.",
                "features": [
                    "إنشاء وحدات إدارة",
                    "إنشاء الجداول والحقول",
                    "إدارة السجلات",
                    "لوحات المعلومات الأساسية",
                    "حدود استخدام عادلة",
                ],
            },
            {
                "code": "pro",
                "name": "Pro",
                "price": 200,
                "period": "شهريًا",
                "description": "لأصحاب الأعمال الذين يحتاجون أدوات إدارة أكثر.",
                "features": [
                    "كل مميزات الباقة المجانية",
                    "أدوات وتقارير متقدمة",
                    "عمليات تلقائية",
                    "لوحات معلومات مخصصة",
                    "إدارة المستخدمين والصلاحيات",
                ],
            },
            {
                "code": "business",
                "name": "Business",
                "price": 500,
                "period": "شهريًا",
                "description": "للشركات وفرق العمل التي تحتاج إدارة متكاملة.",
                "features": [
                    "كل مميزات باقة Pro",
                    "مساحة عمل متقدمة",
                    "إدارة فرق العمل",
                    "إمكانات وتقارير موسعة",
                    "أولوية في الدعم",
                ],
            },
        ],
    }

    return render(
        request,
        "smartops/plans.html",
        context,
    )
    