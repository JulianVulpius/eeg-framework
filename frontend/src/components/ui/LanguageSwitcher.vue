<script setup>
import { ref, computed, onUnmounted } from 'vue';
import { useI18n } from 'vue-i18n';
import { supportedLanguages } from '@/config/languageConfig';
import AppIcon from '@/components/ui/AppIcon.vue';
import { loadLocaleMessages } from '@/i18n';
import { useAuth } from '@/composables/useAuth';

const auth = useAuth();

const { locale } = useI18n();
const isOpen = ref(false);
const dropdownRef = ref(null);

const isToggleMode = computed(() => supportedLanguages.length === 2);

const otherLanguage = computed(() => {
  return supportedLanguages.find(lang => lang.code !== locale.value) || supportedLanguages[1];
});

const currentLanguage = computed(() => {
  return supportedLanguages.find(lang => lang.code === locale.value) || supportedLanguages[0];
});

const switchLanguage = async (newLocaleCode) => {
  if (locale.value === newLocaleCode) {
    isOpen.value = false;
    return;
  }
  
  await loadLocaleMessages(newLocaleCode);
  isOpen.value = false;
  if (auth.isLoggedIn.value && !auth.isInvited.value && ['de', 'en'].includes(newLocaleCode)) {
    auth.updateMe({ language: newLocaleCode }).catch(() => {});
  }
};

const handleClickOutside = (event) => {
  if (dropdownRef.value && !dropdownRef.value.contains(event.target)) {
    isOpen.value = false;
  }
};

onUnmounted(() => {
  document.removeEventListener('click', handleClickOutside);
});
</script>

<template>
  <div class="language-switcher" ref="dropdownRef">
    
    <button 
      v-if="isToggleMode" 
      @click="switchLanguage(otherLanguage.code)"
      class="switcher-btn toggle-btn"
      :title="`Switch to ${otherLanguage.name}`"
    >
      <AppIcon name="globe" />
      <span class="lang-name">{{ otherLanguage.name }}</span>
    </button>

    <div v-else class="dropdown-container">
      <button 
        @click="isOpen = !isOpen" 
        class="switcher-btn dropdown-trigger"
        :class="{ 'is-open': isOpen }"
      >
        <AppIcon name="globe" />
        <span class="lang-name">{{ currentLanguage.name }}</span>
        <svg class="chevron" :class="{ 'rotate': isOpen }" viewBox="0 0 24 24" width="16" height="16">
          <path fill="currentColor" d="M7 10l5 5 5-5z"/>
        </svg>
      </button>

      <transition name="fade-slide">
        <ul v-if="isOpen" class="dropdown-menu">
          <li 
            v-for="lang in supportedLanguages" 
            :key="lang.code"
            @click="switchLanguage(lang.code)"
            role="menuitemradio"
            :aria-checked="lang.code === locale ? 'true' : 'false'"
            tabindex="0"
            @keydown.enter.prevent="switchLanguage(lang.code)"
            @keydown.space.prevent="switchLanguage(lang.code)"
            class="dropdown-item"
            :class="{ 'is-active': lang.code === locale }"
          >
            <span class="lang-code">{{ lang.code.toUpperCase() }}</span>
            <span class="lang-name">{{ lang.name }}</span>
            <svg v-if="lang.code === locale" class="check-icon" viewBox="0 0 24 24" width="14" height="14">
              <path fill="currentColor" d="M9 16.17L4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z"/>
            </svg>
          </li>
        </ul>
      </transition>
    </div>

  </div>
</template>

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

.emoji {
  font-size: 16px;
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