
document.addEventListener("DOMContentLoaded", function () {

    const sidebar = document.getElementById("sidebar");

    const menuButton = document.getElementById("menuButton");

    const overlay = document.getElementById("sidebarOverlay");

    if (!sidebar || !menuButton || !overlay) {
        return;
    }

    function openSidebar() {

        sidebar.classList.add("open");
        overlay.classList.add("active");

        menuButton.setAttribute("aria-expanded", "true");

    }

    function closeSidebar() {

        sidebar.classList.remove("open");
        overlay.classList.remove("active");

        menuButton.setAttribute("aria-expanded", "false");

    }

    menuButton.addEventListener("click", function () {

        if (sidebar.classList.contains("open")) {
            closeSidebar();
        } else {
            openSidebar();
        }

    });

    overlay.addEventListener("click", closeSidebar);

    document.addEventListener("keydown", function (event) {

        if (event.key === "Escape") {
            closeSidebar();
        }

    });

    window.addEventListener("resize", function () {

        if (window.innerWidth > 900) {
            closeSidebar();
        }

    });

});
