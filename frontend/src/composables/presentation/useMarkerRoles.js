import { computed, reactive, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { loadChoice, saveChoice } from '@/utils/sessions/desk'
import { findTriggerCodeConflicts, stimulusStartCode } from '@/utils/sessions/presentation'

const ROLE_TEXTS = {
  end: 'role_end',
  transition_start: 'role_trans_start',
  transition_end: 'role_trans_end',
  pause_start: 'role_pause_start',
  pause_end: 'role_pause_end'
}

export function useMarkerRoles ({ group, lists, flow, hasTransitions, items }) {
  const { t } = useI18n()
  const roles = reactive({ start: null, end: null, transition_start: null, transition_end: null, pause_start: null, pause_end: null })

  const definitionOf = (id) => lists.find('definitions', id)
  const charOf = (id) => (definitionOf(id) ? definitionOf(id).trigger_character : '0')
  const charOrNull = (id) => (id ? charOf(id) : null)

  const hotkeysOfGroup = computed(() => lists.hotkeys.value.filter(hotkey => hotkey.group === group.value))
  const options = computed(() => {
    if (!group.value) return []
    const listed = lists.find('groups', group.value)?.triggers
    const offered = listed?.length ? listed : hotkeysOfGroup.value.map(hotkey => hotkey.definition)
    return lists.definitions.value.filter(definition => offered.includes(definition.id))
      .map(definition => ({ id: definition.id, name: `${definition.name} (${definition.trigger_character})` }))
  })

  watch(group, () => {
    const last = loadChoice('marker-roles', group.value) || {}
    const defaults = lists.find('groups', group.value)?.default_roles || {}
    const offered = options.value.map(option => option.id)
    for (const name of Object.keys(roles)) roles[name] = defaults[name] ?? (offered.includes(last[name]) ? last[name] : null)
  })
  const remember = () => saveChoice('marker-roles', group.value, { ...roles })

  const areAssigned = computed(() => Boolean(
    roles.start && roles.end
    && (!hasTransitions.value || (roles.transition_start && roles.transition_end))
    && (!flow.value.pauseEnabled || (roles.pause_start && roles.pause_end))))

  const freeKeys = computed(() => {
    if (!group.value) return []
    const used = Object.values(roles).filter(Boolean)
    return hotkeysOfGroup.value.filter(hotkey => !used.includes(hotkey.definition)).map(hotkey => {
      const definition = definitionOf(hotkey.definition)
      return { ...hotkey, triggerName: definition?.name ?? t('common.unknown'), triggerChar: definition?.trigger_character ?? '?' }
    })
  })

  const conflicts = computed(() => findTriggerCodeConflicts(items.value, Object.fromEntries([
    ...Object.entries(ROLE_TEXTS).map(([name, text]) => [t(`views.session_control.${text}`), charOrNull(roles[name])]),
    ...freeKeys.value.map(key => [`${key.triggerName} (${key.key_code})`, key.triggerChar])
  ])))

  const startCodeOf = (item) => stimulusStartCode(item, charOf(roles.start))
  const codes = () => ({
    start: charOf(roles.start), end: charOf(roles.end),
    transitionStart: charOrNull(roles.transition_start), transitionEnd: charOrNull(roles.transition_end),
    pauseStart: charOrNull(roles.pause_start), pauseEnd: charOrNull(roles.pause_end)
  })

  return { roles, options, charOf, areAssigned, freeKeys, conflicts, startCodeOf, codes, remember }
}
