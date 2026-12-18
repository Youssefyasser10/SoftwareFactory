
document.addEventListener("DOMContentLoaded", function () {

    const programInputs = document.querySelectorAll('input[name="program"]');
    const buildInputs = document.querySelectorAll('input[name="build_type"]');
    const platformInputs = document.querySelectorAll('input[name="platform"]');
    const languageInputs = document.querySelectorAll('input[name="language"]');
    const featureInputs = document.querySelectorAll('input[name="features"]');
    
    const moduleInputs = document.querySelectorAll('input[name="modules"]');

    const moduleGroups = document.querySelectorAll(".modules-group");
    console.log("Modules:", moduleInputs.length);
    console.log("Groups:", moduleGroups.length);
    const priceElement = document.getElementById("total-price");
    const daysElement = document.getElementById("total-days");

    const summaryProgram = document.getElementById("summary-program");
    const summaryBuild = document.getElementById("summary-build");
    const summaryPlatform = document.getElementById("summary-platform");
    const summaryLanguage = document.getElementById("summary-language");

    const reviewButton = document.getElementById("review-btn");
    const form = document.getElementById("configurator-form");

    const programNames = {
        school: "إدارة المدارس",
        clinic: "إدارة العيادات",
        inventory: "إدارة المخازن",
        company: "إدارة الشركات",
        finance: "الإدارة المالية",
        training: "إدارة مراكز التدريب"
    };

    const platformNames = {
        desktop: "Desktop",
        web: "Web",
        mobile: "Mobile"
    };

    const languageNames = {
        ar: "العربية",
        en: "الإنجليزية",
        both: "العربية والإنجليزية"
    };

    function getSelected(name) {
        return document.querySelector(`input[name="${name}"]:checked`);
    }

    function getPrice(input) {
        return Number(input?.dataset.price) || 0;
    }

    function getDays(input) {
        return Number(input?.dataset.days) || 0;
    }

    // إظهار أقسام البرنامج المختار فقط
    function updateModuleGroups(clearSelection = false) {
        console.log("Selected modules:", 
    [...moduleInputs].filter(m => m.checked).length
);
        const program = getSelected("program");
        const selectedProgram = program?.value;

        moduleGroups.forEach(function (group) {

            const isActive = group.dataset.program === selectedProgram;

            group.hidden = !isActive;

            if (!isActive || clearSelection) {
                group.querySelectorAll('input[name="modules"]').forEach(function (input) {
                    input.checked = false;
                });
            }
        });
    }

    // حساب السعر والمدة
    function updateEstimate() {

        const program = getSelected("program");
        const build = getSelected("build_type");
        const platform = getSelected("platform");
        const language = getSelected("language");

        if (!program) return;

        let price = getPrice(program);
        let days = getDays(program);

        price += getPrice(build);
        days += getDays(build);

        price += getPrice(platform);
        days += getDays(platform);

        price += getPrice(language);
        days += getDays(language);

        let featuresTotal = 0;
        let modulesTotal = 0;

        featureInputs.forEach(function (feature) {
            if (feature.checked) {
                price += getPrice(feature);
                days += getDays(feature);
                featuresTotal += getPrice(feature);
            }
        });

        document.querySelectorAll('input[name="modules"]:checked')
            .forEach(function (module) {
                const modulePrice = Number(module.dataset.price) || 0;
                const moduleDays = Number(module.dataset.days) || 0;

                price += modulePrice;
                days += moduleDays;
                modulesTotal += modulePrice;
            });

        priceElement.textContent = "$" + price;
        daysElement.textContent = days;

        summaryProgram.textContent =
            programNames[program.value] || program.value;

        summaryBuild.textContent =
            build?.value === "custom"
                ? "مخصص بالكامل"
                : "برنامج جاهز قابل للتخصيص";

        summaryPlatform.textContent =
            platformNames[platform?.value] || "-";

        summaryLanguage.textContent =
            languageNames[language?.value] || "-";
        console.log("عدد الأقسام:", moduleInputs.length);

        console.log(
            "الأقسام المختارة:",
            [...moduleInputs]
                .filter(module => module.checked)
                .map(module => ({
                    name: module.value,
                    price: module.dataset.price,
                    days: module.dataset.days
                }))
        );
        console.table({
            "البرنامج الأساسي": getPrice(program),
            "نوع التنفيذ": getPrice(build),
            "المنصة": getPrice(platform),
            "اللغة": getPrice(language),
            "المميزات الإضافية": featuresTotal,
            "أقسام البرنامج": modulesTotal,
            "الإجمالي": price,
            "المدة بالأيام": days
        });
    }

    // تغيير البرنامج
    programInputs.forEach(function (input) {
        input.addEventListener("change", function () {
            updateModuleGroups(true);
            updateEstimate();
        });
    });

    // تحديث الحساب عند تغيير أي اختيار آخر
    const otherInputs = [
        ...buildInputs,
        ...platformInputs,
        ...languageInputs,
        ...featureInputs,
        ...moduleInputs
    ];

    otherInputs.forEach(function (input) {
        input.addEventListener("change", updateEstimate);
    });

    // التحقق قبل إرسال الطلب
    if (form) {
        form.addEventListener("submit", function (event) {

            const program = getSelected("program");
            const build = getSelected("build_type");
            const platform = getSelected("platform");
            const language = getSelected("language");

            if (!program) {
                event.preventDefault();
                alert("من فضلك اختر نوع البرنامج أولاً.");
                return;
            }

            if (!build || !platform || !language) {
                event.preventDefault();
                alert("من فضلك أكمل جميع الاختيارات.");
                return;
            }
        });
    }

    // تشغيل أولي
    updateModuleGroups(false);
    updateEstimate();

});
