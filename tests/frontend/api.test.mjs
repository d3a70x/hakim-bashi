import assert from "node:assert/strict";
import test from "node:test";

import { ApiError, createClient, query } from "../../app/ui/assets/api.mjs";

function storage(initial) {
    let value = initial ? JSON.stringify(initial) : null;
    return {
        getItem: () => value,
        setItem: (_, next) => {
            value = next;
        },
        removeItem: () => {
            value = null;
        },
    };
}

const old = {
    access_token: "expired",
    refresh_token: "old-refresh",
    role: "PATIENT",
};
const ok = (payload) => Response.json(payload);
const denied = () => Response.json({ detail: "Unauthorized" }, { status: 401 });

test("concurrent expired requests share one refresh and retry with the rotated token", async () => {
    const store = storage(old);
    const attempts = [];
    let rotations = 0;
    const client = createClient("/api/v1", store, async (path, request) => {
        if (path.endsWith("/auth/refresh")) {
            rotations += 1;
            assert.deepEqual(JSON.parse(request.body), {
                refresh_token: "old-refresh",
            });
            return ok({
                access_token: "current",
                refresh_token: "new-refresh",
            });
        }
        attempts.push([path, request.headers.Authorization]);
        return request.headers.Authorization === "Bearer current"
            ? ok({ path })
            : denied();
    });
    const result = await Promise.all([
        client.json("/appointments"),
        client.json("/prescriptions/me"),
    ]);
    assert.equal(rotations, 1);
    assert.equal(attempts.length, 4);
    assert.equal(result.length, 2);
    assert.equal(client.session().refresh_token, "new-refresh");
});

test("rejected refresh removes the session while public auth errors do not refresh it", async () => {
    const paths = [];
    const client = createClient("/api/v1", storage(old), async (path) => {
        paths.push(path);
        return denied();
    });
    await assert.rejects(
        client.json("/auth/patients/login", { public: true }),
        ApiError,
    );
    assert.equal(client.session().access_token, "expired");
    await assert.rejects(client.json("/patients/me/profile"), ApiError);
    assert.equal(client.session(), null);
    assert.deepEqual(paths, [
        "/api/v1/auth/patients/login",
        "/api/v1/patients/me/profile",
        "/api/v1/auth/refresh",
    ]);
});

test("logout revokes the refresh token restored after an expired access token", async () => {
    const logouts = [];
    const client = createClient(
        "/api/v1",
        storage(old),
        async (path, options) => {
            if (path.endsWith("/auth/refresh"))
                return ok({
                    access_token: "current",
                    refresh_token: "new-refresh",
                });
            logouts.push(JSON.parse(options.body).refresh_token);
            return options.headers.Authorization === "Bearer current"
                ? new Response(null, { status: 204 })
                : denied();
        },
    );
    await client.logout();
    assert.equal(client.session(), null);
    assert.deepEqual(logouts, ["old-refresh", "new-refresh"]);
});

test("query encodes Persian input and keeps explicit false and zero values", () => {
    const url = new URL(
        query("/patients", {
            search: "آزمون رابط",
            offset: 0,
            archived: false,
            other: "",
        }),
        "http://localhost",
    );
    assert.equal(url.searchParams.get("search"), "آزمون رابط");
    assert.equal(url.searchParams.get("offset"), "0");
    assert.equal(url.searchParams.get("archived"), "false");
    assert.equal(url.searchParams.has("other"), false);
});
