import { query } from "./api.mjs";
import {
    addDays,
    badge,
    button,
    cardHead,
    check,
    data,
    date,
    dayISO,
    digits,
    e,
    edit,
    empty,
    field,
    form,
    getFile,
    head,
    icon,
    link,
    marriage,
    name,
    notify,
    num,
    onSubmit,
    pathLink,
    statusLabel,
    time,
    useActions,
    userError,
    visitNames,
} from "./ui.mjs";

const mobile = (value) => digits(value.trim()).replace(/[\s-]/g, "");
function validMobile(value) {
    const clean = mobile(value);
    if (!/^(?:09|\+989|989)\d{9}$/.test(clean))
        throw userError(
            "شماره همراه ایرانی را وارد کنید، مانند ۰۹۱۲۳۴۵۶۷۸۹.",
            "mobile",
        );
    return clean;
}
function password(value, repeat) {
    if (value.length < 12)
        throw userError("رمز عبور باید دست‌کم ۱۲ نویسه داشته باشد.");
    if (repeat !== undefined && value !== repeat)
        throw userError("رمز عبور و تکرار آن یکسان نیستند.");
    return value;
}
const mobileField = (label = "شماره همراه") =>
    field(label, "mobile", "", {
        type: "tel",
        dir: "ltr",
        autocomplete: "tel",
        required: true,
        placeholder: "0912…",
        maxLength: 16,
    });
const passwordField = (
    label,
    key = "password",
    autocomplete = "new-password",
) =>
    field(label, key, "", {
        type: "password",
        dir: "ltr",
        autocomplete,
        required: true,
        maxLength: 200,
    });
const otpField = () =>
    field("کد شش رقمی پیامک", "code", "", {
        required: true,
        dir: "ltr",
        inputmode: "numeric",
        autocomplete: "one-time-code",
        maxLength: 6,
    });
const identity = (row = {}) =>
    [
        field("نام", "first_name", row.first_name, {
            required: true,
            maxLength: 100,
            autocomplete: "given-name",
        }),
        field("نام خانوادگی", "last_name", row.last_name, {
            required: true,
            maxLength: 100,
            autocomplete: "family-name",
        }),
        field("وضعیت تأهل", "marital_status", row.marital_status, {
            options: marriage,
        }),
        field("نام معرف (اختیاری)", "referrer_name", row.referrer_name, {
            maxLength: 200,
        }),
    ].join("");
function switchPassword(el) {
    el.querySelector("[data-reveal]")?.addEventListener("click", (event) => {
        const field = el.querySelector('input[name="password"]');
        const show = field.type === "password";
        field.type = show ? "text" : "password";
        event.currentTarget.textContent = show ? "پنهان‌کردن رمز" : "نمایش رمز";
        event.currentTarget.setAttribute("aria-pressed", String(show));
    });
}
function authPage(view, title, lead, content, footer) {
    view.innerHTML = `<section class="auth"><div class="card"><span class="glyph">${icon("person")}</span><h1>${e(title)}</h1><p class="muted">${e(lead)}</p>${content}<div class="section-gap small stack">${footer || ""}</div></div></section>`;
}
export function home({ view, api }) {
    const patient = api.session()?.role === "PATIENT";
    const signedIn = Boolean(api.session());
    view.innerHTML = `<section class="hero"><div><p class="eyebrow">مطب طب سنتی حکیم‌باشی</p><h1>نوبت‌تان را <span>آسان رزرو کنید</span></h1><p>زمان مراجعهٔ حضوری یا مشاورهٔ تلفنی را انتخاب کنید. نوبت‌ها، سوابق و نسخه‌ها در حساب شما در دسترس‌اند.</p><div class="actions">${link("/portal/book", "رزرو نوبت", true, "calendar")}${link(patient ? "/portal/appointments" : signedIn ? "/staff" : "/login", patient ? "نوبت‌های من" : signedIn ? "پنل مدیریت" : "ورود بیماران")}</div></div><div class="hero-art" aria-hidden="true"><img src="/clinic-assets/icon.svg" alt="" width="64" height="64"></div></section>
  <div class="grid3 section-gap">${[
      [
          "calendar",
          "رزرو آنلاین",
          "روز و ساعت مراجعه را از تقویم شمسی انتخاب کنید.",
      ],
      [
          "file",
          "نسخه‌ها و سوابق",
          "نسخه‌ها و توصیه‌های ثبت‌شدهٔ پزشک را در پنل بیمار ببینید.",
      ],
      ["person", "حساب بیمار", "برای نخستین مراجعه درخواست عضویت ثبت کنید."],
  ]
      .map(
          ([glyph, title, copy]) =>
              `<section class="card stack"><span class="glyph">${icon(glyph)}</span><h2>${title}</h2><p class="muted">${copy}</p></section>`,
      )
      .join("")}</div>`;
}
export function login({ view, api, go, path, params }) {
    const staff = path === "/admin/login";
    const id = staff
        ? field("نام کاربری", "username", "", {
              required: true,
              dir: "ltr",
              autocomplete: "username",
              maxLength: 80,
          })
        : mobileField();
    authPage(
        view,
        staff ? "ورود مدیریت" : "ورود بیماران",
        staff
            ? "ویژهٔ پزشکان، پذیرش و مدیران مطب"
            : "برای رزرو نوبت و مشاهدهٔ سوابق وارد شوید.",
        form(
            id +
                passwordField("رمز عبور", "password", "current-password") +
                `<div class="row wrap">${button("نمایش رمز", "ghost", 'data-reveal aria-pressed="false"')}${pathLink(staff ? "/recovery?staff=1" : "/recovery", "فراموشی رمز عبور")}</div>`,
            staff ? "ورود به پنل مدیریت" : "ورود به حساب کاربری",
        ),
        staff
            ? pathLink("/login", "ورود بیماران")
            : `<span>حساب ندارید؟ ${pathLink("/register", "ثبت درخواست عضویت")}</span>`,
    );
    switchPassword(view);
    onSubmit(view.querySelector("form"), async (data) => {
        await api.login(staff, {
            ...(staff
                ? { username: data.username.trim() }
                : { mobile: validMobile(data.mobile) }),
            password: data.password,
        });
        const target = params.get("next");
        go(
            staff
                ? "/staff"
                : target?.startsWith("/portal/")
                  ? target
                  : "/portal",
        );
    });
}
export function register({ view, api, go }) {
    const fields = `<div class="form-grid">${identity()}${mobileField()}${field("تاریخ تولد شمسی", "birth_date", "", { required: true, dir: "ltr", inputmode: "numeric", placeholder: "۱۳۷۰-۰۱-۰۱", maxLength: 10 })}${passwordField("رمز عبور")}${passwordField("تکرار رمز عبور", "password_confirmation")}</div><p class="muted small">رمز عبور باید دست‌کم ۱۲ نویسه داشته باشد. ورود پس از تأیید مطب فعال می‌شود.</p>`;
    authPage(
        view,
        "ثبت‌نام بیمار",
        "اطلاعات لازم برای بررسی عضویت را وارد کنید.",
        form(fields, "ثبت درخواست عضویت"),
        pathLink("/login", "بازگشت به ورود بیماران"),
    );
    onSubmit(view.querySelector("form"), async (row) => {
        await api.json("/auth/patients/register", {
            public: true,
            method: "POST",
            body: {
                ...row,
                mobile: validMobile(row.mobile),
                birth_date: digits(row.birth_date).replaceAll("/", "-"),
                password: password(row.password, row.password_confirmation),
                marital_status: row.marital_status || null,
                referrer_name: row.referrer_name || null,
            },
        });
        go("/pending");
    });
}
export function pending({ view }) {
    authPage(
        view,
        "درخواست عضویت ثبت شد",
        "درخواست شما در انتظار بررسی مطب است. پس از تأیید می‌توانید وارد حساب خود شوید.",
        '<div class="section-gap">' + badge("PENDING") + "</div>",
        link("/login", "بازگشت به ورود", true),
    );
}
export function recovery({ view, api, params, go }) {
    const back = params.get("staff") ? "/admin/login" : "/login";
    authPage(
        view,
        "بازیابی رمز عبور",
        "شمارهٔ همراه ثبت‌شده در حساب را وارد کنید.",
        form(mobileField(), "ارسال کد تأیید"),
        pathLink(back, "بازگشت به ورود"),
    );
    const start = () =>
        go("/recovery" + (params.get("staff") ? "?staff=1" : ""), true);
    onSubmit(view.querySelector("form"), async ({ mobile }) => {
        const phone = validMobile(mobile);
        await api.json("/auth/recovery/request", {
            public: true,
            method: "POST",
            body: { mobile: phone },
        });
        authPage(
            view,
            "کد تأیید و رمز جدید",
            "اگر حساب واجد شرایط باشد، کد تأیید به شمارهٔ ثبت‌شده ارسال می‌شود.",
            form(
                otpField() +
                    passwordField("رمز جدید", "new_password") +
                    passwordField("تکرار رمز جدید", "repeat"),
                "ثبت رمز جدید",
            ) +
                button(
                    "تغییر شماره یا دریافت دوباره کد",
                    "ghost",
                    "data-restart",
                ),
            pathLink(back, "بازگشت به ورود"),
        );
        view.querySelector("[data-restart]").onclick = start;
        onSubmit(
            view.querySelector("form"),
            async ({ code, new_password, repeat }) => {
                await api.json("/auth/recovery/complete", {
                    public: true,
                    method: "POST",
                    body: {
                        mobile: phone,
                        code: digits(code),
                        new_password: password(new_password, repeat),
                    },
                });
                notify("رمز عبور تغییر کرد.");
                go(back);
            },
        );
    });
}
export async function portal({ view, api }) {
    const [profile, upcoming, exams] = await Promise.all([
        api.json("/patients/me/profile").catch((error) => {
            if (error.status === 404) return null;
            throw error;
        }),
        api.json(
            query("/appointments", {
                start: dayISO(),
                calendar: "gregorian",
                limit: 50,
            }),
        ),
        api.json("/examinations/me"),
    ]);
    const next = upcoming.items.find(
        (row) =>
            new Date(row.starts_at) >= new Date() &&
            ["PENDING", "CONFIRMED", "CHECKED_IN"].includes(row.status),
    );
    const recent = exams[0];
    const tiles = [
        ["/portal/appointments", "نوبت‌های من", "calendar"],
        ["/portal/visits", "سوابق مراجعات", "tray"],
        ["/portal/prescriptions", "نسخه‌های من", "file"],
        ["/portal/billing", "صورتحساب‌ها", "finance"],
        ["/portal/profile", "پروفایل من", "person"],
    ];
    view.innerHTML = `<section class="welcome card row wrap"><div><span class="muted">پنل بیمار</span><h1>${profile ? `سلام، ${e(profile.first_name)}` : "به حکیم‌باشی خوش آمدید"}</h1></div>${link("/portal/book", "رزرو نوبت", true, "add")}</section>
  ${profile ? "" : `<p class="note section-gap">پرونده‌ای به حساب شما متصل نشده است. برای رزرو و مشاهدهٔ سوابق، از پذیرش بخواهید پرونده را به حساب شما متصل کند.</p>`}
  <div class="grid2 section-gap"><section class="card">${cardHead("نوبت پیش‌رو")}${next ? appointmentLine(next) : empty("نوبتی در پیش ندارید", "", link("/portal/book", "رزرو نوبت"))}</section>
  <section class="card">${cardHead("آخرین مراجعه")}${recent ? `<p><strong>${e(date(recent.visit_at))}</strong></p><p class="muted">${e(recent.doctor_name)} · ${e(visitNames[recent.visit_type])}</p>${pathLink("/portal/visits", "مشاهدهٔ سوابق")}` : empty("سابقه‌ای ثبت نشده است")}</section></div>
  <nav aria-label="دسترسی سریع" class="grid3 section-gap">${tiles.map(([path, label, glyph]) => `<a class="card nav-link" href="#${path}"><span class="glyph">${icon(glyph)}</span><strong>${e(label)}</strong></a>`).join("")}</nav>`;
}
export function appointmentLine(row, extra = "") {
    return `<div class="row wrap line-row"><div><strong>${e(date(row.starts_at))} · ${e(time(row.starts_at))}</strong><p class="muted small">${e(row.doctor_name)} · ${e(visitNames[row.visit_type])} · نوبت ${num(row.id)}</p></div><div class="actions">${badge(row.status)}${extra}</div></div>`;
}
export async function myAppointments({ view, api, params, go }) {
    const past = params.get("period") === "past";
    const offset = Math.max(0, Number(params.get("offset")) || 0);
    const today = dayISO();
    const day = past ? { end: addDays(today, -1) } : { start: today };
    const page = await api.json(
        query("/appointments", {
            ...day,
            calendar: "gregorian",
            limit: 20,
            offset,
        }),
    );
    const editable = (row) =>
        ["PENDING", "CONFIRMED"].includes(row.status) &&
        new Date(row.starts_at) > new Date();
    view.innerHTML =
        head(
            "نوبت‌های من",
            "زمان مراجعه و وضعیت نوبت‌های ثبت‌شده.",
            link("/portal/book", "رزرو نوبت", true, "add"),
        ) +
        `<section class="card"><nav class="actions card-head" aria-label="بازه نوبت‌ها">${link("/portal/appointments", "نوبت‌های امروز و بعد", !past)}${link("/portal/appointments?period=past", "نوبت‌های گذشته", past)}</nav>
    ${page.items.map((row) => appointmentLine(row, editable(row) ? link(`/portal/book?appointment=${row.id}`, "تغییر زمان") + button("لغو نوبت", "danger", data(row.id, "cancel")) : "")).join("") || empty("نوبتی در این بازه ثبت نشده است")}
    ${pager("/portal/appointments", offset, page.total, 20, past ? { period: "past" } : {})}</section>`;
    useActions(view, (_, id) =>
        edit(
            "لغو نوبت",
            field("دلیل لغو (اختیاری)", "reason", "", ""),
            "تأیید لغو",
            async ({ reason }) => {
                await api.json(`/appointments/${id}/cancel`, {
                    method: "POST",
                    body: { reason: reason || null },
                });
                notify("نوبت لغو شد.");
                go(location.hash.slice(1), true);
            },
        ),
    );
}
export function pager(path, offset, total, limit, params = {}) {
    if (total <= limit && offset === 0) return "";
    return `<nav class="actions section-gap" aria-label="صفحه‌بندی">${offset ? link(query(path, { ...params, offset: Math.max(0, offset - limit) }), "صفحه قبل") : ""}
  <span class="muted small">${num(total)} مورد</span>${offset + limit < total ? link(query(path, { ...params, offset: offset + limit }), "صفحه بعد") : ""}</nav>`;
}
const temperamentLabels = {
    DAMAVI: "دموی",
    SAFRAVI: "صفراوی",
    BALGHAMI: "بلغمی",
    SODAVI: "سوداوی",
};
const recommendationLabels = {
    DIETARY_RESTRICTION: "پرهیزهای غذایی",
    DIETARY_RECOMMENDATION: "توصیه‌های غذایی",
    LIFESTYLE: "توصیه‌های سبک زندگی",
};
export { temperamentLabels, recommendationLabels };
export async function visits({ view, api, path }) {
    const rows = await api.json("/examinations/me");
    const recommendationsOnly = path.endsWith("/recommendations");
    const entries = recommendationsOnly
        ? rows.filter((row) => row.treatment_recommendations.length)
        : rows;
    view.innerHTML =
        head(
            recommendationsOnly ? "پرهیزها و توصیه‌ها" : "سوابق مراجعات",
            "اطلاعات ثبت‌شده توسط پزشک.",
            link(
                recommendationsOnly
                    ? "/portal/visits"
                    : "/portal/recommendations",
                recommendationsOnly ? "سوابق مراجعات" : "پرهیزها و توصیه‌ها",
            ),
        ) +
        `<div class="stack">${
            entries
                .map(
                    (
                        row,
                    ) => `<details class="card"><summary>${e(date(row.visit_at))} · ${e(row.doctor_name)} · ${e(visitNames[row.visit_type])}</summary>
    <div class="stack">${
        recommendationsOnly
            ? ""
            : [
                  ["علت مراجعه", row.reason],
                  ["نتیجه معاینه", row.observations],
                  ["تشخیص", row.diagnosis],
                  ["یادداشت پزشک", row.patient_notes],
                  [
                      "تاریخ پیگیری",
                      row.follow_up_date ? date(row.follow_up_date) : null,
                  ],
              ]
                  .filter(([, v]) => v)
                  .map(
                      ([label, v]) =>
                          `<div><h3>${label}</h3><p>${e(v)}</p></div>`,
                  )
                  .join("")
    }
    ${row.primary_temperament ? `<p>مزاج ثبت‌شده: ${e(temperamentLabels[row.primary_temperament])}</p>` : ""}
    ${Object.entries(recommendationLabels)
        .map(([category, label]) => {
            const items = row.treatment_recommendations.filter(
                (item) => item.category === category,
            );
            return items.length
                ? `<div><h3>${label}</h3><ul>${items.map((item) => `<li>${e(item.text)}</li>`).join("")}</ul></div>`
                : "";
        })
        .join("")}</div></details>`,
                )
                .join("") ||
            `<section class="card">${empty(recommendationsOnly ? "توصیه‌ای ثبت نشده است" : "سابقه‌ای ثبت نشده است")}</section>`
        }</div>`;
}
export function medicationDetails(item) {
    return `<div class="line-row"><h3>${e(item.medication_name)} · ${num(item.quantity)}</h3><p class="muted">${[item.dosage, item.frequency, item.timing, item.duration_days ? `${num(item.duration_days)} روز` : null, item.administration_method].filter(Boolean).map(e).join(" · ")}</p>${item.instructions ? `<p>${e(item.instructions)}</p>` : ""}</div>`;
}
export async function myPrescriptions({ view, api }) {
    const rows = await api.json("/prescriptions/me");
    view.innerHTML =
        head("نسخه‌های من", "نسخه‌های نهایی و روش مصرف ثبت‌شده برای شما.") +
        `<div class="stack">${
            rows
                .map(
                    (
                        row,
                    ) => `<details class="card"><summary><bdi>${e(row.prescription_number)}</bdi> · ${e(date(row.created_at))}</summary>${row.notes ? `<p>${e(row.notes)}</p>` : ""}
    ${row.items.map(medicationDetails).join("")}<div class="actions section-gap">${button("دانلود نسخه PDF", "", data(row.id, "pdf"))}</div></details>`,
                )
                .join("") ||
            `<section class="card">${empty("نسخه‌ای برای نمایش وجود ندارد")}</section>`
        }</div>`;
    useActions(view, async (_, id) =>
        getFile(
            await api.pdf(`/prescriptions/${id}/pdf`),
            `prescription-${id}.pdf`,
        ),
    );
}
export async function profile({ view, api, go }) {
    const [row, prefs] = await Promise.all([
        api.json("/patients/me/profile").catch((err) => {
            if (err.status === 404) return null;
            throw err;
        }),
        api.json("/patients/me/preferences"),
    ]);
    view.innerHTML =
        head("پروفایل من", "اطلاعات حساب و تنظیمات اعلان‌ها.") +
        `<div class="grid2"><section class="card">${cardHead("اطلاعات پرونده")}${
            row
                ? `<p class="muted">شماره پرونده <bdi>${e(row.record_number)}</bdi> · ${e(date(row.birth_date))}</p>
    <p class="muted">شماره همراه <bdi>${e(row.mobile || "—")}</bdi></p>
    <div class="section-gap" data-profile>${form(`<div class="form-grid">${identity(row)}</div>`, "ذخیره اطلاعات")}</div>`
                : empty(
                      "پرونده به حساب متصل نشده است",
                      "برای اتصال پرونده با پذیرش مطب تماس بگیرید.",
                  )
        }</section>
    <section class="card">${cardHead("اعلان‌ها")}<div data-prefs>${form(check("یادآوری نوبت", "appointment_reminders", prefs.appointment_reminders) + check("به‌روزرسانی نسخه", "prescription_updates", prefs.prescription_updates), "ذخیره تنظیمات")}</div><hr class="divider">
    <div class="actions">${button("تغییر رمز", "", data(0, "password"))}${button("تغییر شماره همراه", "", data(0, "mobile"))}</div></section></div>`;
    const formEl = view.querySelector("[data-profile] form");
    if (formEl)
        onSubmit(formEl, async (values) => {
            await api.json("/patients/me/profile", {
                method: "PATCH",
                body: {
                    ...values,
                    marital_status: values.marital_status || null,
                    referrer_name: values.referrer_name || null,
                },
            });
            notify("اطلاعات ذخیره شد.");
        });
    onSubmit(view.querySelector("[data-prefs] form"), async (inputs) => {
        await api.json("/patients/me/preferences", {
            method: "PUT",
            body: {
                appointment_reminders: Boolean(inputs.appointment_reminders),
                prescription_updates: Boolean(inputs.prescription_updates),
            },
        });
        notify("تنظیمات ذخیره شد.");
    });
    useActions(view, (action) => {
        if (action === "password")
            edit(
                "تغییر رمز عبور",
                passwordField(
                    "رمز فعلی",
                    "current_password",
                    "current-password",
                ) +
                    passwordField("رمز جدید", "new_password") +
                    passwordField("تکرار رمز جدید", "repeat"),
                "ذخیره",
                async (input) => {
                    await api.json("/auth/change-password", {
                        method: "POST",
                        body: {
                            current_password: input.current_password,
                            new_password: password(
                                input.new_password,
                                input.repeat,
                            ),
                        },
                    });
                    api.clear();
                    notify("رمز عبور تغییر کرد. دوباره وارد شوید.");
                    go("/login");
                },
            );
        if (action === "mobile")
            edit(
                "تغییر شماره همراه",
                mobileField("شماره همراه جدید"),
                "ارسال کد",
                async (input) => {
                    await api.json("/auth/mobile-change/request", {
                        method: "POST",
                        body: { mobile: validMobile(input.mobile) },
                    });
                    setTimeout(
                        () =>
                            edit(
                                "تأیید شماره همراه",
                                otpField(),
                                "تأیید",
                                async ({ code }) => {
                                    await api.json(
                                        "/auth/mobile-change/verify",
                                        {
                                            method: "POST",
                                            body: { code: digits(code) },
                                        },
                                    );
                                    notify("شماره همراه تغییر کرد.");
                                    go("/portal/profile", true);
                                },
                            ),
                        0,
                    );
                },
            );
    });
}
