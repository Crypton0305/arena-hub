/**
 * ArenaHub global client-side utilities (Bootstrap 5 + HTMX + Vanilla JS).
 */

document.addEventListener("DOMContentLoaded", () => {
    // 1. Auto-dismissible flash alerts after 6 seconds
    const alerts = document.querySelectorAll(".alert-dismissible[data-auto-dismiss='true']");
    alerts.forEach((alertEl) => {
        window.setTimeout(() => {
            if (window.bootstrap && window.bootstrap.Alert) {
                const instance = window.bootstrap.Alert.getOrCreateInstance(alertEl);
                instance.close();
            }
        }, 6000);
    });

    // 2. Password visibility toggles
    document.querySelectorAll("[data-toggle-password]").forEach((button) => {
        button.addEventListener("click", () => {
            const targetId = button.getAttribute("data-toggle-password");
            const input = document.getElementById(targetId);
            const icon = button.querySelector("i");
            if (!input) return;

            const showing = input.type === "text";
            input.type = showing ? "password" : "text";
            if (icon) {
                icon.className = showing ? "bi bi-eye" : "bi bi-eye-slash";
            }
            button.setAttribute("aria-label", showing ? "Show password" : "Hide password");
        });
    });

    // 3. Copy share link / code buttons with brief visual confirmation
    document.querySelectorAll("[data-copy-text]").forEach((button) => {
        button.addEventListener("click", async () => {
            const text = button.getAttribute("data-copy-text") || window.location.href;
            const originalHtml = button.innerHTML;
            try {
                if (navigator.clipboard && navigator.clipboard.writeText) {
                    await navigator.clipboard.writeText(text);
                }
                button.innerHTML = '<i class="bi bi-check2 me-1"></i>Copied';
                window.setTimeout(() => {
                    button.innerHTML = originalHtml;
                }, 1800);
            } catch {
                // Clipboard API may be unavailable on non-HTTPS origins
            }
        });
    });

    // 4. Character counter for constrained textareas
    document.querySelectorAll("[data-char-counter]").forEach((textarea) => {
        const max = textarea.getAttribute("maxlength");
        const outputId = textarea.getAttribute("data-char-counter");
        const counterEl = outputId ? document.getElementById(outputId) : null;
        if (!max || !counterEl) return;

        const update = () => {
            counterEl.textContent = `${textarea.value.length} / ${max}`;
        };
        textarea.addEventListener("input", update);
        update();
    });

    // 5. Attach CSRF token header to non-GET HTMX requests
    if (window.htmx) {
        document.body.addEventListener("htmx:configRequest", (event) => {
            const csrfToken = document
                .querySelector("meta[name='csrf-token']")
                ?.getAttribute("content");
            const method = (event.detail.verb || "get").toLowerCase();
            if (csrfToken && method !== "get") {
                event.detail.headers["X-CSRFToken"] = csrfToken;
            }
        });
    }
});
