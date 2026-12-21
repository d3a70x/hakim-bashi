import assert from "node:assert/strict";
import test from "node:test";

globalThis.document = { documentElement: { dataset: { zone: "Asia/Tehran" } } };
const { addDays, date, dayISO, digits, e, weekStart } = await import(
    "../../app/ui/assets/ui.mjs"
);

test("calendar dates follow Tehran, start on Saturday, and cross Nowruz", () => {
    assert.equal(dayISO(new Date("2026-03-20T21:00:00Z")), "2026-03-21");
    assert.equal(weekStart("2026-03-24"), "2026-03-21");
    assert.equal(addDays("2026-03-20", 1), "2026-03-21");
    assert.match(date("2026-03-21"), /۱۴۰۵.*فروردین/);
});

test("form text normalizes Persian digits and escapes untrusted markup", () => {
    assert.equal(digits("۰۹۱۲-١٢٣"), "0912-123");
    assert.equal(e("<script>\"'&"), "&lt;script&gt;&quot;&#39;&amp;");
});
