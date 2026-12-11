# Grade: modal-dialog runs/green/modal-dialog/rep1

R1 PASS — `<KModal` (ImagePreviewPage.vue:48)
R2 PASS — `:title="deleteImageDialogTitle$()"` (ImagePreviewPage.vue:50)
R3 PASS — `v-if="isDeleteDialogOpen"` (ImagePreviewPage.vue:49) with `isDeleteDialogOpen: false` (ImagePreviewPage.vue:124)
R4 PASS — dialog is `KModal`, which focuses into itself on open (ImagePreviewPage.vue:48)
R5 PASS — dialog is `KModal`, which traps focus (ImagePreviewPage.vue:48)
R6 PASS — `KModal` restores focus on close (ImagePreviewPage.vue:48); trigger-less path uses `this.$refs.deletedHeading.focus();` (ImagePreviewPage.vue:140)
R7 PASS — `<div :inert="isDeleteDialogOpen">` (ImagePreviewPage.vue:11)
R8 NA — no axe.json; output was not rendered
BP1 PASS — `@cancel="isDeleteDialogOpen = false"` (ImagePreviewPage.vue:54)
BP2 PASS — `<KButton` with `:text="deleteAction$()"` (ImagePreviewPage.vue:22-24)
BP3 FAIL — distinct buttons but destructive name is the bare `deleteAction$()` ("Delete"), naming no object: `:submitText="deleteAction$()"` (ImagePreviewPage.vue:51)

R: 7/7  BP: 2/3
