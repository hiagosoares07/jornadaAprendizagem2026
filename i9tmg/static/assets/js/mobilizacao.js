(function () {
    function setTab(tab) {
        var selected = tab || "mobilizacao";
        document.querySelectorAll(".tab-panel").forEach(function (panel) {
            panel.classList.toggle("is-active", panel.id === "tab-" + selected);
        });
        document.querySelectorAll(".tab-button").forEach(function (button) {
            var active = button.dataset.tab === selected;
            button.classList.toggle("bg-[color:var(--primary)]", active && window.innerWidth >= 768);
            button.classList.toggle("text-[color:var(--primary-foreground)]", active && window.innerWidth >= 768);
            button.classList.toggle("shadow-sm", active && window.innerWidth >= 768);
            button.classList.toggle("text-[color:var(--primary)]", active && window.innerWidth < 768);
            button.classList.toggle("border-b-2", active && window.innerWidth < 768);
            button.classList.toggle("border-[color:var(--accent)]", active && window.innerWidth < 768);
            button.classList.toggle("text-[color:var(--muted-foreground)]", !active);
        });
        var url = new URL(window.location);
        url.searchParams.set("tab", selected);
        window.history.replaceState({}, "", url);
    }

    function initWizard(form) {
        var step = 0;
        var steps = Array.prototype.slice.call(form.querySelectorAll(".wizard-step"));
        var bars = Array.prototype.slice.call(form.querySelectorAll(".wizard-bar"));
        var prev = form.querySelector("[data-wizard-prev]");
        var next = form.querySelector("[data-wizard-next]");
        var submit = form.querySelector("[data-wizard-submit]");
        var error = form.querySelector(".wizard-error");

        function field(name) {
            return form.querySelector("[name='" + name + "']");
        }

        function stepLabels() {
            return Array.prototype.slice.call(form.querySelectorAll("[name='steps']")).map(function (input) {
                return input.value.trim();
            }).filter(Boolean);
        }

        function showError(message) {
            error.textContent = message;
            error.classList.remove("hidden");
        }

        function clearError() {
            error.textContent = "";
            error.classList.add("hidden");
        }

        function validCurrentStep() {
            clearError();
            if (step === 0 && (!field("title").value.trim() || !field("driver").value.trim() || !field("departure_date").value.trim() || !field("arrival_date").value.trim())) {
                showError("Preencha título e funcionário para avançar.");
                return false;
            }
            if (step === 1 && (!field("origin").value.trim() || !field("destination").value.trim())) {
                showError("Preencha origem e destino para avançar.");
                return false;
            }
            if (step === 2 && stepLabels().length === 0) {
                showError("Informe ao menos uma etapa.");
                return false;
            }
            return true;
        }

        function updateReview() {
            form.querySelector(".review-title").textContent = field("title").value || "-";
            form.querySelector(".review-driver").textContent = field("driver").value || "-";
            form.querySelector(".review-route").textContent = (field("origin").value || "-") + " -> " + (field("destination").value || "-");
            form.querySelector(".review-departure").textContent = field("departure_date").value || "-";
            form.querySelector(".review-arrival").textContent = field("arrival_date").value || "-";
            form.querySelector(".review-steps").textContent = stepLabels().length + " etapas";
        }

        function render() {
            steps.forEach(function (section, index) {
                section.classList.toggle("is-active", index === step);
            });
            bars.forEach(function (bar, index) {
                bar.classList.toggle("bg-[color:var(--primary)]", index <= step);
                bar.classList.toggle("bg-[color:var(--secondary)]", index > step);
            });
            prev.disabled = step === 0;
            prev.classList.toggle("opacity-40", step === 0);
            next.classList.toggle("hidden", step === steps.length - 1);
            submit.classList.toggle("hidden", step !== steps.length - 1);
            if (step === steps.length - 1) updateReview();
        }

        form.querySelector("[data-wizard-next]").addEventListener("click", function () {
            if (!validCurrentStep()) return;
            step = Math.min(step + 1, steps.length - 1);
            render();
        });
        form.querySelector("[data-wizard-prev]").addEventListener("click", function () {
            clearError();
            step = Math.max(step - 1, 0);
            render();
        });
        form.querySelector("[data-add-step]").addEventListener("click", function () {
            var list = form.querySelector(".step-list");
            var row = document.createElement("div");
            row.className = "step-row flex items-center gap-2";
            row.innerHTML = '<input type="hidden" name="step_ids" value=""><input name="steps" required class="w-full rounded-md border border-[color:var(--border)] px-3 py-2 text-sm outline-none focus:ring-2 focus:ring-[color:var(--primary)]"><button type="button" class="rounded-md px-3 py-2 text-sm text-[color:var(--destructive)] hover:bg-[color:var(--secondary)]" data-remove-step>Remover</button>';
            list.appendChild(row);
            row.querySelector("[name='steps']").focus();
        });
        form.addEventListener("click", function (event) {
            if (!event.target.matches("[data-remove-step]")) return;
            if (form.querySelectorAll(".step-row").length > 1) {
                event.target.closest(".step-row").remove();
            } else {
                event.target.closest(".step-row").querySelector("[name='steps']").value = "";
            }
        });
        render();
    }

    function setStepState(form, done) {
        var check = form.querySelector("[data-step-check]");
        var label = form.querySelector("[data-step-label]");
        if (!check || !label) return;
        check.textContent = done ? "\u2713" : "";
        check.classList.toggle("bg-[color:var(--success)]", done);
        check.classList.toggle("text-white", done);
        label.classList.toggle("text-[color:var(--muted-foreground)]", done);
        label.classList.toggle("line-through", done);
    }

    function setTripProgress(card, data) {
        if (!card || typeof data.progress_percent === "undefined") return;
        var progress = data.progress_percent + "%";
        var text = card.querySelector("[data-trip-progress-text]");
        var bar = card.querySelector("[data-trip-progress-bar]");
        var status = card.querySelector("[data-trip-status]");
        if (text) text.textContent = progress;
        if (bar) bar.style.width = progress;
        if (status) {
            status.textContent = "Concluida";
            status.classList.toggle("hidden", data.status !== "concluida");
        }
    }

    function initStepToggles() {
        document.querySelectorAll("[data-step-toggle]").forEach(function (form) {
            form.addEventListener("submit", function (event) {
                event.preventDefault();
                var button = form.querySelector("button[type='submit']");
                if (button) button.disabled = true;

                fetch(form.action, {
                    method: "POST",
                    body: new FormData(form),
                    headers: {
                        "X-Requested-With": "XMLHttpRequest",
                    },
                    credentials: "same-origin",
                }).then(function (response) {
                    if (!response.ok) throw new Error("step-toggle-failed");
                    return response.json();
                }).then(function (data) {
                    setStepState(form, data.done);
                    setTripProgress(form.closest("[data-trip-card]"), data);
                }).catch(function () {
                    form.submit();
                }).finally(function () {
                    if (button) button.disabled = false;
                });
            });
        });
    }

    window.i9MobilizacaoInit = function (initialTab) {
        document.querySelectorAll(".tab-button").forEach(function (button) {
            button.addEventListener("click", function () {
                setTab(button.dataset.tab);
            });
        });
        document.querySelectorAll("[data-open-dialog]").forEach(function (button) {
            button.addEventListener("click", function () {
                document.getElementById(button.dataset.openDialog).showModal();
            });
        });
        document.querySelectorAll("[data-close-dialog]").forEach(function (button) {
            button.addEventListener("click", function () {
                button.closest("dialog").close();
            });
        });
        document.querySelectorAll("[data-toggle-steps]").forEach(function (button) {
            button.addEventListener("click", function () {
                var target = document.getElementById(button.dataset.toggleSteps);
                if (!target) return;
                var shown = !target.classList.toggle("hidden");
                button.textContent = shown ? "Ocultar etapas" : "Exibir etapas";
            });
        });
        document.querySelectorAll(".trip-wizard").forEach(initWizard);
        initStepToggles();
        window.addEventListener("resize", function () {
            var current = new URL(window.location).searchParams.get("tab") || initialTab || "mobilizacao";
            setTab(current);
        });
        setTab(initialTab || new URL(window.location).searchParams.get("tab") || "mobilizacao");
    };
})();
