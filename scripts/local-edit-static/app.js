(function () {
    'use strict';

    const state = {
        editor: null,
        comments: [],          // [{id, line, body}]
        nextCommentId: 1,
        originalContent: '',
        submitted: false,
    };

    async function loadContent() {
        const resp = await fetch('/api/content');
        const data = await resp.json();
        state.originalContent = data.content;
        const textarea = document.getElementById('editor');
        textarea.value = data.content;
        state.easyMDE = new EasyMDE({
            element: textarea,
            toolbar: [
                'bold', 'italic', 'strikethrough', 'heading', '|',
                'quote', 'unordered-list', 'ordered-list', '|',
                'link', 'image', 'table', 'code', 'horizontal-rule', '|',
                'guide',
            ],
            spellChecker: false,
            autofocus: false,
            status: false,
            lineNumbers: true,
            lineWrapping: true,
        });
        state.editor = state.easyMDE.codemirror;
        state.editor.on('gutterClick', onGutterClick);
        // CodeMirror's internal hidden textarea has no label — add one for a11y.
        const inputField = state.editor.getInputField();
        if (inputField) inputField.setAttribute('aria-label', 'Markdown content');
    }

    function onGutterClick(_cm, lineIndex) {
        // CodeMirror lines are 0-indexed; display as 1-indexed.
        openCommentModal(lineIndex + 1);
    }

    function openCommentModal(line, existingId) {
        const modal = document.getElementById('comment-modal');
        const title = document.getElementById('comment-modal-title');
        const body = document.getElementById('comment-body');
        title.textContent = `Comment on line ${line}`;
        if (existingId) {
            const c = state.comments.find(x => x.id === existingId);
            body.value = c ? c.body : '';
        } else {
            body.value = '';
        }
        modal.dataset.line = String(line);
        modal.dataset.editingId = existingId ? String(existingId) : '';
        modal.showModal();
        body.focus();
    }

    function saveCommentFromModal() {
        const modal = document.getElementById('comment-modal');
        const line = Number(modal.dataset.line);
        const editingId = modal.dataset.editingId ? Number(modal.dataset.editingId) : null;
        const body = document.getElementById('comment-body').value.trim();
        if (!body) {
            modal.close();
            return;
        }
        if (editingId) {
            const c = state.comments.find(x => x.id === editingId);
            if (c) c.body = body;
        } else {
            state.comments.push({id: state.nextCommentId++, line, body});
        }
        renderComments();
        markCommentedLine(line);
        modal.close();
    }

    function deleteComment(id) {
        const c = state.comments.find(x => x.id === id);
        state.comments = state.comments.filter(x => x.id !== id);
        renderComments();
        if (c && !state.comments.some(x => x.line === c.line)) {
            unmarkCommentedLine(c.line);
        }
    }

    function markCommentedLine(line) {
        const marker = document.createElement('div');
        marker.className = 'has-comment';
        marker.textContent = '●';
        marker.style.color = '#9a6700';
        state.editor.setGutterMarker(line - 1, 'CodeMirror-linenumbers', marker);
    }

    function unmarkCommentedLine(line) {
        state.editor.setGutterMarker(line - 1, 'CodeMirror-linenumbers', null);
    }

    function renderComments() {
        const empty = document.getElementById('comments-empty');
        const list = document.getElementById('comments-list');
        list.innerHTML = '';
        if (state.comments.length === 0) {
            empty.style.display = 'block';
            return;
        }
        empty.style.display = 'none';
        state.comments
            .slice()
            .sort((a, b) => a.line - b.line)
            .forEach(c => {
                const li = document.createElement('li');
                li.innerHTML = `
                    <button class="delete" data-id="${c.id}" aria-label="Delete comment">✕</button>
                    <div class="line-ref">L${c.line}</div>
                    <div class="body"></div>
                `;
                li.querySelector('.body').textContent = c.body;
                li.querySelector('.delete').addEventListener('click', () => deleteComment(c.id));
                li.querySelector('.body').addEventListener('click', () => openCommentModal(c.line, c.id));
                list.appendChild(li);
            });
    }

    async function submit() {
        const edited = state.editor.getValue();
        const payload = {
            edited,
            comments: state.comments.map(c => ({line: c.line, body: c.body})),
        };
        const resp = await fetch('/api/submit', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(payload),
        });
        if (resp.ok) {
            state.submitted = true;
            document.body.innerHTML = '<p style="padding: 2rem;">Submitted. You can close this tab.</p>';
        } else {
            alert('Submit failed: ' + resp.status);
        }
    }

    function isDirty() {
        if (state.submitted) return false;
        if (state.comments.length > 0) return true;
        if (!state.editor) return false;
        return state.editor.getValue() !== state.originalContent;
    }

    function onBeforeUnload(e) {
        if (isDirty()) {
            e.preventDefault();
            e.returnValue = '';
        }
    }

    function onPageHide() {
        if (!state.submitted) {
            navigator.sendBeacon('/api/cancel');
        }
    }

    function init() {
        loadContent().then(() => {
            document.getElementById('submit-btn').addEventListener('click', submit);
            document.getElementById('comment-save').addEventListener('click', saveCommentFromModal);
            document.getElementById('comment-cancel').addEventListener('click', () => {
                document.getElementById('comment-modal').close();
            });
            window.addEventListener('beforeunload', onBeforeUnload);
            window.addEventListener('pagehide', onPageHide);
        });
    }

    document.addEventListener('DOMContentLoaded', init);
})();
