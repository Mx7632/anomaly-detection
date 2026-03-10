# LLM 异常检测分析功能使用指南

## 📋 功能概述

将 RAG 检索结果交给大模型（通义千问），自动生成异常检测判断报告。

## 🚀 快速开始

### 1. 设置 API Key

**Windows PowerShell:**
```powershell
$env:DASHSCOPE_API_KEY="your_api_key_here"
```

**Windows CMD:**
```cmd
set DASHSCOPE_API_KEY=your_api_key_here
```

**Linux/Mac:**
```bash
export DASHSCOPE_API_KEY=your_api_key_here
```

**获取 API Key**: https://dashscope.console.aliyun.com/

---

### 2. 启动后端服务

```bash
python api_server.py
```

---

### 3. 测试 LLM 分析功能

```bash
python test_llm_analysis.py
```

---

## 📡 API 端点

### `/analyze` - 异常检测分析

**请求方式**: POST

**参数**:
- `query` (可选): 文本查询描述
- `file` (可选): 图像文件
- `k` (默认 5): 检索结果数量
- `threshold` (可选): 相似度阈值
- `dataset_id` (可选): 数据集过滤
- `model` (默认 "qwen-turbo-latest"): LLM 模型

**响应**:
```json
{
  "retrieval_results": [...],
  "llm_analysis": {
    "anomaly_type": "电缆弯曲",
    "severity": "中等",
    "confidence": 85.0,
    "analysis": "详细分析说明...",
    "recommendations": "建议措施...",
    "raw_analysis": "完整报告..."
  },
  "query": "电缆出现弯曲和断裂",
  "total_results": 5
}
```

---

## 💻 使用示例

### 示例 1: 文本查询分析

```python
import requests

response = requests.post(
    "http://127.0.0.1:8000/analyze",
    params={
        "query": "瓶子表面有划痕",
        "k": 5
    }
)

data = response.json()
print(f"异常类型: {data['llm_analysis']['anomaly_type']}")
print(f"严重程度: {data['llm_analysis']['severity']}")
print(f"建议措施: {data['llm_analysis']['recommendations']}")
```

### 示例 2: 图像查询分析

```python
import requests

with open("test_image.png", "rb") as f:
    response = requests.post(
        "http://127.0.0.1:8000/analyze",
        files={"file": f},
        params={"k": 5}
    )

data = response.json()
print(data['llm_analysis'])
```

### 示例 3: 混合查询 + 数据集过滤

```python
import requests

with open("cable_image.png", "rb") as f:
    response = requests.post(
        "http://127.0.0.1:8000/analyze",
        files={"file": f},
        params={
            "query": "电缆可能存在断裂",
            "k": 5,
            "dataset_id": "cable",
            "threshold": 0.6
        }
    )

data = response.json()
```

---

## 🎯 LLM 分析输出

### 结构化字段

| 字段 | 说明 | 示例 |
|------|------|------|
| `anomaly_type` | 异常类型 | "电缆弯曲" |
| `severity` | 严重程度 | "轻微/中等/严重" |
| `confidence` | 置信度 | 85.0 (%) |
| `analysis` | 详细分析 | "根据检索结果..." |
| `recommendations` | 建议措施 | "建议检查..." |
| `raw_analysis` | 完整报告 | 原始 LLM 输出 |

---

## 🔧 工作流程

```
用户输入（文本/图像）
    ↓
混合检索（RAG）
    ↓
提取相似样本（Top-K）
    ↓
构建 Prompt
    ↓
调用通义千问 LLM
    ↓
解析结构化结果
    ↓
返回分析报告
```

---

## 📝 Prompt 模板

系统会自动构建以下格式的 Prompt：

```
你是一位工业异常检测专家。请基于以下信息，对查询的异常情况进行专业分析和判断。

**用户查询**: {query}

**检索到的相似样本**:
结果 1:
- 类别: cable
- 类型: bent_wire
- 相似度: 92.5%

结果 2:
...

请提供以下内容的专业分析：
1. 异常类型判断
2. 严重程度评估
3. 置信度
4. 相似案例分析
5. 建议措施
```

---

## ⚙️ 配置选项

### 切换 LLM 模型

```python
response = requests.post(
    "http://127.0.0.1:8000/analyze",
    params={
        "query": "异常检测",
        "model": "qwen-plus"  # 或 "qwen-max"
    }
)
```

### 调整检索参数

```python
params = {
    "query": "表面缺陷",
    "k": 10,              # 检索更多结果
    "threshold": 0.7,     # 提高相似度阈值
    "dataset_id": "bottle"  # 限定数据集
}
```

---

## 🐛 故障排查

### 问题 1: API Key 未设置
```
错误: dashscope.api_key is not set
解决: 设置环境变量 DASHSCOPE_API_KEY
```

### 问题 2: LLM 调用失败
```
错误: Request failed
解决: 检查网络连接和 API Key 是否有效
```

### 问题 3: 解析结果失败
```
错误: 结构化字段为空
解决: 检查 LLM 输出格式，可能需要调整 Prompt
```

---

## 📊 性能优化

1. **缓存检索结果**: 相同查询避免重复检索
2. **批量分析**: 一次性分析多个样本
3. **异步调用**: 使用异步 API 提高并发
4. **结果缓存**: 缓存 LLM 分析结果

---

## 🎉 下一步

- 集成到前端界面
- 添加分析历史记录
- 支持批量分析
- 导出分析报告（PDF/Excel）

---

**需要帮助？** 查看 `test_llm_analysis.py` 获取更多示例！

