<template>
  <v-card class="mt-4">
    <v-card-title class="subtitle-1 font-weight-bold d-flex align-center py-2">
      Live Result Preview
      <v-spacer />
      <!-- Settings / Export Gear Button -->
      <v-menu offset-y>
        <template #activator="{ on, attrs }">
          <v-btn icon small v-bind="attrs" title="Export / Download Format" v-on="on">
            <v-icon small>{{ mdiCog }}</v-icon>
          </v-btn>
        </template>
        <v-list dense>
          <v-subheader class="text-caption font-weight-bold">Export Format</v-subheader>
          <v-list-item @click="exportFormat('JSONL')">
            <v-list-item-icon class="mr-2">
              <v-icon small>{{ mdiDownload }}</v-icon>
            </v-list-item-icon>
            <v-list-item-title>JSONL (.jsonl)</v-list-item-title>
          </v-list-item>
          <v-list-item @click="exportFormat('JSON')">
            <v-list-item-icon class="mr-2">
              <v-icon small>{{ mdiDownload }}</v-icon>
            </v-list-item-icon>
            <v-list-item-title>JSON (.json)</v-list-item-title>
          </v-list-item>
          <v-list-item @click="exportFormat('CSV')">
            <v-list-item-icon class="mr-2">
              <v-icon small>{{ mdiDownload }}</v-icon>
            </v-list-item-icon>
            <v-list-item-title>CSV (.csv)</v-list-item-title>
          </v-list-item>
        </v-list>
      </v-menu>

      <!-- Expand / Collapse -->
      <v-btn icon small @click="expanded = !expanded">
        <v-icon small>{{ expanded ? mdiChevronUp : mdiChevronDown }}</v-icon>
      </v-btn>
    </v-card-title>

    <v-expand-transition>
      <div v-show="expanded">
        <v-divider />
        <!-- Mode Switch: Table vs JSONL -->
        <div class="d-flex px-3 pt-2 align-center">
          <v-btn-toggle v-model="viewMode" mandatory dense active-class="primary--text">
            <v-btn small value="table">
              <v-icon x-small left>{{ mdiTable }}</v-icon> Table
            </v-btn>
            <v-btn small value="code">
              <v-icon x-small left>{{ mdiCodeJson }}</v-icon> JSONL
            </v-btn>
          </v-btn-toggle>

          <v-spacer />

          <v-btn icon small title="Copy JSONL" @click="copyJsonl">
            <v-icon x-small>{{ mdiContentCopy }}</v-icon>
          </v-btn>
        </div>

        <v-card-text class="pa-2">
          <!-- Table View -->
          <div v-if="viewMode === 'table'">
            <v-simple-table v-if="parsedSpans.length > 0" dense class="preview-table">
              <template #default>
                <thead>
                  <tr>
                    <th class="text-left">Start</th>
                    <th class="text-left">End</th>
                    <th class="text-left">Label</th>
                    <th class="text-left">Text</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(item, idx) in paginatedSpans" :key="idx">
                    <td>{{ item.start }}</td>
                    <td>{{ item.end }}</td>
                    <td>
                      <v-chip
                        x-small
                        :color="item.color || 'primary'"
                        :text-color="$contrastColor(item.color || '#1976D2')"
                      >
                        {{ item.labelName }}
                      </v-chip>
                    </td>
                    <td class="text-truncate" style="max-width: 120px;" :title="item.subText">
                      {{ item.subText }}
                    </td>
                  </tr>
                </tbody>
              </template>
            </v-simple-table>

            <!-- Pagination Controls -->
            <div v-if="totalPages > 1" class="d-flex justify-center align-center pt-2">
              <v-btn icon x-small :disabled="page === 1" @click="page--">
                <v-icon x-small>{{ mdiChevronLeft }}</v-icon>
              </v-btn>
              <span class="text-caption mx-2">{{ page }} / {{ totalPages }}</span>
              <v-btn icon x-small :disabled="page === totalPages" @click="page++">
                <v-icon x-small>{{ mdiChevronRight }}</v-icon>
              </v-btn>
            </div>

            <div v-else-if="parsedSpans.length === 0" class="text-caption text-center py-4 grey--text">
              No annotations added yet.
            </div>
          </div>

          <!-- JSONL Code View -->
          <div v-else>
            <pre class="json-code pa-2">{{ jsonlOutput }}</pre>
          </div>
        </v-card-text>
      </div>
    </v-expand-transition>

    <v-snackbar v-model="snackbar" timeout="2000" top right color="success">
      Copied JSONL to clipboard!
    </v-snackbar>
  </v-card>
</template>

<script lang="ts">
import Vue from 'vue'
import {
  mdiCog,
  mdiDownload,
  mdiChevronUp,
  mdiChevronDown,
  mdiTable,
  mdiCodeJson,
  mdiContentCopy,
  mdiChevronLeft,
  mdiChevronRight
} from '@mdi/js'

export default Vue.extend({
  props: {
    text: {
      type: String,
      default: ''
    },
    annotations: {
      type: Array,
      default: () => []
    },
    labelTypes: {
      type: Array,
      default: () => []
    }
  },

  data() {
    return {
      expanded: true,
      viewMode: 'table',
      snackbar: false,
      page: 1,
      itemsPerPage: 10,
      mdiCog,
      mdiDownload,
      mdiChevronUp,
      mdiChevronDown,
      mdiTable,
      mdiCodeJson,
      mdiContentCopy,
      mdiChevronLeft,
      mdiChevronRight
    }
  },

  watch: {
    'annotations.length'() {
      this.page = 1
    }
  },

  computed: {
    parsedSpans(): Array<{ id: number; start: number; end: number; labelName: string; color: string; subText: string }> {
      if (!Array.isArray(this.annotations)) return []
      
      const mapped = this.annotations.map((ann: any) => {
        const id = ann.id ?? 0
        const start = ann.startOffset ?? ann.start_offset ?? ann.start ?? 0
        const end = ann.endOffset ?? ann.end_offset ?? ann.end ?? 0
        const labelObj = this.labelTypes.find((l: any) => l.id === ann.label) as any
        const labelName = labelObj ? labelObj.text : (ann.label_name || ann.label || 'LABEL')
        const color = labelObj ? labelObj.backgroundColor : '#1976D2'
        const subText = this.text ? this.text.slice(start, end) : ''

        return { id, start, end, labelName, color, subText }
      })

      // Sort by id descending so the newest/last-updated is first
      return mapped.sort((a, b) => b.id - a.id)
    },

    paginatedSpans(): Array<any> {
      const startIdx = (this.page - 1) * this.itemsPerPage
      const endIdx = startIdx + this.itemsPerPage
      return this.parsedSpans.slice(startIdx, endIdx)
    },

    totalPages(): number {
      return Math.ceil(this.parsedSpans.length / this.itemsPerPage)
    },

    jsonlOutput(): string {
      // Export functions should output spans in ascending/reading order
      const readingOrderSpans = [...this.parsedSpans].sort((a, b) => a.start - b.start)
      const labelsFormatted = readingOrderSpans.map((s) => [s.start, s.end, s.labelName, s.subText])
      const payload = {
        text: this.text || '',
        label: labelsFormatted
      }
      return JSON.stringify(payload)
    }
  },

  methods: {
    copyJsonl() {
      if (navigator.clipboard) {
        navigator.clipboard.writeText(this.jsonlOutput)
        this.snackbar = true
      }
    },

    exportFormat(format: string) {
      let content = ''
      let extension = 'jsonl'

      if (format === 'JSONL') {
        content = this.jsonlOutput
        extension = 'jsonl'
      } else if (format === 'JSON') {
        content = JSON.stringify([JSON.parse(this.jsonlOutput)], null, 2)
        extension = 'json'
      } else if (format === 'CSV') {
        const readingOrderSpans = [...this.parsedSpans].sort((a, b) => a.start - b.start)
        const labelsStr = readingOrderSpans.map((s) => `${s.labelName}`).join('#')
        content = `text,label\n"${(this.text || '').replace(/"/g, '""')}","${labelsStr}"`
        extension = 'csv'
      }

      const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
      const link = document.createElement('a')
      link.href = URL.createObjectURL(blob)
      link.download = `annotation_result.${extension}`
      link.click()
      URL.revokeObjectURL(link.href)
    }
  }
})
</script>

<style scoped>
.json-code {
  background-color: #1e1e1e;
  color: #d4d4d4;
  font-family: 'Fira Code', 'Courier New', Courier, monospace;
  font-size: 11px;
  line-height: 1.4;
  white-space: pre-wrap;
  word-break: break-all;
  border-radius: 4px;
  max-height: 200px;
  overflow-y: auto;
}

.preview-table {
  font-size: 12px;
}
</style>
