<template>
  <div v-if="user" ref="root" class="user-menu">
    <button
      type="button" class="user-button" :aria-label="user.display_name" :aria-expanded="open ? 'true' : 'false'" aria-haspopup="menu"
      @click="open = !open"
    >
      <span class="avatar" aria-hidden="true">{{ initials }}</span>
      <span class="user-name">{{ user.display_name }}</span>
      <AppIcon name="chevronDown" :size="14" class="caret" />
    </button>
    <div v-if="open" class="user-dropdown card" role="menu" @keydown.esc="open = false">
      <div class="dropdown-head">
        <strong>{{ user.display_name }}</strong>
        <small>{{ roleText }}</small>
      </div>
      <router-link v-if="user.subject" to="/my-data" class="dropdown-item" role="menuitem" @click="open = false">{{ $t('nav.my_data') }}</router-link>
      <router-link to="/account" class="dropdown-item" role="menuitem" @click="open = false">{{ $t('auth.account_title') }}</router-link>
      <router-link :to="{ path: '/account', hash: '#darstellung' }" class="dropdown-item" role="menuitem" data-testid="menu-preferences"
                   @click="open = false">{{ $t('prefs.menu') }}</router-link>
      <div class="dropdown-theme" data-tour="theme-switch">
        <span>{{ $t('theme.label') }}</span>
        <ThemeSwitcher />
      </div>
      <button type="button" class="dropdown-item" role="menuitem" @click="logout">{{ $t('auth.logout') }}</button>
    </div>
  </div>
</template>

<script setup>
import AppIcon from '@/components/ui/AppIcon.vue'
import ThemeSwitcher from '@/components/ui/ThemeSwitcher.vue'
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { useAuth } from '@/composables/useAuth'
import { askBeforeLeaving } from '@/composables/useUnsaved'

const auth = useAuth()
const router = useRouter()
const user = auth.user
const open = ref(false)
const root = ref(null)

const initials = computed(() => {
  const u = user.value
  if (!u) return ''
  const parts = [u.first_name, u.last_name].filter(Boolean)
  return (parts.length ? parts.map(p => p[0]).join('') : u.username.slice(0, 2)).toUpperCase()
})
const { t } = useI18n()
const roleText = computed(() => {
  const u = user.value
  if (!u) return ''
  if (u.view_as) return t('admin.view_as_short', { role: u.view_as.name })
  if (u.is_admin) return t('auth.administrator')
  if (u.subject_only) return t('my_data.subject_label', { id: u.subject?.identifier })
  return (u.roles || []).map(r => r.name).join(', ')
})

const logout = async () => {
  open.value = false
  if (!(await askBeforeLeaving())) return
  await auth.logout()
  router.push({ name: 'login' })
}

const onClickOutside = (event) => {
  if (root.value && !root.value.contains(event.target)) open.value = false
}
onMounted(() => document.addEventListener('click', onClickOutside))
onUnmounted(() => document.removeEventListener('click', onClickOutside))
</script>

<style scoped>
.user-menu { position: relative; }
.user-button { display: flex; align-items: center; gap: 8px; background: none; border: 1px solid var(--border); border-radius: var(--radius);
  padding: 4px 10px 4px 4px; cursor: pointer; color: var(--text); }
.user-button:hover { background: var(--surface-3); }
.avatar { display: inline-flex; align-items: center; justify-content: center; width: 26px; height: 26px; border-radius: 50%;
  background: var(--accent-subtle); color: var(--accent-text); font-size: var(--fs-xs); font-weight: var(--fw-bold); }
.user-name { font-size: var(--fs-sm); font-weight: var(--fw-medium); max-width: 160px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  }
.caret { font-size: var(--fs-xs); color: var(--text-muted); }
.user-dropdown { position: absolute; right: 0; top: calc(100% + 6px); min-width: 220px; padding: 6px; z-index: 50; display: flex;
  flex-direction: column; }
.dropdown-head { display: flex; flex-direction: column; padding: 6px 10px 10px; border-bottom: 1px solid var(--border); margin-bottom: 4px; }
.dropdown-head small { color: var(--text-muted); }
.dropdown-item { display: block; text-align: left; padding: 8px 10px; border-radius: var(--radius); background: none; border: none;
  color: var(--text);
  text-decoration: none; cursor: pointer; font-size: var(--fs-sm); }
.dropdown-item:hover { background: var(--surface-3); }
.dropdown-theme { display: flex; align-items: center; justify-content: space-between; gap: var(--space-3); padding: 6px 10px; font-size: var(--fs-sm);
  }
</style>
