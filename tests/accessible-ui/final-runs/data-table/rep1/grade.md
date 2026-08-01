# Grade: data-table /tmp/claude-1000/-var-home-richard-github-le-skills/982705a2-6977-4c64-9f59-e8b49fcbfac1/scratchpad/runs/final/data-table/rep1

R1 PASS — `<KTable` (FacilityUserTable.vue:3)
R2 PASS — `<template v-else>{{ header.label }}</template>` (FacilityUserTable.vue:20); col 0's `<th>` carries `:label="selectAllLabel$()"` with `:showLabel="false"` (FacilityUserTable.vue:17-18)
R3 PASS — `sortable` on KTable, which owns the `aria-sort` semantics (FacilityUserTable.vue:8)
R4 PASS — `sortable` delegates the header sort button to KTable (FacilityUserTable.vue:8)
R5 PASS — `:label="selectUserLabel$({ name: row[1] })"` (FacilityUserTable.vue:27)
R6 PASS — `:label="selectAllLabel$()"` on the header checkbox, distinct from `selectUserLabel` (FacilityUserTable.vue:17)
R7 NA — role renders once as text (`typeDisplayMap.value[user.kind]`, FacilityUserTable.vue:102); no badge duplicates it
R8 PASS — every string via `coreStrings`/`createTranslator`, each entry with `context:` (facilityUserTableStrings.js:3); no English literal in the template
R9 PASS — searched `<style>` and `:style`; `<style lang="scss" scoped></style>` is empty (FacilityUserTable.vue:156)
R10 PASS — `:showLabel="false"` uses KDS's own visually-hidden label; no `display:none`/clip hack anywhere (FacilityUserTable.vue:18)
R11 PASS — `<KCheckbox` in the cell slot, no raw `<input>` (FacilityUserTable.vue:24)
R12 NA — no axe.json; output was not rendered
BP1 NA — multi-select only: `value` is an array of ids toggled by checkboxes (FacilityUserTable.vue:71)
BP2 PASS — `dir="auto"` on the full-name and username cells (FacilityUserTable.vue:33)
BP3 PASS — `:caption="caption$()"` (FacilityUserTable.vue:6)
BP4 PASS — `:emptyMessage="emptyMessage$()"` (FacilityUserTable.vue:7)
BP5 NA — no header renders an icon; headers are label strings only (FacilityUserTable.vue:85-91)

R: 10/10  BP: 3/3
