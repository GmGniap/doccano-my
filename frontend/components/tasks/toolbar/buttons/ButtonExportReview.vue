<template>
  <v-menu offset-y>
    <template #activator="{ on, attrs }">
      <v-btn text v-bind="attrs" v-on="on" class="text-capitalize">
        <v-icon left>{{ mdiFileExportOutline }}</v-icon>
        Export &amp; Review
      </v-btn>
    </template>
    <v-list dense>
      <v-list-item @click="$emit('click:export')">
        <v-list-item-icon class="mr-2">
          <v-icon small>{{ mdiDownload }}</v-icon>
        </v-list-item-icon>
        <v-list-item-title>Export Current Item</v-list-item-title>
      </v-list-item>
      <v-list-item @click="$emit('click:review-export')">
        <v-list-item-icon class="mr-2">
          <v-icon small>{{ mdiEye }}</v-icon>
        </v-list-item-icon>
        <v-list-item-title>Review Current Item</v-list-item-title>
      </v-list-item>
    </v-list>
  </v-menu>
</template>

<script lang="ts">
import Vue from 'vue'
import { mdiFileExportOutline, mdiDownload, mdiEye } from '@mdi/js'

export default Vue.extend({
  data() {
    return {
      mdiFileExportOutline,
      mdiDownload,
      mdiEye
    }
  }
})
</script>
