import { FileDiff, parsePatchFiles } from "https://cdn.jsdelivr.net/npm/@pierre/diffs@1.5.2/+esm";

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
const fileViews = new Map();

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
            for (const { view } of fileViews.values()) view.setThemeType(themeType());
        });
    }

    await loadDiff();
    setupEventListeners();
});

function themeType() {
    return document.documentElement.getAttribute("data-theme") === "dark" ? "dark" : "light";
}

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
    document.getElementById("target-ref").textContent =
        state.mode === "compose" ? `${state.target}...HEAD` : `${state.target}... + staged`;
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
        container.innerHTML = `<div class="diff-empty">No changes in ${escapeHtml(state.target)}...HEAD${state.mode === "compose" ? "" : " or staged"}. Unstaged and untracked files are not shown.</div>`;
        return;
    }

    container.innerHTML = "";
    for (const fileDiff of parsePatchFiles(state.diff).flatMap(p => p.files)) {
        const wrapper = document.createElement("div");
        wrapper.className = "diff-file";
        wrapper.dataset.fileName = fileDiff.name;
        container.appendChild(wrapper);

        const view = new FileDiff({
            themeType: themeType(),
            diffStyle: "unified",
            overflow: "wrap",
            enableGutterUtility: true,
            onGutterUtilityClick: range => {
                view.setSelectedLines(null);
                openCommentForm(fileDiff.name, range);
            },
            renderAnnotation: ({ metadata }) => metadata.draft ? renderCommentForm(metadata) : renderComment(metadata),
        });
        view.render({ fileDiff, containerWrapper: wrapper });
        fileViews.set(fileDiff.name, { view, fileDiff, annotations: [] });
    }
}

// --- Comment System ---

function setAnnotations(file, annotations) {
    const entry = fileViews.get(file);
    entry.annotations = annotations;
    entry.view.render({ fileDiff: entry.fileDiff, lineAnnotations: annotations });
}

function addAnnotation(item) {
    const entry = fileViews.get(item.file);
    setAnnotations(item.file, [...entry.annotations, { side: item.side, lineNumber: item.line, metadata: item }]);
}

function replaceAnnotation(oldItem, newItem) {
    const entry = fileViews.get(oldItem.file);
    setAnnotations(oldItem.file, entry.annotations.map(a =>
        a.metadata === oldItem ? { side: newItem.side, lineNumber: newItem.line, metadata: newItem } : a));
}

function removeAnnotation(item) {
    const entry = fileViews.get(item.file);
    setAnnotations(item.file, entry.annotations.filter(a => a.metadata !== item));
}

function location(c) {
    return c.start_line !== c.line ? `${c.file}:${c.start_line}-${c.line}` : `${c.file}:${c.line}`;
}

function openCommentForm(file, range) {
    const side = range.endSide ?? range.side ?? "additions";
    const sameSide = (range.side ?? side) === side;
    const start = sameSide ? Math.min(range.start, range.end) : range.end;
    const end = sameSide ? Math.max(range.start, range.end) : range.end;

    const open = fileViews.get(file).annotations.find(a =>
        a.metadata.draft && a.side === side && a.lineNumber === end);
    if (open) return;

    addAnnotation({ draft: true, id: nextCommentId++, file, side, start_line: start, line: end, body: "", severity: "suggestion" });
}

function renderCommentForm(draft) {
    const severities = ["blocking", "suggestion", "nitpick", "praise"];
    const form = document.createElement("div");
    form.className = "comment-form";
    form.innerHTML = `
        <div class="comment-form-header">${escapeHtml(location(draft))}</div>
        <div class="comment-form-severity">
            ${severities.map(s => `<label class="severity-option"><input type="radio" name="severity-${draft.id}" value="${s}"${draft.severity === s ? " checked" : ""}><span class="severity-label ${s}">${s[0].toUpperCase() + s.slice(1)}</span></label>`).join("")}
        </div>
        <textarea class="comment-textarea" placeholder="Add your review comment..." rows="3">${escapeHtml(draft.body)}</textarea>
        <div class="comment-form-actions">
            <button class="btn comment-cancel">Cancel</button>
            <button class="btn btn-primary comment-save">Save</button>
        </div>
    `;

    const textarea = form.querySelector(".comment-textarea");
    setTimeout(() => textarea.focus());

    const cancel = () => draft.editing ? replaceAnnotation(draft, draft.editing) : removeAnnotation(draft);
    const save = () => {
        const body = textarea.value.trim();
        if (!body) return;
        const severity = form.querySelector(`input[name="severity-${draft.id}"]:checked`)?.value || "suggestion";
        const { draft: _, editing, ...fields } = draft;
        const comment = { ...fields, body, severity };
        state.comments = state.comments.filter(c => c !== editing);
        state.comments.push(comment);
        replaceAnnotation(draft, comment);
    };

    textarea.addEventListener("keydown", (e) => {
        if (e.key === "Escape") {
            e.stopPropagation();
            cancel();
        } else if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) {
            save();
        }
    });
    form.querySelector(".comment-cancel").addEventListener("click", cancel);
    form.querySelector(".comment-save").addEventListener("click", save);
    return form;
}

function renderComment(comment) {
    const el = document.createElement("div");
    el.className = "comment-display";
    el.innerHTML = `
        <div class="comment-meta">
            <span class="comment-severity-badge ${comment.severity}">${comment.severity}</span>
            <span class="comment-location">${escapeHtml(location(comment))}</span>
        </div>
        <div class="comment-body">${escapeHtml(comment.body)}</div>
        <div class="comment-actions">
            <button class="btn-small comment-edit">Edit</button>
            <button class="btn-small comment-delete">Delete</button>
        </div>
    `;

    el.querySelector(".comment-delete").addEventListener("click", () => {
        state.comments = state.comments.filter(c => c !== comment);
        removeAnnotation(comment);
    });
    el.querySelector(".comment-edit").addEventListener("click", () => {
        replaceAnnotation(comment, { ...comment, draft: true, editing: comment });
    });
    return el;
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

    const submitBtn = document.getElementById("submit-btn");
    submitBtn.textContent = "Submit comments only";
    submitBtn.classList.remove("btn-primary");
    document.querySelector("#submit-modal h2").textContent = "Submit comments only — no PR";

    const toggle = document.getElementById("compose-toggle");
    toggle.hidden = false;
    toggle.addEventListener("click", () => {
        panel.hidden = !panel.hidden;
        toggle.setAttribute("aria-expanded", String(!panel.hidden));
        toggle.textContent = panel.hidden ? "Show PR description" : "Hide PR description";
    });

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
        ? (state.mode === "compose" ? "No comments" : "No comments — will submit as LGTM")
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
