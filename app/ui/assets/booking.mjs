import { query } from "./api.mjs";
import {
    addDays,
    badge,
    button,
    cardHead,
    date,
    dayISO,
    e,
    empty,
    field,
    head,
    icon,
    link,
    monthLabel,
    name,
    notify,
    num,
    onSubmit,
    submit,
    time,
    userError,
    visitNames,
    visitOptions,
    weekdays,
    weekStart,
} from "./ui.mjs";

export async function booking({ view, api, path, params }) {
    const staff = path === "/staff/book";
    const listPath = staff ? "/staff/appointments" : "/portal/appointments";
    const appointmentId = Number(params.get("appointment")) || null;
    const [doctors, existing, patientRecord] = await Promise.all([
        api.json("/appointments/doctors", { public: true }),
        appointmentId ? api.json(`/appointments/${appointmentId}`) : null,
        staff
            ? params.get("patient")
                ? api.json(`/patients/${Number(params.get("patient"))}`)
                : null
            : api.json("/patients/me/profile").catch((error) => {
                  if (error.status === 404) return null;
                  throw error;
              }),
    ]);
    if (!staff && !patientRecord) {
        view.innerHTML =
            head("رزرو نوبت") +
            `<section class="card">${empty("پرونده به حساب متصل نشده است", "برای رزرو نوبت از پذیرش بخواهید پرونده را به حساب شما متصل کند.", link("/portal", "بازگشت به پنل بیمار"))}</section>`;
        return;
    }
    if (!doctors.length) {
        view.innerHTML =
            head("رزرو نوبت") +
            `<section class="card">${empty("پزشکی برای رزرو در دسترس نیست", "پس از تنظیم ساعات کار پزشک، نوبت‌های موجود در این صفحه نمایش داده می‌شوند.", staff ? link("/staff/settings", "مدیریت کارکنان") : "")}</section>`;
        return;
    }
    if (existing && !doctors.some((row) => row.id === existing.doctor_id))
        throw userError("این پزشک دیگر برای رزرو در دسترس نیست.");
    const today = dayISO();
    const first = weekStart(today);
    let start = first;
    let doctor = existing?.doctor_id ?? doctors[0].id;
    let kind = existing?.visit_type ?? "IN_PERSON";
    let days = [];
    let chosen = null;
    let slot = null;
    let patient = patientRecord;
    let problem = "";
    let loading = true;
    let revision = 0;
    let review = false;
    let note = "";
    const weeklyHeaders = weekdays
        .map(
            (day) =>
                `<span class="week-label" title="${e(day)}">${e(day.slice(0, 2))}</span>`,
        )
        .join("");
    view.innerHTML =
        head(
            existing ? "تغییر زمان نوبت" : staff ? "ثبت نوبت" : "رزرو نوبت",
            "زمان مراجعه را از نوبت‌های موجود انتخاب کنید.",
            link(listPath, "بازگشت به نوبت‌ها"),
        ) +
        `<div class="booking"><section class="stack" data-book-main></section><aside class="card summary stack" data-book-summary></aside></div>`;
    const content = view.querySelector("[data-book-main]");
    const summary = view.querySelector("[data-book-summary]");

    const activeSlots = (day) =>
        day.slots.filter((time) => time.visit_type === kind);
    const dayLabels = {
        PAST: "گذشته",
        FULL: "تکمیل ظرفیت",
        CLOSED: "تعطیل",
        UNAVAILABLE: "بدون نوبت",
    };
    const title = () => {
        const a = monthLabel(start),
            b = monthLabel(addDays(start, 27));
        return a === b ? a : `${a} تا ${b}`;
    };
    function renderSummary() {
        summary.innerHTML = `${cardHead(review ? "مرور و تأیید" : "خلاصه نوبت")}
      <div class="stack"><div><span class="small muted">بیمار</span><p><strong>${e(existing?.patient_name || (patient ? name(patient) : "انتخاب نشده"))}</strong></p></div>
      <div><span class="small muted">پزشک و نوع مراجعه</span><p><strong>${e(doctors.find((row) => row.id === doctor)?.name)}</strong> · ${e(visitNames[kind])}</p></div>
      <div><span class="small muted">تاریخ و ساعت</span><p><strong>${chosen && slot ? `${e(date(chosen.date_iso))} · ${e(time(slot.starts_at))}` : "از تقویم انتخاب کنید"}</strong></p></div></div>
      ${
          review
              ? `<form class="stack">${!existing ? field("یادداشت برای مطب (اختیاری)", "patient_note", note, { type: "textarea", maxLength: 1000 }) : ""}
        <p class="form-error" aria-live="polite"></p><div class="actions">${submit(existing ? "ثبت تغییر زمان" : "تأیید و رزرو نوبت")}${button("بازگشت به انتخاب ساعت", "ghost", "data-back")}</div></form>`
              : `<button class="btn primary" type="button" data-review ${!slot || (!patient && !existing) ? "disabled" : ""}>مرور نوبت</button>`
      }`;
        summary
            .querySelector("[data-review]")
            ?.addEventListener("click", () => {
                review = true;
                renderSummary();
                summary.querySelector("form button")?.focus();
            });
        summary.querySelector("[data-back]")?.addEventListener("click", () => {
            note = summary.querySelector("textarea")?.value || note;
            review = false;
            renderSummary();
        });
        if (review)
            onSubmit(
                summary.querySelector("form"),
                async ({ patient_note }) => {
                    const body = existing
                        ? { starts_at: slot.starts_at }
                        : {
                              doctor_id: doctor,
                              starts_at: slot.starts_at,
                              visit_type: kind,
                              patient_note: patient_note?.trim() || null,
                              ...(staff ? { patient_id: patient.id } : {}),
                          };
                    try {
                        const endpoint = existing
                            ? `/appointments/${existing.id}/reschedule`
                            : staff
                              ? "/appointments"
                              : "/appointments/me";
                        const row = await api.json(endpoint, {
                            method: "POST",
                            body,
                        });
                        view.innerHTML =
                            head("نوبت ثبت شد") +
                            `<section class="card stack"><span class="glyph">${icon("check")}</span><h2>${existing ? "زمان نوبت تغییر کرد" : "درخواست نوبت شما ثبت شد"}</h2><p>${e(date(row.starts_at))} · ${e(time(row.starts_at))} · ${e(visitNames[row.visit_type])}</p>
          <div class="actions"><strong>شماره نوبت ${num(row.id)}</strong>${badge(row.status)}</div><div class="actions">${link(listPath, "مشاهدهٔ نوبت‌ها", true)}</div></section>`;
                    } catch (error) {
                        if (error.status !== 409) throw error;
                        note = patient_note || "";
                        review = false;
                        slot = null;
                        notify(
                            "زمان انتخابی دیگر در دسترس نیست. ساعت دیگری انتخاب کنید.",
                        );
                        await load(true);
                    }
                },
            );
    }
    function renderCalendar() {
        const current = content.querySelector("[data-calendar]");
        current.innerHTML = `${cardHead("تقویم ۲۸ روزه", `<div class="actions">${button("بازه قبل", "compact", `data-prev ${start <= first ? "disabled" : ""}`)}${button("بازه بعد", "compact", "data-next")}</div>`)}
      <p class="muted small">${e(title())}</p>${
          loading
              ? '<p role="status">در حال دریافت نوبت‌ها…</p>'
              : problem
                ? `<p class="form-error">${e(problem)}</p>${button("تلاش دوباره", "", "data-retry")}`
                : `<div class="calendar">${weeklyHeaders}${days
                      .map((day, index) => {
                          const slots = activeSlots(day),
                              selected = day.date_iso === chosen?.date_iso,
                              old = day.date_iso < today;
                          const status = day.states?.[kind] || "UNAVAILABLE";
                          const state = old
                              ? "گذشته"
                              : slots.length
                                ? `${num(slots.length)} ساعت آزاد`
                                : dayLabels[status] || "بدون نوبت";
                          const cls = slots.length
                              ? "available"
                              : status === "FULL"
                                ? "full"
                                : status === "CLOSED"
                                  ? "closed"
                                  : "";
                          return `<button type="button" class="day ${cls} ${day.date_iso === today ? "today" : ""}" data-day="${index}" aria-pressed="${selected}" aria-label="${e(date(day.date_iso))}، ${e(state)}" ${old || !slots.length ? "disabled" : ""}>${num(Number(day.date_jalali.split("-").at(-1)))}</button>`;
                      })
                      .join(
                          "",
                      )}</div><div class="legend"><span>● دارای نوبت</span><span>◯ امروز</span><span>◆ تکمیل ظرفیت</span><span>× تعطیل</span><span>– بدون نوبت</span></div>${days.some((day) => activeSlots(day).length) ? "" : empty("در این بازه نوبتی موجود نیست", "بازه بعدی یا نوع دیگری از مراجعه را بررسی کنید.")}`
      }`;
        current.querySelector("[data-next]").onclick = () => {
            start = addDays(start, 28);
            reset();
            load();
        };
        current.querySelector("[data-prev]").onclick = () => {
            if (start > first) {
                start = addDays(start, -28);
                reset();
                load();
            }
        };
        current
            .querySelector("[data-retry]")
            ?.addEventListener("click", () => load());
        current.querySelectorAll("[data-day]").forEach(
            (control) =>
                (control.onclick = () => {
                    chosen = days[Number(control.dataset.day)];
                    slot = null;
                    review = false;
                    current
                        .querySelectorAll("[data-day]")
                        .forEach((btn) =>
                            btn.setAttribute(
                                "aria-pressed",
                                String(btn === control),
                            ),
                        );
                    renderTimes();
                    renderSummary();
                }),
        );
    }
    function renderTimes() {
        const area = content.querySelector("[data-times]");
        if (!chosen) {
            area.innerHTML =
                cardHead("ساعت مراجعه") +
                '<p class="muted">ابتدا یک روز دارای نوبت انتخاب کنید.</p>';
            return;
        }
        const slots = activeSlots(chosen);
        area.innerHTML =
            cardHead(
                "ساعت مراجعه",
                `<span class="small muted">${e(date(chosen.date_iso))}</span>`,
            ) +
            `<div class="slots">${slots.map((entry, i) => button(time(entry.starts_at), "slot", `data-slot="${i}" aria-pressed="${slot?.starts_at === entry.starts_at}"`)).join("")}</div>`;
        area.querySelectorAll("[data-slot]").forEach(
            (control) =>
                (control.onclick = () => {
                    slot = slots[Number(control.dataset.slot)];
                    review = false;
                    area.querySelectorAll("[data-slot]").forEach((btn) =>
                        btn.setAttribute(
                            "aria-pressed",
                            String(btn === control),
                        ),
                    );
                    renderSummary();
                }),
        );
    }
    function reset() {
        chosen = null;
        slot = null;
        review = false;
        renderTimes();
        renderSummary();
    }
    async function load(keepDay = false) {
        const request = ++revision;
        const previousDay = chosen?.date_iso;
        loading = true;
        problem = "";
        renderCalendar();
        try {
            const result = await api.json(
                query("/appointments/availability", {
                    doctor_id: doctor,
                    start_date: start,
                    days: 28,
                    calendar: "gregorian",
                }),
                { public: true },
            );
            if (request !== revision) return;
            days = result.days;
            if (keepDay)
                chosen =
                    days.find(
                        (day) =>
                            day.date_iso === previousDay &&
                            activeSlots(day).length,
                    ) || null;
        } catch {
            if (request === revision)
                problem = "دریافت زمان‌های آزاد ممکن نشد.";
        } finally {
            if (request === revision) {
                loading = false;
                renderCalendar();
                renderTimes();
                renderSummary();
            }
        }
    }
    content.innerHTML = `<ol class="steps" aria-label="مراحل رزرو"><li>۱. نوع مراجعه</li><li aria-current="step">۲. تاریخ و ساعت</li><li>۳. تأیید</li></ol>
    <section class="card stack"><div class="form-grid">${field("پزشک", "doctor", doctor, { options: doctors.map((row) => [row.id, row.name]) })}${field("نوع مراجعه", "kind", kind, { options: visitOptions })}</div>
    ${staff && !existing ? `<div data-patient><p class="muted" data-selected>${patient ? e(name(patient)) : "بیمار را انتخاب کنید"}</p><form class="toolbar">${field("جست‌وجوی بیمار", "search", "", "")}${submit("جست‌وجو")}<p class="form-error"></p></form><div data-match></div></div>` : ""}</section>
    <section class="card" data-calendar></section><section class="card" data-times></section>`;
    const docField = content.querySelector('[name="doctor"]'),
        kindField = content.querySelector('[name="kind"]');
    if (existing) {
        docField.disabled = true;
        kindField.disabled = true;
    }
    docField.onchange = () => {
        doctor = Number(docField.value);
        reset();
        load();
    };
    kindField.onchange = () => {
        kind = kindField.value;
        reset();
        renderCalendar();
    };
    const search = content.querySelector("[data-patient] form");
    if (search)
        onSubmit(search, async ({ search }) => {
            const result = await api.json(
                query("/patients", { search, limit: 12 }),
            );
            const matches = content.querySelector("[data-match]");
            matches.innerHTML = result.items.length
                ? `<div class="actions">${result.items.map((row) => button(`${name(row)} · ${row.record_number}`, "", `data-patient-id="${row.id}"`)).join("")}</div>`
                : empty("بیماری پیدا نشد");
            matches.querySelectorAll("[data-patient-id]").forEach(
                (control) =>
                    (control.onclick = () => {
                        patient = result.items.find(
                            (row) =>
                                row.id === Number(control.dataset.patientId),
                        );
                        content.querySelector("[data-selected]").textContent =
                            name(patient);
                        matches.innerHTML = "";
                        renderSummary();
                    }),
            );
        });
    renderTimes();
    renderSummary();
    await load();
}
