<template>
  <FrappeUIProvider>
    <AppShellSkeleton v-if="initialNavigationPending" />
    <!-- Routes flagged meta.remountOnParamChange (the generic doctype
    list/form pages) share one component across every doctype, so switching
    between them from the sidebar would keep the previous doctype's loaded
    data. Keying on the path remounts the page per doctype/record; filter
    changes only touch the query string, so they don't remount. -->
    <router-view v-slot="{ Component, route }">
      <component :is="Component" :key="route.meta.remountOnParamChange ? route.path : undefined" />
    </router-view>
  </FrappeUIProvider>
  <PwaUpdatePrompt />
</template>

<script setup>
import { watch } from 'vue'
import { FrappeUIProvider } from 'frappe-ui'
import '@/data/session'
import '@/data/theme'
import { brandingResource } from '@/data/branding'
import PwaUpdatePrompt from '@/components/PwaUpdatePrompt.vue'
import AppShellSkeleton from '@/components/AppShellSkeleton.vue'
import { initialNavigationPending } from '@/data/navigation'

// The browser tab icon should match whatever logo is actually configured
// in Master Settings (app_logo, editable by an admin at any time) rather
// than a static file baked in at build time. index.html ships a default
// favicon.png as a fallback for the moment before this resolves (and for
// sites that haven't set a logo at all).
watch(
  () => brandingResource.data?.app_logo,
  (logo) => {
    if (!logo) return
    const link = document.getElementById('app-favicon')
    if (link) link.href = logo
  },
  { immediate: true },
)
</script>
