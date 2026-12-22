
document.addEventListener("DOMContentLoaded", function () {

    "use strict";

    /* =====================================================
       1. Elements
    ===================================================== */

    const form = document.getElementById("configurator-form");

    if (!form) return;

    const programInputs = document.querySelectorAll(
        'input[name="program"]'
    );

    const buildInputs = document.querySelectorAll(
        'input[name="build_type"]'
    );

    const platformInputs = document.querySelectorAll(
        'input[name="platform"]'
    );

    const languageInputs = document.querySelectorAll(
        'input[name="language"]'
    );

    const featureInputs = document.querySelectorAll(
        'input[name="features"]'
    );

    const programSearch = document.getElementById("program-search");
    const featureSearch = document.getElementById("feature-search");

    const primaryColor = document.getElementById("primary_color");
    const secondaryColor = document.getElementById("secondary_color");

    const customerNotes = document.getElementById("customer_notes");

    const totalPriceElement = document.getElementById("total-price");

    const summaryProgram = document.getElementById("summary-program");
    const summaryBuild = document.getElementById("summary-build");
    const summaryPlatform = document.getElementById("summary-platform");
    const summaryLanguage = document.getElementById("summary-language");

    const summaryFeatures = document.getElementById("summary-features");
    const summaryFeatureNames = document.getElementById(
        "summary-feature-names"
    );

    const notesCount = document.getElementById("notes-count");

    const primaryColorValue = document.getElementById(
        "primary-color-value"
    );

    const secondaryColorValue = document.getElementById(
        "secondary-color-value"
    );

    const previewHeader = document.getElementById("preview-header");
    const previewPrimary = document.getElementById("preview-primary");
    const previewSecondary = document.getElementById("preview-secondary");

    const noProgramResults = document.getElementById(
        "no-program-results"
    );

    const noFeatureResults = document.getElementById(
        "no-feature-results"
    );


    /* =====================================================
       2. Currency Formatter
    ===================================================== */

    function formatPrice(value) {

        const number = Number(value) || 0;

        return new Intl.NumberFormat("en-US", {
            maximumFractionDigits: 2
        }).format(number);

    }


    /* =====================================================
       3. Get Selected Input
    ===================================================== */

    function getSelectedInput(inputs) {

        return Array.from(inputs).find(function (input) {
            return input.checked;
        }) || null;

    }


    /* =====================================================
       4. Get Input Price
    ===================================================== */

    function getInputPrice(input) {

        if (!input) return 0;

        const price = Number(input.dataset.price);

        return Number.isFinite(price) && price >= 0
            ? price
            : 0;

    }


    /* =====================================================
       5. Program Name
    ===================================================== */

    function getProgramName(input) {

        if (!input) return "لم يتم الاختيار";

        const card = input.closest(".option-card");

        const title = card
            ? card.querySelector(".option-title")
            : null;

        if (title) {
            return title.textContent.trim();
        }

        return input.dataset.name || "برنامج مختار";

    }


    /* =====================================================
       6. Selected Options Labels
    ===================================================== */

    const buildLabels = {
        template: "قالب جاهز",
        custom: "تنفيذ مخصص"
    };

    const platformLabels = {
        desktop: "Desktop",
        web: "Web",
        mobile: "Mobile",
        web_mobile: "Web + Mobile"
    };

    const languageLabels = {
        ar: "العربية",
        en: "English",
        both: "العربية والإنجليزية"
    };


    /* =====================================================
       7. Calculate Total Price
    ===================================================== */

    function calculateTotal() {

        let total = 0;

        const selectedProgram = getSelectedInput(programInputs);
        const selectedBuild = getSelectedInput(buildInputs);
        const selectedPlatform = getSelectedInput(platformInputs);
        const selectedLanguage = getSelectedInput(languageInputs);

        const selectedFeatures = Array.from(featureInputs).filter(
            function (input) {
                return input.checked;
            }
        );

        // Program base price
        total += getInputPrice(selectedProgram);

        // Build type price
        total += getInputPrice(selectedBuild);

        // Platform price
        total += getInputPrice(selectedPlatform);

        // Language price
        total += getInputPrice(selectedLanguage);

        // Optional features
        selectedFeatures.forEach(function (feature) {
            total += getInputPrice(feature);
        });

        return {
            total: total,
            program: selectedProgram,
            build: selectedBuild,
            platform: selectedPlatform,
            language: selectedLanguage,
            features: selectedFeatures
        };

    }


    /* =====================================================
       8. Update Summary
    ===================================================== */

    function updateSummary() {

        const result = calculateTotal();

        // Program
        if (summaryProgram) {
            summaryProgram.textContent = getProgramName(
                result.program
            );
        }

        // Build type
        if (summaryBuild) {

            const value = result.build
                ? result.build.value
                : null;

            summaryBuild.textContent =
                buildLabels[value] || "لم يتم الاختيار";

        }

        // Platform
        if (summaryPlatform) {

            const value = result.platform
                ? result.platform.value
                : null;

            summaryPlatform.textContent =
                platformLabels[value] || "لم يتم الاختيار";

        }

        // Language
        if (summaryLanguage) {

            const value = result.language
                ? result.language.value
                : null;

            summaryLanguage.textContent =
                languageLabels[value] || "لم يتم الاختيار";

        }

        // Features count
        if (summaryFeatures) {

            summaryFeatures.textContent =
                result.features.length;

        }

        // Feature names
        if (summaryFeatureNames) {

            summaryFeatureNames.innerHTML = "";

            if (result.features.length === 0) {

                const emptyItem = document.createElement("li");

                emptyItem.className = "empty-summary";
                emptyItem.textContent =
                    "لم تختر أي إضافات بعد";

                summaryFeatureNames.appendChild(emptyItem);

            } else {

                result.features.forEach(function (feature) {

                    const item = document.createElement("li");

                    const card = feature.closest(".option-card");

                    const title = card
                        ? card.querySelector(".option-title")
                        : null;

                    item.textContent = title
                        ? title.textContent.trim()
                        : feature.value;

                    summaryFeatureNames.appendChild(item);

                });

            }

        }

        // Total price
        if (totalPriceElement) {

            totalPriceElement.textContent =
                formatPrice(result.total);

        }

        // Trigger a custom event for other page scripts if needed.
        form.dispatchEvent(
            new CustomEvent("configurator:updated", {
                detail: {
                    total: result.total,
                    featuresCount: result.features.length
                }
            })
        );

    }


    function searchPrograms() {
        if (!programSearch) return;

        const grid = document.getElementById("program-grid");
        if (!grid) return;

        const normalize = function (value) {
            return String(value || "")
                .toLocaleLowerCase("ar")
                .normalize("NFKC")
                .replace(/[\u064B-\u065F\u0670]/g, "")
                .replace(/[أإآ]/g, "ا")
                .replace(/ة/g, "ه")
                .replace(/ى/g, "ي")
                .trim();
        };

        const searchValue = normalize(programSearch.value);
        const cards = grid.querySelectorAll(".program-card");
        let visibleCount = 0;

        cards.forEach(function (card) {
            const title = card.querySelector(".option-title");
            const description = card.querySelector(".option-description");
            const input = card.querySelector('input[name="program"]');

            const searchText = normalize([
                title ? title.textContent : "",
                description ? description.textContent : "",
                input ? input.dataset.name : ""
            ].join(" "));

            const matches = !searchValue || searchText.includes(searchValue);

            card.style.setProperty(
                "display",
                matches ? "" : "none",
                "important"
            );

            card.hidden = !matches;

            if (matches) visibleCount++;
        });

        if (noProgramResults) {
            noProgramResults.hidden = visibleCount !== 0;
        }
    }



    /* =====================================================
       10. Feature Search
    ===================================================== */

    function searchFeatures() {

        if (!featureSearch) return;

        const searchValue = featureSearch.value
            .trim()
            .toLocaleLowerCase("ar");

        let visibleCount = 0;

        const cards = document.querySelectorAll(
            ".feature-card"
        );

        cards.forEach(function (card) {

            const title = card.querySelector(".option-title");

            const description = card.querySelector(
                ".option-description"
            );

            const searchText = (
                (title ? title.textContent : "") +
                " " +
                (description ? description.textContent : "")
            ).toLocaleLowerCase("ar");

            const matches = searchText.includes(searchValue);

            card.hidden = !matches;

            if (matches) {
                visibleCount++;
            }

        });

        if (noFeatureResults) {

            noFeatureResults.hidden = visibleCount !== 0;

        }

    }


    /* =====================================================
       11. Update Colors Preview
    ===================================================== */

    function updateColors() {

        if (primaryColor) {

            const value = primaryColor.value;

            if (primaryColorValue) {
                primaryColorValue.textContent =
                    value.toUpperCase();
            }

            if (previewHeader) {
                previewHeader.style.backgroundColor = value;
            }

            if (previewPrimary) {
                previewPrimary.style.backgroundColor = value;
            }

        }

        if (secondaryColor) {

            const value = secondaryColor.value;

            if (secondaryColorValue) {
                secondaryColorValue.textContent =
                    value.toUpperCase();
            }

            if (previewSecondary) {
                previewSecondary.style.backgroundColor = value;
            }

        }

    }


    /* =====================================================
       12. Notes Character Counter
    ===================================================== */

    function updateNotesCount() {

        if (!customerNotes || !notesCount) return;

        const length = customerNotes.value.length;

        notesCount.textContent = length;

    }


    /* =====================================================
       13. Input Event Listeners
    ===================================================== */

    const allOptionInputs = [
        ...programInputs,
        ...buildInputs,
        ...platformInputs,
        ...languageInputs,
        ...featureInputs
    ];

    allOptionInputs.forEach(function (input) {

        input.addEventListener("change", function () {

            updateSummary();

        });

    });


    /* =====================================================
       14. Searsh Events
    ===================================================== */
    if (programSearch) {
        programSearch.addEventListener("input", searchPrograms);

        programSearch.addEventListener("search", searchPrograms);

        programSearch.addEventListener("keydown", function (event) {
            if (event.key === "Enter") {
                event.preventDefault();
            }
        });
    }

    if (featureSearch) {
        featureSearch.addEventListener("input", searchFeatures);

        featureSearch.addEventListener("keydown", function (event) {
            if (event.key === "Enter") {
                event.preventDefault();
            }
        });
    }



    /* =====================================================
       15. Color Events
    ===================================================== */

    if (primaryColor) {

        primaryColor.addEventListener(
            "input",
            updateColors
        );

        primaryColor.addEventListener(
            "change",
            updateColors
        );

    }

    if (secondaryColor) {

        secondaryColor.addEventListener(
            "input",
            updateColors
        );

        secondaryColor.addEventListener(
            "change",
            updateColors
        );

    }


    /* =====================================================
       16. Notes Events
    ===================================================== */

    if (customerNotes) {

        customerNotes.addEventListener(
            "input",
            updateNotesCount
        );

    }


    /* =====================================================
       17. Form Validation
    ===================================================== */

    form.addEventListener("submit", function (event) {

        const selectedProgram = getSelectedInput(programInputs);
        const selectedBuild = getSelectedInput(buildInputs);
        const selectedPlatform = getSelectedInput(platformInputs);
        const selectedLanguage = getSelectedInput(languageInputs);

        if (
            !selectedProgram ||
            !selectedBuild ||
            !selectedPlatform ||
            !selectedLanguage
        ) {

            event.preventDefault();

            let target = null;

            if (!selectedProgram) {
                target = document.getElementById("program-section");
            } else if (!selectedBuild) {
                target = document.getElementById("build-section");
            } else if (!selectedPlatform) {
                target = document.getElementById("platform-section");
            } else if (!selectedLanguage) {
                target = document.getElementById("language-section");
            }

            if (target) {

                target.scrollIntoView({
                    behavior: "smooth",
                    block: "center"
                });

            }

            alert(
                "من فضلك أكمل اختيار البرنامج وطريقة التنفيذ والمنصة واللغة."
            );

            return;

        }

        const submitButton = document.getElementById(
            "submit-configurator"
        );

        if (submitButton) {

            submitButton.disabled = true;

            const buttonText = submitButton.querySelector(
                "span:first-child"
            );

            if (buttonText) {
                buttonText.textContent = "جاري مراجعة الطلب...";
            }

        }

    });


    /* =====================================================
       18. Initial Setup
    ===================================================== */

    updateSummary();
    updateColors();
    updateNotesCount();

    searchPrograms();
    searchFeatures();


    /* =====================================================
       19. Smooth Navigation
    ===================================================== */

    document.querySelectorAll(
        '.configurator-progress a[href^="#"]'
    ).forEach(function (link) {

        link.addEventListener("click", function (event) {

            const targetId = link.getAttribute("href");

            const target = document.querySelector(targetId);

            if (!target) return;

            event.preventDefault();

            target.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });

        });

    });


    /* =====================================================
       20. Active Progress Indicator
    ===================================================== */

    const progressLinks = document.querySelectorAll(
        ".configurator-progress .progress-step"
    );

    const sections = document.querySelectorAll(
        ".config-section[id]"
    );

    if ("IntersectionObserver" in window) {

        const observer = new IntersectionObserver(
            function (entries) {

                entries.forEach(function (entry) {

                    if (!entry.isIntersecting) return;

                    progressLinks.forEach(function (link) {

                        link.classList.remove("active");

                        if (
                            link.getAttribute("href") ===
                            "#" + entry.target.id
                        ) {

                            link.classList.add("active");

                        }

                    });

                });

            },
            {
                root: null,
                threshold: 0.25,
                rootMargin: "-80px 0px -45% 0px"
            }
        );

        sections.forEach(function (section) {

            observer.observe(section);

        });

    }

});
