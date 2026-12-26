import { query } from "./api.mjs";
import { pager } from "./patient.mjs";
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
    getFile,
    head,
    link,
    notify,
    num,
    onSubmit,
    pathLink,
    submit,
    table,
    toman,
    useActions,
    userError,
} from "./ui.mjs";

function medicationFields(row, categories) {
    return `<div class="form-grid">${field("نام دارو", "name", row.name, { required: true, maxLength: 200 })}
    ${field("کد دارو", "code", row.code, { required: true, maxLength: 40, dir: "ltr" })}
    ${field("دسته", "category_id", row.category_id, { required: true, options: [["", "انتخاب کنید"], ...categories.map((r) => [r.id, r.name])] })}
    ${field("شکل دارویی", "pharmaceutical_form", row.pharmaceutical_form, { required: true })}
    ${field("واحد فروش", "unit", row.unit, { required: true })}
    ${row.id ? "" : field("قیمت (تومان)", "sale_price", 0, { type: "number", min: 0, required: true }) + field("موجودی آغازین", "stock_quantity", 0, { type: "number", min: 0, required: true })}
    ${field("آستانه کمبود", "low_stock_threshold", row.low_stock_threshold ?? 0, { type: "number", min: 0, required: true })}
    ${field("مقدار مصرف پیش‌فرض", "default_dosage", row.default_dosage, { required: true })}
    ${field("دفعات مصرف پیش‌فرض", "default_frequency", row.default_frequency, { required: true })}
    ${field("زمان مصرف", "default_timing", row.default_timing)}${field("مدت مصرف (روز)", "default_duration_days", row.default_duration_days, { type: "number", min: 1, max: 3650 })}
    ${field("نحوه مصرف", "default_method", row.default_method)}${field("دستور پیش‌فرض", "default_instructions", row.default_instructions, { type: "textarea", wide: true })}
    ${field("توضیحات تکمیلی", "additional_instructions", row.additional_instructions, { type: "textarea", wide: true })}
    ${field("توضیح کالا", "description", row.description, { type: "textarea", wide: true })}</div>`;
}
export async function pharmacy({ view, api, params, go, role }) {
    const offset = Math.max(0, Number(params.get("offset")) || 0);
    const filters = {
        search: params.get("search") || "",
        category_id: params.get("category_id") || "",
        active: params.get("active") || "true",
        low_stock: params.get("low_stock") || "false",
    };
    const [page, categories] = await Promise.all([
        api.json(
            query("/pharmacy/medications", { ...filters, limit: 20, offset }),
        ),
        api.json("/pharmacy/categories"),
    ]);
    const canEdit = role !== "RECEPTIONIST";
    view.innerHTML =
        head(
            "داروخانه",
            "موجودی داروها، قیمت فروش و دستور مصرف پیش‌فرض.",
            canEdit ? button("افزودن دارو", "primary", data(0, "new")) : "",
        ) +
        `<div class="stack"><section class="card">${cardHead("فهرست داروها", canEdit ? button("دسته‌بندی داروها", "", data(0, "categories")) : "")}
    <form class="toolbar">${field("نام یا کد دارو", "search", filters.search, { type: "search" })}
      ${field("دسته", "category_id", filters.category_id, { options: [["", "همه دسته‌ها"], ...categories.map((row) => [row.id, row.name])] })}
      ${field("وضعیت", "active", filters.active, {
          options: [
              ["true", "فعال"],
              ["false", "غیرفعال"],
          ],
      })}
      ${field("موجودی", "low_stock", filters.low_stock, {
          options: [
              ["false", "همه"],
              ["true", "کم‌موجود"],
          ],
      })}${submit("نمایش")}<p class="form-error"></p></form>
    ${
        page.items.length
            ? table(
                  ["دارو", "کد", "دسته", "قیمت", "موجودی", "عملیات"],
                  page.items.map((row) => [
                      e(row.name),
                      `<bdi>${e(row.code)}</bdi>`,
                      e(row.category_name),
                      toman(row.sale_price),
                      `${num(row.stock_quantity)} ${e(row.unit)}${row.stock_quantity <= row.low_stock_threshold ? ' <span class="badge warn">کم‌موجود</span>' : ""}`,
                      button("جزئیات", "", data(row.id, "details")),
                  ]),
              )
            : empty("دارویی پیدا نشد")
    }
    ${pager("/staff/pharmacy", offset, page.total, 20, filters)}</section></div>`;
    onSubmit(view.querySelector("form"), (input) =>
        go(query("/staff/pharmacy", input)),
    );
    const reload = () => go(location.hash.slice(1), true);
    function openMedication(row = {}) {
        const active = categories.filter((category) => category.active);
        if (!active.length)
            throw userError("ابتدا یک دسته فعال برای دارو ایجاد کنید.");
        edit(
            row.id ? "ویرایش دارو" : "افزودن دارو",
            medicationFields(row, active),
            "ذخیره",
            async (input) => {
                const payload = {
                    ...input,
                    category_id: Number(input.category_id),
                    sale_price: row.id
                        ? row.sale_price
                        : Number(input.sale_price),
                    stock_quantity: row.id
                        ? row.stock_quantity
                        : Number(input.stock_quantity),
                    low_stock_threshold: Number(input.low_stock_threshold),
                    default_duration_days: input.default_duration_days
                        ? Number(input.default_duration_days)
                        : null,
                };
                for (const key of [
                    "default_timing",
                    "default_method",
                    "default_instructions",
                    "additional_instructions",
                    "description",
                ])
                    payload[key] = blank(input[key]);
                await api.json(
                    row.id
                        ? `/pharmacy/medications/${row.id}`
                        : "/pharmacy/medications",
                    { method: row.id ? "PUT" : "POST", body: payload },
                );
                notify("دارو ذخیره شد.");
                reload();
            },
        );
    }
    useActions(view, async (action, id) => {
        if (action === "new") {
            openMedication();
            return;
        }
        if (action === "categories") {
            edit(
                "دسته‌بندی داروها",
                `<div class="stack">${categories.map((row) => `<div class="row"><span>${e(row.name)}</span><span class="muted small">${row.active ? "فعال" : "غیرفعال"}</span></div>`).join("")}</div>` +
                    field("نام دسته جدید", "name", "", {
                        required: true,
                        maxLength: 100,
                    }),
                "افزودن دسته",
                async ({ name }) => {
                    await api.json("/pharmacy/categories", {
                        method: "POST",
                        body: { name },
                    });
                    notify("دسته اضافه شد.");
                    reload();
                },
            );
            return;
        }
        const row = page.items.find((r) => r.id === Number(id));
        const base = `/pharmacy/medications/${row.id}`;
        const history = await api.json(`${base}/history`);
        const options = [
            ["stock", "اصلاح موجودی"],
            ...(canEdit
                ? [
                      ["edit", "ویرایش دارو"],
                      ["price", "تغییر قیمت"],
                      ["active", row.active ? "غیرفعال‌کردن" : "فعال‌کردن"],
                  ]
                : []),
        ];
        edit(
            row.name,
            `<div class="stack"><p>${e(row.default_dosage)} · ${e(row.default_frequency)} · ${e(row.default_instructions || "")}</p>
      <details><summary>تاریخچه قیمت</summary>${history.prices.map((r) => `<p>${e(date(r.created_at))} · ${toman(r.old_price)} ← ${toman(r.new_price)}</p>`).join("") || "<p>تغییری ثبت نشده است.</p>"}</details>
      <details><summary>تاریخچه موجودی</summary>${history.movements.map((r) => `<p>${e(date(r.created_at))} · ${num(r.quantity_delta)} · ${e(r.note || "")}</p>`).join("") || "<p>گردشی ثبت نشده است.</p>"}</details></div>` +
                field("اقدام", "operation", "", {
                    options: [["", "انتخاب کنید"], ...options],
                    required: true,
                }),
            "ادامه",
            ({ operation }) => {
                setTimeout(() => {
                    if (operation === "edit") {
                        openMedication(row);
                        return;
                    }
                    if (operation === "stock")
                        edit(
                            "اصلاح موجودی",
                            field(
                                "تغییر موجودی (مثبت یا منفی)",
                                "quantity_delta",
                                "",
                                {
                                    type: "number",
                                    min: -100000,
                                    max: 100000,
                                    required: true,
                                },
                            ) +
                                field("دلیل", "note", "", {
                                    required: true,
                                    maxLength: 500,
                                }),
                            "ثبت",
                            async (input) => {
                                await api.json(`${base}/stock`, {
                                    method: "POST",
                                    body: {
                                        quantity_delta: Number(
                                            input.quantity_delta,
                                        ),
                                        note: input.note,
                                    },
                                });
                                notify("موجودی به‌روز شد.");
                                reload();
                            },
                        );
                    if (operation === "price")
                        edit(
                            "تغییر قیمت",
                            field(
                                "قیمت جدید (تومان)",
                                "sale_price",
                                row.sale_price,
                                { type: "number", min: 0, required: true },
                            ),
                            "ثبت قیمت",
                            async (input) => {
                                await api.json(`${base}/price`, {
                                    method: "POST",
                                    body: {
                                        sale_price: Number(input.sale_price),
                                    },
                                });
                                notify("قیمت به‌روز شد.");
                                reload();
                            },
                        );
                    if (operation === "active")
                        edit(
                            row.active ? "غیرفعال‌کردن دارو" : "فعال‌کردن دارو",
                            `<p>${e(row.name)}</p>`,
                            "تأیید",
                            async () => {
                                await api.json(
                                    `${base}/active?active=${!row.active}`,
                                    { method: "PATCH" },
                                );
                                notify("وضعیت دارو به‌روز شد.");
                                reload();
                            },
                        );
                }, 0);
            },
        );
    });
}
const methods = {
    CASH: "نقدی",
    POS: "کارتخوان",
    BANK_TRANSFER: "انتقال بانکی",
};
export async function invoices({ view, api, params, go, path }) {
    const staff = path.startsWith("/staff/");
    const target = staff ? "/staff/invoice" : "/portal/invoice";
    const status = params.get("status") || "";
    const offset = Math.max(0, Number(params.get("offset")) || 0);
    const rows = await api.json(
        query("/billing/invoices", { status, limit: 21, offset }),
    );
    const labels = [
        ["", "همه وضعیت‌ها"],
        ["UNPAID", "پرداخت نشده"],
        ["PARTIALLY_PAID", "پرداخت ناقص"],
        ["PAID", "پرداخت شده"],
        ["CANCELLED", "لغو شده"],
        ["REFUNDED", "مسترد شده"],
    ];
    view.innerHTML =
        head(
            "صورتحساب‌ها",
            staff
                ? "مرور صورتحساب‌ها، پرداخت و تحویل دارو."
                : "صورتحساب‌ها و رسیدهای حساب شما.",
        ) +
        `<section class="card"><form class="toolbar">${field("وضعیت پرداخت", "status", status, { options: labels })}${submit("نمایش")}<p class="form-error"></p></form>
      ${
          rows.length
              ? table(
                    ["شماره صورتحساب", "تاریخ", "مبلغ", "مانده", "وضعیت"],
                    rows
                        .slice(0, 20)
                        .map((row) => [
                            pathLink(
                                `${target}?id=${row.id}`,
                                row.invoice_number,
                            ),
                            e(date(row.created_at)),
                            toman(row.total),
                            toman(row.balance),
                            badge(row.status),
                        ]),
                )
              : empty("صورتحسابی برای نمایش وجود ندارد")
      }
      ${pager(path, offset, offset + rows.length, 20, { status })}</section>`;
    onSubmit(view.querySelector("form"), (input) => go(query(path, input)));
}
export async function invoice({ view, api, params, go, path, role }) {
    const id = Number(params.get("id"));
    const staff = path.startsWith("/staff/");
    const base = `/billing/invoices/${id}`;
    const row = await api.json(base);
    const payable =
        staff &&
        row.balance > 0 &&
        ["UNPAID", "PARTIALLY_PAID"].includes(row.status);
    view.innerHTML =
        head(
            "جزئیات صورتحساب",
            row.invoice_number,
            link(staff ? "/staff/billing" : "/portal/billing", "صورتحساب‌ها"),
        ) +
        `<div class="grid2"><section class="card">${cardHead("اقلام", badge(row.status))}
      ${
          row.items.length
              ? table(
                    ["دارو", "تعداد", "قیمت واحد", "مبلغ"],
                    row.items.map((item) => [
                        e(item.medication_name),
                        num(item.quantity),
                        toman(item.unit_price),
                        toman(item.line_total),
                    ]),
                )
              : empty("قلم دارویی ثبت نشده است")
      }
      <div class="actions section-gap">${button("دانلود صورتحساب PDF", "", data(id, "pdf"))}
      ${staff && row.prescription_id ? button("دانلود نسخه PDF", "", data(row.prescription_id, "rx")) : ""}</div></section>
      <section class="card stack">${cardHead("جمع پرداخت")}
      ${[
          ["ویزیت", row.consultation_fee],
          ["مبلغ داروها", row.medication_subtotal],
          ["تخفیف", row.discount],
          ["مبلغ نهایی", row.total],
          ["پرداخت شده", row.paid],
          ["مانده", row.balance],
      ]
          .map(
              ([label, amount]) =>
                  `<div class="row"><span>${label}</span><strong>${toman(amount)}</strong></div>`,
          )
          .join("")}
      <div class="actions">${payable ? button("ثبت پرداخت", "primary", data(id, "pay")) : ""}
        ${staff && row.status === "PAID" && !row.dispensed_at ? button("تحویل دارو", "primary", data(id, "dispense")) : ""}
        ${staff && row.paid > 0 && !row.dispensed_at && role === "SUPER_ADMIN" && ["PAID", "PARTIALLY_PAID"].includes(row.status) ? button("بازپرداخت", "", data(id, "refund")) : ""}
        ${staff && role !== "RECEPTIONIST" && row.status === "UNPAID" ? button("لغو صورتحساب", "danger", data(id, "cancel")) : ""}</div>
      ${row.dispensed_at ? '<p class="note">دارو تحویل شده است.</p>' : ""}</section></div>
      <section class="card section-gap">${cardHead("تاریخچه پرداخت")}${
          row.payments.length
              ? table(
                    ["تاریخ", "نوع", "روش", "مبلغ"],
                    row.payments.map((p) => [
                        e(date(p.created_at)),
                        p.kind === "REFUND" ? "بازپرداخت" : "پرداخت",
                        e(methods[p.method]),
                        toman(p.amount),
                    ]),
                )
              : empty("تراکنشی ثبت نشده است")
      }</section>`;
    const reload = () => go(location.hash.slice(1), true);
    useActions(view, async (action, ref) => {
        if (action === "pdf")
            getFile(await api.pdf(`${base}/pdf`), `${row.invoice_number}.pdf`);
        if (action === "rx")
            getFile(
                await api.pdf(`/prescriptions/${ref}/pdf`),
                `prescription-${ref}.pdf`,
            );
        if (action === "pay" || action === "refund") {
            const pay = action === "pay";
            let key = crypto.randomUUID(),
                last = "";
            edit(
                pay ? "ثبت پرداخت" : "ثبت بازپرداخت",
                field("مبلغ (تومان)", "amount", pay ? row.balance : row.paid, {
                    type: "number",
                    required: true,
                    min: 1,
                    max: pay ? row.balance : row.paid,
                }) +
                    (pay && row.payments.length === 0
                        ? field("تخفیف (تومان)", "discount", row.discount, { type: "number", min: 0, required: true })
                        : "") +
                    (pay
                        ? field("روش پرداخت", "method", "POS", {
                              options: Object.entries(methods),
                          }) +
                          field("شماره پیگیری (اختیاری)", "reference", "", {
                              maxLength: 120,
                          })
                        : field("دلیل بازپرداخت", "reason", "", {
                              type: "textarea",
                              required: true,
                              maxLength: 500,
                          })),
                "ثبت",
                async (input) => {
                    const signature = JSON.stringify(input);
                    if (last && last !== signature) key = crypto.randomUUID();
                    last = signature;
                    const body = {
                        ...input,
                        amount: Number(input.amount),
                        idempotency_key: key,
                    };
                    if (input.discount !== undefined) body.discount = Number(input.discount);
                    if (pay) body.reference = blank(input.reference);
                    await api.json(`${base}/${pay ? "payments" : "refund"}`, {
                        method: "POST",
                        body,
                    });
                    notify("تراکنش ثبت شد.");
                    reload();
                },
            );
        }
        if (action === "dispense")
            edit(
                "تحویل دارو",
                "<p>با ثبت تحویل، موجودی اقلام این صورتحساب کم می‌شود.</p>",
                "تأیید تحویل",
                async () => {
                    await api.json(`${base}/dispense`, { method: "POST" });
                    notify("تحویل ثبت شد.");
                    reload();
                },
            );
        if (action === "cancel")
            edit(
                "لغو صورتحساب",
                field("دلیل لغو", "reason", "", {
                    type: "textarea",
                    required: true,
                    maxLength: 500,
                }),
                "تأیید لغو",
                async (input) => {
                    await api.json(`${base}/cancel`, {
                        method: "POST",
                        body: input,
                    });
                    notify("صورتحساب لغو شد.");
                    reload();
                },
            );
    });
}
