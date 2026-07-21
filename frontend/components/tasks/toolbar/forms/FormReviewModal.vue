<template>
  <v-card class="d-flex flex-column" height="100%">
    <v-toolbar dark color="primary" dense flat shrink-on-mobile="false">
      <v-toolbar-title class="text-h6">
        Review Export Output (Current Item)
      </v-toolbar-title>

      <v-spacer />

      <!-- Top Dropdown Option to Select File Types -->
      <div style="width: 220px;" class="mt-4 mr-4">
        <v-select
          v-model="selectedFormat"
          :items="availableFormats"
          label="Format"
          solo
          light
          dense
          hide-details
          @change="fetchPreview"
        />
      </div>

      <!-- Copy to Clipboard Button -->
      <v-btn icon title="Copy Content" class="mr-2" @click="copyToClipboard">
        <v-icon>{{ mdiContentCopy }}</v-icon>
      </v-btn>

      <!-- Download File Button -->
      <v-btn icon title="Download File" class="mr-2" @click="downloadFile">
        <v-icon>{{ mdiDownload }}</v-icon>
      </v-btn>

      <!-- Close Button -->
      <v-btn icon @click="$emit('click:close')">
        <v-icon>{{ mdiClose }}</v-icon>
      </v-btn>
    </v-toolbar>

    <v-card-text class="flex-grow-1 overflow-y-auto pa-4" style="background-color: #1e1e1e;">
      <v-progress-linear v-if="loading" indeterminate color="primary" class="mb-4" />

      <div v-if="snackbar" class="mb-2 text-caption text-right green--text">
        Copied to clipboard!
      </div>

      <pre
        v-if="!loading"
        class="code-preview pa-4"
      ><code>{{ previewContent || 'No output formatted.' }}</code></pre>
    </v-card-text>
  </v-card>
</template>

<script lang="ts">
import Vue from 'vue'
import { mdiClose, mdiContentCopy, mdiDownload } from '@mdi/js'

export default Vue.extend({
  props: {
    projectId: {
      type: [Number, String],
      required: true
    },
    exampleId: {
      type: [Number, String],
      required: true
    }
  },

  data() {
    return {
      mdiClose,
      mdiContentCopy,
      mdiDownload,
      selectedFormat: 'JSONL',
      availableFormats: ['JSONL', 'JSON', 'CSV', 'fastText', 'CoNLL'],
      previewContent: '',
      loading: false,
      snackbar: false
    }
  },

  watch: {
    exampleId() {
      this.fetchPreview()
    }
  },

  mounted() {
    this.fetchPreview()
  },

  methods: {
    async fetchPreview() {
      this.loading = true
      try {
        const response = await this.$axios.$get(
          `/projects/${this.projectId}/examples/${this.exampleId}/export-preview`,
          {
            params: { format: this.selectedFormat }
          }
        )
        this.previewContent = response.content
      } catch (error) {
        this.previewContent = '// Error generating export preview.'
      } finally {
        this.loading = false
      }
    },

    copyToClipboard() {
      if (navigator.clipboard && this.previewContent) {
        navigator.clipboard.writeText(this.previewContent)
        this.snackbar = true
        setTimeout(() => {
          this.snackbar = false
        }, 2000)
      }
    },

    downloadFile() {
      const url = `/api/projects/${this.projectId}/examples/${this.exampleId}/export-download?format=${this.selectedFormat}`
      window.open(url, '_blank')
    }
  }
})
</script>

<style scoped>
.code-preview {
  color: #d4d4d4;
  font-family: 'Fira Code', 'Courier New', Courier, monospace;
  font-size: 14px;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-all;
}
</style>
