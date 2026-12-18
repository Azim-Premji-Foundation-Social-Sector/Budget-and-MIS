<!--
  The DoctypeList route's page. A few doctypes get a page of their own in
  place of the generic record list (CUSTOM_LIST_PAGES); every other doctype
  gets DoctypeList. The route, breadcrumbs, sidebar and the generic form
  (/:doctypeRoute/:name) are the same either way.
-->
<template>
	<component :is="page" :doctype="doctype" />
</template>

<script setup>
import { computed, defineAsyncComponent } from "vue";
import DoctypeList from "@/pages/DoctypeList.vue";

const CUSTOM_LIST_PAGES = {
	User: defineAsyncComponent(() => import("@/pages/UsersDirectory.vue")),
};

const props = defineProps({ doctype: { type: String, required: true } });
const page = computed(() => CUSTOM_LIST_PAGES[props.doctype] || DoctypeList);
</script>
