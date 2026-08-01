# UI copy and i18n

The words the interface says, and how they reach a translator. Associating a label, help text, or an error with its control is `components/forms.md`; announcement timing and politeness is `status-messages.md`; this file is only the text itself. House style follows [KDS writing guidance](https://design-system.learningequality.org/writing).

## Quick checks

- [ ] **One name per action, kept through the whole flow.** The control's verb names what happens, and the confirmation reuses it — "Publish" produces "Published", not "Your changes were submitted". A user who never saw the button cannot match a renamed outcome to what they did.
- [ ] **Sentence case, present tense, second person.** "Sentence case" for titles and labels, never "Title Case". Address the user as "you", never "we"; use singular "they". Digits, not words ("3", not "three"). No exclamation marks; no full stop on a label or short fragment.
- [ ] **Plain verbs, no filler.** Communicate only the essential detail, and reveal the rest as needed. No complex terminology, no idiom that will not survive translation, and no new Proper Nouns in casual copy ("you are a coach", not "a Coach"). Wrap user-generated text in 'single quotes'.
- [ ] **A label states the field's purpose in words** — what to enter, not an example of it and not an instruction about operating the widget.
- [ ] **Errors name what happened and the next action**, in the interface's voice: not an apology ("Sorry, something went wrong") and not a verdict ("Invalid input"). Say what failed and what to change.
- [ ] **Empty states offer the action** that fills them — "No lessons yet. Create one to get started", not "No data".
- [ ] **Never a sensory-only reference.** No "the button on the right", "the field in red", "the icon above": position, color, and shape are unavailable to a screen reader user and move under reflow and RTL. Name the control. (Conveying *state* by more than color → `contrast-forced-colors.md`.)
- [ ] **One job per element.** A label labels, help text explains, an error corrects. When two of them say the same thing, the screen reader reads it twice.

## Internationalization

Every user-facing string goes through a translator, including live-region announcements — they are text a user hears. Reference implementation: `packages/kolibri-common/components/sortable/dragSortStrings.js` and its use in `DragContainer.vue`.

- [ ] **Define strings in a sibling `*Strings.js` module** — not in the template, and not in a `createTranslator` call inside the component's own `<script>` block: `createTranslator('DragSortStrings', { key: { message, context } })` from `kolibri/utils/i18n`, exported as a named const. `$trs:` blocks are deprecated — plenty of existing components still have them, but do not add new strings that way.
- [ ] **When there is no catalog to wire into, write the module anyway.** `createTranslator(namespace, messages)` returns a translator built from the messages you hand it (`packages/kolibri/utils/i18n.js:200`) — there is no registration step to be missing, and those default messages are the source strings. A demo component, a prototype, a page outside any plugin: same sibling module, same `context` entries. Hardcoded English is never the fallback.
- [ ] **Consume by destructuring the `$`-suffixed accessor** in `setup()` — `const { currentOrder$ } = dragSortStrings` (`DragContainer.vue:21`) — then call it: `this.currentOrder$({ order })` (`:125`).
- [ ] **`context` is mandatory on every entry.** It says where the string appears and what it does; the translator sees a spreadsheet row, not the UI. All six entries in `dragSortStrings.js` carry one.
- [ ] **One entry holds the whole sentence; ICU placeholders carry data only.** `'{item} moved to position {position, number} of {total, number}'` — a placeholder is filled with a value the app holds (a name, a count, a date), never with another translated string. `errorPrefixed$({ error: coreString('requiredFieldError') })` is the shape to avoid: no translator ever sees the sentence the two entries combine into, and its word order and agreement stay English. Write the prefixed error as its own entry.
- [ ] **No markup inside a string.** The framework does not render bold or italics within a translated message. Restructure the layout instead of splitting a sentence across elements.
- [ ] **Announcements take strings like any other copy** — `sendPoliteMessage(this.currentOrder$({ order }))`, never an English literal passed to the live region. Same for column headers, table captions, and `ariaLabel` props.
- [ ] **Check the common modules before defining a new string** — `coreStrings` from `kolibri/uiText/commonCoreStrings`, and the plugin's own `common*Strings`. Add to a common module only once a string is used in three or more files.
