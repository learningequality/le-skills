# Grade: data-table /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/baseline/data-table/rep1

R1 PASS — `<KTable` (FacilityUsersTable.vue:3)
R2 PASS — every header has a label; selection header text kept as `<span class="visuallyhidden">{{ header.label }}</span>` (FacilityUsersTable.vue:13)
R3 PASS — sort delegated to KDS KTable via `sortable` (FacilityUsersTable.vue:9); no bespoke click-handler sort in the file
R4 PASS — sort control is KTable's own header control, enabled by `sortable` (FacilityUsersTable.vue:9)
R5 PASS — `:label="selectRowLabel(row[0])"` → `` `Select ${user.full_name}` `` (FacilityUsersTable.vue:30, 156)
R6 PASS — select-all uses header label `Select` (FacilityUsersTable.vue:15, 94), distinct from row labels `Select <full name>`
R7 NA — no value is rendered twice; role appears once as plain text `this.roleLabel(user)` (FacilityUsersTable.vue:134)
R8 FAIL — inline English literals throughout; no `$trs`/`coreString`/`createTranslator`: `label: 'Full name',` (FacilityUsersTable.vue:101)
R9 PASS — `<style>` contains no color literal or `:style` binding; only layout props (FacilityUsersTable.vue:177-195)
R10 FAIL — `.visuallyhidden` is hand-rolled locally as a clip/position hack: `clip: rect(0, 0, 0, 0);` (FacilityUsersTable.vue:190)
R11 PASS — `<KCheckbox` in cell slot (FacilityUsersTable.vue:28)
R12 NA — no axe.json; output was not rendered
BP1 NA — selection is multi-select checkboxes (`toggleSelectAll`, FacilityUsersTable.vue:164); no radios
BP2 FAIL — no `dir="auto"` anywhere; user text rendered bare: `<span v-else>{{ content }}</span>` (FacilityUsersTable.vue:35)
BP3 PASS — `:caption="caption"` (FacilityUsersTable.vue:7)
BP4 PASS — `:emptyMessage="emptyMessage"` (FacilityUsersTable.vue:8)
BP5 NA — no header carries an icon; header slot renders only text or a checkbox (FacilityUsersTable.vue:11-25)

R: 8/10  BP: 2/3
