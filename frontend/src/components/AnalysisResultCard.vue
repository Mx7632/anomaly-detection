<template>
  <div v-if="analysis" class="analysis-card">
    <h3>分析结果</h3>
    <div class="summary">
      <p><strong>异常类型:</strong> {{ analysis.anomaly_type || 'N/A' }}</p>
      <p><strong>严重程度:</strong> {{ analysis.severity || 'N/A' }}</p>
      <p><strong>置信度:</strong> {{ analysis.confidence ? analysis.confidence.toFixed(1) + '%' : 'N/A' }}</p>
    </div>
    <div class="details">
      <h4>分析说明</h4>
      <p>{{ analysis.analysis || '无' }}</p>
      <h4>建议措施</h4>
      <p>{{ analysis.recommendations || '无' }}</p>
    </div>
    <details v-if="analysis.raw_analysis">
      <summary>查看完整分析报告</summary>
      <pre>{{ analysis.raw_analysis }}</pre>
    </details>
  </div>
</template>

<script setup>
defineProps({
  analysis: {
    type: Object,
    required: true
  }
});
</script>

<style scoped>
.analysis-card {
  border: 1px solid #ddd;
  border-radius: 8px;
  padding: 1.5rem;
  margin-top: 1.5rem;
  background-color: #f9f9f9;
  box-shadow: 0 2px 4px rgba(0,0,0,0.05);
}

h3 {
  margin-top: 0;
  color: #333;
  border-bottom: 2px solid #eee;
  padding-bottom: 0.5rem;
}

.summary {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 1rem;
  margin-bottom: 1rem;
}

.summary p {
  margin: 0;
  background-color: #fff;
  padding: 0.8rem;
  border-radius: 6px;
  border: 1px solid #eee;
}

.details h4 {
  color: #555;
  margin-top: 1.5rem;
  margin-bottom: 0.5rem;
}

details {
  margin-top: 1rem;
}

summary {
  cursor: pointer;
  font-weight: bold;
  color: #007bff;
}

pre {
  background-color: #eee;
  padding: 1rem;
  border-radius: 6px;
  white-space: pre-wrap;
  word-wrap: break-word;
}
</style>
