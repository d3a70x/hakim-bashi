import { createClient } from "./api.mjs";
import { booking } from "./booking.mjs";
import { clinicalSettings, examination, prescription } from "./clinical.mjs";
import { invoice, invoices, pharmacy } from "./inventory.mjs";
import {
    home,
    login,
    myAppointments,
    myPrescriptions,
    pending,
    portal,
    profile,
    recovery,
    register,
    visits,
} from "./patient.mjs";
import {
    accounts,
    appointments,
    dashboard,
    patientRecord,
    records,
    schedule,
    settings,
} from "./staff.mjs";
import {
    brand,
    date,
    dayISO,
    e,
    empty,
    errorText,
    icon,
    link,
    notify,
} from "./ui.mjs";

const api = createClient(
    document.documentElement.dataset.api,
    window.sessionStorage,
);
const root = document.getElementById("app");
const modal = document.getElementById("modal");
const publicPages = {
    "/": home,
    "/login": login,
    "/register": register,
    "/recovery": recovery,
    "/pending": pending,
    "/admin/login": login,
};
const portalPages = {
    "/portal": portal,
    "/portal/book": booking,
    "/portal/appointments": myAppointments,
    "/portal/visits": visits,
    "/portal/recommendations": visits,
    "/portal/prescriptions": myPrescriptions,
    "/portal/profile": profile,
    "/portal/billing": invoices,
    "/portal/invoice": invoice,
};
const staffPages = {
    "/staff": dashboard,
    "/staff/book": booking,
    "/staff/appointments": appointments,
    "/staff/schedule": schedule,
    "/staff/patients": records,
    "/staff/patient": patientRecord,
    "/staff/accounts": accounts,
    "/staff/exam": examination,
    "/staff/prescription": prescription,
    "/staff/pharmacy": pharmacy,
    "/staff/billing": invoices,
    "/staff/invoice": invoice,
    "/staff/settings": settings,
    "/staff/clinical-settings": clinicalSettings,
};
const clinicianOnly = new Set([
    "/staff/exam",
    "/staff/prescription",
    "/staff/clinical-settings",
    "/staff/settings",
]);
const portalNav = [
    ["/portal", "خانه", "home"],
    ["/portal/book", "رزرو نوبت", "calendar"],
    ["/portal/appointments", "نوبت‌های من", "calendar"],
    ["/portal/visits", "سوابق", "tray"],
    ["/portal/prescriptions", "نسخه‌ها", "file"],
    ["/portal/billing", "صورتحساب‌ها", "finance"],
    ["/portal/profile", "پروفایل", "person"],
];
const staffNav = [
    [
        "مطب",
        [
            ["/staff", "داشبورد", "home"],
            ["/staff/appointments", "تقویم نوبت‌ها", "calendar"],
            ["/staff/schedule", "برنامه کاری", "settings"],
        ],
    ],
    [
        "بیماران",
        [
            ["/staff/patients", "لیست بیماران", "person"],
            ["/staff/accounts", "درخواست‌های عضویت", "tray"],
        ],
    ],
    [
        "داروخانه و مالی",
        [
            ["/staff/pharmacy", "داروخانه", "medicine"],
            ["/staff/billing", "صورتحساب‌ها", "finance"],
        ],
    ],
    [
        "تنظیمات",
        [
            ["/staff/clinical-settings", "تنظیمات بالینی", "file"],
            ["/staff/settings", "تنظیمات مطب", "settings"],
        ],
    ],
];
let generation = 0;
const navItem = ([to, label, glyph], active) =>
    `<a href="#${to}" class="nav-link" ${to === active ? 'aria-current="page"' : ""}>${icon(glyph)}${e(label)}</a>`;
function activeNav(path) {
    return (
        {
            "/staff/book": "/staff/appointments",
            "/staff/patient": "/staff/patients",
            "/staff/exam": "/staff/patients",
            "/staff/prescription": "/staff/patients",
            "/staff/invoice": "/staff/billing",
            "/portal/invoice": "/portal/billing",
            "/portal/recommendations": "/portal/visits",
        }[path] || path
    );
}
function makePublic() {
    const who = api.session()?.role;
    root.innerHTML = `<header class="public-head">${brand()}<nav class="actions" aria-label="حساب">
    ${who ? link(who === "PATIENT" ? "/portal" : "/staff", "پنل کاربری", true) : link("/login", "ورود بیماران")}</nav></header>
    <main class="public-content" id="content" tabindex="-1"></main>
    <footer class="public-foot"><span>مطب طب سنتی حکیم‌باشی</span>${who && who !== "PATIENT" ? link("/staff", "پنل مدیریت") : link("/admin/login", "ورود مدیریت")}</footer>`;
}
function makeShell(staff, path, role) {
    const groups = staff ? staffNav : [["پنل بیمار", portalNav]];
    const active = activeNav(path);
    const items = groups
        .map(
            ([title, links]) =>
                `<div class="nav-group"><small>${e(title)}</small>${links
                    .filter(
                        ([to]) =>
                            (role !== "DOCTOR" || to !== "/staff/accounts") &&
                            (role !== "RECEPTIONIST" || !clinicianOnly.has(to)),
                    )
                    .map((item) => navItem(item, active))
                    .join("")}</div>`,
        )
        .join("");
    const exit =
        '<button type="button" class="btn ghost" data-logout>' +
        icon("exit") +
        "خروج از حساب</button>";
    root.innerHTML = `<div class="shell"><aside class="sidebar" id="sidebar">${brand()}<nav aria-label="ناوبری اصلی">${items}</nav><div class="sidebar-footer">${exit}</div></aside>
    <main class="main"><header class="topbar"><div class="topbar-mobile"><button class="btn ghost" type="button" aria-expanded="false" aria-controls="sidebar" aria-label="منو" data-menu>${icon("menu")}</button>${brand()}</div>
    <span class="desktop-only">${staff ? "پنل کارکنان مطب" : "پنل بیمار"}</span><span class="small">${e(date(dayISO()))}</span></header>
    <div id="content" tabindex="-1"></div></main>
    ${staff ? "" : `<nav class="mobile-nav" aria-label="ناوبری موبایل">${[0, 1, 3, 4, 6].map((i) => navItem(portalNav[i], active)).join("")}</nav>`}</div>`;
    const toggle = root.querySelector("[data-menu]"),
        sidebar = root.querySelector(".sidebar");
    const setOpen = (open) => {
        sidebar.classList.toggle("open", open);
        toggle.setAttribute("aria-expanded", String(open));
        if (open) sidebar.querySelector("nav a")?.focus();
    };
    toggle.onclick = () => setOpen(!sidebar.classList.contains("open"));
    sidebar.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            setOpen(false);
            toggle.focus();
        }
    });
    root.querySelector(".main").addEventListener("click", (event) => {
        if (
            !event.target.closest("[data-menu]") &&
            sidebar.classList.contains("open")
        )
            setOpen(false);
    });
    root.querySelector("[data-logout]").onclick = async () => {
        try {
            await api.logout();
        } catch {
            notify("نشست محلی بسته شد. ارتباط با سرور برقرار نشد.");
        }
        go(staff ? "/admin/login" : "/login");
    };
}
function go(path, force = false) {
    const target = "#" + path;
    if (location.hash !== target) {
        location.hash = target;
    } else if (force) render();
}
function destination() {
    const hash = location.hash.slice(1);
    return hash.startsWith("/") ? hash : location.pathname;
}
async function render() {
    const seq = ++generation;
    if (modal.open) modal.close();
    const target = destination();
    const url = new URL(target, location.origin);
    const path = url.pathname;
    const role = api.session()?.role;
    const staff = Object.hasOwn(staffPages, path),
        patient = Object.hasOwn(portalPages, path);
    if (staff && (!role || role === "PATIENT")) {
        go("/admin/login");
        return;
    }
    if (patient && role !== "PATIENT") {
        go("/login?next=" + encodeURIComponent(target));
        return;
    }
    if (
        staff &&
        ((role === "DOCTOR" && path === "/staff/accounts") ||
            (role === "RECEPTIONIST" && clinicianOnly.has(path)))
    ) {
        go("/staff");
        return;
    }
    if (staff || patient) makeShell(staff, path, role);
    else makePublic();
    const view = root.querySelector("#content");
    view.innerHTML =
        '<section class="card"><p class="muted" role="status">در حال بارگذاری…</p></section>';
    scrollTo(0, 0);
    const page = (staff ? staffPages : patient ? portalPages : publicPages)[
        path
    ];
    try {
        if (
            typeof page !== "function" ||
            (!staff && !patient && !Object.hasOwn(publicPages, path))
        ) {
            view.innerHTML = `<section class="card">${empty("صفحه پیدا نشد", "", link("/", "صفحه اصلی", true))}</section>`;
        } else
            await page({ view, api, go, path, params: url.searchParams, role });
        if (seq === generation && location.hash)
            view.focus({ preventScroll: true });
    } catch (error) {
        if (seq !== generation) return;
        if ((staff || patient) && error.status === 401) {
            api.clear();
            notify("نشست شما پایان یافته است. دوباره وارد شوید.");
            go(staff ? "/admin/login" : "/login");
            return;
        }
        view.innerHTML = `<section class="card error-box stack" role="alert"><h1>نمایش صفحه ممکن نشد</h1><p>${e(errorText(error))}</p><div class="actions"><button type="button" class="btn" data-retry>تلاش دوباره</button>${link(staff ? "/staff" : patient ? "/portal" : "/", "بازگشت")}</div></section>`;
        view.querySelector("[data-retry]").onclick = render;
    }
}
document.querySelector(".skip").addEventListener("click", (event) => {
    event.preventDefault();
    document.getElementById("content")?.focus();
});
window.addEventListener("hashchange", render);
render();
