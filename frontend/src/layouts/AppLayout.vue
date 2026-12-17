<template>
  <MobileShell v-if="isMobile">
    <slot />
  </MobileShell>
  <!-- fixed inset-0, not h-screen: 100vh can go stale after the browser's
  viewport changes and leave a blank band below the shell. -->
  <div v-else class="fixed inset-0 flex flex-col bg-surface-white text-ink-gray-8">
    <!-- Desktop: TopNavbar full width on top (logo, breadcrumbs, tools), and
    below it the module sidebar (an accordion tree, collapsible to an icon
    rail) beside the page. -->
    <TopNavbar />
    <div class="flex min-h-0 flex-1">
      <DesktopSidebar />
      <!-- Any press on the page folds an open sidebar back to the rail. Capture
      phase, and the click itself still goes through. -->
      <main
        class="min-w-0 flex-1 overflow-y-auto bg-surface-white px-5 py-4 sm:px-6"
        :class="fillHeight ? 'flex flex-col' : ''"
        @pointerdown.capture="collapseSidebar"
      >
        <slot />
      </main>
    </div>
    <AiAssistant />
  </div>
</template>

<script setup>
import { defineAsyncComponent } from 'vue'
import { breakpointsTailwind, useBreakpoints } from '@vueuse/core'
import DesktopSidebar from '@/components/DesktopSidebar.vue'
import TopNavbar from '@/components/TopNavbar.vue'
import MobileShell from '@/components/MobileShell.vue'
import { sidebarCollapsed } from '@/data/sidebar'

function collapseSidebar() {
  if (!sidebarCollapsed.value) sidebarCollapsed.value = true
}

// AiAssistant itself renders nothing until opened (its root is `v-if="show"`
// - the trigger buttons living in TopNavbar/MobileNav flip that flag), but
// was still being eagerly imported into AppLayout's own chunk, which loads
// on every single page. Deferring the import until AppLayout actually mounts
// it keeps the ~31kB chat panel out of the shell every page pays for, while
// still always being present in the DOM tree for the trigger buttons to
// reveal, same as before.
const AiAssistant = defineAsyncComponent(() => import('@/components/AiAssistant.vue'))

const breakpoints = useBreakpoints(breakpointsTailwind)
const isMobile = breakpoints.smaller('sm')

defineProps({
  // Opt-in for pages with their own bounded-height scroll region (e.g. a
  // table that scrolls internally): makes `main` a flex column so the
  // page's own flex-1 content can fill exactly the remaining height when
  // there's enough of it. `main` keeps overflow-y-auto either way, so if
  // the content above the flex-1 region (filters, cards) genuinely doesn't
  // leave enough room - a narrower viewport where filters wrap to more
  // rows, say - the page falls back to scrolling normally instead of
  // silently crushing the flexed region down to its min-height.
  fillHeight: { type: Boolean, default: false },
})
</script>
