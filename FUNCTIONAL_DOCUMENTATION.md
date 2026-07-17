# 异常检测RAG系统 - 完整功能文档

## 📑 目录

1. [项目结构](#项目结构)
2. [核心模块](#核心模块)
3. [API服务](#api服务)
4. [智能体工作流](#智能体工作流)
5. [数据处理](#数据处理)
6. [测试与演示](#测试与演示)

---

## 项目结构

```
ad_rag/
├── 📁 frontend/                    # 前端应用（Vue.js + Vite）
│   ├── src/
│   │   ├── components/             # Vue组件
│   │   │   ├── AnalysisResultCard.vue    # 分析结果卡片
│   │   │   └── ResultCard.vue            # 检索结果卡片
│   │   ├── App.vue                 # 主应用组件
│   │   ├── main.js                 # 应用入口
│   │   └── style.css               # 全局样式
│   ├── public/                     # 静态资源
│   ├── index.html                  # HTML模板
│   ├── package.json                # 依赖配置
│   └── vite.config.js              # Vite配置
│
├── 📁 upload/                      # 上传文件存储目录
│   └── 000.png                     # 示例图像
│
├── 🐍 核心Python模块
│   ├── agent_workflow.py           # 智能体工作流实现
│   ├── rag_service.py              # RAG服务层
│   ├── llms.py                     # LLM集成模块
│   ├── multimodal_embeddings.py    # 多模态嵌入模型
│   ├── api_server.py               # FastAPI服务器
│   ├── ingest.py                   # 数据导入脚本
│   └── ingest_test_anomalies.py    # 测试数据导入
│
├── 🧪 测试与演示
│   ├── test_agent_workflow.py      # 智能体工作流测试
│   ├── test_llm_analysis.py        # LLM分析测试
│   ├── agent_workflow_demo.py      # 工作流演示脚本
│   └── rag_demo.py                 # RAG系统演示
│
├── 📚 文档
│   ├── AGENT_WORKFLOW_README.md
│   ├── AGENT_WORKFLOW_GUIDE.md
│   ├── AGENT_WORKFLOW_ARCHITECTURE.md
│   ├── IMPLEMENTATION_SUMMARY.md
│   ├── FUNCTIONAL_DOCUMENTATION.md # 本文档
│   └── 其他文档...
│
└── ⚙️ 配置文件
    ├── requirements.txt            # Python依赖
    ├── .gitignore                  # Git忽略配置
    └── README.md                   # 项目说明
```

### 目录作用说明

| 目录 | 作用 | 说明 |
|------|------|------|
| `frontend/` | 用户界面 | Vue.js前端应用，提供Web UI用于异常检测 |
| `upload/` | 文件存储 | 存储用户上传的图像文件 |
| 根目录 | 核心逻辑 | Python模块和API服务器 |

---

## 核心模块

### 1. rag_service.py - RAG服务层

**作用**: 提供向量检索和混合搜索的核心服务

#### 类: RagService

```python
class RagService:
    """
    RAG服务层 - 向量存储和检索的中心枢纽
    
    职责:
    - 初始化OpenCLIP嵌入模型和Chroma向量数据库
    - 提供多种检索方式（文本、图像、混合）
    - 支持相似度阈值过滤和数据集过滤
    - 实现Self-RAG反馈机制
    """
```

#### 核心方法

##### 1. `__init__(persist_directory, collection_name)`
- **作用**: 初始化RAG服务
- **参数**:
  - `persist_directory`: 向量数据库持久化路径
  - `collection_name`: 集合名称
- **返回**: 无
- **异常**: 向量数据库不存在时抛出RuntimeError
- **流程**:
  1. 验证向量数据库存在
  2. 初始化OpenCLIP嵌入模型
  3. 连接Chroma向量存储
  4. 配置检索器

##### 2. `search_text(query, k, threshold, dataset_id)`
- **作用**: 执行文本到图像的语义检索
- **参数**:
  - `query` (str): 自然语言查询
  - `k` (int): 返回结果数量，默认5
  - `threshold` (float): 相似度阈值(0-1)，可选
  - `dataset_id` (str): 数据集过滤，可选
- **返回**: `List[Tuple[Document, float]]` - 文档和相似度分数列表
- **流程**:
  1. 向量化查询文本
  2. 执行相似度搜索
  3. 按阈值过滤结果
  4. 按数据集过滤结果
  5. 返回排序结果

##### 3. `search_image(image_path, k, threshold, dataset_id)`
- **作用**: 执行图像到图像的检索
- **参数**:
  - `image_path` (str): 本地图像路径
  - `k` (int): 返回结果数量
  - `threshold` (float): 相似度阈值
  - `dataset_id` (str): 数据集过滤
- **返回**: `List[Tuple[Document, float]]` - 相似图像列表
- **流程**:
  1. 验证图像文件存在
  2. 使用OpenCLIP提取图像特征
  3. 向量数据库相似度搜索
  4. 应用阈值和数据集过滤
  5. 返回结果

##### 4. `search_hybrid(query, image_path, k, threshold, dataset_id, text_weight)`
- **作用**: 混合检索 - 结合文本和图像搜索
- **参数**:
  - `query` (str): 文本查询，可选
  - `image_path` (str): 图像路径，可选
  - `k` (int): 返回结果数量
  - `threshold` (float): 相似度阈值
  - `dataset_id` (str): 数据集过滤
  - `text_weight` (float): 文本权重(0-1)，默认0.5
- **返回**: `List[Tuple[Document, float]]` - 加权排序的结果
- **流程**:
  1. 执行文本搜索（如果提供查询）
  2. 执行图像搜索（如果提供图像）
  3. 合并结果并计算加权分数
  4. 按加权分数排序
  5. 返回Top-K结果

##### 5. `analyze_anomaly(query, image_path, k, threshold, dataset_id, model)`
- **作用**: 使用LLM分析异常检测结果
- **参数**:
  - `query` (str): 文本查询
  - `image_path` (str): 图像路径
  - `k` (int): 检索结果数量
  - `threshold` (float): 相似度阈值
  - `dataset_id` (str): 数据集过滤
  - `model` (str): LLM模型名称
- **返回**: `Dict[str, Any]` - 包含检索结果和LLM分析的字典
- **流程**:
  1. 执行混合检索
  2. 格式化检索结果
  3. 调用LLM生成分析报告
  4. 返回完整分析结果

##### 6. `record_feedback(query, chosen_doc)`
- **作用**: 记录用户反馈，实现Self-RAG
- **参数**:
  - `query` (str): 原始查询
  - `chosen_doc` (Document): 用户选择的文档
- **返回**: 无
- **流程**:
  1. 继承选中文档的元数据
  2. 添加反馈标记
  3. 将反馈存储到向量数据库
  4. 改进未来的检索结果

---

### 2. llms.py - LLM集成模块

**作用**: 与DashScope LLM API交互，进行图像分析和文本生成

#### 函数

##### 1. `describe_image_anomaly(image_path, model)`
- **作用**: 使用多模态LLM分析图像中的异常
- **参数**:
  - `image_path` (str): 图像文件路径
  - `model` (str): 模型名称，默认"qwen3.5-plus"
- **返回**: `str` - 异常描述文本
- **流程**:
  1. 转换图像路径为file://格式
  2. 构建多模态消息
  3. 调用DashScope API
  4. 解析并返回响应

##### 2. `get_completion(prompt, model)`
- **作用**: 调用LLM生成文本
- **参数**:
  - `prompt` (str): 输入提示词
  - `model` (str): 模型名称
- **返回**: `str` - LLM生成的文本
- **异常**: API错误时抛出异常
- **流程**:
  1. 构建消息格式
  2. 调用DashScope API
  3. 检查响应状态
  4. 返回生成的文本

##### 3. `generate_anomaly_analysis(query, retrieval_results, model)`
- **作用**: 基于检索结果生成异常分析报告
- **参数**:
  - `query` (str): 用户查询
  - `retrieval_results` (List[Dict]): 检索到的相似样本
  - `model` (str): 模型名称
- **返回**: `Dict[str, Any]` - 结构化分析结果
- **流程**:
  1. 构建分析提示词
  2. 调用LLM生成分析
  3. 解析结构化结果
  4. 返回分析报告

##### 4. `_build_analysis_prompt(query, retrieval_results)` (内部)
- **作用**: 构建异常分析的提示词
- **参数**:
  - `query` (str): 用户查询
  - `retrieval_results` (List[Dict]): 检索结果
- **返回**: `str` - 格式化的提示词
- **内容**: 包含异常类型、严重程度、置信度等分析要求

##### 5. `_parse_analysis_result(analysis_text)` (内部)
- **作用**: 解析LLM生成的分析结果
- **参数**:
  - `analysis_text` (str): LLM生成的文本
- **返回**: `Dict[str, Any]` - 结构化的分析结果
- **提取字段**:
  - `anomaly_type`: 异常类型
  - `severity`: 严重程度
  - `confidence`: 置信度
  - `analysis`: 分析说明
  - `recommendations`: 建议措施

---

### 3. agent_workflow.py - 智能体工作流

**作用**: 实现具有自我批评和查询重构能力的智能异常检测代理

#### 数据类

##### RetrievalRound
```python
@dataclass
class RetrievalRound:
    round_num: int                              # 轮次号
    query: str                                  # 该轮查询
    results: List[Tuple[Document, float]]       # 检索结果
    top_result: Optional[Tuple[Document, float]]# Top-1结果
    agent_thought: str                          # 代理思考
    action_taken: str                           # 采取的行动
```

##### AgentWorkflowResult
```python
@dataclass
class AgentWorkflowResult:
    initial_query: str                          # 初始查询
    image_path: Optional[str]                   # 图像路径
    rounds: List[RetrievalRound]                # 所有轮次
    final_result: Tuple[Document, float]        # 最终结果
    confidence_score: float                     # 置信度分数
    workflow_summary: str                       # 工作流摘要
```

#### 类: AnomalyDetectionAgent

```python
class AnomalyDetectionAgent:
    """
    智能异常检测代理 - 具有自我纠正能力
    
    工作流程:
    1. 初次检索 - 观察输入，执行向量搜索
    2. 自我批评 - 评估Top-1结果相关性
    3. 思考推理 - LLM分析是否匹配
    4. 查询重构 - 改进查询策略
    5. 再次检索 - 使用新查询搜索
    6. 最终确认 - 返回最佳结果
    """
```

#### 核心方法

##### 1. `__init__(rag_service, model)`
- **作用**: 初始化智能体
- **参数**:
  - `rag_service` (RagService): RAG服务实例
  - `model` (str): LLM模型名称
- **配置属性**:
  - `max_rounds`: 最大检索轮次（默认3）
  - `similarity_threshold`: 相似度阈值（默认0.5）

##### 2. `run(query, image_path, k, dataset_id)`
- **作用**: 执行完整的智能体工作流
- **参数**:
  - `query` (str): 文本查询，可选
  - `image_path` (str): 图像路径，可选
  - `k` (int): 每轮检索结果数
  - `dataset_id` (str): 数据集过滤
- **返回**: `AgentWorkflowResult` - 完整工作流结果
- **流程**:
  1. 验证输入（至少提供查询或图像）
  2. 如果只有图像，调用LLM生成描述
  3. 循环执行检索轮次（最多max_rounds）：
     - 执行混合检索
     - 自我批评评估结果
     - 如果不满意，重构查询
     - 记录轮次信息
  4. 计算置信度和摘要
  5. 返回完整结果

##### 3. `_self_criticize(original_query, image_path, top_result, similarity_score, round_num)`
- **作用**: 自我批评机制 - 评估检索结果相关性
- **参数**:
  - `original_query` (str): 原始查询
  - `image_path` (str): 图像路径
  - `top_result` (Document): Top-1结果
  - `similarity_score` (float): 相似度分数
  - `round_num` (int): 当前轮次
- **返回**: `Tuple[str, bool]` - (思考过程, 是否继续)
- **流程**:
  1. 构建批评提示词
  2. 调用LLM进行评估
  3. 根据相似度决定是否继续
  4. 返回思考过程和决策

##### 4. `_reconstruct_query(original_query, top_result, thought)`
- **作用**: 查询重构 - 基于批评改进查询
- **参数**:
  - `original_query` (str): 原始查询
  - `top_result` (Document): 前一轮结果
  - `thought` (str): 代理思考
- **返回**: `str` - 改进的查询
- **流程**:
  1. 构建重构提示词
  2. 调用LLM生成新查询
  3. 返回改进的查询文本

##### 5. `_calculate_confidence(rounds)`
- **作用**: 计算工作流置信度分数
- **参数**:
  - `rounds` (List[RetrievalRound]): 所有检索轮次
- **返回**: `float` - 置信度分数(0-1)
- **计算方式**:
  - 基础分数：最终轮次的相似度
  - 加成：多轮迭代的持久性奖励
  - 最终分数：min(1.0, 基础分数 + 加成)

##### 6. `_generate_summary(rounds)`
- **作用**: 生成工作流摘要
- **参数**:
  - `rounds` (List[RetrievalRound]): 所有检索轮次
- **返回**: `str` - 摘要文本
- **内容**: 轮次数、最终结果、查询重构次数

#### 函数

##### `format_workflow_result(result)`
- **作用**: 格式化工作流结果为JSON
- **参数**:
  - `result` (AgentWorkflowResult): 工作流结果
- **返回**: `Dict[str, Any]` - JSON序列化的结果
- **包含信息**:
  - 初始查询和图像路径
  - 每轮的详细信息
  - 最终结果和置信度
  - 工作流摘要

---

## API服务

### api_server.py - FastAPI服务器

**作用**: 提供RESTful API接口，支持异常检测和智能体工作流

#### 响应模型

##### SearchRequest
```python
class SearchRequest:
    query: str                      # 查询文本
    k: int = 5                      # 返回结果数
    threshold: Optional[float]      # 相似度阈值
    dataset_id: Optional[str]       # 数据集过滤
```

##### SearchResultItem
```python
class SearchResultItem:
    page_content: str               # 文档内容
    metadata: Dict[str, Any]        # 元数据
    similarity_score: Optional[float]# 相似度分数
```

##### AgentWorkflowResponse
```python
class AgentWorkflowResponse:
    initial_query: str              # 初始查询
    image_path: Optional[str]       # 图像路径
    rounds: List[Dict]              # 检索轮次
    final_result: Dict              # 最终结果
    confidence_score: float         # 置信度
    workflow_summary: str           # 摘要
```

#### API端点

##### 1. GET /health
- **作用**: 健康检查
- **返回**: `{"status": "ok"}` 或 `{"status": "missing_vector_store"}`

##### 2. POST /search/text
- **作用**: 文本检索
- **请求**: SearchRequest
- **返回**: SearchResponse
- **功能**: 执行文本到图像的语义检索

##### 3. POST /search/image
- **作用**: 图像检索
- **参数**: 图像文件 + 检索参数
- **返回**: SearchResponse
- **功能**: 执行图像到图像的检索

##### 4. POST /search/hybrid
- **作用**: 混合检索
- **参数**: 文本查询 + 图像文件（至少一个）
- **返回**: SearchResponse
- **功能**: 结合文本和图像的混合检索

##### 5. POST /analyze
- **作用**: 异常分析
- **参数**: 查询 + 图像 + LLM模型
- **返回**: AnalysisResponse
- **功能**: 检索 + LLM分析

##### 6. POST /agent/workflow
- **作用**: 智能体工作流
- **参数**: 查询 + 图像 + 检索参数
- **返回**: AgentWorkflowResponse
- **功能**: 执行多轮自我纠正的异常检测

##### 7. POST /feedback
- **作用**: 提交用户反馈
- **参数**: FeedbackRequest
- **返回**: `{"status": "ok"}`
- **功能**: 记录用户反馈，改进知识库

---

## 数据处理

### ingest.py - 数据导入

**作用**: 将MVTec异常检测数据集导入向量数据库

#### 主要流程
1. 扫描数据集目录
2. 提取图像和元数据
3. 使用OpenCLIP生成嵌入
4. 存储到Chroma向量数据库

### multimodal_embeddings.py - 多模态嵌入

**作用**: 使用OpenCLIP模型生成图像和文本的统一嵌入

#### 功能
- 图像嵌入提取
- 文本嵌入提取
- 跨模态相似度计算

---

## 测试与演示

### test_agent_workflow.py - 测试套件

**覆盖范围**:
- 智能体初始化
- 文本查询工作流
- 多轮检索机制
- 自我批评功能
- 查询重构功能
- 置信度计算
- 工作流摘要
- 错误处理

### agent_workflow_demo.py - 演示脚本

**演示内容**:
- Demo 1: 文本查询工作流
- Demo 2: 图像查询工作流
- Demo 3: 单轮 vs 多轮检索对比

---

## 工作流总结

### 单轮检索流程
```
用户输入 → 向量化 → 数据库搜索 → 返回结果
```

### 多轮智能体工作流
```
用户输入
    ↓
第1轮: 初次检索 → 自我批评 → 评估
    ↓
    ├─ 满意 → 返回结果
    └─ 不满意 → 查询重构
    ↓
第2轮: 再次检索 → 自我批评 → 评估
    ↓
    ├─ 满意 → 返回结果
    └─ 不满意 → 继续迭代（最多3轮）
    ↓
最终确认 → 返回结果 + 置信度 + 工作流摘要
```

---

**文档版本**: 1.0  
**创建时间**: 2024年  
**状态**: 完成
