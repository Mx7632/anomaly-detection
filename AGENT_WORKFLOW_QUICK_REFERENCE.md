# 智能体工作流 - 快速参考

## 🎯 核心概念

智能体工作流通过以下步骤实现自我纠正的异常检测：

```
初次检索 → 自我批评 → 查询重构 → 再次检索 → 最终确认
```

## 📦 新增文件清单

| 文件 | 说明 |
|------|------|
| `agent_workflow.py` | 核心智能体实现（331行） |
| `api_server.py` | 更新的API服务器，新增 `/agent/workflow` 端点 |
| `AGENT_WORKFLOW_GUIDE.md` | 详细使用文档 |
| `AGENT_WORKFLOW_README.md` | 项目概览和快速开始 |
| `agent_workflow_demo.py` | 演示脚本（3个演示） |
| `test_agent_workflow.py` | 集成测试套件 |

## 🚀 快速使用

### Python 代码
```python
from rag_service import RagService
from agent_workflow import AnomalyDetectionAgent

rag_service = RagService()
agent = AnomalyDetectionAgent(rag_service=rag_service)

result = agent.run(query="Linear scratch on metal surface", k=5)

print(f"轮次: {len(result.rounds)}")
print(f"置信度: {result.confidence_score:.2%}")
print(f"最终结果: {result.final_result[0].metadata.get('type')}")
```

### API 调用
```bash
# 文本查询
curl -X POST "http://localhost:8000/agent/workflow" \
  -H "Content-Type: application/json" \
  -d '{"query": "Linear scratch on metal surface", "k": 5}'

# 图像查询
curl -X POST "http://localhost:8000/agent/workflow" \
  -F "file=@image.png" -F "k=5"
```

## 🔧 主要类和方法

### AnomalyDetectionAgent

```python
class AnomalyDetectionAgent:
    def __init__(self, rag_service, model="qwen3.5-plus")
    def run(self, query=None, image_path=None, k=5, dataset_id=None) -> AgentWorkflowResult
    def _self_criticize(self, original_query, image_path, top_result, similarity_score, round_num) -> (str, bool)
    def _reconstruct_query(self, original_query, top_result, thought) -> str
    def _calculate_confidence(self, rounds) -> float
    def _generate_summary(self, rounds) -> str
```

### 数据结构

```python
@dataclass
class RetrievalRound:
    round_num: int
    query: str
    results: List[Tuple[Document, float]]
    top_result: Optional[Tuple[Document, float]]
    agent_thought: str
    action_taken: str

@dataclass
class AgentWorkflowResult:
    initial_query: str
    image_path: Optional[str]
    rounds: List[RetrievalRound]
    final_result: Tuple[Document, float]
    confidence_score: float
    workflow_summary: str
```

## 📊 工作流示例

### 输入
```
查询: "Circular pit defect on fabric surface"
```

### 第1轮
- 查询: Circular pit defect on fabric surface
- 结果: 线性划痕 (相似度: 0.65)
- 思考: 不匹配，需要重构查询

### 第2轮
- 查询: Circular pit with round shape on fabric (重构后)
- 结果: 圆形凹坑 (相似度: 0.88)
- 思考: 匹配，可以返回结果

### 输出
```json
{
  "rounds": 2,
  "final_result": "pit",
  "confidence_score": 0.92,
  "workflow_summary": "Completed 2 retrieval round(s) | Final result: pit (similarity: 88%) | Query was reconstructed 1 time(s)"
}
```

## ⚙️ 配置参数

```python
# 调整最大轮次
agent.max_rounds = 5  # 默认: 3

# 调整相似度阈值
agent.similarity_threshold = 0.7  # 默认: 0.5

# 使用不同模型
agent = AnomalyDetectionAgent(
    rag_service=rag_service,
    model="qwen-turbo-latest"
)
```

## 📈 性能对比

| 方面 | 单轮检索 | 多轮检索 |
|------|---------|---------|
| 速度 | ⚡⚡⚡ | ⚡⚡ |
| 准确性 | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| 可解释性 | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| 成本 | 低 | 中 |

## 🧪 测试

```bash
# 运行所有测试
python test_agent_workflow.py

# 运行演示
python agent_workflow_demo.py
```

## 📚 文档导航

- **快速开始**: 本文件
- **详细指南**: `AGENT_WORKFLOW_GUIDE.md`
- **项目概览**: `AGENT_WORKFLOW_README.md`
- **源代码**: `agent_workflow.py`
- **测试用例**: `test_agent_workflow.py`
- **演示脚本**: `agent_workflow_demo.py`

## 🔑 关键特性

✅ **自我批评** - 智能体评估检索结果的相关性
✅ **查询重构** - 基于批评自动改进查询
✅ **多轮迭代** - 最多3轮检索（可配置）
✅ **置信度评分** - 反映结果的可靠性
✅ **完整追踪** - 记录每一轮的思考过程
✅ **易于集成** - 简单的API和Python接口

## 💡 使用场景

### 适合使用智能体工作流
- 需要高准确性的异常检测
- 异常类型多样且相似度高
- 需要可解释的检索过程
- 用户需要了解系统的决策过程

### 适合使用单轮检索
- 需要快速响应
- 异常类型差异明显
- 实时性要求高
- 系统资源有限

## 🎓 最佳实践

1. **提供详细查询** - 更具体的描述能提高准确性
2. **监控置信度** - 低置信度可能需要人工审查
3. **调整参数** - 根据实际需求调整 `max_rounds` 和 `similarity_threshold`
4. **混合使用** - 先用单轮检索快速过滤，再用多轮检索精细搜索
5. **收集反馈** - 使用 `/feedback` 端点改进知识库

## 🐛 常见问题

**Q: 工作流为什么这么慢？**
A: 多轮检索需要多次LLM调用。如果需要快速响应，使用单轮检索。

**Q: 如何提高准确性？**
A: 提供更详细的初始查询，增加 `k` 参数，调整 `similarity_threshold`。

**Q: 可以自定义工作流吗？**
A: 可以，继承 `AnomalyDetectionAgent` 并覆盖相关方法。

## 📞 获取帮助

- 查看 `AGENT_WORKFLOW_GUIDE.md` 了解详细信息
- 运行 `agent_workflow_demo.py` 查看使用示例
- 查看 `test_agent_workflow.py` 了解测试用例
- 检查源代码注释获取更多细节
