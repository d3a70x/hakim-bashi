const SESSION_KEY = "hakim-bashi-session";

export class ApiError extends Error {
    constructor(status, problem) {
        super(problem?.detail || "");
        this.status = status;
        this.fields = problem?.errors || [];
    }
}

export function createClient(prefix, storage, fetcher = globalThis.fetch) {
    let session;
    let refreshing;
    let identity = 0;
    try {
        session = JSON.parse(storage.getItem(SESSION_KEY));
    } catch {
        session = null;
    }

    function save(next) {
        session = next;
        if (next) storage.setItem(SESSION_KEY, JSON.stringify(next));
        else storage.removeItem(SESSION_KEY);
    }

    async function send(path, { method = "GET", body, token, signal } = {}) {
        const headers = { Accept: "application/json" };
        if (body !== undefined) headers["Content-Type"] = "application/json";
        if (token) headers.Authorization = `Bearer ${token}`;
        const response = await fetcher(prefix + path, {
            method,
            headers,
            signal,
            cache: "no-store",
            ...(body === undefined ? {} : { body: JSON.stringify(body) }),
        });
        if (!response.ok) {
            const problem = await response.json().catch(() => null);
            throw new ApiError(response.status, problem);
        }
        return response;
    }

    async function refresh(previous, account) {
        if (!session || identity !== account) throw new ApiError(401);
        if (session !== previous) return session;
        if (!refreshing) {
            refreshing = (async () => {
                try {
                    const response = await send("/auth/refresh", {
                        method: "POST",
                        body: { refresh_token: previous.refresh_token },
                    });
                    const next = {
                        ...(await response.json()),
                        role: previous.role,
                    };
                    if (session !== previous) throw new ApiError(401);
                    save(next);
                    return next;
                } catch (error) {
                    if (
                        session === previous &&
                        [400, 401, 403, 404].includes(error.status)
                    )
                        save(null);
                    throw error;
                } finally {
                    refreshing = undefined;
                }
            })();
        }
        return refreshing;
    }

    async function request(path, options = {}) {
        const previous = options.public ? null : session;
        const account = identity;
        try {
            return await send(path, {
                ...options,
                token: previous?.access_token,
            });
        } catch (error) {
            if (error.status !== 401 || !previous || !session) throw error;
            const next = await refresh(previous, account);
            return send(path, { ...options, token: next.access_token });
        }
    }

    return {
        session: () => session,
        clear: () => {
            identity += 1;
            save(null);
        },
        async json(path, options) {
            const response = await request(path, options);
            return response.status === 204 ? null : response.json();
        },
        pdf: async (path) => (await request(path)).blob(),
        async login(staff, payload) {
            const response = await send(
                staff ? "/auth/admin/login" : "/auth/patients/login",
                {
                    method: "POST",
                    body: payload,
                },
            );
            const tokens = await response.json();
            let role = staff ? "SUPER_ADMIN" : "PATIENT";
            // The decoded role selects navigation only. The API authorizes every operation.
            try {
                const part = tokens.access_token
                    .split(".")[1]
                    .replace(/-/g, "+")
                    .replace(/_/g, "/");
                role = JSON.parse(atob(part)).role ?? role;
            } catch {
                /* The API still validates the session and requests. */
            }
            identity += 1;
            save({ ...tokens, role });
        },
        async logout() {
            if (!session) return;
            const active = session;
            const account = identity;
            try {
                const current = refreshing ? await refreshing : active;
                try {
                    await send("/auth/logout", {
                        method: "POST",
                        body: { refresh_token: current.refresh_token },
                        token: current.access_token,
                    });
                } catch (error) {
                    if (error.status !== 401) throw error;
                    const next = await refresh(current, account);
                    await send("/auth/logout", {
                        method: "POST",
                        body: { refresh_token: next.refresh_token },
                        token: next.access_token,
                    });
                }
            } finally {
                if (account === identity) {
                    identity += 1;
                    save(null);
                }
            }
        },
    };
}

export function query(path, params) {
    const values = new URLSearchParams(
        Object.entries(params).filter(
            ([, value]) =>
                value !== undefined && value !== null && value !== "",
        ),
    );
    return values.size ? `${path}?${values}` : path;
}
