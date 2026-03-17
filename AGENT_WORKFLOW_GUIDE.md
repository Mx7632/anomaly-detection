# 智能体工作流（Agentic Workflow）文档

## 概述

智能体工作流是一个高级的异常检测系统，它赋予系统"锲而不舍"寻找正确案例的能力，而不是仅仅依赖一次概率性的向量计算。

### 核心特性

1. **初次检索**：智能体观察图像或查询，调用向量数据库搜索
2. **自我批评**：智能体观察返回的Top-1案例，进行相关性评估
3. **思考**：代理推理检索结果是否与输入相匹配
4. **查询重构**：如果检测到不匹配，智能体改变策略并生成新查询
5. **再次检索**：使用改进的查询进行二次搜索
6. **最终确认**：找到匹配度高的案例并返回结果

## 工作流程图

```
┌─────────────────────────────────────────────────────────────┐
│ 输入：图像或文本查询                                          │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
        ┌────────────────────────────┐
        │ Round 1: 初次检索          │
        │ search_vector_db(input)    │
        └────────────┬───────────────┘
                     │
                     ▼
        ┌────────────────────────────┐
        │ 自我批评                    │
        │ 评估Top-1结果相关性        │
        └────────────┬───────────────┘
                     │
         ┌───────────┴───────────┐
         │                       │
    相关性高                  相关性低
         │                       │
         ▼                       ▼
    ┌─────────┐      ┌──────────────────────┐
    │ 返回结果 │      │ 查询重构              │
    └─────────┘      │ 生成新的查询策略      │
                     └──────────┬───────────┘
                                │
                                ▼
                     ┌────────────────────────────┐
                     │ Round 2+: 再次检索         │
                     │ search_text_db(new_query)  │
                     └────────────┬───────────────┘
                                  │
                                  ▼
                     ┌────────────────────────────┐
                     │ 评估新结果                  │
                     └────────────┬───────────────┘
                                  │
                          ┌────────┴────────┐
                          │                 │
                      满足条件          继续迭代
                          │                 │
                          ▼                 ▼
                      ┌─────────┐    (最多3轮)
                      │ 返回结果 │
                      └─────────┘
```

## API 使用

### 端点

```
POST /agent/workflow
```

### 请求参数

| 参数 | 类型 | 必需 | 说明 |
|------|------|------|------|
| query | string | 否 | 文本查询描述异常 |
| file | file | 否 | 异常图像文件 |
| k | integer | 否 | 每轮检索返回的结果数（默认5） |
| dataset_id | string | 否 | 可选的数据集过滤 |
| model | string | 否 | 使用的LLM模型（默认qwen3.5-plus） |

**注意**：`query` 和 `file` 至少需要提供一个。

### 响应格式

```json
{
  "initial_query": "Linear scratch on metal surface",
  "image_path": null,
  "rounds": [
    {
      "round": 1,
      "query": "Linear scratch on metal surface",
      "top_result": {
        "category": "metal",
        "type": "scratch",
        "similarity": 0.85
      },
      "thought": "返回的案例是线性划痕，与输入相匹配...",
      "action": "",
      "num_results": 5
    },
    {
      "round": 2,
      "query": "Linear scratch with parallel lines on metal",
      "top_result": {
        "category": "metal",
        "type": "scratch",
        "similarity": 0.92
      },
      "thought": "新的查询返回了更相关的结果...",
      "action": "Query reconstructed: Linear scratch with...",
      "num_results": 5
    }
  ],
  "final_result": {
    "category": "metal",
    "type": "scratch",
    "similarity": 0.92,
    "content": "Linear scratch defect on metal surface"
  },
  "confidence_score": 0.95,
  "workflow_summary": "Completed 2 retrieval round(s) | Final result: scratch (similarity: 92%) | Query was reconstructed 1 time(s)"
}
```

## 使用示例

### 1. 文本查询示例

```bash
curl -X POST "http://localhost:8000/agent/workflow" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "Circular pit defect on fabric surface",
    "k": 5,
    "model": "qwen3.5-plus"
  }'
```

### 2. 图像查询示例

```bash
curl -X POST "http://localhost:8000/agent/workflow" \
  -F "file=@/path/to/anomaly_image.png" \
  -F "k=5" \
  -F "model=qwen3.5-plus"
```

### 3. Python 客户端示例

```python
from rag_service import RagService
from agent_workflow import AnomalyDetectionAgent

# 初始化服务
rag_service = RagService()
agent = AnomalyDetectionAgent(rag_service=rag_service, model="qwen3.5-plus")

# 执行工作流
result = agent.run(
    query="Linear scratch on metal surface",
    k=5
)

# 访问结果
print(f"最终结果: {result.final_result[0].metadata.get('type')}")
print(f"置信度: {result.confidence_score:.2%}")
print(f"工作流摘要: {result.workflow_summary}")

# 查看所有检索轮次
for round_info in result.rounds:
    print(f"\n第 {round_info.round_num} 轮:")
    print(f"  查询: {round_info.query}")
    print(f"  代理思考: {round_info.agent_thought}")
    print(f"  采取的行动: {round_info.action_taken}")
```

## 工作流配置

### 调整最大轮次

```python
agent = AnomalyDetectionAgent(rag_service=rag_service)
agent.max_rounds = 5  # 增加最大轮次到5
```

### 调整相似度阈值

```python
agent = AnomalyDetectionAgent(rag_service=rag_service)
agent.similarity_threshold = 0.7  # 设置相似度阈值为0.7
```

## 工作流的优势

### 1. 自我纠正能力
- 系统能够识别不准确的检索结果
- 自动调整搜索策略而不是返回错误结果

### 2. 多维度搜索
- 第一轮：基于整体相似性搜索
- 第二轮：基于形状特征搜索
- 第三轮：基于纹理或其他特征搜索

### 3. 提高准确性
- 通过多轮迭代，找到更匹配的案例
- 置信度分数反映了搜索的可靠性

### 4. 可解释性
- 每一轮的思考过程都被记录
- 用户可以理解系统为什么做出最终决定

## 与传统单轮检索的对比

### 传统方法（单轮检索）
```
查询 → 向量搜索 → 返回Top-K结果
```
- 优点：快速、简单
- 缺点：可能返回不准确的结果，无法自我纠正

### 智能体方法（多轮检索）
```
查询 → 向量搜索 → 自我批评 → 查询重构 → 再次搜索 → 最终确认
```
- 优点：准确性高、可自我纠正、可解释
- 缺点：需要更多API调用，响应时间较长

## 性能考虑

### 响应时间
- 单轮检索：~100-200ms
- 多轮检索（2-3轮）：~500-1000ms
- 取决于LLM响应时间和向量数据库大小

### 成本
- 每轮检索都会调用LLM进行自我批评和查询重构
- 建议在需要高准确性的场景中使用

## 最佳实践

1. **对于高准确性需求**：使用智能体工作流
2. **对于实时性需求**：使用传统单轮检索
3. **混合方案**：先用单轮检索快速过滤，再用智能体工作流精细搜索

## 故障排除

### 问题：工作流返回相同的结果多次
**解决方案**：
- 增加 `k` 参数以获取更多候选结果
- 调整 `similarity_threshold` 以改变停止条件

### 问题：LLM 查询重构不理想
**解决方案**：
- 尝试不同的 LLM 模型
- 在初始查询中提供更详细的描述

### 问题：工作流耗时过长
**解决方案**：
- 减少 `max_rounds` 的值
- 使用更快的 LLM 模型
- 考虑使用传统单轮检索

## 扩展功能

### 1. 添加自定义评分函数
```python
class CustomAgent(AnomalyDetectionAgent):
    def _calculate_confidence(self, rounds):
        # 自定义置信度计算逻辑
        pass
```

### 2. 集成外部知识库
```python
def _reconstruct_query(self, original_query, top_result, thought):
    # 使用外部知识库改进查询重构
    pass
```

### 3. 添加用户反馈循环
```python
agent.record_feedback(
    query=original_query,
    chosen_doc=final_result,
    feedback_score=0.95
)
```

## 参考资源

- [LangChain 文档](https://python.langchain.com/)
- [OpenCLIP 模型](https://github.com/mlfoundations/open_clip)
- [Chroma 向量数据库](https://www.trychroma.com/)
- [DashScope API](https://dashscope.aliyun.com/)
