<script setup>
const props = defineProps({
  result: {
    type: Object,
    required: true,
  },
});

const imageUrl = `/api/images/${props.result.metadata.source}`;
</script>

<template>
  <div class="result-card">
    <img :src="imageUrl" :alt="result.page_content" />
    <div class="result-info">
      <p><strong>类别:</strong> {{ result.metadata.category }}</p>
      <p><strong>类型:</strong> {{ result.metadata.type }}</p>
      <p><strong>相似度:</strong> {{ (result.similarity_score * 100).toFixed(2) }}%</p>
    </div>
  </div>
</template>

<style scoped>
.result-card {
  border: 1px solid #ccc;
  border-radius: 8px;
  padding: 1rem;
  text-align: center;
}

.result-card img {
  max-width: 100%;
  height: auto;
  border-radius: 4px;
}

.result-info {
  margin-top: 1rem;
}
</style>
