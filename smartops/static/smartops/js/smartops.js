document.addEventListener("DOMContentLoaded", function () {

    const app = document.getElementById("soApp");
    const sidebar = document.getElementById("soSidebar");
    const overlay = document.getElementById("soOverlay");

    const menuButton = document.getElementById("soMenuButton");
    const closeButton = document.getElementById("soSidebarClose");

    const sidebarToggle = document.getElementById("soSidebarToggle");
    const toggleIcon = document.getElementById("soToggleIcon");

    if (!app || !sidebar) return;

    const mobileBreakpoint = 760;

    /* ======================================
       Desktop Sidebar
    ====================================== */

    function toggleDesktopSidebar() {

        const isHidden = app.classList.toggle("sidebar-collapsed");

        sidebarToggle.setAttribute(
            "aria-expanded",
            String(!isHidden)
        );

        sidebarToggle.setAttribute(
            "aria-label",
            isHidden ? "إظهار القائمة" : "إخفاء القائمة"
        );

        sidebarToggle.setAttribute(
            "title",
            isHidden ? "إظهار القائمة" : "إخفاء القائمة"
        );

        if (toggleIcon) {
            toggleIcon.textContent = isHidden ? "⇥" : "⇤";
        }

    }

    if (sidebarToggle) {
        sidebarToggle.addEventListener(
            "click",
            toggleDesktopSidebar
        );
    }

    /* ======================================
       Mobile Sidebar
    ====================================== */

    function openMobileSidebar() {

        sidebar.classList.add("so-sidebar-open");

        if (overlay) {
            overlay.classList.add("so-overlay-visible");
        }

        document.body.style.overflow = "hidden";

        if (menuButton) {
            menuButton.setAttribute("aria-expanded", "true");
            menuButton.setAttribute("aria-label", "إغلاق القائمة");
        }

    }

    function closeMobileSidebar() {

        sidebar.classList.remove("so-sidebar-open");

        if (overlay) {
            overlay.classList.remove("so-overlay-visible");
        }

        document.body.style.overflow = "";

        if (menuButton) {
            menuButton.setAttribute("aria-expanded", "false");
            menuButton.setAttribute("aria-label", "فتح القائمة");
        }

    }

    if (menuButton) {
        menuButton.addEventListener(
            "click",
            openMobileSidebar
        );
    }

    if (closeButton) {
        closeButton.addEventListener(
            "click",
            closeMobileSidebar
        );
    }

    if (overlay) {
        overlay.addEventListener(
            "click",
            closeMobileSidebar
        );
    }

    /* Close mobile sidebar after navigation */
    sidebar.querySelectorAll("a").forEach(function (link) {

        link.addEventListener("click", function () {

            if (window.innerWidth <= mobileBreakpoint) {
                closeMobileSidebar();
            }

        });

    });

    /* Escape key */
    document.addEventListener("keydown", function (event) {

        if (event.key === "Escape") {
            closeMobileSidebar();
        }

    });

    /* Reset mobile state when resizing */
    window.addEventListener("resize", function () {

        if (window.innerWidth > mobileBreakpoint) {
            closeMobileSidebar();
        }

    });

});