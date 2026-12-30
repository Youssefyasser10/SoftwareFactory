from .models import SmartAutomation, SmartAutomationLog


def execute_automations(table, trigger, record_id=None):
    """
    تنفيذ قواعد الأتمتة النشطة المرتبطة بجدول معين وحدث معين.
    """

    automations = SmartAutomation.objects.filter(
        owner_id=table.module.owner_id,
        module=table.module,
        table=table,
        trigger=trigger,
        is_active=True,
    ).select_related("module", "table")

    for automation in automations:

        try:
            # حماية إضافية من تنفيذ قاعدة غير متوافقة مع مالك الوحدة
            if automation.owner_id != automation.module.owner_id:
                raise PermissionError(
                    "مالك قاعدة الأتمتة لا يطابق مالك الوحدة."
                )

            if automation.action == "log_event":
                message = (
                    f"تم رصد الحدث بنجاح: "
                    f"{automation.get_trigger_display()}"
                )

            elif automation.action == "activate_module":
                automation.module.is_active = True
                automation.module.save(update_fields=["is_active"])

                message = (
                    f"تم تفعيل الوحدة: {automation.module.name}"
                )

            elif automation.action == "deactivate_module":
                automation.module.is_active = False
                automation.module.save(update_fields=["is_active"])

                message = (
                    f"تم إيقاف الوحدة: {automation.module.name}"
                )

            else:
                raise ValueError("إجراء الأتمتة غير معروف.")

            SmartAutomationLog.objects.create(
                automation=automation,
                record_id=record_id,
                status="success",
                message=message,
            )

        except Exception as error:
            try:
                SmartAutomationLog.objects.create(
                    automation=automation,
                    record_id=record_id,
                    status="failed",
                    message=str(error),
                )
            except Exception:
                # لا نسمح لفشل تسجيل النتيجة بتعطيل بقية القواعد
                pass