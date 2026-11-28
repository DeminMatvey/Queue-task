<script setup lang="ts">
import { ref } from 'vue'

const emit = defineEmits<{ submit: [text: string] }>()
const text = ref('')
const submitting = ref(false)
const localError = ref<string | null>(null)

async function onSubmit() {
  localError.value = null
  if (!text.value.trim()) {
    localError.value = 'Введите текст обращения'
    return
  }
  submitting.value = true
  try {
    emit('submit', text.value.trim())
    text.value = ''
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <form class="form" @submit.prevent="onSubmit">
    <textarea
      v-model="text"
      rows="3"
      placeholder="Опишите обращение..."
      :disabled="submitting"
    />
    <div class="row">
      <span v-if="localError" class="error">{{ localError }}</span>
      <button type="submit" :disabled="submitting">Создать</button>
    </div>
  </form>
</template>

<style scoped>
.form { display: flex; flex-direction: column; gap: 8px; margin-bottom: 16px; }
textarea {
  width: 100%; box-sizing: border-box; padding: 8px;
  border: 1px solid #d1d5db; border-radius: 8px; font: inherit; resize: vertical;
}
.row { display: flex; align-items: center; justify-content: space-between; }
.error { color: #991b1b; font-size: 14px; }
button {
  padding: 8px 16px; border: 0; border-radius: 8px;
  background: #2563eb; color: white; font-weight: 600; cursor: pointer;
}
button:disabled { opacity: 0.6; cursor: not-allowed; }
</style>