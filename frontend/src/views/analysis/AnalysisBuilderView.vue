<template>
  <div class="builder-page">
    <p v-if="loading" class="loading-state">{{ $t('common.loading') }}…</p>
    <div v-else-if="!recipe" class="card empty-state">{{ $t('builder.not_found') }}</div>
    <template v-else>
      <div class="page-header">
        <div class="builder-head">
          <router-link to="/sessions/analysis/builder" class="back-link"><AppIcon name="arrowLeft" /> {{ $t('builder.back') }}</router-link>
          <input v-model="name" class="form-control builder-name" maxlength="200" :aria-label="$t('builder.name_label')" data-testid="builder-title" />
        </div>
        <div class="header-actions">
          <span class="save-state" :class="`state-${saveState}`" role="status" data-tour="builder-saved" data-testid="builder-save-state">
            {{ $t(`builder.save_${saveState}`) }}
          </span>
          <button type="button" class="btn-secondary" :disabled="!finalTable" data-tour="builder-csv" data-testid="builder-csv" @click="downloadCsv">
            <AppIcon name="download" /> {{ $t('builder.download_csv') }}
          </button>
          <button type="button" class="btn-secondary" :disabled="!finalTable || reporting" :title="$t('builder.report.hint')"
                  data-tour="builder-report" data-testid="builder-report" @click="downloadReport">
            <AppIcon name="file" /> {{ $t('builder.report.download') }}
          </button>
        </div>
      </div>

      <div v-if="!recipe.mine" class="info-box" role="note" data-testid="builder-readonly">
        {{ $t('builder.readonly', { name: recipe.created_by_name || '-' }) }}
        <button type="button" class="btn-primary btn-sm" @click="saveCopy">{{ $t('builder.save_copy') }}</button>
      </div>

      <details class="builder-notes">
        <summary>{{ $t('builder.description_label') }}</summary>
        <textarea v-model="description" class="form-control" rows="2" :aria-label="$t('builder.description_label')"></textarea>
      </details>

      <ol class="builder-steps">
        <li v-for="(step, index) in steps" :key="step.id" class="card builder-step" :class="{ 'has-error': results[index]?.error }"
            :data-type="step.type" :data-testid="`builder-step-${index}`">
          <header class="step-head">
            <span class="step-number" aria-hidden="true">{{ index + 1 }}</span>
            <span class="step-icon" aria-hidden="true"><AppIcon :name="BLOCK_ICONS[step.type] || 'blocks'" :size="18" /></span>
            <div class="step-title-box">
              <h2 class="step-title">{{ stepTitle(step) }}</h2>
              <p class="step-desc">{{ stepDesc(step) }}</p>
            </div>
            <div v-if="index > 0" class="step-tools">
              <button type="button" class="btn-icon" :disabled="index === 1" :title="$t('builder.move_up')" :aria-label="$t('builder.move_up')" @click="move(index, -1)"><AppIcon name="arrowUp" /></button>
              <button type="button" class="btn-icon" :disabled="index === steps.length - 1" :title="$t('builder.move_down')" :aria-label="$t('builder.move_down')" @click="move(index, 1)"><AppIcon name="arrowDown" /></button>
              <button type="button" class="btn-icon danger" :title="$t('builder.remove')" :aria-label="$t('builder.remove')" data-testid="builder-remove" @click="removeStep(index)"><AppIcon name="x" /></button>
            </div>
          </header>

          <div v-if="step.type === 'source'" class="step-body form-columns">
            <div class="form-group">
              <label :for="`src-kind-${step.id}`">{{ $t('builder.source.kind') }}</label>
              <select :id="`src-kind-${step.id}`" v-model="step.kind" class="form-control" data-testid="builder-source-kind">
                <option v-for="kind in sourceKinds" :key="kind" :value="kind">{{ $t(`builder.source.kinds.${kind}`) }}</option>
              </select>
            </div>
            <RecordingSource v-if="step.kind === 'recording'" :step="step" :addons="recordingAddons" :examples="recordingExamples" :events="events"
                             :groups="groupOptions" :phases="pageGroupOptions" :errorText="errorText"
                             @install="installExample" @result="found => keepPictures(step, found)" />
            <template v-else-if="step.kind === 'addon'">
              <div class="form-group flex-2">
                <label :for="`src-addon-${step.id}`">{{ $t('builder.addons.which') }}</label>
                <select :id="`src-addon-${step.id}`" v-model="step.addon" class="form-control" data-testid="builder-source-addon">
                  <option value="">{{ $t('actions.select') }}</option>
                  <option v-for="addon in sourceAddons" :key="addon.id" :value="String(addon.id)">{{ addon.name }}</option>
                </select>
              </div>
              <div class="full-width">
                <p v-if="!sourceAddons.length" class="hint-text m-0" data-testid="builder-no-source-addon">
                  {{ $t('builder.addons.none_source') }}
                  <button type="button" class="btn-secondary btn-sm" @click="installExample(missingExample(step))">
                    {{ $t('builder.addons.install_example', { name: exampleName(missingExample(step)) }) }}
                  </button>
                  <router-link to="/sessions/analysis/builder#addons">{{ $t('builder.addons.manage') }}</router-link>
                </p>
                <template v-else-if="addonOf(step)">
                  <AddonSettingsForm :manifest="addonOf(step).manifest" :modelValue="step.settings" :idPrefix="`src-set-${step.id}`"
                                     @update:modelValue="value => (step.settings = value)" />
                  <div class="file-line">
                    <label class="btn-primary file-button" :class="{ disabled: reading }">
                      <AppIcon name="folderOpen" /> {{ step.data ? $t('builder.addons.read_again') : $t('builder.addons.read') }}
                      <input type="file" class="sr-only" multiple :accept="addonOf(step).manifest.accept || undefined" :disabled="reading"
                             data-testid="builder-files" @change="readFiles(step, $event)" />
                    </label>
                    <button v-if="isLabchart(step) && !step.data" type="button" class="btn-secondary" :disabled="reading"
                            data-testid="builder-sample" @click="readSample(step)">
                      <AppIcon name="file" /> {{ $t('builder.addons.read_sample') }}
                    </button>
                    <span v-if="reading" class="hint-text">{{ $t('builder.addons.reading') }}</span>
                    <span v-else-if="step.files?.length" class="hint-text" data-testid="builder-file-names">
                      {{ $t('builder.addons.files', { names: step.files.map(f => f.name).join(', ') }) }}
                    </span>
                  </div>
                  <p v-if="step.data && settingsChanged(step)" class="hint-text warning-text m-0">{{ $t('builder.addons.settings_changed') }}</p>
                  <p v-if="readError" class="error-text m-0" role="alert"><AppIcon name="alert" /> {{ errorText(readError) }}</p>
                </template>
              </div>
            </template>
            <div v-else-if="step.kind === 'practice'" class="form-group flex-2">
              <label :for="`src-practice-${step.id}`">{{ $t('builder.practice.which') }}</label>
              <select :id="`src-practice-${step.id}`" v-model="step.practice" class="form-control" data-testid="builder-practice">
                <option v-for="name in PRACTICE_TABLES" :key="name" :value="name">{{ $t(`builder.practice.tables.${name}`) }}</option>
              </select>
            </div>
            <template v-else>
            <div class="form-group flex-2">
              <label :for="`src-event-${step.id}`">{{ $t('analysis.study') }}</label>
              <select :id="`src-event-${step.id}`" v-model="step.event" class="form-control" data-tour="builder-study" data-testid="builder-study"
                      @change="step.group = ''; step.page_group = ''">
                <option value="">{{ $t('analysis.choose_study') }}</option>
                <option v-for="e in events" :key="e.id" :value="String(e.id)">{{ e.name }}{{ e.is_practice ? ` (${$t('tour.practice_badge')})` : '' }}</option>
              </select>
            </div>
            <div class="form-group">
              <label :for="`src-group-${step.id}`">{{ $t('analysis.group') }}</label>
              <select :id="`src-group-${step.id}`" v-model="step.group" class="form-control" :disabled="!step.event">
                <option value="">{{ $t('analysis.all_groups') }}</option>
                <option v-for="g in groupOptions" :key="g.id" :value="String(g.id)">{{ g.name }}</option>
              </select>
            </div>
            <div class="form-group">
              <label :for="`src-phase-${step.id}`">{{ $t('analysis.phase') }}</label>
              <select :id="`src-phase-${step.id}`" v-model="step.page_group" class="form-control" :disabled="!step.event">
                <option value="">{{ $t('analysis.all_phases') }}</option>
                <option v-for="p in pageGroupOptions" :key="p.id" :value="String(p.id)">{{ p.name }}</option>
              </select>
            </div>
            <template v-if="step.kind !== 'answers'">
              <div class="form-group">
                <label :for="`src-stream-${step.id}`">{{ $t('builder.source.stream_type') }}</label>
                <input :id="`src-stream-${step.id}`" v-model.trim="step.stream_type" class="form-control" :list="`src-streams-${step.id}`" />
                <datalist :id="`src-streams-${step.id}`">
                  <option v-for="entry in available" :key="entry.type" :value="entry.type" />
                </datalist>
              </div>
              <div class="form-group">
                <label :for="`src-channel-${step.id}`">{{ $t('builder.source.channel') }}</label>
                <select :id="`src-channel-${step.id}`" v-model.number="step.channel" class="form-control">
                  <option v-for="(channelName, number) in channelNames" :key="number" :value="number">{{ channelName }}</option>
                </select>
              </div>
            </template>
            <template v-if="step.kind === 'eeg'">
              <div class="form-group">
                <label :for="`src-band-${step.id}`">{{ $t('builder.source.band') }}</label>
                <select :id="`src-band-${step.id}`" v-model="step.band" class="form-control" data-testid="builder-band">
                  <option v-for="band in lab.bands.value" :key="band.key" :value="band.key">{{ lab.labelWithRange(band) }}</option>
                  <option :value="ALL_BANDS">{{ $t('builder.source.all_bands') }}</option>
                </select>
              </div>
              <label class="checkbox-line">
                <input v-model="step.relative" type="checkbox" /> {{ $t('builder.source.relative') }}
              </label>
            </template>
            <template v-if="step.kind !== 'answers'">
              <div v-if="stimulusQuestions.length || step.condition_question" class="form-group flex-2">
                <label :for="`src-cond-${step.id}`">{{ $t('builder.source.condition') }}</label>
                <select :id="`src-cond-${step.id}`" v-model="step.condition_question" class="form-control" data-testid="builder-condition">
                  <option value="">{{ $t('builder.chart.none') }}</option>
                  <option v-for="question in stimulusQuestions" :key="question.id" :value="String(question.id)">{{ question.name }}</option>
                </select>
              </div>
              <div class="form-group flex-2">
                <label :for="`src-excl-${step.id}`">{{ $t('builder.source.exclude') }}</label>
                <input :id="`src-excl-${step.id}`" v-model.lazy.trim="step.exclude" class="form-control" maxlength="60"
                       :placeholder="$t('builder.source.exclude_example')" data-testid="builder-exclude" />
              </div>
              <div v-if="step.exclude" class="form-group">
                <label :for="`src-buf-${step.id}`">{{ $t('builder.source.exclude_buffer') }}</label>
                <input :id="`src-buf-${step.id}`" v-model.lazy.number="step.exclude_buffer" type="number" min="0" :max="MAX_EXCLUDE_BUFFER" step="0.5"
                       class="form-control" data-testid="builder-exclude-buffer" />
              </div>
            </template>
            </template>
            <p class="hint-text full-width m-0">{{ $t(`builder.source.kinds_help.${step.kind}`) }}</p>
            <p v-if="['heartrate', 'eeg'].includes(step.kind) && step.exclude" class="hint-text full-width m-0">{{ $t('builder.source.exclude_help') }}</p>
          </div>

          <div v-else-if="step.type === 'filter'" class="step-body form-columns">
            <div class="form-group flex-2">
              <label :for="`f-col-${step.id}`">{{ $t('builder.filter.column') }}</label>
              <select :id="`f-col-${step.id}`" v-model="step.column" class="form-control">
                <option value="">{{ $t('actions.select') }}</option>
                <option v-for="column in columnsFor(index)" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
              </select>
            </div>
            <div class="form-group">
              <label :for="`f-op-${step.id}`">{{ $t('builder.filter.op') }}</label>
              <select :id="`f-op-${step.id}`" v-model="step.op" class="form-control">
                <option v-for="op in FILTER_OPS" :key="op" :value="op">{{ $t(`builder.filter.ops.${op}`) }}</option>
              </select>
            </div>
            <div v-if="!['empty', 'filled', 'inlier'].includes(step.op)" class="form-group">
              <label :for="`f-val-${step.id}`">{{ $t('builder.filter.value') }}</label>
              <input :id="`f-val-${step.id}`" v-model="step.value" class="form-control" :list="`f-vals-${step.id}`" />
              <datalist :id="`f-vals-${step.id}`">
                <option v-for="value in valuesOf(index, step.column)" :key="value" :value="value" />
              </datalist>
            </div>
            <p v-if="step.op === 'inlier'" class="hint-text m-0 full-width">{{ $t('builder.filter.inlier_note') }}</p>
          </div>

          <div v-else-if="step.type === 'columns'" class="step-body">
            <p class="field-label">{{ $t('builder.columns.keep') }}</p>
            <SearchableCheckboxGroup v-model="step.keep" :options="columnOptions(index)" :searchable="columnsFor(index).length > 8" />
            <details v-if="keptColumns(index, step).length" class="rename" data-testid="builder-rename">
              <summary>{{ $t('builder.columns.rename') }}</summary>
              <div class="rename-grid">
                <div v-for="column in keptColumns(index, step)" :key="column.key" class="form-group">
                  <label :for="`r-${step.id}-${column.key}`">{{ columnLabel(column) }}</label>
                  <input :id="`r-${step.id}-${column.key}`" :value="(step.rename || {})[column.key] || ''" class="form-control" maxlength="80"
                         :placeholder="$t('builder.columns.rename_same')" @input="setRename(step, column.key, $event.target.value)" />
                </div>
              </div>
            </details>
          </div>

          <div v-else-if="step.type === 'compute'" class="step-body">
            <div class="form-columns">
              <div class="form-group flex-2">
                <label :for="`c-kind-${step.id}`">{{ $t('builder.compute.kind') }}</label>
                <select :id="`c-kind-${step.id}`" v-model="step.kind" class="form-control">
                  <option v-for="kind in COMPUTE_KINDS" :key="kind" :value="kind">{{ $t(`builder.compute.kinds.${kind}`) }}</option>
                </select>
              </div>
              <div class="form-group flex-2">
                <label :for="`c-name-${step.id}`">{{ $t('builder.compute.name') }}</label>
                <input :id="`c-name-${step.id}`" v-model="step.name" class="form-control" maxlength="80" />
              </div>
            </div>
            <template v-if="['mean', 'sum'].includes(step.kind)">
              <p class="field-label">{{ $t('builder.compute.columns') }}</p>
              <SearchableCheckboxGroup v-model="step.columns" :options="columnOptions(index, true)" :searchable="numberColumns(index).length > 8" />
              <div v-if="step.kind === 'mean' && (step.columns || []).length > 1" class="form-group min-valid">
                <label :for="`c-min-${step.id}`">{{ $t('builder.compute.min_valid') }}</label>
                <input :id="`c-min-${step.id}`" v-model="step.min_valid" type="number" min="1" :max="step.columns.length" class="form-control"
                       :placeholder="$t('builder.compute.min_valid_all', { n: step.columns.length })" data-testid="builder-min-valid" />
                <p class="hint-text m-0">{{ $t('builder.compute.min_valid_hint') }}</p>
              </div>
            </template>
            <div v-else class="form-columns">
              <div v-for="slot in (['difference', 'ratio'].includes(step.kind) ? [0, 1] : [0])" :key="slot" class="form-group flex-2">
                <label :for="`c-col-${step.id}-${slot}`">{{ $t(slot === 0 ? 'builder.compute.first' : 'builder.compute.second') }}</label>
                <select :id="`c-col-${step.id}-${slot}`" :value="step.columns[slot] || ''" class="form-control" data-testid="builder-compute-column"
                        @change="setColumn(step, slot, $event.target.value)">
                  <option value="">{{ $t('actions.select') }}</option>
                  <option v-for="column in (step.kind === 'recode' ? columnsFor(index) : numberColumns(index))" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                </select>
              </div>
              <template v-if="step.kind === 'reverse'">
                <div class="form-group">
                  <label :for="`c-low-${step.id}`">{{ $t('builder.compute.low') }}</label>
                  <input :id="`c-low-${step.id}`" v-model.number="step.low" type="number" class="form-control" />
                </div>
                <div class="form-group">
                  <label :for="`c-high-${step.id}`">{{ $t('builder.compute.high') }}</label>
                  <input :id="`c-high-${step.id}`" v-model.number="step.high" type="number" class="form-control" />
                </div>
              </template>
              <div v-if="step.kind === 'rank'" class="form-group flex-2">
                <label :for="`c-dir-${step.id}`">{{ $t('builder.compute.direction') }}</label>
                <select :id="`c-dir-${step.id}`" v-model="step.direction" class="form-control">
                  <option value="desc">{{ $t('builder.compute.rank_desc') }}</option>
                  <option value="asc">{{ $t('builder.compute.rank_asc') }}</option>
                </select>
              </div>
              <template v-if="step.kind === 'baseline'">
                <div class="form-group flex-2">
                  <label :for="`c-cond-${step.id}`">{{ $t('builder.compute.condition') }}</label>
                  <select :id="`c-cond-${step.id}`" v-model="step.condition" class="form-control" data-testid="builder-baseline-condition">
                    <option value="">{{ $t('actions.select') }}</option>
                    <option v-for="column in columnsFor(index)" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                  </select>
                </div>
                <div class="form-group">
                  <label :for="`c-ref-${step.id}`">{{ $t('builder.compute.reference') }}</label>
                  <input :id="`c-ref-${step.id}`" v-model="step.reference" class="form-control" :list="`c-refs-${step.id}`" data-testid="builder-baseline-reference" />
                  <datalist :id="`c-refs-${step.id}`">
                    <option v-for="value in valuesOf(index, step.condition)" :key="value" :value="value" />
                  </datalist>
                </div>
                <div class="form-group">
                  <label :for="`c-mode-${step.id}`">{{ $t('builder.compute.mode') }}</label>
                  <select :id="`c-mode-${step.id}`" v-model="step.mode" class="form-control">
                    <option value="difference">{{ $t('builder.compute.mode_difference') }}</option>
                    <option value="percent">{{ $t('builder.compute.mode_percent') }}</option>
                  </select>
                </div>
              </template>
              <div v-if="step.kind === 'bins'" class="form-group flex-2">
                <label :for="`c-cuts-${step.id}`">{{ $t('builder.compute.cuts') }}</label>
                <input :id="`c-cuts-${step.id}`" v-model="step.cuts" class="form-control" placeholder="18 30 50" data-testid="builder-cuts" />
              </div>
              <div v-if="step.kind === 'recode'" class="form-group full-width">
                <label :for="`c-map-${step.id}`">{{ $t('builder.compute.map') }}</label>
                <input :id="`c-map-${step.id}`" v-model="step.map" class="form-control" :placeholder="$t('builder.compute.map_example')" data-testid="builder-map" />
              </div>
            </div>
            <template v-if="GROUPED.includes(step.kind)">
              <p class="field-label">{{ $t(`builder.compute.by.${step.kind === 'baseline' ? 'baseline' : 'other'}`) }}</p>
              <SearchableCheckboxGroup :modelValue="step.by || []" :options="columnOptions(index)" :searchable="columnsFor(index).length > 8"
                                 @update:modelValue="value => (step.by = value.slice(0, 3))" />
            </template>
            <p v-if="te(`builder.compute.notes.${step.kind}`)" class="hint-text m-0">{{ $t(`builder.compute.notes.${step.kind}`) }}</p>
            <p class="hint-text m-0">{{ $t('builder.compute.note') }}</p>
          </div>

          <div v-else-if="step.type === 'reshape'" class="step-body">
            <div class="form-columns">
              <div class="form-group flex-2">
                <label :for="`w-kind-${step.id}`">{{ $t('builder.reshape.kind') }}</label>
                <select :id="`w-kind-${step.id}`" v-model="step.kind" class="form-control" data-testid="builder-reshape-kind">
                  <option v-for="kind in RESHAPE_KINDS" :key="kind" :value="kind">{{ $t(`builder.reshape.kinds.${kind}`) }}</option>
                </select>
              </div>
              <div v-if="step.kind === 'unpack'" class="form-group flex-2">
                <label :for="`w-list-${step.id}`">{{ $t('builder.reshape.list') }}</label>
                <select :id="`w-list-${step.id}`" v-model="step.value" class="form-control" data-testid="builder-reshape-list">
                  <option value="">{{ $t('actions.select') }}</option>
                  <option v-for="column in listColumns(index)" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                </select>
              </div>
              <template v-else-if="step.kind !== 'long'">
                <div class="form-group flex-2">
                  <label :for="`w-names-${step.id}`">{{ $t('builder.reshape.names') }}</label>
                  <select :id="`w-names-${step.id}`" v-model="step.names" class="form-control" data-testid="builder-reshape-names">
                    <option value="">{{ $t('actions.select') }}</option>
                    <option v-for="column in columnsFor(index)" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                  </select>
                </div>
                <div class="form-group flex-2">
                  <label :for="`w-value-${step.id}`">{{ $t('builder.reshape.value') }}</label>
                  <select :id="`w-value-${step.id}`" v-model="step.value" class="form-control" data-testid="builder-reshape-value">
                    <option value="">{{ $t('actions.select') }}</option>
                    <option v-for="column in columnsFor(index)" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                  </select>
                </div>
              </template>
            </div>
            <template v-if="step.kind === 'long'">
              <p class="field-label">{{ $t('builder.reshape.columns') }}</p>
              <SearchableCheckboxGroup v-model="step.columns" :options="columnOptions(index)" :searchable="columnsFor(index).length > 8" />
            </template>
            <template v-else-if="step.kind !== 'unpack'">
              <p class="field-label">{{ $t('builder.reshape.by') }}</p>
              <SearchableCheckboxGroup :modelValue="step.by || []" :options="columnOptions(index)" :searchable="columnsFor(index).length > 8"
                                 @update:modelValue="value => (step.by = value.slice(0, 4))" />
            </template>
            <p class="hint-text m-0">{{ $t(`builder.reshape.notes.${RESHAPE_KINDS.includes(step.kind) ? step.kind : 'wide'}`) }}</p>
          </div>

          <div v-else-if="step.type === 'summarize'" class="step-body">
            <div class="form-columns">
              <div class="form-group flex-2">
                <label :for="`s-val-${step.id}`">{{ $t('builder.summarize.value') }}</label>
                <select :id="`s-val-${step.id}`" :value="step.count ? '__count' : step.value" class="form-control" data-tour="builder-value"
                        data-testid="builder-value" @change="setValue(step, $event.target.value)">
                  <option value="">{{ $t('actions.select') }}</option>
                  <option value="__count">{{ $t('builder.summarize.count_only') }}</option>
                  <option v-for="column in numberColumns(index)" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                </select>
              </div>
              <div v-if="step.value && !step.count" class="form-group flex-2">
                <label :for="`s-with-${step.id}`">{{ $t('builder.summarize.with') }}</label>
                <select :id="`s-with-${step.id}`" v-model="step.with" class="form-control" data-testid="builder-with">
                  <option value="">{{ $t('builder.chart.none') }}</option>
                  <option v-for="column in numberColumns(index).filter(c => c.key !== step.value)" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                </select>
              </div>
            </div>
            <p class="field-label">{{ $t('builder.summarize.by') }}</p>
            <SearchableCheckboxGroup :modelValue="step.by" :options="columnOptions(index)" :searchable="columnsFor(index).length > 8"
                               @update:modelValue="value => (step.by = value.slice(0, 3))" />
            <p class="hint-text m-0">{{ $t(step.with && step.value ? 'builder.summarize.note_with' : 'builder.summarize.note') }}</p>
          </div>

          <div v-else-if="step.type === 'join'" class="step-body">
            <div class="form-columns">
              <div class="form-group flex-2">
                <label :for="`j-kind-${step.id}`">{{ $t('builder.join.kind') }}</label>
                <select :id="`j-kind-${step.id}`" v-model="step.kind" class="form-control" data-testid="builder-join-kind" @change="step.on = []; step.take = []">
                  <option v-for="kind in JOIN_KINDS" :key="kind" :value="kind">{{ $t(kind === 'analysis' ? 'builder.join.kind_analysis' : `builder.source.kinds.${kind}`) }}</option>
                </select>
              </div>
              <div v-if="step.kind === 'analysis'" class="form-group flex-2">
                <label :for="`j-recipe-${step.id}`">{{ $t('builder.join.analysis') }}</label>
                <select :id="`j-recipe-${step.id}`" v-model="step.recipe" class="form-control" data-testid="builder-join-analysis" @change="step.on = []; step.take = []">
                  <option value="">{{ $t('actions.select') }}</option>
                  <option v-for="other in otherChoices" :key="other.id" :value="String(other.id)">{{ other.name }}</option>
                </select>
              </div>
              <div v-if="step.kind === 'practice'" class="form-group flex-2">
                <label :for="`j-practice-${step.id}`">{{ $t('builder.practice.which') }}</label>
                <select :id="`j-practice-${step.id}`" v-model="step.practice" class="form-control" data-testid="builder-join-practice" @change="step.on = []; step.take = []">
                  <option v-for="name in PRACTICE_TABLES" :key="name" :value="name">{{ $t(`builder.practice.tables.${name}`) }}</option>
                </select>
              </div>
              <div v-if="!['analysis', 'practice'].includes(step.kind)" class="form-group flex-2">
                <label :for="`j-event-${step.id}`">{{ $t('analysis.study') }}</label>
                <select :id="`j-event-${step.id}`" v-model="step.event" class="form-control" data-testid="builder-join-study" @change="step.page_group = ''">
                  <option value="">{{ source.event ? $t('builder.join.same_study') : $t('analysis.choose_study') }}</option>
                  <option v-for="e in events" :key="e.id" :value="String(e.id)">{{ e.name }}{{ e.is_practice ? ` (${$t('tour.practice_badge')})` : '' }}</option>
                </select>
              </div>
              <div v-if="!['analysis', 'practice'].includes(step.kind)" class="form-group">
                <label :for="`j-phase-${step.id}`">{{ $t('analysis.phase') }}</label>
                <select :id="`j-phase-${step.id}`" v-model="step.page_group" class="form-control" :disabled="!joinEvent(step)">
                  <option value="">{{ $t('analysis.all_phases') }}</option>
                  <option v-for="p in pageGroupsOf(joinEvent(step))" :key="p.id" :value="String(p.id)">{{ p.name }}</option>
                </select>
              </div>
              <div v-if="step.kind === 'eeg'" class="form-group">
                <label :for="`j-band-${step.id}`">{{ $t('builder.source.band') }}</label>
                <select :id="`j-band-${step.id}`" v-model="step.band" class="form-control">
                  <option v-for="band in lab.bands.value" :key="band.key" :value="band.key">{{ lab.labelWithRange(band) }}</option>
                </select>
              </div>
            </div>
            <template v-if="secondOf(step)">
              <p class="field-label">{{ $t('builder.join.on') }}</p>
              <div v-for="(pair, slot) in joinPairs(step, index)" :key="slot" class="form-columns join-pair">
                <div class="form-group flex-2">
                  <label :for="`j-left-${step.id}-${slot}`">{{ $t('builder.join.left') }}</label>
                  <select :id="`j-left-${step.id}-${slot}`" :value="pair.left" class="form-control" :data-testid="`builder-join-left-${slot}`"
                          @change="setPair(step, index, slot, 'left', $event.target.value)">
                    <option value="">{{ slot ? $t('builder.chart.none') : $t('actions.select') }}</option>
                    <option v-for="column in columnsFor(index)" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                  </select>
                </div>
                <span class="join-equals" aria-hidden="true">=</span>
                <div class="form-group flex-2">
                  <label :for="`j-right-${step.id}-${slot}`">{{ $t('builder.join.right') }}</label>
                  <select :id="`j-right-${step.id}-${slot}`" :value="pair.right" class="form-control" :data-testid="`builder-join-right-${slot}`"
                          @change="setPair(step, index, slot, 'right', $event.target.value)">
                    <option value="">{{ slot ? $t('builder.chart.none') : $t('actions.select') }}</option>
                    <option v-for="column in secondOf(step).columns" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                  </select>
                </div>
              </div>
              <div class="form-columns">
                <div class="form-group flex-2">
                  <label :for="`j-how-${step.id}`">{{ $t('builder.join.how') }}</label>
                  <select :id="`j-how-${step.id}`" v-model="step.how" class="form-control">
                    <option v-for="how in JOIN_HOW" :key="how" :value="how">{{ $t(`builder.join.hows.${how}`) }}</option>
                  </select>
                </div>
              </div>
              <details class="join-take">
                <summary>{{ $t('builder.join.take', { n: (step.take || []).length || joinOptions(step, index).length }) }}</summary>
                <SearchableCheckboxGroup v-model="step.take" :options="joinOptions(step, index)" :searchable="joinOptions(step, index).length > 8" />
                <p class="hint-text m-0">{{ $t('builder.join.take_hint') }}</p>
              </details>
            </template>
            <p class="hint-text m-0">{{ $t(step.kind === 'analysis' ? 'builder.join.note_analysis' : 'builder.join.note') }}</p>
          </div>

          <div v-else-if="step.type === 'sort'" class="step-body form-columns">
            <div class="form-group flex-2">
              <label :for="`o-col-${step.id}`">{{ $t('builder.sort.column') }}</label>
              <select :id="`o-col-${step.id}`" v-model="step.column" class="form-control">
                <option value="">{{ $t('actions.select') }}</option>
                <option v-for="column in columnsFor(index)" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
              </select>
            </div>
            <div class="form-group">
              <label :for="`o-dir-${step.id}`">{{ $t('builder.sort.direction') }}</label>
              <select :id="`o-dir-${step.id}`" v-model="step.direction" class="form-control">
                <option value="asc">{{ $t('builder.sort.asc') }}</option>
                <option value="desc">{{ $t('builder.sort.desc') }}</option>
              </select>
            </div>
          </div>

          <div v-else-if="step.type === 'chart'" class="step-body">
            <div class="form-columns">
              <div class="form-group">
                <label :for="`g-kind-${step.id}`">{{ $t('builder.chart.kind') }}</label>
                <select :id="`g-kind-${step.id}`" v-model="step.kind" class="form-control" data-testid="builder-chart-kind">
                  <option v-for="kind in CHART_KINDS" :key="kind" :value="kind">{{ $t(`builder.chart.kinds.${kind}`) }}</option>
                </select>
              </div>
              <div v-if="step.kind !== 'hist'" class="form-group flex-2">
                <label :for="`g-x-${step.id}`">{{ $t(step.kind === 'scatter' ? 'builder.chart.x_scatter' : 'builder.chart.x') }}</label>
                <select :id="`g-x-${step.id}`" v-model="step.x" class="form-control" data-testid="builder-chart-x">
                  <option value="">{{ $t('actions.select') }}</option>
                  <option v-for="column in (step.kind === 'scatter' ? numberColumns(index) : columnsFor(index))" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                </select>
              </div>
              <div class="form-group flex-2">
                <label :for="`g-y-${step.id}`">{{ $t(step.kind === 'hist' ? 'builder.chart.y_hist' : 'builder.chart.y') }}</label>
                <select :id="`g-y-${step.id}`" v-model="step.y" class="form-control" data-testid="builder-chart-y">
                  <option value="">{{ $t('actions.select') }}</option>
                  <option v-for="column in numberColumns(index)" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                </select>
              </div>
              <div v-if="step.kind !== 'hist'" class="form-group flex-2">
                <label :for="`g-s-${step.id}`">{{ $t('builder.chart.series') }}</label>
                <select :id="`g-s-${step.id}`" v-model="step.series" class="form-control">
                  <option value="">{{ $t('builder.chart.none') }}</option>
                  <option v-for="column in columnsFor(index)" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                </select>
              </div>
              <div v-if="step.kind === 'means'" class="form-group flex-2">
                <label :for="`g-e-${step.id}`">{{ $t('builder.chart.error') }}</label>
                <select :id="`g-e-${step.id}`" v-model="step.error" class="form-control" data-testid="builder-chart-error">
                  <option v-for="kind in ERROR_BARS" :key="kind" :value="kind">{{ $t(`builder.chart.errors.${kind}`) }}</option>
                </select>
              </div>
              <div v-if="step.kind === 'hist'" class="form-group">
                <label :for="`g-b-${step.id}`">{{ $t('builder.chart.bins') }}</label>
                <input :id="`g-b-${step.id}`" v-model="step.bins" type="number" min="2" max="50" class="form-control" :placeholder="$t('builder.chart.bins_auto')" />
              </div>
            </div>
            <p class="hint-text m-0">{{ $t(te(`builder.chart.note_${step.kind}`) ? `builder.chart.note_${step.kind}` : 'builder.chart.note') }}</p>
          </div>

          <div v-else-if="step.type === 'test'" class="step-body">
            <div class="form-columns">
              <div class="form-group flex-2">
                <label :for="`t-kind-${step.id}`">{{ $t('builder.test.kind') }}</label>
                <select :id="`t-kind-${step.id}`" v-model="step.kind" class="form-control" data-testid="builder-test-kind">
                  <option v-for="kind in TEST_KINDS" :key="kind" :value="kind">{{ $t(`builder.test.kinds.${kind}`) }}</option>
                </select>
              </div>
              <template v-if="COLUMN_TESTS.includes(step.kind) || step.kind === 'chi2'">
                <div v-for="slot in ['first', 'second']" :key="slot" class="form-group flex-2">
                  <label :for="`t-${slot}-${step.id}`">{{ $t(step.kind === 'chi2' ? `builder.test.cat_${slot}` : `builder.test.${slot}`) }}</label>
                  <select :id="`t-${slot}-${step.id}`" v-model="step[slot]" class="form-control" :data-testid="`builder-test-${slot}`">
                    <option value="">{{ $t('actions.select') }}</option>
                    <option v-for="column in (step.kind === 'chi2' ? columnsFor(index) : numberColumns(index))" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                  </select>
                </div>
              </template>
              <template v-else-if="step.kind !== 'cronbach'">
                <div class="form-group flex-2">
                  <label :for="`t-value-${step.id}`">{{ $t('builder.test.value') }}</label>
                  <select :id="`t-value-${step.id}`" v-model="step.value" class="form-control" data-testid="builder-test-value">
                    <option value="">{{ $t('actions.select') }}</option>
                    <option v-for="column in numberColumns(index)" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                  </select>
                </div>
                <div v-if="step.kind === 'onesample'" class="form-group">
                  <label :for="`t-mu-${step.id}`">{{ $t('builder.test.mu') }}</label>
                  <input :id="`t-mu-${step.id}`" v-model="step.mu" type="number" step="any" class="form-control" data-testid="builder-test-mu" />
                </div>
                <template v-else>
                  <div class="form-group flex-2">
                    <label :for="`t-group-${step.id}`">{{ $t(step.kind === 'anova' ? 'builder.test.groups' : 'builder.test.group') }}</label>
                    <select :id="`t-group-${step.id}`" v-model="step.group" class="form-control" data-testid="builder-test-group" @change="step.a = ''; step.b = ''">
                      <option value="">{{ $t('actions.select') }}</option>
                      <option v-for="column in columnsFor(index)" :key="column.key" :value="column.key">{{ columnLabel(column) }}</option>
                    </select>
                  </div>
                  <template v-if="step.kind !== 'anova' && (groupsOfTest(index, step).length > 2 || step.a || step.b)">
                    <div v-for="slot in ['a', 'b']" :key="slot" class="form-group">
                      <label :for="`t-${slot}-${step.id}`">{{ $t(`builder.test.side_${slot}`) }}</label>
                      <select :id="`t-${slot}-${step.id}`" v-model="step[slot]" class="form-control" :data-testid="`builder-test-${slot}`">
                        <option value="">{{ $t('actions.select') }}</option>
                        <option v-for="name in groupsOfTest(index, step)" :key="name" :value="name">{{ name }}</option>
                      </select>
                    </div>
                  </template>
                </template>
              </template>
            </div>
            <template v-if="step.kind === 'cronbach'">
              <p class="field-label">{{ $t('builder.test.items') }}</p>
              <SearchableCheckboxGroup :modelValue="step.columns || []" :options="columnOptions(index, true)" :searchable="numberColumns(index).length > 8"
                                 @update:modelValue="value => (step.columns = value)" />
            </template>
            <p class="hint-text m-0">{{ $t(`builder.test.notes.${step.kind}`) }}</p>
          </div>

          <div v-else-if="step.type === 'addon'" class="step-body">
            <p v-if="!addonOf(step)" class="hint-text m-0">{{ $t('builder.errors.addon_missing') }}</p>
            <AddonSettingsForm v-else :manifest="addonOf(step).manifest" :modelValue="step.settings" :columns="columnsFor(index)"
                               :idPrefix="`addon-set-${step.id}`" @update:modelValue="value => (step.settings = value)" />
            <div v-if="results[index]?.tables?.length > 1" class="form-group addon-table">
              <label :for="`addon-table-${step.id}`">{{ $t('builder.recording.table') }}</label>
              <select :id="`addon-table-${step.id}`" v-model="step.table" class="form-control">
                <option v-for="(tableName, number) in results[index].tables" :key="tableName" :value="tableName">{{ tableName || $t('builder.recording.main_table', { n: number + 1 }) }}</option>
              </select>
            </div>
            <PythonPackCard v-if="results[index]?.error?.code === 'python_missing'" @ready="addonResults.clear()" />
          </div>

          <div v-else class="step-body"><p class="hint-text m-0">{{ $t('builder.errors.unknown_block') }}</p></div>

          <div class="step-result">
            <p v-if="index === 0 && sourceState === 'loading'" class="loading-state m-0">{{ $t('builder.loading_source') }}</p>
            <p v-else-if="index === 0 && sourceState === 'error'" class="error-text m-0" role="alert">{{ sourceError }}</p>
            <p v-else-if="index === 0 && !['addon', 'practice', 'recording'].includes(step.kind) && !step.event" class="hint-text m-0">{{ $t('builder.choose_study') }}</p>
            <p v-else-if="index === 0 && step.kind === 'addon' && !step.data" class="hint-text m-0">{{ $t('builder.addons.read_hint') }}</p>
            <p v-else-if="index === 0 && step.kind === 'recording' && !step.data" class="hint-text m-0">{{ $t('builder.recording.hint') }}</p>
            <p v-else-if="results[index]?.pending" class="loading-state m-0" data-testid="builder-pending">{{ $t(step.type === 'join' ? 'builder.join.loading' : 'builder.addons.running') }}</p>
            <p v-else-if="results[index]?.error" class="error-text m-0" role="alert" data-testid="builder-error"><AppIcon name="alert" /> {{ errorText(results[index].error) }}</p>
            <p v-else-if="results[index]?.skipped" class="hint-text m-0">{{ $t('builder.skipped') }}</p>
            <template v-else-if="results[index]?.table">
              <div v-if="addonChartOf(index)" data-testid="builder-addon-chart">
                <p v-if="addonChartOf(index).title" class="addon-chart-title">{{ addonChartOf(index).title }}</p>
                <BuilderChart :chart="addonChartOf(index)" :kind="addonChartOf(index).kind" :label="addonChartOf(index).title || stepTitle(step)"
                              :yTitle="addonChartOf(index).yTitle" :xTitle="addonChartOf(index).xTitle" />
              </div>
              <AddonPictures v-if="picturesOfStep(index).length" :pictures="picturesOfStep(index)" />
              <div v-if="results[index].test" class="test-result" data-testid="builder-test-result">
                <p class="test-sentence">{{ testSentence(index, step) }}</p>
                <p class="test-verdict" :class="{ 'is-found': testFound(results[index].test) }">{{ testVerdict(results[index].test) }}</p>
                <BuilderTable :table="testTablesOf(index, step).sides" :count="false" />
                <BuilderTable :table="testTablesOf(index, step).result" :count="false" />
                <details class="chart-table">
                  <summary>{{ $t('builder.test.show_table') }}</summary>
                  <BuilderTable :table="results[index].table" />
                </details>
              </div>
              <template v-else-if="results[index].chart?.kind === 'box'">
                <p v-if="!results[index].chart.boxes.length" class="hint-text m-0">{{ $t('builder.no_rows') }}</p>
                <BuilderBoxplot v-else :chart="results[index].chart" :label="boxLabel(index, step)"
                                :yTitle="columnTitle(index, step.y)" :xTitle="columnTitle(index, step.x)" />
                <details class="chart-table" :open="true">
                  <summary>{{ $t('builder.chart.box_numbers') }}</summary>
                  <BuilderTable :table="boxTable(results[index].chart, { x: columnTitle(index, step.x), series: columnTitle(index, step.series) })" :count="false" />
                </details>
              </template>
              <template v-else-if="results[index].chart?.kind === 'means'">
                <p v-if="!results[index].chart.boxes.length" class="hint-text m-0">{{ $t('builder.no_rows') }}</p>
                <BuilderBoxplot v-else :chart="results[index].chart" :label="boxLabel(index, step)"
                                :yTitle="columnTitle(index, step.y)" :xTitle="columnTitle(index, step.x)" />
                <details class="chart-table" :open="true">
                  <summary>{{ $t(`builder.chart.means_numbers.${results[index].chart.error}`) }}</summary>
                  <BuilderTable :table="meansTableOf(index, step)" :count="false" />
                </details>
              </template>
              <template v-else-if="results[index].chart?.kind === 'hist'">
                <p v-if="!results[index].chart.n" class="hint-text m-0">{{ $t('builder.no_rows') }}</p>
                <BuilderChart v-else :chart="results[index].chart" kind="hist" :label="chartLabel(index, step)"
                              :yTitle="$t('builder.stats.count')" :xTitle="columnTitle(index, step.y)" />
                <details class="chart-table">
                  <summary>{{ $t('builder.show_table') }}</summary>
                  <BuilderTable :table="results[index].table" />
                </details>
              </template>
              <template v-else-if="results[index].chart?.kind === 'scatter'">
                <p v-if="!results[index].chart.datasets.length" class="hint-text m-0">{{ $t('builder.no_rows') }}</p>
                <BuilderChart v-else :chart="results[index].chart" kind="scatter" :label="chartLabel(index, step)"
                              :yTitle="columnTitle(index, step.y)" :xTitle="columnTitle(index, step.x)" />
                <details class="chart-table" :open="true">
                  <summary>{{ $t('builder.chart.scatter_numbers') }}</summary>
                  <BuilderTable :table="scatterTableOf(index, step)" :count="false" />
                </details>
              </template>
              <template v-else-if="results[index].chart">
                <BuilderChart :chart="results[index].chart" :kind="step.kind"
                              :label="chartLabel(index, step)" :yTitle="columnTitle(index, step.y)" :xTitle="columnTitle(index, step.x)" />
                <details class="chart-table">
                  <summary>{{ $t('builder.show_table') }}</summary>
                  <BuilderTable :table="results[index].table" />
                </details>
              </template>
              <BuilderTable v-else :table="results[index].table" />
              <ul v-if="warningsOf(index).length" class="hint-text warnings">
                <li v-for="warning in warningsOf(index).slice(0, 5)" :key="warningText(warning)">{{ warningText(warning) }}</li>
              </ul>
            </template>
          </div>
        </li>
      </ol>

      <div class="builder-add">
        <button type="button" class="btn-secondary" :disabled="steps.length >= MAX_STEPS" data-tour="builder-add" data-testid="builder-add"
                aria-haspopup="dialog" @click="palette = true">
          <AppIcon name="plus" /> {{ $t('builder.add_block') }}
        </button>
      </div>
      <BaseModal :isOpen="palette" :title="$t('builder.palette_title')" :confirmDiscard="false" customClass="builder-palette-dialog" @close="palette = false">
        <div class="palette" role="group" :aria-label="$t('builder.palette_title')" data-testid="builder-palette">
          <div class="palette-grid">
            <button v-for="type in BLOCK_TYPES" :key="type" type="button" class="palette-item" :data-block="type" @click="addStep(type)">
              <span class="palette-icon" aria-hidden="true"><AppIcon :name="BLOCK_ICONS[type]" :size="18" /></span>
              <span class="palette-title">{{ $t(`builder.blocks.${type}.title`) }}</span>
              <span class="palette-desc">{{ $t(`builder.blocks.${type}.desc`) }}</span>
            </button>
            <button v-for="addon in stepAddons" :key="`addon-${addon.id}`" type="button" class="palette-item is-addon" data-block="addon"
                    :data-addon="addon.id" :data-addon-name="addon.name" @click="addStep('addon', { addon: String(addon.id) })">
              <span class="palette-icon" aria-hidden="true"><AppIcon :name="BLOCK_ICONS.addon" :size="18" /></span>
              <span class="palette-title">{{ addon.name }}</span>
              <span class="palette-desc">{{ addon.description || $t('builder.blocks.addon.desc') }}</span>
            </button>
          </div>
          <p class="hint-text m-0">
            {{ $t('builder.addons.palette_hint') }}
            <router-link to="/sessions/analysis/builder#addons">{{ $t('builder.addons.manage') }}</router-link>
          </p>
        </div>
      </BaseModal>
    </template>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import AppIcon from '@/components/ui/AppIcon.vue'
import { onBeforeRouteLeave, useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import api, { apiErrorMessage, reportApiError } from '@/services/api'
import SearchableCheckboxGroup from '@/components/ui/SearchableCheckboxGroup.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import AddonPictures from '@/components/domain/AddonPictures.vue'
import AddonSettingsForm from '@/components/domain/AddonSettingsForm.vue'
import BuilderBoxplot from '@/components/domain/BuilderBoxplot.vue'
import BuilderChart from '@/components/domain/BuilderChart.vue'
import BuilderTable from '@/components/domain/BuilderTable.vue'
import PythonPackCard from '@/components/domain/PythonPackCard.vue'
import RecordingSource from '@/components/domain/RecordingSource.vue'
import { useBands } from '@/composables/useBands'
import { useAuth } from '@/composables/useAuth'
import { useSaveQueue } from '@/composables/useSaveQueue'
import { useToast } from '@/composables/useToast'
import { useUnsaved } from '@/composables/useUnsaved'
import { downloadText } from '@/utils/files'
import {
  ALL_BANDS, BLOCK_ICONS, BLOCK_TYPES, CHART_KINDS, COLUMN_TESTS, COMPUTE_KINDS, ERROR_BARS, FILTER_OPS, GROUPED, GROUP_TESTS, JOIN_HOW, JOIN_KINDS,
  MAX_EXCLUDE_BUFFER, MAX_JOIN_KEYS, MAX_STEPS, PRACTICE_TABLES, RESHAPE_KINDS, SOURCE_KINDS, TEST_KINDS, alphaWord, answersTable, biosignalTable, boxTable,
  defaultJoinKeys, effectSize, effectWord, formatCell, isEmpty, joinOffered, joinTables, lastTable, meansTable, newStep, runSteps, scatterTable, sourceParams,
  sourceUrl, testGroups, testTables, withIds
} from '@/utils/analysisBuilder'
import { practiceTable } from '@/utils/analysisExamples'
import { tableToCsv } from '@/utils/csv'
import { REPORT_RESULT_ROWS, buildReportHtml, reportTable, stepSettings } from '@/utils/analysisReport'
import { imageFileName, picturesIn } from '@/utils/chartImage'
import {
  MAX_SOURCE_ROWS, addonSettings, checkAnalysisAddon, chosenTable, readAddonChart, readAddonResult, runAnalysisAddon
} from '@/utils/analysisAddons'
import { fingerprint } from '@/utils/addonRunner'
import { storedTable } from '@/utils/recordingRun'
import { ANALYSIS_ADDON_EXAMPLES, LABCHART_SAMPLE } from '@/addons/analysis/index.js'

const { t, te, locale } = useI18n()
const route = useRoute()
const router = useRouter()
const { showToast } = useToast()
const auth = useAuth()

const lab = useBands()
const recipe = ref(null)
const loading = ref(true)
const name = ref('')
const description = ref('')
const steps = ref([])
const palette = ref(false)
const events = ref([])
const groups = ref([])
const pageGroups = ref([])

const sourceTable = ref(null)
const sourceState = ref('idle')
const sourceError = ref('')
const sourceWarnings = ref([])
const available = ref([])
const stimulusQuestions = ref([])

const saveState = ref('saved')
let saveTimer = null
const { enqueue } = useSaveQueue(reportApiError)
let sourceTimer = null
let snapshot = ''

const addons = ref([])
const addonById = computed(() => new Map(addons.value.map(addon => [String(addon.id), addon])))
const sourceAddons = computed(() => addons.value.filter(addon => addon.kind === 'source'))
const recordingAddons = computed(() => addons.value.filter(addon => addon.kind === 'recording'))
const mayRecordings = computed(() => auth.can('recording_addons', 'view'))
const sourceKinds = computed(() => SOURCE_KINDS.filter(kind => kind !== 'recording' || mayRecordings.value || source.value.kind === 'recording'))
const recordingExamples = computed(() => (auth.can('recording_addons', 'edit') ? ANALYSIS_ADDON_EXAMPLES.filter(example => example.recording)
  .map(example => ({ key: example.key, name: exampleName(example.key) })) : []))
const stepAddons = computed(() => addons.value.filter(addon => addon.kind === 'step'))
const addonOf = (step) => addonById.value.get(String(step.addon || '')) || null
const reading = ref(false)
const readError = ref(null)
const addonResults = reactive(new Map())
const running = new Set()

const addonRunner = (step, table) => {
  const addon = addonOf(step)
  if (!addon) return { error: { code: 'addon_missing', params: {} } }
  const { settings, missing } = addonSettings(addon.manifest, step.settings, table)
  if (missing.length) return { error: { code: 'addon_choose', params: { names: missing.join(', ') } } }
  const key = `${addon.id}:${addon.checksum}:${fingerprint(settings)}:${fingerprint(table)}`
  if (addonResults.has(key)) {
    const known = addonResults.get(key)
    return known.error ? known : { ...known, table: chosenTable(known, step.table), tables: known.tables?.map(entry => entry.name) }
  }
  if (!running.has(key)) {
    running.add(key)
    runAnalysisAddon(addon.html, { table, settings, files: [], language: locale.value }).then((answer) => {
      running.delete(key)
      const read = answer.error ? { error: answer.error } : readAddonResult(answer.result)
      if (addonResults.size > 60) addonResults.delete(addonResults.keys().next().value)
      addonResults.set(key, read.error ? { error: read.error } : { ...read, addonChart: read.chart || null })
    })
  }
  return { pending: true }
}

const secondTables = reactive(new Map())
const secondLoading = new Set()
const joinEvent = (step, fallback = source.value.event) => String(step.event || fallback || '')
const joinSpec = (step, event) => ({ kind: ['answers', 'heartrate', 'eeg'].includes(step.kind) ? step.kind : 'answers', event, group: '',
  page_group: step.page_group || '', stream_type: step.stream_type, channel: step.channel, band: step.band, relative: step.relative })
const serverTable = (spec) => {
  const key = JSON.stringify([sourceUrl(spec), sourceParams(spec)])
  const known = secondTables.get(key)
  if (known) return known
  if (!secondLoading.has(key)) {
    secondLoading.add(key)
    api.get(sourceUrl(spec), { params: sourceParams(spec), timeout: 0 }).then((response) => {
      if (secondTables.size > 12) secondTables.delete(secondTables.keys().next().value)
      secondTables.set(key, { table: spec.kind === 'answers' ? answersTable(response.data) : biosignalTable(response.data) })
    }).catch((error) => {
      secondTables.set(key, { error: { code: 'source_failed', params: { message: apiErrorMessage(error, t('common.error')) } } })
    }).finally(() => secondLoading.delete(key))
  }
  return { pending: true }
}

const others = reactive({ state: 'idle', list: [], error: null })
const loadOthers = async () => {
  if (others.state === 'loading' || others.state === 'ready') return
  others.state = 'loading'
  try {
    const response = await api.get('analysis/recipes/')
    const list = Array.isArray(response.data) ? response.data : (response.data?.results || [])
    others.list = list.map(entry => ({ id: entry.id, name: entry.name, steps: withIds(entry.steps).map(step => ({ ...newStep(step.type), ...step })) }))
    others.state = 'ready'
  } catch (error) {
    others.error = { code: 'source_failed', params: { message: apiErrorMessage(error, t('common.error')) } }
    others.state = 'error'
  }
}
const otherChoices = computed(() => others.list.filter(entry => String(entry.id) !== String(recipe.value?.id)))
const otherName = (id) => others.list.find(entry => String(entry.id) === String(id))?.name || ''
const otherAnalysis = (step) => {
  if (!step.recipe) return { error: { code: 'join_choose_analysis', params: {} } }
  if (others.state === 'error') return { error: others.error }
  if (others.state !== 'ready') {
    loadOthers()
    return { pending: true }
  }
  const other = others.list.find(entry => String(entry.id) === String(step.recipe))
  if (!other || String(other.id) === String(recipe.value?.id)) return { error: { code: 'join_analysis_gone', params: {} } }
  const first = other.steps[0] || {}
  const empty = { error: { code: 'join_analysis_empty', params: { name: other.name } } }
  let start
  if (first.kind === 'recording') start = storedTable(first) ? { table: storedTable(first) } : empty
  else if (first.kind === 'addon') start = first.data ? { table: readAddonResult(first.data, MAX_SOURCE_ROWS).table } : empty
  else if (first.kind === 'practice') start = { table: practice(first.practice) }
  else start = first.event ? serverTable(first) : empty
  if (!start.table) return start.pending || start.error ? start : empty
  const nested = runSteps(start.table, other.steps, {
    addon: addonRunner,
    label: (column) => columnLabel(column),
    join: (inner, table) => {
      const second = secondResult(inner, first.event, true)
      return second.table ? joinTables(table, second.table, inner) : second
    }
  })
  if (nested.some(result => result.pending)) return { pending: true }
  const failed = nested.findIndex(result => result.error)
  if (failed > -1) {
    if (nested[failed].error.code === 'join_nested') return { error: nested[failed].error }
    return { error: { code: 'join_analysis_failed', params: { name: other.name, step: failed + 1 } } }
  }
  const table = lastTable(nested)
  return table ? { table } : empty
}

const demoWords = () => ({
  demoGroups: ['a', 'b', 'c'].map(key => t(`builder.practice.demo_groups.${key}`)),
  conditions: ['rest', 'task', 'recovery'].map(key => t(`builder.practice.conditions.${key}`)),
  sexes: [t('builder.practice.sexes.w'), t('builder.practice.sexes.m')], yesNo: [t('builder.practice.yes'), t('builder.practice.no')]
})
const practice = (name) => practiceTable(name, {
  groups: [t('builder.practice.groups.a'), t('builder.practice.groups.b')],
  eyes: [t('builder.practice.eyes.open'), t('builder.practice.eyes.closed')], rest: t('builder.practice.rest'),
  songs: ['A', 'B', 'C', 'D', 'E'].map(letter => t('builder.practice.song', { letter })),
  ...demoWords()
})

const secondResult = (step, fallbackEvent = source.value.event, nested = false) => {
  if (step.kind === 'practice') return { table: practice(step.practice || 'pulse') }
  if (step.kind === 'analysis') return nested ? { error: { code: 'join_nested', params: {} } } : otherAnalysis(step)
  const event = joinEvent(step, fallbackEvent)
  if (!event) return { error: { code: 'join_choose_study', params: {} } }
  return serverTable(joinSpec(step, event))
}
const secondOf = (step) => secondResult(step).table || null
const joinRunner = (step, table) => {
  const second = secondResult(step)
  return second.table ? joinTables(table, second.table, step) : second
}
const pageGroupsOf = (eventId) => {
  const ids = events.value.find(e => String(e.id) === String(eventId))?.page_groups || []
  return pageGroups.value.filter(p => ids.includes(p.id))
}
const tableAbove = (index) => {
  for (let i = index - 1; i >= 0; i--) if (results.value[i]?.table) return results.value[i].table
  return null
}
const joinPairs = (step, index) => {
  const second = secondOf(step)
  const above = tableAbove(index)
  const chosen = (step.on || []).filter(pair => pair && (pair.left || pair.right))
  const pairs = chosen.length ? chosen : (above && second ? defaultJoinKeys(above, second) : [])
  return [...pairs, ...(pairs.length < MAX_JOIN_KEYS ? [{ left: '', right: '' }] : [])].slice(0, MAX_JOIN_KEYS)
}
const setPair = (step, index, slot, side, value) => {
  const pairs = joinPairs(step, index).map(pair => ({ ...pair }))
  pairs[slot] = { ...pairs[slot], [side]: value }
  step.on = pairs.filter(pair => pair.left || pair.right)
}
const joinOptions = (step, index) => {
  const second = secondOf(step)
  const above = tableAbove(index)
  if (!second || !above) return []
  const on = joinPairs(step, index).filter(pair => pair.left && pair.right)
  return joinOffered(above, second, on).map(column => ({ id: column.key, name: columnLabel(column) }))
}
const sourceChart = computed(() => (source.value.kind === 'addon' && source.value.data && source.value.chart ? readAddonChart(source.value.chart).chart || null : null))
const addonChartOf = (index) => (index === 0 ? sourceChart.value : results.value[index]?.addonChart || null)
const boxLabel = (index, step) => `${t(`builder.chart.kinds.${step.kind === 'means' ? 'means' : 'box'}`)}: ${columnTitle(index, step.y)} / ${columnTitle(index, step.x)}`
const chartLabel = (index, step) => (step.kind === 'hist' ? `${t('builder.chart.kinds.hist')}: ${columnTitle(index, step.y)}`
  : `${t('builder.blocks.chart.title')}: ${columnTitle(index, step.y)} / ${columnTitle(index, step.x)}`)
const meansTableOf = (index, step) => meansTable(results.value[index].chart, { x: columnTitle(index, step.x), series: columnTitle(index, step.series) })
const scatterTableOf = (index, step) => scatterTable(results.value[index].chart, { series: columnTitle(index, step.series), all: t('builder.chart.all') })

const groupsOfTest = (index, step) => {
  const table = tableAbove(index)
  return table && step.value && step.group && table.columns.some(column => column.key === step.group) ? testGroups(table, step) : []
}
const testNames = (index) => {
  const test = results.value[index].test
  return GROUP_TESTS.includes(test.kind) ? test.names : (test.keys || []).map((key, i) => columnTitle(index, key) || test.names[i])
}
const testTablesOf = (index, step) => {
  const test = results.value[index].test
  const names = testNames(index)
  const side = GROUP_TESTS.includes(test.kind) ? columnTitle(index, step.group)
    : test.kind === 'chi2' ? t('builder.test.cross', { rows: names[0], columns: names[1] }) : test.kind === 'cronbach' ? t('builder.test.item') : t('builder.test.column')
  return testTables({ ...test, names }, { side })
}
const digits = (value, places = 2) => formatCell(value, 'number', { digits: places })
const testSentence = (index, step) => {
  const test = results.value[index].test
  const [a, b] = testNames(index)
  return t(`builder.test.sentence.${test.kind}`, { a, b, value: columnTitle(index, step.value), ma: digits(test.mean1), mb: digits(test.mean2),
    mda: digits(test.median1), mdb: digits(test.median2), na: test.n1, nb: test.n2, n: test.n ?? test.n1, diff: digits(test.difference),
    low: digits(test.low), high: digits(test.high), t: digits(test.t), df: digits(test.df),
    p: test.p < 0.001 ? 'p < 0.001' : `p = ${formatCell(test.p, 'number', { format: 'p' })}`, d: digits(test.d), mu: digits(test.mu), u: digits(test.u, 1),
    w: digits(test.w, 1), used: test.used, rb: digits(test.rb), f: digits(test.f), df1: test.df1, df2: test.df2, eta2: digits(test.eta2, 3),
    groups: test.sides?.length, chi2: digits(test.chi2), v: digits(test.v), alpha: digits(test.alpha), items: test.items })
}
const testFound = (test) => (test.kind === 'cronbach' ? test.alpha >= 0.7 : test.p < 0.05)
const testVerdict = (test) => {
  if (test.kind === 'cronbach') return t(`builder.test.alpha.${alphaWord(test.alpha)}`)
  const found = test.p < 0.05 ? 'yes' : 'no'
  if (test.kind === 'anova') return t(`builder.test.verdict.anova_${found}`, { size: t(`builder.test.size_eta.${effectWord('eta2', test.eta2)}`) })
  if (test.kind === 'chi2') return t(`builder.test.verdict.chi2_${found}`, { size: t(`builder.test.size_r.${effectWord('r', test.v)}`) })
  if (test.kind === 'onesample') return t(`builder.test.verdict.one_${found}`, { mu: digits(test.mu), size: t(`builder.test.size.${effectSize(test.d)}`) })
  if (['mannwhitney', 'wilcoxon'].includes(test.kind)) return t(`builder.test.verdict.${found}`, { size: t(`builder.test.size_r.${effectWord('r', test.rb)}`) })
  return t(`builder.test.verdict.${found}`, { size: t(`builder.test.size.${effectSize(test.d)}`) })
}
const warningText = (warning) => (typeof warning === 'string' ? warning
  : te(`builder.warnings.${warning.code}`) ? t(`builder.warnings.${warning.code}`, warning.params || {}) : warning.code)

const results = computed(() => runSteps(sourceTable.value, steps.value, { addon: addonRunner, join: joinRunner, label: (column) => columnLabel(column) }))
const finalTable = computed(() => lastTable(results.value))
const source = computed(() => steps.value[0] || {})

const groupOptions = computed(() => groups.value.filter(g => String(g.event) === String(source.value.event)))
const pageGroupOptions = computed(() => {
  const ids = events.value.find(e => String(e.id) === String(source.value.event))?.page_groups || []
  return pageGroups.value.filter(p => ids.includes(p.id))
})
const channelNames = computed(() => {
  const entry = available.value.find(a => String(a.type).toLowerCase() === String(source.value.stream_type || '').toLowerCase())
  return entry?.channels?.length ? entry.channels : ['1']
})

const stepTitle = (step) => (step.type === 'addon' ? (addonOf(step)?.name || t('builder.blocks.addon.title')) : t(`builder.blocks.${step.type}.title`))
const stepDesc = (step) => (step.type === 'addon' ? (addonOf(step)?.description || t('builder.blocks.addon.desc')) : t(`builder.blocks.${step.type}.desc`))
const pictures = ref({})
const keepPictures = (step, found) => {
  const next = { ...pictures.value }
  if (found?.length) next[step.id] = found
  else delete next[step.id]
  pictures.value = next
  const own = recipe.value?.mine && `analysis/recipes/${recipe.value.id}/`
  if (own) enqueue(() => api.patch(own, { pictures: next }, { timeout: 0, hideToast: true }))
}
const picturesOfStep = (index) => {
  const step = steps.value[index]
  if (index > 0) return results.value[index]?.pictures || []
  return ['recording', 'addon'].includes(step?.kind) && step.data ? pictures.value[step.id] || [] : []
}
const warningsOf = (index) => {
  if (index === 0) return ['addon', 'recording'].includes(source.value.kind) ? (source.value.warnings || []) : sourceWarnings.value
  return results.value[index]?.warnings || []
}
const settingsChanged = (step) => JSON.stringify(step.settings || {}) !== JSON.stringify(step.read_settings || {})

const readFiles = async (step, event) => {
  const chosen = [...(event.target.files || [])]
  event.target.value = ''
  await readChosen(step, chosen)
}
const isLabchart = (step) => Boolean(addonOf(step)) && addonOf(step).name === exampleName('labchart_text')
const readSample = (step) => readChosen(step, [{ name: LABCHART_SAMPLE.name, size: LABCHART_SAMPLE.text.length, text: async () => LABCHART_SAMPLE.text }])
const readChosen = async (step, chosen) => {
  const addon = addonOf(step)
  if (!chosen.length || !addon) return
  reading.value = true
  readError.value = null
  try {
    const files = await Promise.all(chosen.map(async file => ({ name: file.name, text: await file.text() })))
    const { settings } = addonSettings(addon.manifest, step.settings, null)
    const answer = await runAnalysisAddon(addon.html, { table: null, settings, files, language: locale.value })
    const read = answer.error ? { error: answer.error } : readAddonResult(answer.result, MAX_SOURCE_ROWS)
    if (read.error) {
      readError.value = read.error
      return
    }
    step.data = read.table
    step.warnings = read.warnings
    step.chart = read.chart || null
    step.files = chosen.map(file => ({ name: file.name, size: file.size }))
    step.read_settings = { ...(step.settings || {}) }
    step.read_at = new Date().toISOString()
    keepPictures(step, (read.pictures || []).map(picture => ({ label: '', ...picture })))
  } catch (error) {
    readError.value = { code: 'addon_failed', params: { message: String(error?.message || error) } }
  } finally {
    reading.value = false
  }
}

const exampleOf = (key) => ANALYSIS_ADDON_EXAMPLES.find(example => example.key === key) || null
const exampleName = (key) => checkAnalysisAddon(exampleOf(key)?.code || '').manifest?.name || key
const missingExample = (step) => (step.example && exampleOf(step.example) ? step.example : 'labchart_text')
const installExample = async (key) => {
  try {
    const response = await api.post('analysis/addons/', { html: exampleOf(key).code })
    addons.value = [...addons.value, response.data]
    if (['addon', 'recording'].includes(source.value.kind) && !source.value.addon) source.value.addon = String(response.data.id)
  } catch (error) {
    reportApiError(error)
  }
}
const chooseExample = () => {
  const step = source.value
  if (!['addon', 'recording'].includes(step.kind) || step.addon || !step.example) return
  const wanted = exampleName(step.example)
  const found = addons.value.find(addon => addon.name === wanted && addon.kind === (step.kind === 'recording' ? 'recording' : 'source'))
  if (found) step.addon = String(found.id)
}

const columnLabel = (column) => (column.labelKey && te(column.labelKey) ? t(column.labelKey) : column.label)
const columnsFor = (index) => {
  for (let i = index - 1; i >= 0; i--) {
    const table = results.value[i]?.table
    if (table) {
      const own = (column) => Boolean(column.form) || !column.labelKey
      return [...table.columns.filter(own), ...table.columns.filter(column => !own(column))]
    }
  }
  return []
}
const numberColumns = (index) => columnsFor(index).filter(column => column.type === 'number')
const columnOptions = (index, numbersOnly = false) =>
  (numbersOnly ? numberColumns(index) : columnsFor(index)).map(column => ({ id: column.key, name: columnLabel(column) }))
const columnTitle = (index, key) => {
  const column = results.value[index]?.table?.columns.find(c => c.key === key)
  return column ? columnLabel(column) : ''
}
const valuesOf = (index, key) => {
  if (!key) return []
  const table = results.value[index - 1]?.table
  if (!table) return []
  const seen = new Set()
  for (const row of table.rows) {
    if (!isEmpty(row[key])) seen.add(String(row[key]))
    if (seen.size >= 30) break
  }
  return [...seen]
}

const errorText = (error) => {
  const params = { ...(error.params || {}) }
  if (params.key) {
    const known = [`builder.stats.${params.key}`, `builder.columns.${params.key}`].find(key => te(key))
    params.key = known ? t(known) : params.key
  }
  return te(`builder.errors.${error.code}`) ? t(`builder.errors.${error.code}`, params) : error.code
}

const setColumn = (step, slot, value) => {
  const columns = [...(step.columns || [])]
  columns[slot] = value
  step.columns = columns.slice(0, slot === 0 ? Math.max(1, columns.length) : 2)
}
const setValue = (step, value) => {
  step.count = value === '__count'
  step.value = value === '__count' ? '' : value
  if (step.count || !step.value || step.with === step.value) step.with = ''
}
const listColumns = (index) => {
  const table = tableAbove(index)
  if (!table) return []
  const holdsList = (column) => {
    if (column.type !== 'text') return false
    const first = table.rows.find(row => !isEmpty(row[column.key]))?.[column.key]
    return Array.isArray(first) || (typeof first === 'string' && first.trim().startsWith('['))
  }
  const found = columnsFor(index).filter(holdsList)
  return found.length ? found : columnsFor(index).filter(column => column.type === 'text')
}
const keptColumns = (index, step) => columnsFor(index).filter(column => (step.keep || []).includes(column.key))
const setRename = (step, key, value) => {
  const names = { ...(step.rename || {}) }
  if (String(value).trim()) names[key] = value
  else delete names[key]
  step.rename = names
}

const addStep = (type, extra = {}) => {
  if (steps.value.length >= MAX_STEPS) return
  steps.value.push({ ...newStep(type), ...extra })
  palette.value = false
  const index = steps.value.length - 1
  nextTick(() => document.querySelector(`[data-testid="builder-step-${index}"]`)?.scrollIntoView?.({ block: 'center', behavior: 'smooth' }))
}
const move = (index, by) => {
  const target = index + by
  if (target < 1 || target >= steps.value.length) return
  const copy = [...steps.value]
  ;[copy[index], copy[target]] = [copy[target], copy[index]]
  steps.value = copy
}
const removeStep = (index) => {
  if (index > 0) steps.value.splice(index, 1)
}

const sourceKey = computed(() => {
  const s = source.value
  if (s.kind === 'addon') return JSON.stringify(['addon', s.addon, s.read_at])
  if (s.kind === 'recording') return JSON.stringify(['recording', s.read_at, s.table])
  if (s.kind === 'practice') return JSON.stringify(['practice', s.practice, locale.value])
  return JSON.stringify([s.kind, s.event, s.group, s.page_group, s.kind === 'answers' ? '' : s.stream_type,
    s.kind === 'answers' ? 0 : s.channel, s.kind === 'eeg' ? s.band : '', s.kind === 'eeg' ? s.relative : '',
    ...(s.kind === 'answers' ? [] : [s.condition_question || '', s.exclude || '', s.exclude ? s.exclude_buffer : ''])])
})

const excludedHint = (data) => {
  const out = data?.excluded
  if (!out) return []
  return [out.seconds > 0 ? t('builder.source.excluded', { seconds: formatCell(out.seconds, 'number', { digits: 1 }), text: out.text, buffer: out.buffer_s })
    : t('builder.source.excluded_none', { text: out.text })]
}

const loadSource = async () => {
  const step = source.value
  if (step.kind === 'addon') {
    const read = step.data ? readAddonResult(step.data, MAX_SOURCE_ROWS) : null
    sourceTable.value = read?.table || null
    sourceState.value = read?.table ? 'ready' : 'idle'
    return
  }
  if (step.kind === 'recording') {
    sourceTable.value = storedTable(step)
    sourceState.value = sourceTable.value ? 'ready' : 'idle'
    return
  }
  if (step.kind === 'practice') {
    sourceTable.value = practice(step.practice)
    sourceWarnings.value = [t('builder.practice.warning')]
    sourceState.value = 'ready'
    return
  }
  if (!step.event) {
    sourceTable.value = null
    sourceState.value = 'idle'
    return
  }
  sourceState.value = 'loading'
  const key = sourceKey.value
  try {
    const response = await api.get(sourceUrl(step), { params: sourceParams(step), timeout: 0 })
    if (key !== sourceKey.value) return
    const data = response.data
    sourceTable.value = step.kind === 'answers' ? answersTable(data) : biosignalTable(data)
    available.value = data.available || available.value
    if (step.kind !== 'answers') stimulusQuestions.value = data.stimulus_questions || []
    sourceWarnings.value = [...(data.warnings || []), ...excludedHint(data)]
    sourceState.value = 'ready'
  } catch (error) {
    if (key !== sourceKey.value) return
    sourceTable.value = null
    sourceError.value = t('builder.errors.source_failed', { message: apiErrorMessage(error, t('common.error')) })
    sourceState.value = 'error'
  }
}
watch(sourceKey, () => {
  clearTimeout(sourceTimer)
  sourceTimer = setTimeout(loadSource, 250)
})

const payload = () => ({
  name: name.value.trim() || t('builder.name_default'),
  description: description.value,
  event: source.value.event ? Number(source.value.event) : null,
  steps: steps.value
})

const send = async () => {
  if (!recipe.value?.mine) return
  const body = payload()
  const text = JSON.stringify(body)
  if (text === snapshot) {
    saveState.value = 'saved'
    return
  }
  saveState.value = 'saving'
  try {
    await api.patch(`analysis/recipes/${recipe.value.id}/`, body, { hideToast: true })
    snapshot = text
    saveState.value = JSON.stringify(payload()) === snapshot ? 'saved' : 'unsaved'
  } catch (error) {
    saveState.value = 'failed'
    throw error
  }
}
const save = () => {
  clearTimeout(saveTimer)
  return enqueue(send)
}
const isOpen = () => ['unsaved', 'failed'].includes(saveState.value)
useUnsaved(() => saveState.value === 'failed', { save })
watch([name, description, steps], () => {
  if (!recipe.value) return
  if (!recipe.value.mine) {
    saveState.value = 'readonly'
    return
  }
  saveState.value = JSON.stringify(payload()) === snapshot ? 'saved' : 'unsaved'
  clearTimeout(saveTimer)
  saveTimer = setTimeout(save, 700)
}, { deep: true })

const saveCopy = async () => {
  try {
    const response = await api.post('analysis/recipes/', { ...payload(), pictures: pictures.value, name: t('builder.copy_name', { name: name.value }).slice(0, 200) })
    showToast(t('builder.copied'), 'success')
    router.push(`/sessions/analysis/builder/${response.data.id}`)
  } catch (error) {
    reportApiError(error)
  }
}

const MAX_REPORT_PICTURES = 40
const reporting = ref(false)
const dataUrl = (blob) => new Promise((resolve, reject) => {
  const reader = new FileReader()
  reader.onload = () => resolve(reader.result)
  reader.onerror = () => reject(reader.error)
  reader.readAsDataURL(blob)
})
const picturesOf = async (index, alt) => {
  const blobs = await picturesIn(document.querySelector(`[data-testid="builder-step-${index}"]`))
  return Promise.all(blobs.map(async blob => ({ src: await dataUrl(blob), alt })))
}
const reportSay = (index) => ({
  t,
  column: (key) => {
    const column = [...columnsFor(index), ...(results.value[index]?.table?.columns || [])].find(c => c.key === key)
    return column ? columnLabel(column) : ''
  },
  above: (key) => {
    const column = columnsFor(index).find(c => c.key === key)
    return column ? columnLabel(column) : ''
  },
  second: (step, key) => {
    const column = secondOf(step)?.columns.find(c => c.key === key)
    return column ? columnLabel(column) : ''
  },
  sourceEvent: source.value.event,
  study: (id) => events.value.find(e => String(e.id) === String(id))?.name || '',
  group: (id) => groups.value.find(g => String(g.id) === String(id))?.name || '',
  phase: (id) => pageGroups.value.find(p => String(p.id) === String(id))?.name || '',
  addon: (id) => addonById.value.get(String(id || ''))?.name || '',
  analysis: otherName,
  band: (key) => {
    const band = lab.bands.value.find(entry => entry.key === key)
    return band ? lab.labelWithRange(band) : ''
  }
})
const downloadReport = async () => {
  if (!finalTable.value || reporting.value) return
  reporting.value = true
  try {
    const texts = { more: (n) => t('builder.more_rows', { n }), empty: t('builder.no_rows') }
    const sized = (table) => t('builder.size', { rows: table.rows.length, columns: table.columns.length })
    const blocks = []
    for (const [index, step] of steps.value.entries()) {
      const result = results.value[index] || {}
      const block = { number: index + 1, title: stepTitle(step), settings: stepSettings(step, reportSay(index)), sentences: [], images: [], tables: [],
        hints: warningsOf(index).slice(0, 5).map(warningText) }
      if (result.error) block.error = errorText(result.error)
      else if (!result.table) block.skipped = true
      else {
        const stats = (table) => ({ html: reportTable(table, { labelOf: columnLabel, texts }) })
        if (result.test) {
          block.sentences.push(testSentence(index, step), testVerdict(result.test))
          const numbers = testTablesOf(index, step)
          block.tables.push(stats(numbers.sides), stats(numbers.result))
        } else if (picturesOfStep(index).length) {
          block.images = picturesOfStep(index).filter(picture => picture.src).slice(0, MAX_REPORT_PICTURES)
            .map(picture => ({ src: picture.src, alt: [picture.label, picture.name].filter(Boolean).join(': ') }))
          if (!block.images.length) block.images = await picturesOf(index, stepTitle(step))
        } else if (result.chart || addonChartOf(index)) {
          block.images = await picturesOf(index, result.chart ? (['box', 'means'].includes(result.chart.kind) ? boxLabel(index, step) : chartLabel(index, step)) : stepTitle(step))
          if (result.chart?.kind === 'box') {
            block.tables.push(stats(boxTable(result.chart, { x: columnTitle(index, step.x), series: columnTitle(index, step.series) })))
          } else if (result.chart?.kind === 'means') block.tables.push(stats(meansTableOf(index, step)))
          else if (result.chart?.kind === 'scatter') block.tables.push(stats(scatterTableOf(index, step)))
        }
        if (!result.test && !result.chart) block.tables.push({ caption: sized(result.table), html: reportTable(result.table, { labelOf: columnLabel, texts }) })
      }
      blocks.push(block)
    }
    const title = name.value.trim() || t('builder.name_default')
    const html = buildReportHtml({
      title,
      description: description.value,
      language: locale.value,
      meta: t('builder.report.meta', { date: new Date().toLocaleString(locale.value, { dateStyle: 'long', timeStyle: 'short' }), blocks: steps.value.length }, steps.value.length),
      intro: t('builder.report.intro'),
      steps: blocks,
      result: { title: t('builder.report.result'), caption: sized(finalTable.value),
        html: reportTable(finalTable.value, { labelOf: columnLabel, limit: REPORT_RESULT_ROWS, texts }) },
      footer: t('builder.report.footer', { version: auth.version.value || '-' }),
      texts: { skipped: t('builder.skipped') }
    })
    downloadText(html, imageFileName(title, 'html'), 'text/html')
  } finally {
    reporting.value = false
  }
}

const downloadCsv = () => {
  if (!finalTable.value) return
  const stem = (name.value || t('builder.csv_name')).replace(/[^\p{L}\p{N}_-]+/gu, '_').slice(0, 60) || 'analysis'
  downloadText(tableToCsv(finalTable.value, columnLabel), `${stem}.csv`, 'text/csv')
}

const load = async (id) => {
  loading.value = true
  recipe.value = null
  lab.loadBands()
  try {
    const [recipeRes, evRes, grpRes, pgRes, addonRes] = await Promise.all([
      api.get(`analysis/recipes/${id}/`), api.get('events/'), api.get('event-management/groups/'), api.get('page-groups/'),
      api.get('analysis/addons/')
    ])
    addons.value = Array.isArray(addonRes.data) ? addonRes.data : (addonRes.data?.results || [])
    events.value = [...evRes.data].sort((a, b) => Number(Boolean(a.is_practice)) - Number(Boolean(b.is_practice)))
    groups.value = grpRes.data
    pageGroups.value = pgRes.data
    const loaded = recipeRes.data
    let loadedSteps = withIds(loaded.steps).map(step => ({ ...newStep(step.type), ...step }))
    if (!loadedSteps.length || loadedSteps[0].type !== 'source') loadedSteps = [newStep('source'), ...loadedSteps.filter(s => s.type !== 'source')]
    if (loaded.event && !loadedSteps[0].event) loadedSteps[0].event = String(loaded.event)
    recipe.value = loaded
    pictures.value = loaded.pictures || {}
    name.value = loaded.name
    description.value = loaded.description || ''
    steps.value = loadedSteps
    chooseExample()
    if (loadedSteps.some(step => step.type === 'join' && step.kind === 'analysis')) loadOthers()
    snapshot = JSON.stringify(payload())
    saveState.value = loaded.mine ? 'saved' : 'readonly'
    loadSource()
  } catch (error) {
    if (error?.response?.status !== 404) reportApiError(error)
  } finally {
    loading.value = false
  }
}

watch(() => steps.value.some(step => step.type === 'join' && step.kind === 'analysis'), (wanted) => { if (wanted) loadOthers() })
watch(() => route.params.id, (id) => { if (id) load(id) })
onMounted(() => load(route.params.id))
onBeforeRouteLeave(async () => { if (isOpen()) await save() })
onBeforeUnmount(() => {
  clearTimeout(sourceTimer)
  if (saveState.value === 'unsaved') save()
})
</script>

<style scoped>
.builder-head { display: flex; flex-direction: column; gap: var(--space-1); flex: 1 1 20rem; min-width: 0; }
.back-link { font-size: var(--fs-sm); }
.builder-name { font-size: var(--fs-xl); font-weight: var(--fw-semibold); max-width: 36rem; }
.header-actions { display: flex; gap: var(--space-2); align-items: center; flex-wrap: wrap; }
.save-state { font-size: var(--fs-sm); color: var(--text-muted); }
.save-state.state-failed { color: var(--danger-text); }
.save-state.state-saved { color: var(--success-text); }
.info-box { display: flex; gap: var(--space-3); align-items: center; flex-wrap: wrap; padding: var(--space-3); border: 1px solid var(--accent-border);
  background: var(--accent-subtle); border-radius: var(--radius); margin-bottom: var(--space-3); }
.builder-notes { margin-bottom: var(--space-3); }
.builder-notes summary { cursor: pointer; color: var(--text-muted); }
.builder-notes textarea { margin-top: var(--space-2); }
.builder-steps { list-style: none; padding: 0; margin: 0; display: grid; grid-template-columns: minmax(0, 1fr); gap: var(--space-3); }
.builder-step { position: relative; min-width: 0; }
.builder-step + .builder-step::before {
  content: ''; position: absolute; top: calc(-1 * var(--space-3) - 0.25rem); left: 1.5rem; width: 0.85rem; height: 0.85rem;
  background-color: var(--text-faint);
  -webkit-mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 4v16'/%3E%3Cpath d='M6 14l6 6 6-6'/%3E%3C/svg%3E") no-repeat center / contain;
  mask: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 4v16'/%3E%3Cpath d='M6 14l6 6 6-6'/%3E%3C/svg%3E") no-repeat center / contain;
}
.builder-step.has-error { border-color: var(--danger-border); }
.step-head { display: flex; gap: var(--space-3); align-items: flex-start; }
.step-number { flex: none; width: 1.75rem; height: 1.75rem; border-radius: var(--radius-full); background: var(--accent); color: var(--on-accent);
  display: inline-flex; align-items: center; justify-content: center; font-weight: var(--fw-semibold); font-size: var(--fs-sm); }
.step-icon { display: inline-flex; align-items: center; height: 1.75rem; color: var(--accent-text); }
.step-title-box { flex: 1; min-width: 0; }
.step-title { font-size: var(--fs-md); margin: 0; }
.step-desc { margin: var(--space-1) 0 0; color: var(--text-muted); font-size: var(--fs-sm); }
.step-tools { display: flex; gap: var(--space-1); }
.btn-icon { border: 1px solid var(--border); background: var(--surface); border-radius: var(--radius-sm); min-width: 2rem; min-height: 2rem; cursor: pointer; color: var(--text); }
.btn-icon:disabled { opacity: 0.4; cursor: default; }
.btn-icon.danger:hover { color: var(--danger-text); border-color: var(--danger-border); }
.step-body { margin-top: var(--space-3); }
.form-columns { display: flex; flex-wrap: wrap; gap: var(--space-3); align-items: flex-end; }
.form-columns .form-group { flex: 1 1 10rem; margin: 0; }
.form-columns .flex-2 { flex: 2 1 14rem; }
.full-width { flex-basis: 100%; }
.checkbox-line { display: flex; gap: var(--space-2); align-items: center; }
.field-label { margin: var(--space-3) 0 var(--space-1); font-weight: var(--fw-medium); }
.step-result { margin-top: var(--space-3); border-top: 1px dashed var(--border); padding-top: var(--space-2); }
.error-text { color: var(--danger-text); }
.chart-table summary { cursor: pointer; color: var(--text-muted); margin-top: var(--space-2); }
.warnings { margin: var(--space-2) 0 0; padding-left: var(--space-4); }
.builder-add { margin-top: var(--space-4); }
.palette { display: flex; flex-direction: column; gap: var(--space-3); }
.palette-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: var(--space-2); }
.palette-item { display: flex; flex-direction: column; gap: var(--space-1); text-align: left; padding: var(--space-3); border: 1px solid var(--border);
  border-radius: var(--radius); background: var(--surface); cursor: pointer; color: var(--text); }
.palette-item:hover, .palette-item:focus-visible { border-color: var(--accent); background: var(--accent-subtle); }
.palette-icon { display: inline-flex; color: var(--accent-text); }
.palette-title { font-weight: var(--fw-semibold); }
.palette-desc { font-size: var(--fs-sm); color: var(--text-muted); }
.palette-item.is-addon { border-style: dashed; }
.file-line { display: flex; gap: var(--space-3); align-items: center; flex-wrap: wrap; margin-top: var(--space-3); }
.join-pair { align-items: flex-end; }
.join-equals { align-self: center; font-weight: 600; color: var(--text-muted); padding-top: var(--space-4); }
.join-take { margin: var(--space-2) 0; }
.join-take summary { cursor: pointer; color: var(--text-muted); margin-bottom: var(--space-2); }
.min-valid { max-width: 26rem; margin-top: var(--space-3); }
.form-columns .form-group.full-width { flex: 1 1 100%; }
.rename { margin-top: var(--space-2); }
.rename summary { cursor: pointer; color: var(--text-muted); margin-bottom: var(--space-2); }
.rename-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr)); gap: var(--space-2) var(--space-3); }
.rename-grid .form-group { margin: 0; }
.addon-table { max-width: 24rem; margin: var(--space-3) 0 0; }
.addon-chart-title { margin: var(--space-3) 0 0; font-weight: 600; }
.test-sentence { margin: var(--space-2) 0 var(--space-1); font-weight: var(--fw-medium); }
.test-verdict { margin: 0 0 var(--space-2); padding: var(--space-2) var(--space-3); border-left: 3px solid var(--border); background: var(--surface-2);
  border-radius: var(--radius); }
.test-verdict.is-found { border-left-color: var(--accent); }
.file-button { cursor: pointer; display: inline-flex; align-items: center; gap: var(--space-1); }
.file-button.disabled { opacity: 0.6; pointer-events: none; }
.file-button:focus-within { box-shadow: var(--focus-ring); }
.warning-text { color: var(--warning-text); }
</style>
<style>
.builder-palette-dialog { width: min(900px, calc(100vw - 32px)); max-width: none; }
</style>
