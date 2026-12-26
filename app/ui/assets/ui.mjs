export const e = (value) =>
    String(value ?? "").replace(
        /[&<>"']/g,
        (c) =>
            ({
                "&": "&amp;",
                "<": "&lt;",
                ">": "&gt;",
                '"': "&quot;",
                "'": "&#39;",
            })[c],
    );
export const fa = new Intl.NumberFormat("fa-IR");
export const num = (value) => fa.format(value ?? 0);
export const digits = (value) =>
    value.replace(/[۰-۹٠-٩]/g, (c) => String(c.charCodeAt(0) & 15));
export const name = (row) =>
    [row.first_name, row.last_name].filter(Boolean).join(" ");
export const timeZone = document.documentElement.dataset.zone;
const clockDay = new Intl.DateTimeFormat("en-CA", {
    timeZone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
});
const persian = new Intl.DateTimeFormat("fa-IR-u-ca-persian", {
    timeZone,
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
});
const month = new Intl.DateTimeFormat("fa-IR-u-ca-persian", {
    timeZone,
    month: "long",
    year: "numeric",
});
const clock = new Intl.DateTimeFormat("fa-IR", {
    timeZone,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
});
function instant(value) {
    return new Date(value.length === 10 ? value + "T12:00:00Z" : value);
}
export const dayISO = (value = new Date()) => {
    const values = Object.fromEntries(
        clockDay.formatToParts(value).map(({ type, value }) => [type, value]),
    );
    return `${values.year}-${values.month}-${values.day}`;
};
export const addDays = (value, n) => {
    const date = instant(value);
    date.setUTCDate(date.getUTCDate() + n);
    return date.toISOString().slice(0, 10);
};
export const weekStart = (value) =>
    addDays(value, -((instant(value).getUTCDay() + 1) % 7));
export const date = (value) => (value ? persian.format(instant(value)) : "—");
export const monthLabel = (value) => month.format(instant(value));
export const time = (value) => (value ? clock.format(instant(value)) : "—");
const moneyKeys = new Set(["sale_price", "consultation_fee", "discount", "amount"]);
const moneyDigits = (value) => digits(String(value ?? "")).replace(/\D/g, "");
const moneyFormat = (value) => moneyDigits(value).replace(/\B(?=(\d{3})+(?!\d))/g, " ");
export const toman = (value) => `\u2066${moneyFormat(value ?? 0)}\u2069 تومان`;
document.addEventListener("input", (event) => {
    const input = event.target;
    if (!(input instanceof HTMLInputElement) || !input.hasAttribute("data-money")) return;
    const before = moneyDigits(input.value.slice(0, input.selectionStart ?? input.value.length)).length;
    input.value = moneyFormat(input.value);
    let position = 0, count = 0;
    while (position < input.value.length && count < before) {
        if (input.value[position] !== " ") count++;
        position++;
    }
    input.setSelectionRange(position, position);
});
export const visitNames = {
    IN_PERSON: "ویزیت حضوری",
    TELEPHONE: "مشاوره تلفنی",
};
export const weekdays = [
    "شنبه",
    "یکشنبه",
    "دوشنبه",
    "سه‌شنبه",
    "چهارشنبه",
    "پنجشنبه",
    "جمعه",
];
const statuses = {
    PENDING: ["در انتظار تأیید", "warn"],
    CONFIRMED: ["تأیید شده", "ok"],
    CHECKED_IN: ["پذیرش شده", "ok"],
    COMPLETED: ["تکمیل شده", "ok"],
    NO_SHOW: ["عدم مراجعه", "danger"],
    CANCELLED: ["لغو شده", "danger"],
    APPROVED: ["تأیید شده", "ok"],
    REJECTED: ["رد شده", "danger"],
    SUSPENDED: ["مسدود", "danger"],
    DRAFT: ["پیش‌نویس", "warn"],
    FINALIZED: ["نهایی شده", "ok"],
    AMENDED: ["اصلاح شده", "ok"],
    UNPAID: ["پرداخت نشده", "warn"],
    PARTIALLY_PAID: ["پرداخت ناقص", "warn"],
    PAID: ["پرداخت شده", "ok"],
    REFUNDED: ["مسترد شده", "danger"],
};
export const badge = (value) =>
    `<span class="badge ${statuses[value]?.[1] || ""}">${e(statuses[value]?.[0] || value)}</span>`;
export const statusLabel = (value) => statuses[value]?.[0] || value;

const symbols = {
    home: '<path d="m3 10 9-7 9 7v10H3zM9 20v-6h6v6"/>',
    calendar:
        '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M7 3v4m10-4v4M3 10h18m-13 5h2m4 0h2"/>',
    person: '<circle cx="12" cy="8" r="4"/><path d="M4 21v-2a7 7 0 0 1 7-5h2a7 7 0 0 1 7 5v2"/>',
    file: '<path d="M5 3h10l4 4v14H5zM14 3v5h5M8 12h8m-8 4h8"/>',
    tray: '<path d="M3 12l3-7h12l3 7v7H3zM3 12h5l1 3h6l1-3h5"/>',
    medicine:
        '<path d="M5 19a5 5 0 0 1 0-7l7-7a5 5 0 0 1 7 7l-7 7a5 5 0 0 1-7 0Zm4-11 7 7"/>',
    finance:
        '<rect x="3" y="5" width="18" height="15" rx="2"/><path d="M3 10h18M7 15h4"/>',
    add: '<path d="M12 5v14M5 12h14"/>',
    menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
    exit: '<path d="M10 4H4v16h6m4-13 5 5-5 5m5-5H9"/>',
    arrow: '<path d="m14 6-6 6 6 6"/>',
    check: '<path d="m5 12 4 4L19 6"/>',
    settings:
        '<circle cx="12" cy="12" r="3"/><path d="m9 3-.8 2.7-2.7.8-2.4 4.1 2 2.1-.1 2.8 2.4 4.2 2.8-.6 2.4 1.4 4.8-.1.9-2.7 2.6-.9 2.3-4.1-1.9-2.1.1-2.8-2.4-4.1-2.8.6L13 3z"/>',
};
export const icon = (key) =>
    symbols[key]
        ? `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">${symbols[key]}</svg>`
        : "";
export const brand = () =>
    '<a class="brand" href="#/"><img src="/clinic-assets/icon.svg" alt="" width="44" height="44"><span><strong>حکیم‌باشی</strong><small>مطب طب سنتی</small></span></a>';
export const link = (path, label, primary = false, glyph) =>
    `<a class="btn ${primary ? "primary" : ""}" href="#${e(path)}">${icon(glyph)}${e(label)}</a>`;
export const button = (label, cls = "", attrs = "") =>
    `<button type="button" class="btn ${cls}" ${attrs}>${e(label)}</button>`;
export const submit = (label) =>
    `<button type="submit" class="btn primary">${e(label)}</button>`;
export const head = (title, subtitle = "", action = "") =>
    `<header class="page-head"><div><h1>${e(title)}</h1>${subtitle ? `<p>${e(subtitle)}</p>` : ""}</div>${action}</header>`;
export const cardHead = (title, action = "") =>
    `<div class="card-head"><h2>${e(title)}</h2>${action}</div>`;
export const empty = (title, hint = "", action = "") =>
    `<div class="empty"><span class="glyph">${icon("tray")}</span><h2>${e(title)}</h2>${hint ? `<p>${e(hint)}</p>` : ""}${action}</div>`;
let fieldSequence = 0;
export function field(label, key, value = "", opts = {}) {
    const {
        type = "text",
        required,
        wide,
        hint,
        placeholder,
        autocomplete,
        min,
        max,
        maxLength,
        inputmode,
        options,
        dir,
    } = opts;
    const id = `field-${++fieldSequence}`;
    const descriptions = hint ? `${id}-hint ${id}-error` : `${id}-error`;
    const attrs = `name="${e(key)}" aria-labelledby="${id}-label" aria-describedby="${descriptions}"${required ? " required" : ""}${dir ? ` dir="${dir}"` : ""}${min !== undefined ? ` min="${min}"` : ""}${max !== undefined ? ` max="${max}"` : ""}${maxLength ? ` maxlength="${maxLength}"` : ""}${placeholder ? ` placeholder="${e(placeholder)}"` : ""}${inputmode ? ` inputmode="${e(inputmode)}"` : ""}${autocomplete ? ` autocomplete="${e(autocomplete)}"` : ""}`;
    let input;
    if (options)
        input = `<select ${attrs}>${options
            .map(
                ([id, title]) =>
                    `<option value="${e(id)}" ${String(id) === String(value ?? "") ? "selected" : ""}>${e(title)}</option>`,
            )
            .join("")}</select>`;
    else if (type === "textarea")
        input = `<textarea ${attrs}>${e(value)}</textarea>`;
    else if (moneyKeys.has(key))
        input = `<input type="text" dir="ltr" inputmode="numeric" data-money value="${e(moneyFormat(value))}" ${attrs}>`;
    else input = `<input type="${e(type)}" value="${e(value)}" ${attrs}>`;
    return `<label class="field${wide ? " wide" : ""}"><span id="${id}-label">${e(label)}</span>${input}${hint ? `<small id="${id}-hint">${e(hint)}</small>` : ""}<span class="field-error" id="${id}-error"></span></label>`;
}
export const check = (label, key, checked) =>
    `<label class="check"><input type="checkbox" name="${e(key)}" ${checked ? "checked" : ""}>${e(label)}</label>`;
export const form = (fields, caption, cls = "stack") =>
    `<form class="${cls}">${fields}<p class="form-error" aria-live="polite"></p><div class="actions">${submit(caption)}</div></form>`;
const validations = {
    401: "ورود ناموفق بود. اطلاعات حساب را بررسی کنید یا دوباره وارد شوید.",
    403: "این حساب به این بخش دسترسی ندارد.",
    404: "مورد درخواستی پیدا نشد.",
    409: "این تغییر با اطلاعات ثبت‌شده تداخل دارد. اطلاعات را تازه کنید و دوباره تلاش کنید.",
    422: "اطلاعات واردشده را بررسی کنید.",
    429: "تعداد درخواست‌ها زیاد است. کمی صبر کنید و دوباره تلاش کنید.",
};
export function errorText(error) {
    if (error.userMessage) return error.userMessage;
    if (error.status === 422) {
        const labels = {
            mobile: "شماره همراه",
            birth_date: "تاریخ تولد",
            password: "رمز عبور",
            password_confirmation: "تکرار رمز عبور",
            first_name: "نام",
            last_name: "نام خانوادگی",
            code: "کد تأیید",
            starts_at: "زمان شروع",
            ends_at: "زمان پایان",
            amount: "مبلغ",
            quantity: "تعداد",
        };
        const fields = [
            ...new Set(
                error.fields
                    ?.map((row) => labels[row.location?.at?.(-1)])
                    .filter(Boolean),
            ),
        ];
        if (fields.length)
            return `این موارد را بررسی کنید: ${fields.join("، ")}.`;
    }
    return (
        validations[error.status] ||
        "در ارتباط با سامانه مشکلی پیش آمد. دوباره تلاش کنید."
    );
}
export const userError = (userMessage, field) =>
    Object.assign(new Error(userMessage), {
        userMessage,
        fields: field ? [{ location: ["body", field] }] : [],
    });
export const values = (form) => Object.fromEntries(
    [...new FormData(form)].map(([key, value]) => [key, moneyKeys.has(key) ? moneyDigits(value) : value]),
);
export const blank = (value) => value?.trim() || null;
export const lines = (value) =>
    (value ?? "")
        .split("\n")
        .map((v) => v.trim())
        .filter(Boolean);

export function onSubmit(node, handler) {
    node.addEventListener("submit", async (event) => {
        event.preventDefault();
        const control = node.querySelector("[type=submit]");
        const errorEl = node.querySelector(".form-error");
        if (control.disabled) return;
        control.disabled = true;
        const label = control.textContent;
        control.textContent = "در حال ثبت…";
        if (errorEl) errorEl.textContent = "";
        node.querySelectorAll(".field-error").forEach((el) => {
            el.textContent = "";
        });
        node.querySelectorAll("[aria-invalid]").forEach((el) =>
            el.removeAttribute("aria-invalid"),
        );
        try {
            await handler(values(node), node);
        } catch (error) {
            let firstInvalid;
            for (const { location } of error.fields ?? []) {
                const invalid = node.elements.namedItem(location?.[1] ?? "");
                const inlineError = invalid
                    ?.closest?.(".field")
                    ?.querySelector(".field-error");
                if (!inlineError) continue;
                invalid.setAttribute("aria-invalid", "true");
                inlineError.textContent =
                    error.userMessage || "مقدار این فیلد را بررسی کنید.";
                firstInvalid ??= invalid;
            }
            if (errorEl) errorEl.textContent = errorText(error);
            else notify(errorText(error));
            firstInvalid?.focus();
        } finally {
            control.disabled = false;
            control.textContent = label;
        }
    });
}
let noticeTimer;
export function notify(message) {
    document.getElementById("notice").textContent = message;
    clearTimeout(noticeTimer);
    noticeTimer = setTimeout(() => {
        document.getElementById("notice").textContent = "";
    }, 4500);
}
export function edit(title, fields, caption, handler) {
    const modal = document.getElementById("modal");
    const content = document.getElementById("modal-content");
    content.innerHTML = `<div class="card-head"><h2 id="modal-title">${e(title)}</h2>${button("بستن", "ghost", "data-close")}</div>${form(fields, caption)}`;
    content.querySelector("[data-close]").onclick = () => modal.close();
    onSubmit(content.querySelector("form"), async (values, node) => {
        await handler(values, node);
        modal.close();
    });
    if (!modal.open) modal.showModal();
}
export const table = (headers, rows) =>
    `<div class="table-wrap"><table class="table"><thead><tr>${headers.map((h) => `<th scope="col">${e(h)}</th>`).join("")}</tr></thead><tbody>${rows
        .map(
            (row) =>
                `<tr>${row.map((cell) => `<td>${cell}</td>`).join("")}</tr>`,
        )
        .join("")}</tbody></table></div>`;
export function getFile(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export const data = (id, action) =>
    `data-id="${e(id)}" data-action="${e(action)}"`;
export const pathLink = (path, label) =>
    `<a class="text-link" href="#${e(path)}">${e(label)}</a>`;
export const marriage = [
    ["", "انتخاب کنید"],
    ["single", "مجرد"],
    ["married", "متأهل"],
    ["other", "سایر"],
];
export const visitOptions = Object.entries(visitNames);
export function useActions(container, handler) {
    container.addEventListener("click", async (event) => {
        const control = event.target.closest("button[data-action]");
        if (!control || control.disabled) return;
        control.disabled = true;
        try {
            await handler(control.dataset.action, control.dataset.id, control);
        } catch (error) {
            notify(errorText(error));
        } finally {
            control.disabled = false;
        }
    });
}
