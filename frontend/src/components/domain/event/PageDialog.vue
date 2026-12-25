<template>
  <BaseModal :isOpen="true" :title="page ? $t('records.page.edit') : $t('records.page.new')" @close="$emit('close')">
    <form data-testid="page-dialog" @submit.prevent="save">
      <div class="form-group">
        <label for="page-name">{{ $t('common.name') }} *</label>
        <input id="page-name" v-model="form.name" type="text" maxlength="120" class="form-control" :class="{ 'input-invalid': errors.name }" />
        <BaseInputError :message="errors.name" />
      </div>
      <div class="form-row form-columns">
        <div class="form-group flex-1">
          <label for="page-scope">{{ $t('views.pages.scope') }} *</label>
          <select id="page-scope" v-model="form.scope" class="form-control">
            <option v-for="scope in PAGE_SCOPES" :key="scope" :value="scope">{{ $t(`views.pages.scope_${scope.toLowerCase()}`) }}</option>
          </select>
          <BaseInputError :message="errors.scope" />
        </div>
        <div class="form-group flex-1">
          <label>{{ $t('master_data.category') }}</label>
          <BaseSearchSelect v-model="form.category" category="page" :options="categories" :nullLabel="$t('master_data.none')"
                            :error="errors.category" />
        </div>
      </div>
      <div class="form-group">
        <label for="page-description">{{ $t('common.description') }}</label>
        <textarea id="page-description" v-model="form.description" rows="2" class="form-control"></textarea>
      </div>
      <div class="modal-actions">
        <button type="button" class="btn-secondary" @click="$emit('close')">{{ $t('actions.cancel') }}</button>
        <button type="submit" class="btn-primary" :disabled="saving" data-testid="page-save">
          {{ $t(page ? 'actions.save' : 'flow.create_and_build') }}
        </button>
      </div>
    </form>
  </BaseModal>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import BaseInputError from '@/components/ui/BaseInputError.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseSearchSelect from '@/components/ui/BaseSearchSelect.vue'
import api, { reportApiError } from '@/services/api'
import { useCrud } from '@/composables/useCrud'
import { PAGE_SCOPES } from '@/utils/pages'

const props = defineProps({ page: { type: Object, default: null } })
const emit = defineEmits(['close', 'saved'])

const { t } = useI18n()
const crud = useCrud()
const errors = crud.fieldErrors
const categories = ref([])
const saving = ref(false)
const form = reactive({
  name: props.page?.name || '', scope: props.page?.scope || 'ALL', category: props.page?.category ?? null, description: props.page?.description || ''
})

const save = async () => {
  crud.clearErrors()
  if (!form.name.trim()) {
    errors.value.name = t('errors.required_field')
    return
  }
  saving.value = true
  try {
    const { data } = props.page
      ? await api.patch(`pages/${props.page.id}/`, form, { hideToast: true })
      : await api.post('pages/', { ...form, components: [] })
    emit('saved', data)
  } catch (error) {
    crud.handleFormError(error, t)
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  try {
    categories.value = (await api.get('category/page/')).data
  } catch (error) { reportApiError(error) }
})
</script>
