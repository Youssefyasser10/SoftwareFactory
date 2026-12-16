
document.addEventListener("DOMContentLoaded", function () {

    const programInputs = document.querySelectorAll('input[name="program"]');
    const buildInputs = document.querySelectorAll('input[name="build_type"]');
    const platformInputs = document.querySelectorAll('input[name="platform"]');
    const languageInputs = document.querySelectorAll('input[name="language"]');
    const featureInputs = document.querySelectorAll('input[name="features"]');

    const priceElement = document.getElementById("total-price");
    const daysElement = document.getElementById("total-days");

    const summaryProgram = document.getElementById("summary-program");
    const summaryBuild = document.getElementById("summary-build");
    const summaryPlatform = document.getElementById("summary-platform");
    const summaryLanguage = document.getElementById("summary-language");

    const reviewButton = document.getElementById("review-btn");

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

        featureInputs.forEach(function (feature) {
            if (feature.checked) {
                const featurePrice = getPrice(feature);
                const featureDays = getDays(feature);

                price += featurePrice;
                days += featureDays;
                featuresTotal += featurePrice;
            }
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

        // تفاصيل الحساب في Console للتأكد من الأسعار
        console.table({
            "البرنامج الأساسي": getPrice(program),
            "نوع التنفيذ": getPrice(build),
            "المنصة": getPrice(platform),
            "اللغة": getPrice(language),
            "كل المميزات": featuresTotal,
            "الإجمالي": price
        });
    }

    const allInputs = [
        ...programInputs,
        ...buildInputs,
        ...platformInputs,
        ...languageInputs,
        ...featureInputs
    ];

    allInputs.forEach(function (input) {
        input.addEventListener("change", updateEstimate);
    });

    if (reviewButton) {
        reviewButton.addEventListener("click", function () {

            const program = getSelected("program");

            if (!program) {
                alert("من فضلك اختر نوع البرنامج أولاً.");
                return;
            }

            const selectedFeatures = Array.from(featureInputs)
                .filter(feature => feature.checked)
                .map(feature => feature.value);

            const projectData = {
                program: program.value,
                build_type: getSelected("build_type")?.value,
                platform: getSelected("platform")?.value,
                language: getSelected("language")?.value,
                features: selectedFeatures,
                price: priceElement.textContent,
                days: daysElement.textContent
            };

            console.log("Project Configuration:", projectData);

            alert(
                "تم تجهيز ملخص اختيارات مشروعك بنجاح!\n\n" +
                "السعر التقديري: " + projectData.price + "\n" +
                "مدة التسليم: " + projectData.days + " أيام"
            );
        });
    }

    updateEstimate();

});
