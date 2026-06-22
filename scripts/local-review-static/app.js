// --- State ---
const state = {
    comments: [],
    diff: "",
    target: "",
    stats: {},
    files: [],
    submitted: false,
    mode: "review",
    sections: [],
};

let nextCommentId = 1;

// --- Initialization ---
document.addEventListener("DOMContentLoaded", async () => {
    // Theme toggle (independent of diff loading)
    const themeBtn = document.getElementById("theme-toggle");
    if (themeBtn) {
        const savedTheme = localStorage.getItem("local-review-theme");
        if (savedTheme === "dark") {
            document.documentElement.setAttribute("data-theme", "dark");
            themeBtn.textContent = "\u{2600}\u{FE0F}";
        }

        themeBtn.addEventListener("click", () => {
            const html = document.documentElement;
            const isDark = html.getAttribute("data-theme") === "dark";
            if (isDark) {
                html.removeAttribute("data-theme");
                localStorage.setItem("local-review-theme", "light");
                themeBtn.textContent = "\u{1F319}";
            } else {
                html.setAttribute("data-theme", "dark");
                localStorage.setItem("local-review-theme", "dark");
                themeBtn.textContent = "\u{2600}\u{FE0F}";
            }
        });
    }

    await loadDiff();
    setupEventListeners();
});

async function loadDiff() {
    const resp = await fetch("/api/diff");
    const data = await resp.json();
    state.diff = data.diff;
    state.target = data.target;
    state.stats = data.stats;
    state.files = data.files;
    state.mode = data.mode || "review";
    state.sections = data.sections || [];

    renderHeader();
    renderFileSidebar();
    renderDiff();
    if (state.mode === "compose") renderComposePanel();
}

function renderHeader() {
    document.getElementById("target-ref").textContent = `${state.target} → working tree`;
    const s = state.stats;
    document.getElementById("stats").textContent =
        `${s.files} file${s.files !== 1 ? "s" : ""} · +${s.additions} -${s.deletions}`;
}

function renderFileSidebar() {
    const list = document.getElementById("file-list");
    list.innerHTML = "";

    // Build tree structure from flat file list
    const tree = {};
    for (const f of state.files) {
        const parts = f.name.split("/");
        let node = tree;
        for (let i = 0; i < parts.length - 1; i++) {
            if (!node[parts[i]]) node[parts[i]] = {};
            node = node[parts[i]];
        }
        node[parts.at(-1)] = f; // leaf node stores the file info
    }

    function renderTree(node, container, depth) {
        const entries = Object.entries(node).sort(([a], [b]) => a.localeCompare(b));

        for (const [name, value] of entries) {
            if (!value.status) {
                // Directory
                const dirLi = document.createElement("li");
                dirLi.className = "file-tree-dir";
                dirLi.style.paddingLeft = `${8 + depth * 20}px`;
                dirLi.innerHTML = `<span class="dir-toggle"><svg viewBox="0 0 12 12" width="12" height="12"><path d="M4.7 10L8.7 6 4.7 2" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg></span>
                    <svg class="file-tree-icon dir-icon" viewBox="0 0 16 16" width="16" height="16"><path d="M1.75 1A1.75 1.75 0 0 0 0 2.75v10.5C0 14.216.784 15 1.75 15h12.5A1.75 1.75 0 0 0 16 13.25v-8.5A1.75 1.75 0 0 0 14.25 3H7.5a.25.25 0 0 1-.2-.1l-.9-1.2C6.07 1.26 5.55 1 5 1H1.75Z" fill="currentColor"/></svg>
                    <span class="dir-name">${escapeHtml(name)}</span>`;

                const subList = document.createElement("ul");
                subList.className = "file-tree-sublist";
                renderTree(value, subList, depth + 1);

                dirLi.addEventListener("click", (e) => {
                    e.stopPropagation();
                    const isCollapsed = subList.classList.toggle("collapsed");
                    dirLi.querySelector(".dir-toggle").classList.toggle("collapsed", isCollapsed);
                });

                container.appendChild(dirLi);
                container.appendChild(subList);
            } else {
                // File
                const file = value;
                const li = document.createElement("li");
                li.className = "file-tree-file";
                li.style.paddingLeft = `${8 + depth * 20}px`;
                const statusClass = { M: "modified", A: "added", D: "deleted" }[file.status] || "modified";
                li.innerHTML = `<span class="file-icon-wrap">
                        <svg class="file-tree-icon file-icon" viewBox="0 0 16 16" width="16" height="16"><path d="M2 1.75C2 .784 2.784 0 3.75 0h6.586c.464 0 .909.184 1.237.513l2.914 2.914c.329.328.513.773.513 1.237v9.586A1.75 1.75 0 0 1 13.25 16h-9.5A1.75 1.75 0 0 1 2 14.25Zm1.75-.25a.25.25 0 0 0-.25.25v12.5c0 .138.112.25.25.25h9.5a.25.25 0 0 0 .25-.25V6h-2.75A1.75 1.75 0 0 1 9 4.25V1.5Zm6.75.062V4.25c0 .138.112.25.25.25h2.688l-.011-.013-2.914-2.914-.013-.011Z" fill="currentColor"/></svg>
                        <span class="file-status-badge ${statusClass}">${file.status}</span>
                    </span>
                    <span class="file-name">${escapeHtml(name)}</span>`;
                li.addEventListener("click", () => {
                    const fileEl = document.querySelector(`[data-file-name="${CSS.escape(file.name)}"]`);
                    if (fileEl) fileEl.scrollIntoView({ behavior: "smooth", block: "start" });
                });
                container.appendChild(li);
            }
        }
    }

    renderTree(tree, list, 0);
}

function renderDiff() {
    const container = document.getElementById("diff-view");
    if (!state.diff) {
        container.innerHTML = `<div class="diff-empty">No changes between ${escapeHtml(state.target)} and working tree. Check that your target ref is correct.</div>`;
        return;
    }

    const diff2htmlUi = new Diff2HtmlUI(container, state.diff, {
        drawFileList: false,
        matching: "lines",
        outputFormat: "line-by-line",
        highlight: true,
        renderNothingWhenEmpty: false,
    });
    diff2htmlUi.draw();
    diff2htmlUi.highlightCode();

    addFileDataAttributes();
    addCommentButtons();
}

function addFileDataAttributes() {
    const fileHeaders = document.querySelectorAll(".d2h-file-header");
    fileHeaders.forEach(header => {
        const nameEl = header.querySelector(".d2h-file-name");
        if (nameEl) {
            const wrapper = header.closest(".d2h-file-wrapper");
            if (wrapper) {
                wrapper.setAttribute("data-file-name", nameEl.textContent.trim());
            }
        }
    });
}

function addCommentButtons() {
    const rows = document.querySelectorAll(".d2h-code-linenumber");
    rows.forEach(cell => {
        const row = cell.closest("tr");
        if (!row) return;
        if (row.querySelector(".d2h-info")) return;

        const btn = document.createElement("button");
        btn.className = "comment-btn";
        btn.textContent = "+";
        btn.addEventListener("click", (e) => {
            e.stopPropagation();
            showCommentForm(row);
        });
        cell.style.position = "relative";
        cell.appendChild(btn);
    });
}

// --- Comment System ---

function getFileAndLine(row) {
    const wrapper = row.closest(".d2h-file-wrapper");
    const fileName = wrapper?.getAttribute("data-file-name") || "unknown";

    const lineNumEl = row.querySelector(".d2h-code-linenumber .line-num2");
    let lineNum = lineNumEl?.textContent?.trim();
    if (!lineNum) {
        const cell = row.querySelector(".d2h-code-linenumber");
        const nums = cell?.textContent?.trim().split(/\s+/);
        lineNum = nums?.[nums.length - 1] || "?";
    }

    return { file: fileName, line: parseInt(lineNum) || 0 };
}

function showCommentForm(row, defaults) {
    if (row.nextElementSibling?.classList.contains("comment-form-row")) return;

    const { file, line } = getFileAndLine(row);
    const defaultSeverity = defaults?.severity || "suggestion";
    const defaultBody = defaults?.body || "";

    const formRow = document.createElement("tr");
    formRow.className = "comment-form-row";
    formRow.innerHTML = `
        <td colspan="3" class="comment-form-cell">
            <div class="comment-form">
                <div class="comment-form-header">${escapeHtml(file)}:${line}</div>
                <div class="comment-form-severity">
                    <label class="severity-option"><input type="radio" name="severity-${line}" value="blocking"${defaultSeverity === "blocking" ? " checked" : ""}><span class="severity-label blocking">Blocking</span></label>
                    <label class="severity-option"><input type="radio" name="severity-${line}" value="suggestion"${defaultSeverity === "suggestion" ? " checked" : ""}><span class="severity-label suggestion">Suggestion</span></label>
                    <label class="severity-option"><input type="radio" name="severity-${line}" value="nitpick"${defaultSeverity === "nitpick" ? " checked" : ""}><span class="severity-label nitpick">Nitpick</span></label>
                    <label class="severity-option"><input type="radio" name="severity-${line}" value="praise"${defaultSeverity === "praise" ? " checked" : ""}><span class="severity-label praise">Praise</span></label>
                </div>
                <textarea class="comment-textarea" placeholder="Add your review comment..." rows="3">${escapeHtml(defaultBody)}</textarea>
                <div class="comment-form-actions">
                    <button class="btn comment-cancel">Cancel</button>
                    <button class="btn btn-primary comment-save">Save</button>
                </div>
            </div>
        </td>
    `;

    row.after(formRow);

    const textarea = formRow.querySelector(".comment-textarea");
    textarea.focus();

    textarea.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            formRow.remove();
        } else if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
            saveComment(formRow, file, line);
        }
    });

    formRow.querySelector(".comment-cancel").addEventListener("click", () => formRow.remove());
    formRow.querySelector(".comment-save").addEventListener("click", () => saveComment(formRow, file, line));
}

function saveComment(formRow, file, line) {
    const body = formRow.querySelector(".comment-textarea").value.trim();
    if (!body) return;

    const severityEl = formRow.querySelector('input[name^="severity-"]:checked');
    const severity = severityEl ? severityEl.value : "suggestion";

    const comment = {
        id: nextCommentId++,
        file,
        line,
        body,
        severity,
    };
    state.comments.push(comment);

    formRow.className = "comment-display-row";
    formRow.innerHTML = `
        <td colspan="3" class="comment-display-cell">
            <div class="comment-display">
                <div class="comment-meta">
                    <span class="comment-severity-badge ${severity}">${severity}</span>
                    <span class="comment-location">${escapeHtml(file)}:${line}</span>
                </div>
                <div class="comment-body">${escapeHtml(body)}</div>
                <div class="comment-actions">
                    <button class="btn-small comment-edit" data-id="${comment.id}">Edit</button>
                    <button class="btn-small comment-delete" data-id="${comment.id}">Delete</button>
                </div>
            </div>
        </td>
    `;

    formRow.querySelector(".comment-delete").addEventListener("click", () => {
        state.comments = state.comments.filter(c => c.id !== comment.id);
        formRow.remove();
    });

    formRow.querySelector(".comment-edit").addEventListener("click", () => {
        const editDefaults = { body: comment.body, severity: comment.severity };
        state.comments = state.comments.filter(c => c.id !== comment.id);
        const prevRow = formRow.previousElementSibling;
        formRow.remove();
        if (prevRow) showCommentForm(prevRow, editDefaults);
    });
}

function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
}

// --- Compose Panel ---

function renderComposePanel() {
    const panel = document.getElementById("compose-panel");
    panel.hidden = false;
    document.getElementById("submit-btn").hidden = true;

    const container = document.getElementById("section-fields");
    container.innerHTML = "";

    for (const section of state.sections) {
        const div = document.createElement("div");
        div.className = "section-field";
        const fieldId = `field-${section.id}`;
        div.innerHTML = `
            <label for="${fieldId}"></label>
            ${section.guidance ? `<p class="section-guidance">${escapeHtml(section.guidance)}</p>` : ""}
            <textarea id="${fieldId}" rows="4"></textarea>
        `;
        div.querySelector("label").textContent = section.heading || "Description";
        const textarea = div.querySelector("textarea");
        textarea.dataset.sectionId = section.id;
        textarea.dataset.locked = section.humanLocked ? "true" : "false";
        // Never prefill the textarea: template body (e.g. `…` placeholders) would
        // pollute the author's words, and an empty box is the "Claude drafts this" signal.
        container.appendChild(div);
    }

    gateComposeSubmit();

    const lockedTextarea = container.querySelector('textarea[data-locked="true"]');
    if (lockedTextarea) {
        lockedTextarea.addEventListener("input", gateComposeSubmit);
    }

    document.getElementById("compose-submit").addEventListener("click", submitCompose);
}

function gateComposeSubmit() {
    const lockedTextarea = document.querySelector('#section-fields textarea[data-locked="true"]');
    const submitBtn = document.getElementById("compose-submit");
    const note = document.getElementById("summary-note");
    const isEmpty = !lockedTextarea || lockedTextarea.value.trim() === "";
    submitBtn.disabled = isEmpty;
    note.hidden = !isEmpty;
}

async function submitCompose() {
    const textareas = document.querySelectorAll("#section-fields textarea");
    const sections = Array.from(textareas).map(ta => ({
        id: ta.dataset.sectionId,
        text: ta.value,
    }));
    await postSubmit({ sections, comments: state.comments });
}

// --- Submit Flow ---

function setupEventListeners() {
    document.getElementById("submit-btn").addEventListener("click", openSubmitModal);
    document.getElementById("modal-cancel").addEventListener("click", closeSubmitModal);
    document.getElementById("modal-submit").addEventListener("click", submitReview);

    document.getElementById("submit-modal").addEventListener("click", (e) => {
        if (e.target === e.currentTarget) closeSubmitModal();
    });

    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape") closeSubmitModal();
    });
}

function openSubmitModal() {
    const modal = document.getElementById("submit-modal");
    const countEl = document.getElementById("modal-comment-count");
    const n = state.comments.length;
    countEl.textContent = n === 0
        ? "No comments — will submit as LGTM"
        : `${n} comment${n !== 1 ? "s" : ""}`;
    modal.showModal();
}

function closeSubmitModal() {
    document.getElementById("submit-modal").close();
}

async function postSubmit(payload) {
    const resp = await fetch("/api/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });

    const result = await resp.json();
    state.submitted = true;

    document.querySelector(".main-layout").innerHTML = `
        <div class="review-complete">
            <h2>Review Submitted</h2>
            <p>Saved to <code>${escapeHtml(result.file)}</code></p>
            <p>You can close this tab. The server will shut down automatically.</p>
        </div>
    `;
}

async function submitReview() {
    const summary = document.getElementById("review-summary").value.trim();
    closeSubmitModal();
    await postSubmit({ comments: state.comments, summary });
}

// --- Cancel handling: notify server if the user closes the tab without submitting ---
window.addEventListener("beforeunload", function (e) {
    if (!state.submitted && state.comments.length > 0) {
        e.preventDefault();
        e.returnValue = "";
    }
});

window.addEventListener("pagehide", function () {
    if (!state.submitted) {
        navigator.sendBeacon("/api/cancel");
    }
});
