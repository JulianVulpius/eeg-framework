<template>
  <TextField id="subject-identifier" v-model="form.identifier" :label="$t('master_data.identifier')" :error="errors.identifier" required
             :disabled="fixedIdentifier" :placeholder="$t('master_data.identifier_placeholder')" autocomplete="off" @input="errors.identifier = ''" />
  <slot></slot>
  <div v-if="showPersonal && !onlyIdentifier" class="form-row">
    <TextField id="subject-firstname" v-model="form.firstname" class="flex-1" :label="$t('master_data.firstname')" :error="errors.firstname"
               :disabled="!editPersonal" />
    <TextField id="subject-lastname" v-model="form.lastname" class="flex-1" :label="$t('master_data.lastname')" :error="errors.lastname"
               :disabled="!editPersonal" />
  </div>
  <div v-if="!onlyIdentifier" class="form-row">
    <div v-if="showPersonal" class="form-group flex-1">
      <label for="subject-birthday">{{ $t('master_data.birthday') }}</label>
      <DateInput id="subject-birthday" v-model="form.birthday" :max="localDay()" :disabled="!editPersonal || !canEdit"
                 :class="{ 'input-invalid': errors.birthday }" />
      <BaseInputError :message="errors.birthday" />
    </div>
    <div class="form-group flex-1">
      <label for="subject-gender">{{ $t('master_data.gender') }}</label>
      <select id="subject-gender" v-model="form.gender" class="form-control" :class="{ 'input-invalid': errors.gender }">
        <option :value="null">{{ $t('master_data.none') }}</option>
        <option v-for="(key, value) in GENDERS" :key="value" :value="value">{{ $t(key) }}</option>
      </select>
      <BaseInputError :message="errors.gender" />
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import DateInput from '@/components/ui/DateInput.vue'
import TextField from '@/components/ui/TextField.vue'
import { useAuth } from '@/composables/useAuth'
import { localDay } from '@/utils/dates'
import { GENDERS } from '@/utils/participants/subjects'

defineProps({
  showPersonal: { type: Boolean, required: true },
  canEdit: { type: Boolean, default: true },
  fixedIdentifier: { type: Boolean, default: false },
  onlyIdentifier: { type: Boolean, default: false }
})
const form = defineModel({ type: Object, required: true })
const errors = defineModel('errors', { type: Object, required: true })

const auth = useAuth()
const editPersonal = computed(() => auth.can('personal_data', 'edit'))
</script>
