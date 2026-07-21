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
      availableFormats: ['JSONL', 'JSON', 'CSV', 'fastText', 'CoNLL'],
      loading: false
    }
  },

  methods: {
    download() {
      this.loading = true
      const url = `/api/projects/${this.projectId}/examples/${this.exampleId}/export-download?format=${this.selectedFormat}`
      window.open(url, '_blank')
      this.loading = false
      this.$emit('click:cancel')
    }
  }
})
</script>
