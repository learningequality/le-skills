## Current behavior

The `SafeHtmlTable` component currently relies on external state management:
- A `tableCounter` variable is maintained in `index.js` and incremented each render
- `tableCounter` and `windowSizeClass` are passed as props to `SafeHtmlTable`
- Table-specific logic (caption ID generation, width calculation) is split between index.js and the component
- The component is implemented as `SafeHtmlTable.js` using render functions, making the template logic harder to read

## Desired behavior

Move all table-specific logic into a self-contained Vue single-file component (`SafeHtmlTable.vue`):
- Generate caption IDs internally using random strings instead of sequential counters
- Calculate table width based on column count within the component as described in the [figma spec](https://www.figma.com/design/aJIh0jUr7NhYA7nbxkhK4h/HTML5-rendering-support?node-id=0-1&t=5UQbKmE5zaC36XEs-1)
- Handle caption rendering and attribute mapping in component methods
- Use Vue template syntax for clearer, more maintainable code
- Remove `tableCounter` and `windowSizeClass` props entirely from the component API
- Making all rendering logic self-contained within the component.
- Generate caption IDs internally (remove dependency on external tableCounter).
- Calculate table width and handle caption rendering within the component.

The `SafeHtmlTable.vue` would potentially look like this after the refactor; readable, better testable, and maintainable.
```vue
<template>
  <div
    class="table-container"
    role="region"
    :aria-labelledby="captionId"
    data-testid="table-container"
  >
    <table :style="tableStyle" v-bind="attributes">
      <template v-for="(childNode, index) in node.childNodes">
        <caption
          v-if="isCaption(childNode)"
          :key="`caption-${index}`"
          :id="captionId"
          class="safe-html"
          v-bind="getCaptionAttrs(childNode)"
        >
          <component
            v-for="(child, childIndex) in childNode.childNodes"
            :key="childIndex"
            :is="mapNode(child)"
          />
        </caption>
        <component v-else :key="index" :is="mapNode(childNode)" />
      </template>
    </table>
  </div>
</template>

<script>
...

export default {
  name: 'SafeHtmlTable',
  props: {
    node: { required: true },
    attributes: { type: Object, required: true },
    mapNode: { type: Function, required: true },
    mapChildren: { type: Function, required: true },
  },
  ...
};
</script>

<style scoped>
  ...
</style>
```

index.js

```javascript
...

if (tagName === 'table') {
  return h(SafeHtmlTable, {
    props: {
      node,
      attributes,
      mapNode,
      mapChildren,
    },
  });
}

...

```

## Value add

A readable, better testable, and maintainable component

## Possible tradeoffs

## Credits
This issue was written with support from Claude AI
