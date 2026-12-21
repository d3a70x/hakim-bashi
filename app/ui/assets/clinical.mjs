import { query } from "./api.mjs";
import {
    medicationDetails,
    recommendationLabels,
    temperamentLabels,
} from "./patient.mjs";
import {
    badge,
    blank,
    button,
    cardHead,
    data,
    date,
    digits,
    e,
    edit,
    empty,
    field,
    form,
    getFile,
    head,
    link,
    lines,
    name,
    notify,
    num,
    onSubmit,
    pathLink,
    table,
    toman,
    useActions,
    visitOptions,
} from "./ui.mjs";

const temperaments = Object.entries(temperamentLabels);
const recommendations = Object.entries(recommendationLabels);

export async function examination({ view, api, params, go }) {
    const id = Number(params.get("id"));
    const apptId = Number(params.get("appointment")) || null;
    const [existing, appt, templates, categories] = await Promise.all([
        id ? api.json(`/examinations/${id}`) : null,
        !id && apptId ? api.json(`/appointments/${apptId}`) : null,
        api.json("/temperament-templates"),
        api.json("/problem-categories?active_only=true"),
    ]);
    const patientId =
        existing?.patient_id ||
        appt?.patient_id ||
        Number(params.get("patient"));
    const patient = await api.json(`/patients/${patientId}`);
    const prescriptions =
        existing && existing.status !== "DRAFT"
            ? await api.json(query("/prescriptions", { examination_id: id }))
            : [];
    let exam = existing || {
        visit_type: appt?.visit_type || "IN_PERSON",
        visit_at: appt?.starts_at || new Date().toISOString(),
    };
    const draft = !existing || existing.status === "DRAFT";
    const basicFields = [
        ["علت مراجعه", "reason"],
        ["شرح حال", "medical_history"],
        ["سوابق بیماری", "conditions"],
        ["حساسیت‌های دارویی", "allergies"],
        ["علائم", "symptoms"],
        ["یافته‌های معاینه", "observations"],
        ["یادداشت بررسی مزاج", "temperament_notes"],
        ["تشخیص", "diagnosis"],
        ["یادداشت قابل مشاهده برای بیمار", "patient_notes"],
        ["یادداشت خصوصی پزشک", "private_notes"],
    ];
    const arrays = new Set([
        "medical_history",
        "conditions",
        "allergies",
        "symptoms",
    ]);
    let problemRows = (exam.problems || []).map((row) =>
        Object.fromEntries(
            [
                "category_id",
                "title",
                "anatomical_location",
                "spinal_region",
                "vertebrae",
                "severity",
                "observations",
                "notes",
            ].map((key) => [key, row[key]]),
        ),
    );
    const prescribed = (exam.treatment_recommendations || []).map((row) => ({
        category: row.category,
        text: row.text,
    }));
    view.innerHTML =
        head(
            "معاینه و صدور نسخه",
            name(patient),
            link(`/staff/patient?id=${patientId}`, "پرونده بیمار"),
        ) +
        `<div class="stack"><section class="card visit-header"><div class="row wrap"><div><h2>${e(name(patient))}</h2><p class="muted small"><bdi>${e(patient.record_number)}</bdi> · ${e(date(exam.visit_at))}</p></div><div data-exam-status>${badge(existing?.status || "DRAFT")}</div></div></section>
    ${
        draft
            ? `<section class="card" data-editor>${cardHead("فرم معاینه")}
      ${form(
          `<div class="form-grid">${field("نوع مراجعه", "visit_type", exam.visit_type, { options: visitOptions })}
      ${field("پیگیری (تاریخ شمسی)", "follow_up_date", exam.follow_up_date_jalali, { dir: "ltr", placeholder: "۱۴۰۵-۱۰-۰۱" })}
      ${basicFields
          .slice(0, 6)
          .map(([label, key]) =>
              field(
                  label,
                  key,
                  arrays.has(key) ? exam[key]?.join("\n") : exam[key],
                  {
                      type: "textarea",
                      hint: arrays.has(key) ? "هر مورد در یک خط" : undefined,
                  },
              ),
          )
          .join("")}
      ${field("مزاج اصلی", "primary_temperament", exam.primary_temperament, { options: [["", "انتخاب نشده"], ...temperaments] })}
      ${field("مزاج ثانویه", "secondary_temperament", exam.secondary_temperament, { options: [["", "انتخاب نشده"], ...temperaments] })}
      ${basicFields
          .slice(6)
          .map(([label, key]) =>
              field(label, key, exam[key], {
                  type: "textarea",
                  hint:
                      key === "private_notes"
                          ? "فقط کارکنان مجاز این یادداشت را می‌بینند."
                          : undefined,
              }),
          )
          .join("")}
      </div><div class="stack"><h3>توصیه‌های پزشک</h3><div data-templates></div><div class="form-grid">${recommendations
          .map(([key, label]) =>
              field(
                  label,
                  key,
                  prescribed
                      .filter((r) => r.category === key)
                      .map((r) => r.text)
                      .join("\n"),
                  { type: "textarea", hint: "هر توصیه در یک خط" },
              ),
          )
          .join("")}</div></div>
      <div class="stack"><div class="row wrap"><h3>مشکلات بررسی‌شده</h3>${categories.length ? button("افزودن مشکل", "", "data-add-problem") : ""}</div><div data-problems></div></div>`,
          "ذخیره پیش‌نویس",
      )}
      <div class="actions section-gap">${button("مرور و نهایی‌کردن", "", "data-finalize")}</div>
    </section>`
            : `<section class="card stack">${cardHead("خلاصه معاینه نهایی")}${
                  basicFields
                      .map(([label, key]) => [
                          label,
                          Array.isArray(exam[key])
                              ? exam[key].join("، ")
                              : exam[key],
                      ])
                      .filter(([, v]) => v)
                      .map(
                          ([label, v]) =>
                              `<div><h3>${e(label)}</h3><p>${e(v)}</p></div>`,
                      )
                      .join("") || "<p>یادداشتی ثبت نشده است.</p>"
              }
      <div class="actions">${button("اصلاح معاینه", "", "data-amend")}</div></section>
      <section class="card" data-prescriptions>${cardHead("نسخه‌ها", button("ایجاد نسخه", "primary", data(0, "new-rx")))}
      ${prescriptions.map((row) => `<div class="row line-row">${pathLink(`/staff/prescription?id=${row.id}`, row.prescription_number)}${badge(row.status)}</div>`).join("") || empty("هنوز نسخه‌ای صادر نشده است")}</section>`
    }</div>`;
    if (draft) {
        const examForm = view.querySelector("[data-editor] form");
        const problems = view.querySelector("[data-problems]");
        const templateList = view.querySelector("[data-templates]");
        function showProblems() {
            problems.innerHTML =
                problemRows
                    .map(
                        (row, index) =>
                            `<div class="row wrap line-row"><p>${e(row.title)} · ${e(categories.find((v) => v.id === row.category_id)?.name || "")}</p>${button("حذف", "danger", `data-remove="${index}"`)}</div>`,
                    )
                    .join("") || '<p class="muted">موردی اضافه نشده است.</p>';
            problems.querySelectorAll("[data-remove]").forEach(
                (b) =>
                    (b.onclick = () => {
                        problemRows.splice(Number(b.dataset.remove), 1);
                        showProblems();
                    }),
            );
        }
        function showTemplates() {
            const selected = examForm.elements.primary_temperament.value;
            const rows = templates.filter(
                (row) => row.temperament === selected,
            );
            templateList.innerHTML = rows.length
                ? `<p class="muted small">افزودن از الگوهای مطب</p><div class="actions">${rows.map((row) => button(row.text, "compact", `data-template="${row.id}"`)).join("")}</div>`
                : "";
            templateList.querySelectorAll("[data-template]").forEach(
                (b) =>
                    (b.onclick = () => {
                        const row = rows.find(
                            (item) => item.id === Number(b.dataset.template),
                        );
                        const field = examForm.elements[row.category],
                            current = lines(field.value);
                        if (!current.includes(row.text))
                            field.value = [...current, row.text].join("\n");
                    }),
            );
        }
        examForm.elements.primary_temperament.onchange = showTemplates;
        showTemplates();
        showProblems();
        view.querySelector("[data-add-problem]")?.addEventListener(
            "click",
            () =>
                edit(
                    "افزودن مشکل",
                    field("دسته", "category_id", categories[0]?.id, {
                        options: categories.map((row) => [row.id, row.name]),
                        required: true,
                    }) +
                        field("عنوان", "title", "", {
                            required: true,
                            maxLength: 200,
                        }) +
                        field("محل", "anatomical_location") +
                        field("ناحیه ستون فقرات", "spinal_region", "", {
                            options: [
                                ["", "انتخاب نشده"],
                                ["گردنی", "گردنی"],
                                ["سینه‌ای", "سینه‌ای"],
                                ["کمری", "کمری"],
                                ["خاجی", "خاجی"],
                            ],
                        }) +
                        field("مهره", "vertebrae") +
                        field("شدت (۱ تا ۵)", "severity", "", {
                            type: "number",
                            min: 1,
                            max: 5,
                        }) +
                        field("مشاهدات", "observations", "", {
                            type: "textarea",
                        }) +
                        field("یادداشت", "notes", "", { type: "textarea" }),
                    "افزودن",
                    (input) => {
                        problemRows.push({
                            ...Object.fromEntries(
                                Object.entries(input).map(([key, v]) => [
                                    key,
                                    blank(v),
                                ]),
                            ),
                            category_id: Number(input.category_id),
                            severity: input.severity
                                ? Number(input.severity)
                                : null,
                        });
                        showProblems();
                    },
                ),
        );
        const save = async (input) => {
            const body = {
                patient_id: patientId,
                appointment_id: exam.appointment_id ?? apptId,
                visit_type: input.visit_type,
                visit_at: exam.visit_at,
                follow_up_date: blank(digits(input.follow_up_date)),
                primary_temperament: blank(input.primary_temperament),
                secondary_temperament: blank(input.secondary_temperament),
                problems: problemRows,
                treatment_recommendations: recommendations.flatMap(([key]) =>
                    lines(input[key]).map((text) => ({ category: key, text })),
                ),
            };
            for (const [, key] of basicFields)
                body[key] = arrays.has(key)
                    ? lines(input[key])
                    : blank(input[key]);
            exam = await api.json(
                exam.id ? `/examinations/${exam.id}` : "/examinations",
                { method: exam.id ? "PUT" : "POST", body },
            );
            return exam;
        };
        onSubmit(examForm, async (input) => {
            await save(input);
            history.replaceState(null, "", `/#/staff/exam?id=${exam.id}`);
            notify("پیش‌نویس ذخیره شد.");
        });
        view.querySelector("[data-finalize]").onclick = () => {
            if (!examForm.reportValidity()) return;
            const input = Object.fromEntries(new FormData(examForm));
            edit(
                "مرور و نهایی‌کردن معاینه",
                `<div class="note"><strong>${e(name(patient))}</strong><p>${e(input.diagnosis || input.reason || "تشخیص یا علت مراجعه ثبت نشده است.")}</p><p>${num(recommendations.flatMap(([key]) => lines(input[key])).length)} توصیه برای بیمار</p></div><p>برای تغییر معاینهٔ نهایی باید اصلاحیه ثبت شود.</p>`,
                "تأیید نهایی",
                async () => {
                    await save(input);
                    await api.json(`/examinations/${exam.id}/finalize`, {
                        method: "POST",
                    });
                    notify("معاینه نهایی شد.");
                    go(`/staff/exam?id=${exam.id}`, true);
                },
            );
        };
    } else {
        view.querySelector("[data-amend]").onclick = () =>
            edit(
                "اصلاحیه معاینه",
                field("دلیل اصلاح", "reason", "", {
                    type: "textarea",
                    required: true,
                    maxLength: 500,
                }) +
                    field("تشخیص", "diagnosis", exam.diagnosis, {
                        type: "textarea",
                    }) +
                    field(
                        "یادداشت بیمار",
                        "patient_notes",
                        exam.patient_notes,
                        { type: "textarea" },
                    ),
                "ثبت اصلاحیه",
                async (input) => {
                    await api.json(`/examinations/${id}/amend`, {
                        method: "POST",
                        body: input,
                    });
                    notify("اصلاحیه ثبت شد.");
                    go(location.hash.slice(1), true);
                },
            );
        useActions(view, () =>
            edit(
                "ایجاد نسخه",
                field("توضیحات پزشک (اختیاری)", "notes", "", {
                    type: "textarea",
                }),
                "ایجاد نسخه",
                async ({ notes }) => {
                    const row = await api.json("/prescriptions", {
                        method: "POST",
                        body: { examination_id: id, notes: blank(notes) },
                    });
                    go(`/staff/prescription?id=${row.id}`);
                },
            ),
        );
    }
}
function instructionFields(item) {
    return `<div class="form-grid">${field("تعداد", "quantity", item.quantity, { type: "number", min: 1, max: 10000, required: true })}
    ${field("مقدار مصرف", "dosage", item.dosage, { required: true })}${field("دفعات مصرف", "frequency", item.frequency, { required: true })}
    ${field("زمان مصرف", "timing", item.timing)}${field("مدت مصرف (روز)", "duration_days", item.duration_days, { type: "number", min: 1, max: 3650 })}
    ${field("نحوه مصرف", "administration_method", item.administration_method)}${field("دستور مصرف", "instructions", item.instructions, { type: "textarea", wide: true })}</div>`;
}
export async function prescription({ view, api, params, go }) {
    const id = Number(params.get("id"));
    const row = await api.json(`/prescriptions/${id}`);
    const base = `/prescriptions/${id}`,
        draft = row.status === "DRAFT";
    const reload = () => go(location.hash.slice(1), true);
    view.innerHTML =
        head(
            "نسخه پزشکی",
            row.prescription_number,
            link(`/staff/exam?id=${row.examination_id}`, "بازگشت به معاینه"),
        ) +
        `<section class="card stack">${cardHead("اقلام نسخه", badge(row.status))}
      ${row.notes ? `<p class="note">${e(row.notes)}</p>` : ""}
      ${row.items.map((item) => `<div>${medicationDetails(item)}<div class="row wrap"><span class="muted small">${toman(item.unit_price)}</span>${draft ? `<div class="actions">${button("ویرایش", "", " " + data(item.id, "edit"))}${button("بازگردانی پیش‌فرض", "", data(item.id, "defaults"))}${button("حذف", "danger", data(item.id, "remove"))}</div>` : ""}</div></div>`).join("") || empty("هنوز دارویی به نسخه اضافه نشده است")}
      <div class="actions">${
          draft
              ? button("افزودن دارو", "primary", data(0, "add")) +
                (row.items.length
                    ? button("نهایی‌کردن نسخه", "", data(0, "finalize"))
                    : "")
              : button("دانلود نسخه PDF", "", data(0, "pdf")) +
                button("صدور صورتحساب", "primary", data(0, "invoice"))
      }</div>
    </section>`;
    useActions(view, async (action, itemId) => {
        const item = row.items.find((r) => r.id === Number(itemId));
        if (action === "add")
            edit(
                "جست‌وجوی دارو",
                field("نام یا کد دارو", "search"),
                "جست‌وجو",
                async ({ search }) => {
                    const medicines = await api.json(
                        query("/pharmacy/medications", { search, limit: 30 }),
                    );
                    setTimeout(
                        () =>
                            edit(
                                "افزودن دارو",
                                field("دارو", "medication_id", "", {
                                    required: true,
                                    options: [
                                        ["", "انتخاب کنید"],
                                        ...medicines.items.map((v) => [
                                            v.id,
                                            v.name,
                                        ]),
                                    ],
                                }) +
                                    field("تعداد", "quantity", 1, {
                                        type: "number",
                                        required: true,
                                        min: 1,
                                        max: 10000,
                                    }),
                                "افزودن با دستور پیش‌فرض",
                                async (input) => {
                                    await api.json(`${base}/items`, {
                                        method: "POST",
                                        body: {
                                            medication_id: Number(
                                                input.medication_id,
                                            ),
                                            quantity: Number(input.quantity),
                                        },
                                    });
                                    notify("دارو به نسخه اضافه شد.");
                                    reload();
                                },
                            ),
                        0,
                    );
                },
            );
        if (action === "edit")
            edit(
                "ویرایش دستور مصرف",
                instructionFields(item),
                "ذخیره",
                async (input) => {
                    await api.json(`${base}/items/${itemId}`, {
                        method: "PATCH",
                        body: {
                            ...input,
                            quantity: Number(input.quantity),
                            duration_days: input.duration_days
                                ? Number(input.duration_days)
                                : null,
                        },
                    });
                    reload();
                },
            );
        if (action === "defaults" || action === "remove")
            edit(
                action === "defaults" ? "بازگردانی دستور پیش‌فرض" : "حذف دارو",
                `<p>${e(item.medication_name)}</p>`,
                "تأیید",
                async () => {
                    await api.json(
                        `${base}/items/${itemId}${action === "defaults" ? "/restore-defaults" : ""}`,
                        { method: action === "defaults" ? "POST" : "DELETE" },
                    );
                    reload();
                },
            );
        if (action === "finalize")
            edit(
                "نهایی‌کردن نسخه",
                `<p>${num(row.items.length)} قلم دارو در نسخه ثبت شده است.</p>`,
                "تأیید نهایی",
                async () => {
                    await api.json(`${base}/finalize`, { method: "POST" });
                    notify("نسخه نهایی شد.");
                    reload();
                },
            );
        if (action === "pdf")
            getFile(
                await api.pdf(`${base}/pdf`),
                `${row.prescription_number}.pdf`,
            );
        if (action === "invoice") {
            const clinic = await api.json("/admin/settings");
            edit(
                "صدور صورتحساب",
                field(
                    "هزینه ویزیت (تومان)",
                    "consultation_fee",
                    clinic.consultation_fee,
                    { type: "number", min: 0, required: true },
                ) +
                    field("تخفیف (تومان)", "discount", 0, {
                        type: "number",
                        min: 0,
                        required: true,
                    }),
                "صدور",
                async (input) => {
                    const invoice = await api.json("/billing/invoices", {
                        method: "POST",
                        body: {
                            prescription_id: id,
                            consultation_fee: Number(input.consultation_fee),
                            discount: Number(input.discount),
                        },
                    });
                    notify("صورتحساب صادر شد.");
                    go(`/staff/invoice?id=${invoice.id}`);
                },
            );
        }
    });
}
export async function clinicalSettings({ view, api, go }) {
    const [templates, categories] = await Promise.all([
        api.json("/temperament-templates?include_inactive=true"),
        api.json("/problem-categories"),
    ]);
    view.innerHTML =
        head("تنظیمات بالینی", "الگوهای ثبت‌شده توسط پزشک و دسته‌های مشکلات.") +
        `<div class="stack">
    <section class="card">${cardHead("الگوهای توصیه", button("الگوی جدید", "primary", data(0, "template")))}
    ${
        templates.length
            ? table(
                  ["مزاج", "نوع", "متن", "وضعیت", "عملیات"],
                  templates.map((row) => [
                      e(temperamentLabels[row.temperament]),
                      e(recommendationLabels[row.category]),
                      e(row.text),
                      row.active ? "فعال" : "غیرفعال",
                      button("ویرایش", "", data(row.id, "template")),
                  ]),
              )
            : empty("الگویی تعریف نشده است")
    }</section>
    <section class="card">${cardHead("دسته‌های مشکلات", button("دسته جدید", "primary", data(0, "category")))}
    ${
        categories.length
            ? table(
                  ["دسته", "وضعیت", "عملیات"],
                  categories.map((row) => [
                      e(row.name),
                      row.active ? "فعال" : "غیرفعال",
                      button("ویرایش", "", data(row.id, "category")),
                  ]),
              )
            : empty("دسته‌ای تعریف نشده است")
    }</section></div>`;
    useActions(view, (action, id) => {
        const source = action === "template" ? templates : categories;
        const row = source.find((v) => v.id === Number(id));
        const base =
            action === "template"
                ? "/temperament-templates"
                : "/problem-categories";
        edit(
            action === "template" ? "الگوی توصیه" : "دسته مشکل",
            action === "template"
                ? field("مزاج", "temperament", row?.temperament || "DAMAVI", {
                      options: temperaments,
                  }) +
                      field(
                          "نوع توصیه",
                          "category",
                          row?.category || recommendations[0][0],
                          { options: recommendations },
                      ) +
                      field("متن", "text", row?.text, {
                          type: "textarea",
                          required: true,
                          maxLength: 1000,
                      }) +
                      ('<label class="check"><input type="checkbox" name="active" ' +
                          (row?.active === false ? "" : "checked") +
                          ">فعال</label>")
                : field("نام دسته", "name", row?.name, { required: true }) +
                      ('<label class="check"><input type="checkbox" name="active" ' +
                          (row?.active === false ? "" : "checked") +
                          ">فعال</label>"),
            "ذخیره",
            async (input) => {
                await api.json(row ? `${base}/${row.id}` : base, {
                    method: row ? "PUT" : "POST",
                    body: { ...input, active: Boolean(input.active) },
                });
                notify("ذخیره شد.");
                go("/staff/clinical-settings", true);
            },
        );
    });
}
