import { query } from "./api.mjs";
import { appointmentLine, pager } from "./patient.mjs";
import {
    addDays,
    badge,
    blank,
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
    submit,
    table,
    toman,
    useActions,
    visitNames,
    visitOptions,
    weekdays,
} from "./ui.mjs";

const staffRoles = [
    ["DOCTOR", "پزشک"],
    ["RECEPTIONIST", "پذیرش"],
];
const appointmentStatuses = [
    "PENDING",
    "CONFIRMED",
    "CHECKED_IN",
    "COMPLETED",
    "CANCELLED",
    "NO_SHOW",
];
const accountStatuses = ["PENDING", "APPROVED", "REJECTED", "SUSPENDED"];
const statusOptions = (items) => [
    ["", "همه وضعیت‌ها"],
    ...items.map((s) => [s, statusLabel(s)]),
];
const offset = (params) => Math.max(0, Number(params.get("offset")) || 0);
const reload = (go) => go(location.hash.slice(1), true);
const noteField = (label = "دلیل (اختیاری)", required = false) =>
    field(label, "reason", "", { type: "textarea", maxLength: 500, required });

function appointmentActions(row, role) {
    const keys = {
        PENDING: [
            ["confirm", "تأیید"],
            ["cancel", "لغو"],
        ],
        CONFIRMED: [
            ["check-in", "پذیرش بیمار"],
            ["cancel", "لغو"],
        ],
        CHECKED_IN: [
            ...(role === "RECEPTIONIST" ? [] : [["complete", "تکمیل"]]),
            ["no-show", "عدم مراجعه"],
        ],
    };
    return (
        (keys[row.status] || [])
            .map(([key, title]) =>
                button(
                    title,
                    key === "cancel" ? "danger compact" : "compact",
                    data(row.id, key),
                ),
            )
            .join("") +
        (["CONFIRMED", "PENDING"].includes(row.status)
            ? link(`/staff/book?appointment=${row.id}`, "تغییر زمان")
            : "") +
        (role !== "RECEPTIONIST" &&
        ["CHECKED_IN", "COMPLETED"].includes(row.status)
            ? link(
                  `/staff/exam?patient=${row.patient_id}&appointment=${row.id}`,
                  "معاینه",
              )
            : "")
    );
}
function handleAppointments({ view, api, go }) {
    useActions(view, (action, id) => {
        const labels = {
            confirm: "تأیید نوبت",
            "check-in": "پذیرش بیمار",
            complete: "تکمیل نوبت",
            "no-show": "ثبت عدم مراجعه",
            cancel: "لغو نوبت",
        };
        if (!labels[action]) return;
        edit(
            labels[action],
            action === "cancel"
                ? noteField()
                : "<p>وضعیت نوبت پس از تأیید تغییر می‌کند.</p>",
            "تأیید",
            async ({ reason }) => {
                await api.json(`/appointments/${id}/${action}`, {
                    method: "POST",
                    ...(action === "cancel"
                        ? { body: { reason: blank(reason) } }
                        : {}),
                });
                notify("وضعیت نوبت به‌روز شد.");
                reload(go);
            },
        );
    });
}
export async function dashboard(ctx) {
    const { view, api, role } = ctx;
    const [bookings, metrics] = await Promise.all([
        api.json(
            query("/appointments", {
                start: dayISO(),
                end: dayISO(),
                calendar: "gregorian",
                limit: 15,
            }),
        ),
        role === "RECEPTIONIST" ? null : api.json("/admin/dashboard"),
    ]);
    const stats = metrics && [
        ["نوبت امروز", metrics.today_appointments, "calendar"],
        ["پرونده بیماران", metrics.total_patients, "person"],
        ["درخواست عضویت", metrics.pending_registrations, "tray"],
        ["زمان آزاد امروز", metrics.available_slots_today, "calendar"],
        ["دریافتی امروز", toman(metrics.payments_received_today), "finance"],
    ];
    view.innerHTML =
        head(
            "داشبورد مدیریت",
            date(dayISO()),
            link("/staff/book", "ثبت نوبت", true, "add"),
        ) +
        `<section class="card">${cardHead("نوبت‌های امروز", pathLink("/staff/appointments", "تقویم نوبت‌ها"))}${
            bookings.items
                .map(
                    (row) =>
                        `<div class="row wrap line-row"><div><strong>${e(row.patient_name)}</strong><p class="muted small">${e(row.doctor_name)}</p></div>${appointmentLine(row, appointmentActions(row, role))}</div>`,
                )
                .join("") ||
            empty(
                "امروز نوبتی ثبت نشده است",
                "",
                link("/staff/book", "ثبت نوبت"),
            )
        }</section>
    ${stats ? `<div class="stats section-gap">${stats.map(([label, val, glyph]) => `<section class="card stat"><span class="glyph">${icon(glyph)}</span><strong>${typeof val === "number" ? num(val) : e(val)}</strong><span class="muted small">${label}</span></section>`).join("")}</div>` : ""}`;
    handleAppointments(ctx);
}
export async function appointments(ctx) {
    const { view, api, params, go, role } = ctx;
    const start = params.get("start") || dayISO();
    const status = params.get("status") || "";
    const page = await api.json(
        query("/appointments", {
            start,
            end: addDays(start, 6),
            calendar: "gregorian",
            status,
            limit: 20,
            offset: offset(params),
        }),
    );
    view.innerHTML =
        head(
            "تقویم نوبت‌ها",
            "مرور نوبت‌های هفتگی و مدیریت مراجعه‌ها.",
            link("/staff/book", "ثبت نوبت", true, "add"),
        ) +
        `<section class="card"><div class="row wrap card-head"><h2>${e(date(start))} تا ${e(date(addDays(start, 6)))}</h2><div class="actions">
    ${link(query("/staff/appointments", { start: addDays(start, -7), status }), "هفته قبل")}${link(query("/staff/appointments", { start: addDays(start, 7), status }), "هفته بعد")}${link("/staff/schedule", "برنامه کاری")}</div></div>
    <form class="toolbar">${field("شروع هفته (میلادی)", "start", start, { type: "date", required: true })}${field("وضعیت", "status", status, { options: statusOptions(appointmentStatuses) })}${submit("نمایش")}<p class="form-error"></p></form>
    ${page.items.map((row) => `<div class="line-row"><h3>${e(row.patient_name)} <bdi class="small muted">${e(row.patient_record_number)}</bdi></h3>${appointmentLine(row, appointmentActions(row, role))}</div>`).join("") || empty("نوبتی در این هفته پیدا نشد")}
    ${pager("/staff/appointments", offset(params), page.total, 20, { start, status })}</section>`;
    onSubmit(view.querySelector("form"), (input) =>
        go(query("/staff/appointments", input)),
    );
    handleAppointments(ctx);
}
export async function schedule({ view, api, role, go }) {
    const [rows, doctors] = await Promise.all([
        api.json("/appointments/schedule"),
        api.json("/appointments/doctors", { public: true }),
    ]);
    const manager = role !== "RECEPTIONIST";
    const doctorOptions = [
        ["", "انتخاب کنید"],
        ...doctors.map((row) => [row.id, row.name]),
    ];
    view.innerHTML =
        head(
            "برنامه کاری",
            "ساعت مراجعه، نوبت‌دهی روزانه و تعطیلی مطب.",
            manager && doctors.length
                ? button("افزودن ساعت کاری", "primary", data(0, "period"))
                : "",
        ) +
        `<section class="card">${cardHead("بازه‌های کاری", manager && doctors.length ? button("بستن یک روز", "", data(0, "close")) : "")}
    ${
        rows.length
            ? table(
                  ["پزشک", "روز", "ساعت", "مدت نوبت", "نوع مراجعه", "عملیات"],
                  rows.map((row) => [
                      e(
                          doctors.find((doctor) => doctor.id === row.doctor_id)
                              ?.name || `پزشک ${num(row.doctor_id)}`,
                      ),
                      e(
                          row.specific_date
                              ? date(row.specific_date)
                              : weekdays[row.weekday],
                      ),
                      `<bdi>${e(row.starts_at.slice(0, 5))} – ${e(row.ends_at.slice(0, 5))}</bdi>`,
                      num(row.appointment_minutes),
                      e(visitNames[row.visit_type]),
                      manager
                          ? button(
                                "حذف",
                                "danger compact",
                                data(row.id, "delete"),
                            )
                          : "—",
                  ]),
              )
            : empty(
                  "ساعت کاری تعریف نشده است",
                  doctors.length
                      ? "برای فعال شدن رزرو، ساعت کاری ثبت کنید."
                      : "ابتدا یک حساب پزشک ایجاد کنید.",
              )
    }</section>`;
    useActions(view, (action, id) => {
        if (action === "period")
            edit(
                "افزودن ساعت کاری",
                `<div class="form-grid">${field("پزشک", "doctor_id", "", { options: doctorOptions, required: true })}
      ${field("نوع مراجعه", "visit_type", "IN_PERSON", { options: visitOptions })}
      ${field("روز هفته (برای برنامه تکراری)", "weekday", "", { options: [["", "انتخاب نشده"], ...weekdays.map((day, i) => [i, day])] })}
      ${field("تاریخ شمسی (برای یک روز مشخص)", "specific_date", "", { dir: "ltr", placeholder: "۱۴۰۵-۱۰-۰۱" })}
      ${field("از ساعت", "starts_at", "09:00", { type: "time", required: true })}${field("تا ساعت", "ends_at", "12:00", { type: "time", required: true })}
      ${field("مدت نوبت (دقیقه)", "appointment_minutes", 30, { type: "number", min: 5, max: 240, required: true })}
      ${field("شروع استراحت (اختیاری)", "break_start", "", { type: "time" })}${field("پایان استراحت (اختیاری)", "break_end", "", { type: "time" })}</div>`,
                "ذخیره",
                async (input) => {
                    const { break_start, break_end, ...period } = input;
                    await api.json("/appointments/schedule", {
                        method: "POST",
                        body: {
                            ...period,
                            doctor_id: Number(period.doctor_id),
                            appointment_minutes: Number(
                                period.appointment_minutes,
                            ),
                            weekday:
                                period.weekday === ""
                                    ? null
                                    : Number(period.weekday),
                            specific_date: blank(digits(period.specific_date)),
                            breaks:
                                break_start || break_end
                                    ? [
                                          {
                                              starts_at: break_start,
                                              ends_at: break_end,
                                          },
                                      ]
                                    : [],
                        },
                    });
                    notify("ساعت کاری ثبت شد.");
                    reload(go);
                },
            );
        if (action === "delete")
            edit(
                "حذف ساعت کاری",
                "<p>این بازه از برنامهٔ کاری حذف می‌شود.</p>",
                "حذف بازه",
                async () => {
                    await api.json(`/appointments/schedule/${id}`, {
                        method: "DELETE",
                    });
                    notify("بازه حذف شد.");
                    reload(go);
                },
            );
        if (action === "close")
            edit(
                "بستن یک روز",
                field("پزشک", "doctor_id", "", {
                    options: [["", "همه پزشکان"], ...doctorOptions.slice(1)],
                }) +
                    field("تاریخ شمسی", "day", "", {
                        placeholder: "۱۴۰۵-۱۰-۰۱",
                        required: true,
                        dir: "ltr",
                    }) +
                    noteField("دلیل تعطیلی", true),
                "بررسی نوبت‌ها",
                async (input) => {
                    const doctor = input.doctor_id
                        ? Number(input.doctor_id)
                        : null;
                    const day = digits(input.day).trim();
                    const conflicts = await api.json(
                        query("/appointments/schedule/close-day/conflicts", {
                            day,
                            doctor_id: doctor,
                        }),
                    );
                    setTimeout(
                        () =>
                            edit(
                                "تأیید تعطیلی",
                                conflicts.appointments.length
                                    ? `<p>این نوبت‌ها با بستن روز لغو می‌شوند:</p><ul>${conflicts.appointments.map((r) => `<li>${e(r.patient_name)} · ${e(r.doctor_name)} · ${e(date(r.starts_at))}</li>`).join("")}</ul>`
                                    : "<p>نوبت فعالی در این روز وجود ندارد.</p>",
                                "بستن روز",
                                async () => {
                                    await api.json(
                                        "/appointments/schedule/close-day",
                                        {
                                            method: "POST",
                                            body: {
                                                date: day,
                                                doctor_id: doctor,
                                                appointment_ids:
                                                    conflicts.appointments.map(
                                                        (r) => r.id,
                                                    ),
                                                reason: input.reason,
                                            },
                                        },
                                    );
                                    notify("روز انتخابی بسته شد.");
                                    reload(go);
                                },
                            ),
                        0,
                    );
                },
            );
    });
}
function recordFields(row = {}) {
    return `<div class="form-grid">${field("نام", "first_name", row.first_name, { required: true, maxLength: 100 })}${field("نام خانوادگی", "last_name", row.last_name, { required: true, maxLength: 100 })}
  ${field("شماره همراه", "mobile", row.mobile, { type: "tel", dir: "ltr", maxLength: 16 })}
  ${field("تاریخ تولد شمسی", "birth_date", row.birth_date_jalali, { dir: "ltr", placeholder: "۱۳۷۰-۰۱-۰۱" })}
  ${field("وضعیت تأهل", "marital_status", row.marital_status, { options: marriage })}
  ${field("نام معرف", "referrer_name", row.referrer_name, { maxLength: 200 })}</div>`;
}
const recordPayload = (row) => ({
    ...row,
    mobile: blank(digits(row.mobile)),
    birth_date: blank(digits(row.birth_date)),
    marital_status: blank(row.marital_status),
    referrer_name: blank(row.referrer_name),
});
export async function records({ view, api, params, go, role }) {
    const search = params.get("search") || "";
    const archived = params.get("archived") === "true";
    const page = await api.json(
        query("/patients", {
            search,
            archived,
            limit: 20,
            offset: offset(params),
        }),
    );
    view.innerHTML =
        head(
            "لیست بیماران",
            "جست‌وجو، مشاهده و تشکیل پروندهٔ پزشکی.",
            button("تشکیل پرونده", "primary", data(0, "new")),
        ) +
        `<section class="card"><form class="toolbar">${field("جست‌وجو با نام، شماره همراه یا پرونده", "search", search, { type: "search" })}${field(
            "نمایش پرونده‌ها",
            "archived",
            String(archived),
            {
                options: [
                    ["false", "فعال"],
                    ["true", "بایگانی شده"],
                ],
            },
        )}${submit("جست‌وجو")}<p class="form-error"></p></form>
    ${
        page.items.length
            ? table(
                  ["بیمار", "شماره پرونده", "شماره همراه", "سن", "عملیات"],
                  page.items.map((row) => [
                      pathLink(`/staff/patient?id=${row.id}`, name(row)),
                      `<bdi>${e(row.record_number)}</bdi>`,
                      `<bdi>${e(row.mobile || "—")}</bdi>`,
                      row.age === null ? "—" : num(row.age),
                      !archived
                          ? link(`/staff/book?patient=${row.id}`, "ثبت نوبت")
                          : "—",
                  ]),
              )
            : empty("پرونده‌ای پیدا نشد", "نام یا شماره را بررسی کنید.")
    }${pager("/staff/patients", offset(params), page.total, 20, { search, archived })}</section>`;
    onSubmit(view.querySelector("form"), (input) =>
        go(query("/staff/patients", input)),
    );
    useActions(view, () =>
        edit(
            "تشکیل پرونده پزشکی",
            recordFields(),
            "ثبت پرونده",
            async (row) => {
                const created = await api.json("/patients", {
                    method: "POST",
                    body: recordPayload(row),
                });
                notify("پرونده تشکیل شد.");
                go(`/staff/patient?id=${created.id}`);
            },
        ),
    );
}
export async function patientRecord({ view, api, params, go, role }) {
    const id = Number(params.get("id"));
    const [row, examinations] = await Promise.all([
        api.json(`/patients/${id}`),
        role === "RECEPTIONIST"
            ? []
            : api.json(query("/examinations", { patient_id: id })),
    ]);
    const canArchive = role !== "DOCTOR";
    view.innerHTML =
        head(
            name(row),
            "پرونده پزشکی",
            link("/staff/patients", "لیست بیماران"),
        ) +
        `<section class="card stack"><p><bdi>${e(row.record_number)}</bdi> · <bdi>${e(row.mobile || "—")}</bdi> · ${row.age === null ? "سن نامشخص" : `${num(row.age)} سال`}</p>
    <p class="muted">تاریخ تولد ${e(date(row.birth_date))}</p>
    <div class="actions">${button("ویرایش پرونده", "", data(id, "edit"))}${row.archived_at ? "" : link(`/staff/book?patient=${id}`, "ثبت نوبت")}
    ${!row.archived_at && role !== "RECEPTIONIST" ? link(`/staff/exam?patient=${id}`, "ثبت معاینه", true) : ""}
    ${!row.archived_at && canArchive ? button("بایگانی", "danger", data(id, "archive")) : ""}</div></section>
    ${role !== "RECEPTIONIST" ? `<section class="card section-gap">${cardHead("سوابق معاینه")}${examinations.map((item) => `<div class="row line-row"><div>${pathLink(`/staff/exam?id=${item.id}`, date(item.visit_at))}<p class="muted small">${e(item.reason || visitNames[item.visit_type])}</p></div>${badge(item.status)}</div>`).join("") || empty("معاینه‌ای در پرونده ثبت نشده است")}</section>` : ""}`;
    useActions(view, (action) => {
        if (action === "edit")
            edit("ویرایش پرونده", recordFields(row), "ذخیره", async (input) => {
                await api.json(`/patients/${id}`, {
                    method: "PUT",
                    body: recordPayload(input),
                });
                notify("پرونده به‌روز شد.");
                reload(go);
            });
        if (action === "archive")
            edit(
                "بایگانی پرونده",
                "<p>این پرونده از فهرست فعال خارج می‌شود. سوابق قبلی حفظ می‌شوند.</p>",
                "بایگانی",
                async () => {
                    await api.json(`/patients/${id}`, { method: "DELETE" });
                    notify("پرونده بایگانی شد.");
                    go("/staff/patients");
                },
            );
    });
}
export async function accounts({ view, api, params, go }) {
    const status = params.get("status") || "";
    const search = params.get("search") || "";
    const options = { status, search, limit: 21, offset: offset(params) };
    const result = await api.json(query("/patients/accounts", options));
    const rows = result.slice(0, 20);
    view.innerHTML =
        head(
            "درخواست‌های عضویت",
            "بررسی وضعیت ثبت‌نام و اتصال حساب‌ها به پرونده.",
        ) +
        `<section class="card"><form class="toolbar">${field("نام یا شماره همراه", "search", search, { type: "search" })}${field("وضعیت", "status", status, { options: statusOptions(accountStatuses) })}${submit("نمایش")}<p class="form-error"></p></form>
    ${
        rows.length
            ? table(
                  [
                      "بیمار",
                      "همراه",
                      "تاریخ درخواست",
                      "وضعیت",
                      "پرونده",
                      "عملیات",
                  ],
                  rows.map((row) => [
                      e(name(row)),
                      `<bdi>${e(row.mobile || "—")}</bdi>`,
                      e(date(row.created_at)),
                      badge(row.status),
                      `<bdi>${e(row.record_number || "—")}</bdi>`,
                      button("بررسی", "", data(row.id, "review")),
                  ]),
              )
            : empty("درخواستی پیدا نشد")
    }
    ${pager("/staff/accounts", options.offset, options.offset + result.length, 20, { status, search })}</section>`;
    onSubmit(view.querySelector("form"), (input) =>
        go(query("/staff/accounts", input)),
    );
    useActions(view, async (_, id) => {
        const row = rows.find((item) => item.id === Number(id));
        const actions =
            {
                PENDING: [
                    ["approve", "تأیید عضویت"],
                    ["reject", "رد درخواست"],
                ],
                APPROVED: [["suspend", "مسدودسازی"]],
                SUSPENDED: [["reactivate", "رفع مسدودیت"]],
                REJECTED: [["approve", "تأیید عضویت"]],
            }[row.status] || [];
        const history = await api.json(`/patients/accounts/${id}/history`);
        const modal = document.getElementById("modal");
        edit(
            name(row),
            `<div class="stack"><p>شماره همراه: <bdi>${e(row.mobile || "—")}</bdi></p><p>تاریخ تولد: ${e(date(row.birth_date))}</p>
      ${row.rejection_reason ? `<p>${e(row.rejection_reason)}</p>` : ""}<p>${badge(row.status)}</p>
      ${history.length ? `<details><summary>سابقه وضعیت</summary>${history.map((v) => `<p>${e(date(v.created_at))} · ${badge(v.new_status)} ${e(v.reason || "")}</p>`).join("")}</details>` : ""}
      ${field("اقدام", "operation", "", { options: [["", "انتخاب کنید"], ...actions, ...(row.status === "APPROVED" && !row.record_id ? [["link", "اتصال به پرونده"]] : [])], required: true })}
      ${noteField()}</div>`,
            "ادامه",
            async ({ operation, reason }) => {
                if (operation === "link") {
                    setTimeout(
                        () =>
                            edit(
                                "جست‌وجوی پرونده",
                                field(
                                    "نام یا شماره پرونده",
                                    "search",
                                    name(row),
                                    { required: true },
                                ),
                                "جست‌وجو",
                                async ({ search }) => {
                                    const records = await api.json(
                                        query("/patients", {
                                            search,
                                            limit: 25,
                                        }),
                                    );
                                    setTimeout(
                                        () =>
                                            edit(
                                                "اتصال حساب به پرونده",
                                                field(
                                                    "پرونده مقصد",
                                                    "record",
                                                    "",
                                                    {
                                                        options: [
                                                            ["", "انتخاب کنید"],
                                                            ...records.items
                                                                .filter(
                                                                    (r) =>
                                                                        !r.account_id,
                                                                )
                                                                .map((r) => [
                                                                    r.id,
                                                                    `${name(r)} · ${r.record_number}`,
                                                                ]),
                                                        ],
                                                        required: true,
                                                    },
                                                ),
                                                "تأیید اتصال",
                                                async ({ record }) => {
                                                    await api.json(
                                                        `/patients/${Number(record)}/link-account`,
                                                        {
                                                            method: "POST",
                                                            body: {
                                                                account_id:
                                                                    row.id,
                                                            },
                                                        },
                                                    );
                                                    notify(
                                                        "حساب به پرونده متصل شد.",
                                                    );
                                                    reload(go);
                                                },
                                            ),
                                        0,
                                    );
                                },
                            ),
                        0,
                    );
                    return;
                }
                const label = actions.find(([key]) => key === operation)?.[1];
                setTimeout(
                    () =>
                        edit(
                            label,
                            `<p>تغییر وضعیت حساب <strong>${e(name(row))}</strong> را تأیید کنید.</p>`,
                            "تأیید",
                            async () => {
                                await api.json(
                                    `/patients/accounts/${id}/${operation}`,
                                    {
                                        method: "POST",
                                        ...(["reject", "suspend"].includes(
                                            operation,
                                        )
                                            ? {
                                                  body: {
                                                      reason: blank(reason),
                                                  },
                                              }
                                            : {}),
                                    },
                                );
                                notify("وضعیت حساب به‌روز شد.");
                                reload(go);
                            },
                        ),
                    0,
                );
            },
        );
    });
}
export async function settings({ view, api, role, go }) {
    const [row, staff] = await Promise.all([
        api.json("/admin/settings"),
        role === "SUPER_ADMIN" ? api.json("/admin/staff") : [],
    ]);
    const fields = [
        ["نام مطب", "clinic_name", {}],
        ["تلفن مطب", "phone", { type: "tel", dir: "ltr" }],
        ["نشانی", "address", { type: "textarea", wide: true }],
        [
            "مدت پیش‌فرض نوبت (دقیقه)",
            "appointment_duration_minutes",
            { type: "number", min: 5, max: 240 },
        ],
        [
            "سقف لغو نوبت (ساعت پیش از مراجعه)",
            "cancellation_hours",
            { type: "number", min: 0, max: 720 },
        ],
        [
            "سقف جابه‌جایی نوبت (ساعت)",
            "rescheduling_hours",
            { type: "number", min: 0, max: 720 },
        ],
        ["هزینه ویزیت (تومان)", "consultation_fee", { type: "number", min: 0 }],
        [
            "زمان ارسال یادآوری (ساعت پیش از مراجعه)",
            "sms_reminder_hours",
            { type: "number", min: 1, max: 168 },
        ],
        [
            "اندازه کاغذ",
            "document_paper_size",
            {
                options: [
                    ["A4", "A4"],
                    ["A5", "A5"],
                ],
            },
        ],
    ];
    view.innerHTML =
        head("تنظیمات مطب") +
        `<div class="stack"><section class="card">${cardHead("اطلاعات و سیاست نوبت‌دهی")}
    <div data-settings>${form(`<div class="form-grid">${fields.map(([label, key, opts]) => field(label, key, row[key], { ...opts, required: opts.type === "number" || key === "clinic_name" })).join("")}</div>${check("ارسال پیامک یادآوری", "sms_enabled", row.sms_enabled)}`, "ذخیره تنظیمات")}</div></section>
    ${
        role === "SUPER_ADMIN"
            ? `<section class="card">${cardHead("کارکنان", button("افزودن کارمند", "primary", data(0, "staff")))}${
                  staff.length
                      ? table(
                            ["نام", "نام کاربری", "نقش"],
                            staff.map((r) => [
                                e(name(r)),
                                `<bdi>${e(r.username)}</bdi>`,
                                e(
                                    staffRoles.find(
                                        ([key]) => key === r.role,
                                    )?.[1] || "مدیر",
                                ),
                            ]),
                        )
                      : empty("کارمندی ثبت نشده است")
              }</section>`
            : ""
    }</div>`;
    onSubmit(view.querySelector("[data-settings] form"), async (input) => {
        for (const [, key, opts] of fields)
            if (opts.type === "number") input[key] = Number(input[key]);
        await api.json("/admin/settings", {
            method: "PATCH",
            body: { ...input, sms_enabled: Boolean(input.sms_enabled) },
        });
        notify("تنظیمات به‌روز شد.");
    });
    useActions(view, () =>
        edit(
            "افزودن کارمند",
            `<div class="form-grid">${field("نام", "first_name", "", { required: true })}${field("نام خانوادگی", "last_name", "", { required: true })}
    ${field("نام کاربری", "username", "", { required: true, dir: "ltr", autocomplete: "off" })}
    ${field("نقش", "role", "DOCTOR", { options: staffRoles })}
    ${field("شماره همراه (اختیاری)", "mobile", "", { type: "tel", dir: "ltr" })}
    ${field("رمز عبور اولیه", "password", "", { type: "password", autocomplete: "new-password", required: true, hint: "حداقل ۱۲ نویسه" })}</div>`,
            "ساخت حساب",
            async (input) => {
                await api.json("/admin/staff", {
                    method: "POST",
                    body: { ...input, mobile: blank(digits(input.mobile)) },
                });
                notify("حساب کارمند ساخته شد.");
                reload(go);
            },
        ),
    );
}
