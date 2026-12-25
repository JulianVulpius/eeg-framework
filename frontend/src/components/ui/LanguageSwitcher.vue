<template>
  <div ref="root" class="language-switcher">
    <button v-if="onlyTwo" class="switcher-btn toggle-btn" :title="`Switch to ${other.name}`" @click="choose(other.code)">
      <AppIcon name="globe" />
      <span class="lang-name">{{ other.name }}</span>
    </button>

    <div v-else class="dropdown-container">
      <button class="switcher-btn dropdown-trigger" :class="{ 'is-open': open }" :aria-expanded="open ? 'true' : 'false'" @click="open = !open">
        <AppIcon name="globe" />
        <span class="lang-name">{{ current.name }}</span>
        <AppIcon name="chevronDown" class="chevron" :class="{ rotate: open }" />
      </button>

      <transition name="fade-slide">
        <ul v-if="open" class="dropdown-menu" role="menu">
          <li v-for="language in supportedLanguages" :key="language.code" class="dropdown-item" :class="{ 'is-active': language.code === locale }"
              role="menuitemradio" tabindex="0" :aria-checked="language.code === locale ? 'true' : 'false'" @click="choose(language.code)"
              @keydown.enter.prevent="choose(language.code)" @keydown.space.prevent="choose(language.code)">
            <span class="lang-code">{{ language.code.toUpperCase() }}</span>
            <span class="lang-name">{{ language.name }}</span>
            <AppIcon v-if="language.code === locale" name="check" class="check-icon" />
          </li>
        </ul>
      </transition>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useI18n } from 'vue-i18n'
import AppIcon from '@/components/ui/AppIcon.vue'
import { useAuth } from '@/composables/useAuth'
import { useDropdown } from '@/composables/useDropdown'
import { supportedLanguages } from '@/config/languageConfig'
import { loadLocaleMessages } from '@/i18n'

const auth = useAuth()
const { locale } = useI18n()
const { open, root } = useDropdown()

const onlyTwo = supportedLanguages.length === 2
const current = computed(() => supportedLanguages.find(language => language.code === locale.value) || supportedLanguages[0])
const other = computed(() => supportedLanguages.find(language => language.code !== locale.value) || supportedLanguages[1])

const choose = async (code) => {
  open.value = false
  if (locale.value === code) return
  await loadLocaleMessages(code)
  if (auth.isLoggedIn.value && !auth.isInvited.value) auth.updateMe({ language: code }).catch(() => {})
}
</script>

<style scoped>
.lang-code { font-size: var(--fs-xs); font-weight: var(--fw-semibold); color: var(--text-muted); width: 22px; }
.language-switcher {
  position: relative;
  display: inline-block;
  font-family: inherit;
}

.switcher-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  background-color: transparent;
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 6px 12px;
  font-size: var(--fs-base);
  color: var(--text-2);
  cursor: pointer;
  transition: all 0.2s ease;
}

.switcher-btn:hover, .switcher-btn.is-open {
  background-color: var(--surface-2);
  border-color: var(--border-strong);
}

.lang-name {
  font-weight: 500;
}

.chevron {
  transition: transform 0.2s ease;
}
.chevron.rotate {
  transform: rotate(180deg);
}

.dropdown-menu {
  position: absolute;
  top: calc(100% + 4px);
  right: 0;
  background-color: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  box-shadow: var(--shadow-md);
  min-width: 140px;
  padding: 4px 0;
  margin: 0;
  list-style: none;
  z-index: 50;
}

.dropdown-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 16px;
  cursor: pointer;
  color: var(--text-2);
  font-size: var(--fs-base);
  transition: background-color 0.15s ease;
}

.dropdown-item:hover {
  background-color: var(--surface-3);
}

.dropdown-item.is-active {
  font-weight: 600;
  color: var(--text);
  background-color: var(--surface-2);
}

.check-icon {
  margin-left: auto;
  color: var(--success-text);
}

.fade-slide-enter-active,
.fade-slide-leave-active {
  transition: opacity 0.2s, transform 0.2s;
}
.fade-slide-enter-from,
.fade-slide-leave-to {
  opacity: 0;
  transform: translateY(-5px);
}
</style>
