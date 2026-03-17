<script setup>
import ResultCard from './components/ResultCard.vue';
import AnalysisResultCard from './components/AnalysisResultCard.vue'; // 导入新组件
import { ref } from 'vue';
import axios from 'axios';

const query = ref('');
const file = ref(null);
const results = ref([]);
const analysis = ref(null);
const loading = ref(false);
const error = ref(null);

function handleFileChange(event) {
  file.value = event.target.files[0];
}

async function search() {
  if (!query.value && !file.value) {
    error.value = '请输入查询文本或上传图片。';
    return;
  }

  loading.value = true;
  error.value = null;
  results.value = [];
  analysis.value = null;

  const formData = new FormData();
  if (query.value) {
    formData.append('query', query.value);
  }
  if (file.value) {
    formData.append('file', file.value);
  }

  try {
    const response = await axios.post('/api/search/hybrid', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    results.value = response.data.results;
  } catch (err) {
    error.value = `搜索失败: ${err.response?.data?.detail || err.message}`;
  } finally {
    loading.value = false;
  }
}

// 新增：调用/analyze接口
async function analyzeAnomaly() {
  if (!query.value && !file.value) {
    error.value = '请输入查询文本或上传图片以进行分析。';
    return;
  }

  loading.value = true;
  error.value = null;
  results.value = [];
  analysis.value = null;

  const formData = new FormData();
  if (query.value) {
    formData.append('query', query.value);
  }
  if (file.value) {
    formData.append('file', file.value);
  }

  try {
    const response = await axios.post('/api/analyze', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    analysis.value = response.data.llm_analysis;
    results.value = response.data.retrieval_results; // 同时展示检索结果
  } catch (err) {
    error.value = `分析失败: ${err.response?.data?.detail || err.message}`;
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <div id="app">
    <header>
      <h1>MVTec 异常检测</h1>
    </header>
    <main>
      <div class="search-container">
        <input type="text" v-model="query" placeholder="输入文本描述..." />
        <input type="file" @change="handleFileChange" />
        <button @click="search" :disabled="loading">
          {{ loading ? '正在搜索...' : '搜索' }}
        </button>
        <button @click="analyzeAnomaly" :disabled="loading">
          {{ loading ? '正在分析...' : '执行分析' }}
        </button>
      </div>
      <div v-if="loading" class="loading-spinner"></div>
      <div v-if="error" class="error-message">
        {{ error }}
      </div>
      <div class="results-container">
        <div v-if="analysis" class="analysis-container">
          <AnalysisResultCard :analysis="analysis" />
        </div>
        <div v-if="results.length" class="results-grid">
          <ResultCard v-for="(result, index) in results" :key="index" :result="result" />
        </div>
      </div>
    </main>
  </div>
</template>

<style scoped>
#app {
  font-family: Avenir, Helvetica, Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  text-align: center;
  color: #2c3e50;
  margin-top: 60px;
}

header {
  margin-bottom: 2rem;
}

.search-container {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 1rem;
  margin-bottom: 2rem;
}

.search-container input[type="text"] {
  padding: 0.5rem;
  border: 1px solid #ccc;
  border-radius: 4px;
  width: 300px;
}

.search-container button {
  padding: 0.5rem 1rem;
  border: none;
  background-color: #42b983;
  color: white;
  border-radius: 4px;
  cursor: pointer;
}

.search-container button:disabled {
  background-color: #ccc;
}

.error-message {
  color: red;
  margin-bottom: 1rem;
}

.results-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 1rem;
  padding: 1rem;
}

.loading-spinner {
  border: 4px solid #f3f3f3;
  border-top: 4px solid #3498db;
  border-radius: 50%;
  width: 40px;
  height: 40px;
  animation: spin 1s linear infinite;
  margin: 2rem auto;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
</style>
