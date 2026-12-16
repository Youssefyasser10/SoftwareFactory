
from django.shortcuts import render


def configurator(request):

    programs = [
        {
            "id": "school",
            "name": "إدارة المدارس",
            "description": "إدارة الطلاب والحضور والدرجات والمصروفات والجداول.",
            "price": 25,
            "days": 3,
            "icon": "🎓",
        },
        {
            "id": "clinic",
            "name": "إدارة العيادات",
            "description": "إدارة المرضى والحجوزات والجلسات والفواتير.",
            "price": 20,
            "days": 3,
            "icon": "🏥",
        },
        {
            "id": "inventory",
            "name": "إدارة المخازن",
            "description": "إدارة المنتجات والمخزون والمشتريات والمبيعات.",
            "price": 15,
            "days": 2,
            "icon": "📦",
        },
        {
            "id": "company",
            "name": "إدارة الشركات",
            "description": "إدارة الموظفين والمهام والعملاء والتقارير.",
            "price": 30,
            "days": 4,
            "icon": "🏢",
        },
        {
            "id": "finance",
            "name": "الإدارة المالية",
            "description": "إدارة الحسابات والإيرادات والمصروفات والتقارير.",
            "price": 20,
            "days": 3,
            "icon": "💰",
        },
        {
            "id": "training",
            "name": "إدارة مراكز التدريب",
            "description": "إدارة المتدربين والدورات والمدربين والشهادات.",
            "price": 15,
            "days": 2,
            "icon": "📚",
        },
    ]

    
    features = [
        {"id": "reports", "name": "تقارير وإحصائيات متقدمة", "price": 3, "days": 1},
        {"id": "notifications", "name": "نظام الإشعارات والتنبيهات", "price": 2, "days": 1},
        {"id": "users", "name": "إدارة المستخدمين والصلاحيات", "price": 3, "days": 1},
        {"id": "backup", "name": "النسخ الاحتياطي واستعادة البيانات", "price": 2, "days": 1},
        {"id": "ai", "name": "مساعد ذكاء اصطناعي", "price": 10, "days": 3},
        {"id": "payments", "name": "إدارة المدفوعات والفواتير", "price": 5, "days": 2},
    ]


    return render(request, "products/configurator.html", {
        "programs": programs,
        "features": features,
    })

