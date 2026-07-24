<template>
  <v-card>
    <v-card-title class="text-h6">
      Export Current Item
    </v-card-title>
    <v-card-text>
      <v-select
        v-model="selectedFormat"
        :items="availableFormats"
        label="Select File Format"
        outlined
        dense
      />
    </v-card-text>
    <v-card-actions>
      <v-spacer />
      <v-btn text @click="$emit('click:cancel')">
        Cancel
      </v-btn>
      <v-btn color="primary" :loading="loading" @click="download">
        Download
      </v-btn>
    </v-card-actions>
  </v-card>
</template>

<script lang="ts">
import Vue from 'vue'
import ApiService from '~/services/api.service'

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
      selectedFormat: 'JSONL',
      availableFormats: ['JSONL', 'JSON', 'CSV', 'fastText'],
      loading: false
    }
  },

  async mounted() {
    await this.fetchFormats()
  },

  methods: {
    async fetchFormats() {
      try {
        const response = await ApiService.get(`projects/${this.projectId}/download-format`)
        if (Array.isArray(response.data) && response.data.length > 0) {
          const formats = response.data.map((f: any) => f.name)
          this.availableFormats = formats
          if (!formats.includes(this.selectedFormat)) {
            this.selectedFormat = formats[0]
          }
        }
      } catch (e) {
        // Keep default format options
      }
    },

    async download() {
      if (!this.exampleId || isNaN(Number(this.exampleId))) {
        this.$emit('click:cancel')
        return
      }
      this.loading = true
      try {
        const response = await ApiService.get(
          `projects/${this.projectId}/examples/${this.exampleId}/export-preview`,
          {
            params: { format: this.selectedFormat }
          }
        )
        const content = response.data.content
        const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
        const link = document.createElement('a')
        link.href = URL.createObjectURL(blob)
        link.download = `example_${this.exampleId}.${this.selectedFormat.toLowerCase()}`
        link.click()
        URL.revokeObjectURL(link.href)
      } catch (error) {
        const fallbackUrl = `/v1/projects/${this.projectId}/examples/${this.exampleId}/export-download?format=${this.selectedFormat}`
        window.open(fallbackUrl, '_blank')
      } finally {
        this.loading = false
        this.$emit('click:cancel')
      }
    }
  }
})
</script>
