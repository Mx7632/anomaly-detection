# 项目总结：MVTec 异常检测 RAG 系统

## 1. 项目概述

该项目是一个基于检索增强生成（RAG）的系统，专门用于 MVTec 异常检测数据集。它利用多模态嵌入技术（OpenCLIP）将图像和文本信息转换为向量，并存储在 Chroma 向量数据库中。用户可以通过自然语言查询或上传图片来检索相似的异常样本，并利用大型语言模型（LLM）对检索结果进行深入分析，生成专业的异常检测报告。

## 2. 主要功能

*   **多模态检索**: 支持文本到图像、图像到图像以及文本和图像的混合检索。
*   **向量数据库**: 使用 ChromaDB 高效地存储和检索图像的向量嵌入。
*   **LLM 驱动的分析**: 集成了大型语言模型（通义千问），能够根据检索到的相似案例，从异常类型、严重程度、置信度等多个维度生成结构化的分析报告。
*   **Web 服务接口**: 通过 FastAPI 提供了一套完整的 RESTful API，方便前端或其他服务集成。

## 3. 项目结构和关键文件

*   `api_server.py`: 项目的 Web 服务入口，基于 FastAPI 构建。它定义了 `/search/text`、`/search/image`、`/search/hybrid` 和 `/analyze/anomaly` 等核心 API 接口。
*   `rag_service.py`: 项目的核心业务逻辑层。它封装了与 ChromaDB 和 OpenCLIP 嵌入模型的交互，实现了各种检索功能，并调用 `llms.py` 中的功能来生成分析报告。
*   `llms.py`: 与大型语言模型交互的模块。它负责构建发送给 LLM 的提示（Prompt），调用 `dashscope` API，并解析返回的 JSON 格式的分析结果。
*   `multimodal_embeddings.py`: 定义了一个自定义的 LangChain 嵌入类 `OpenCLIPEmbeddings`，用于生成图像和文本的多模态嵌入。
*   `ingest.py`: 数据预处理脚本。它会扫描 MVTec 数据集，为每张图片生成嵌入，并将它们存储到 ChromaDB 中。
*   `rag_demo.py`: 一个简单的命令行交互脚本，用于演示系统的文本到图像检索功能。
*   `requirements.txt`: 项目的 Python 依赖列表。
*   `LLM_ANALYSIS_GUIDE.md`: LLM 异常检测分析功能的使用指南。
*   `README.md`: 项目的说明文档，包含了项目介绍、设置和使用方法。

## 4. 技术栈

*   **核心框架**: LangChain
*   **Web 框架**: FastAPI
*   **向量数据库**: ChromaDB
*   **多模态模型**: OpenCLIP (ViT-B-32)
*   **大型语言模型**: DashScope (通义千问系列)
*   **主要语言**: Python
