# 智能体工作流 - 系统架构设计

## 系统架构

```
┌─────────────────────────────────────────────────────────────────┐
│                        用户界面 / API 客户端                      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FastAPI 服务器                              │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  /agent/workflow 端点                                    │  │
│  │  - 接收文本查询或图像                                    │  │
│  │  - 创建 AnomalyDetectionAgent 实例                       │  │
│  │  - 执行工作流                                            │  │
│  │  - 返回格式化结果                                        │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│              AnomalyDetectionAgent (agent_workflow.py)           │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ 工作流控制器                                             │   │
│  │ - run(): 主工作流入口                                   │   │
│  │ - max_rounds: 最大轮次 (默认3)                          │   │
│  │ - similarity_threshold: 相似度阈值 (默认0.5)            │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ 自我批评模块                                             │   │
│  │ - _self_criticize(): 评估检索结果                       │   │
│  │ - 调用LLM进行相关性分析                                 │   │
│  │ - 返回思考过程和是否继续的决策                          │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ 查询重构模块                                             │   │
│  │ - _reconstruct_query(): 改进查询                        │   │
│  │ - 调用LLM生成新查询                                     │   │
│  │ - 基于批评结果改变搜索策略                              │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ 结果评估模块                                             │   │
│  │ - _calculate_confidence(): 置信度计算                   │   │
│  │ - _generate_summary(): 工作流摘要                       │   │
│  └─────────────────────────────────────────────────────────┘   │
└────────────────────────────┬────────────────────────────────────┘
                             │
                ┌────────────┼────────────┐
                │            │            │
                ▼            ▼            ▼
        ┌──────────────┐ ┌──────────┐ ┌──────────────┐
        │ RAG Service  │ │ LLM API  │ │ 向量数据库   │
        │              │ │ (DashScope)│ │ (Chroma)    │
        │ - search_*   │ │          │ │              │
        │ - analyze_*  │ │ - 自我批评 │ │ - 向量搜索  │
        │              │ │ - 查询重构 │ │ - 相似度计算│
        └──────────────┘ └──────────┘ └──────────────┘
```

## 数据流

### 单轮检索流程

```
用户输入 (文本/图像)
    │
    ▼
┌─────────────────────────┐
│ 向量化                   │
│ (OpenCLIP embeddings)   │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│ 向量数据库搜索           │
│ (Chroma similarity_search)
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│ 返回Top-K结果           │
│ (Document + Score)      │
└────────┬────────────────┘
         │
         ▼
    返回给用户
```

### 多轮检索流程（智能体工作流）

```
用户输入 (文本/图像)
    │
    ▼
┌─────────────────────────┐
│ 第1轮: 初次检索          │
│ search_hybrid()         │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│ 自我批评                 │
│ LLM评估相关性            │
└────────┬────────────────┘
         │
    ┌────┴────┐
    │          │
   是          否
    │          │
    ▼          ▼
 返回      ┌──────────────┐
结果      │ 查询重构      │
         │ LLM生成新查询  │
         └────┬─────────┘
              │
              ▼
         ┌──────────────┐
         │ 第2轮: 再次检索│
         │ search_text()│
         └────┬─────────┘
              │
              ▼
         ┌──────────────┐
         │ 自我批评      │
         │ 评估新结果    │
         └────┬─────────┘
              │
         ┌────┴────┐
         │          │
        是          否
         │          │
         ▼          ▼
      返回      (继续迭代
      结果       或达到
              max_rounds)
```

## 类设计

### AnomalyDetectionAgent

```python
class AnomalyDetectionAgent:
    """
    智能体类，负责多轮检索和自我纠正
    """
    
    # 配置参数
    max_rounds: int = 3              # 最大检索轮次
    similarity_threshold: float = 0.5 # 相似度阈值
    model: str                        # LLM模型名称
    rag_service: RagService          # RAG服务实例
    
    # 主方法
    def run(self, query, image_path, k, dataset_id) -> AgentWorkflowResult
    
    # 工作流步骤
    def _self_criticize(...) -> (thought: str, should_continue: bool)
    def _reconstruct_query(...) -> new_query: str
    def _calculate_confidence(rounds) -> confidence: float
    def _generate_summary(rounds) -> summary: str
```

### 数据结构

```python
@dataclass
class RetrievalRound:
    """单轮检索的信息"""
    round_num: int                    # 轮次号
    query: str                        # 该轮使用的查询
    results: List[Tuple[Document, float]]  # 检索结果
    top_result: Optional[Tuple[Document, float]]  # Top-1结果
    agent_thought: str                # 代理的思考过程
    action_taken: str                 # 采取的行动

@dataclass
class AgentWorkflowResult:
    """完整工作流的结果"""
    initial_query: str                # 初始查询
    image_path: Optional[str]         # 图像路径
    rounds: List[RetrievalRound]      # 所有轮次信息
    final_result: Tuple[Document, float]  # 最终结果
    confidence_score: float           # 置信度分数
    workflow_summary: str             # 工作流摘要
```

## 工作流状态机

```
┌─────────────┐
│   START     │
└──────┬──────┘
       │
       ▼
┌──────────────────────┐
│ Round N: 执行检索    │
│ (N = 1, 2, 3, ...)   │
└──────┬───────────────┘
       │
       ▼
┌──────────────────────┐
│ 自我批评             │
│ 评估结果相关性       │
└──────┬───────────────┘
       │
   ┌───┴────┐
   │         │
  相关      不相关
   │         │
   ▼         ▼
┌─────┐  ┌──────────────┐
│ END │  │ 查询重构      │
└─────┘  │ 生成新查询    │
         └──────┬───────┘
                │
         ┌──────┴──────┐
         │             │
    N < max_rounds  N >= max_rounds
         │             │
         ▼             ▼
    ┌────────┐      ┌─────┐
    │ Round  │      │ END │
    │ N+1    │      └─────┘
    └────────┘
```

## 模块交互

### 1. 初始化阶段
```
API请求
  │
  ├─> 创建 AnomalyDetectionAgent
  │     │
  │     └─> 初始化 RAG Service
  │           │
  │           └─> 加载向量数据库
  │
  └─> 准备工作流参数
```

### 2. 执行阶段
```
agent.run()
  │
  ├─> 第1轮检索
  │     │
  │     ├─> search_hybrid() [RAG Service]
  │     │
  │     ├─> _self_criticize() [LLM]
  │     │
  │     └─> 评估是否继续
  │
  ├─> 第2轮检索 (如果需要)
  │     │
  │     ├─> _reconstruct_query() [LLM]
  │     │
  │     ├─> search_text() [RAG Service]
  │     │
  │     ├─> _self_criticize() [LLM]
  │     │
  │     └─> 评估是否继续
  │
  └─> 第3轮检索 (如果需要)
        └─> ...
```

### 3. 结果阶段
```
工作流完成
  │
  ├─> _calculate_confidence()
  │
  ├─> _generate_summary()
  │
  ├─> format_workflow_result()
  │
  └─> 返回给用户
```

## 性能优化

### 1. 缓存策略
- 缓存LLM响应以避免重复调用
- 缓存向量搜索结果

### 2. 并行化
- 可以并行执行多个查询重构
- 可以预加载向量数据库

### 3. 早停策略
- 当相似度超过阈值时停止
- 当达到max_rounds时停止
- 当连续两轮结果相同时停止

## 扩展点

### 1. 自定义自我批评
```python
class CustomAgent(AnomalyDetectionAgent):
    def _self_criticize(self, ...):
        # 自定义批评逻辑
        pass
```

### 2. 自定义查询重构
```python
class CustomAgent(AnomalyDetectionAgent):
    def _reconstruct_query(self, ...):
        # 自定义重构逻辑
        pass
```

### 3. 自定义置信度计算
```python
class CustomAgent(AnomalyDetectionAgent):
    def _calculate_confidence(self, rounds):
        # 自定义置信度计算
        pass
```

## 错误处理

```
工作流执行
  │
  ├─> LLM API 错误
  │     └─> 返回错误信息，停止工作流
  │
  ├─> 向量数据库错误
  │     └─> 返回错误信息，停止工作流
  │
  ├─> 无结果返回
  │     └─> 返回空结果，停止工作流
  │
  └─> 其他异常
        └─> 捕获并返回错误信息
```

## 监控和日志

### 关键指标
- 工作流执行时间
- 每轮的相似度分数
- 最终置信度分数
- LLM API调用次数
- 向量数据库查询次数

### 日志输出
```
[Agent] Round 1: Retrieval
Query: Linear scratch on metal surface
[Agent] Top result similarity: 0.65%
[Agent] Category: metal
[Agent] Type: scratch
[Agent] Thought: The result doesn't match...
[Agent] Reconstructing query for next round...
[Agent] New query: Linear scratch with parallel lines...
[Agent] Round 2: Retrieval
...
[Agent] Final result confirmed at round 2
```

## 部署架构

```
┌─────────────────────────────────────────┐
│         用户请求                         │
└────────────────┬────────────────────────┘
                 │
                 ▼
        ┌─────────────────┐
        │  负载均衡器      │
        └────────┬────────┘
                 │
        ┌────────┴────────┐
        │                 │
        ▼                 ▼
    ┌────────┐        ┌────────┐
    │ API    │        │ API    │
    │实例1   │        │实例2   │
    └────┬───┘        └───┬────┘
         │                │
         └────────┬───────┘
                  │
                  ▼
         ┌─────────────────┐
         │ RAG Service     │
         │ (共享实例)      │
         └────────┬────────┘
                  │
        ┌─────────┴─────────┐
        │                   │
        ▼                   ▼
    ┌────────┐          ┌────────┐
    │ Chroma │          │ LLM    │
    │ DB     │          │ API    │
    └────────┘          └────────┘
```

## 总结

智能体工作流系统通过以下关键设计实现了自我纠正的异常检测：

1. **模块化设计** - 清晰的职责分离
2. **可配置性** - 灵活的参数调整
3. **可扩展性** - 易于自定义和扩展
4. **可观测性** - 完整的工作流追踪
5. **容错性** - 完善的错误处理
