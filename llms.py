import dashscope
import os
import re
from typing import List, Dict, Any

# 从环境变量中获取 API Key
dashscope.api_key = os.getenv('DASHSCOPE_API_KEY')

# 基于 prompt 生成文本
def get_completion(prompt, model="qwen-turbo-latest"):
    messages = [{"role": "user", "content": prompt}]
    response = dashscope.Generation.call(
        model=model,
        messages=messages,
        result_format='message',
        temperature=0,
    )
    return response.output.choices[0].message.content


def generate_anomaly_analysis(
    query: str,
    retrieval_results: List[Dict[str, Any]],
    model: str = "qwen-turbo-latest"
) -> Dict[str, Any]:
    """
    基于检索结果生成异常检测判断报告
    
    Args:
        query: 用户查询（文本描述或图像相关信息）
        retrieval_results: 检索到的相似样本列表
        model: 使用的模型名称
    
    Returns:
        包含异常分析结果的字典
    """
    # 构建 Prompt
    prompt = _build_analysis_prompt(query, retrieval_results)
    
    # 调用 LLM 生成分析
    try:
        analysis_text = get_completion(prompt, model=model)
        
        # 解析结构化结果
        result = _parse_analysis_result(analysis_text)
        result["raw_analysis"] = analysis_text
        result["query"] = query
        result["retrieval_count"] = len(retrieval_results)
        
        return result
    
    except Exception as e:
        return {
            "error": str(e),
            "query": query,
            "retrieval_count": len(retrieval_results)
        }


def _build_analysis_prompt(query: str, retrieval_results: List[Dict[str, Any]]) -> str:
    """
    构建异常检测分析的 Prompt
    """
    # 提取检索结果的关键信息
    results_summary = []
    for i, result in enumerate(retrieval_results[:5], 1):  # 只使用前5个结果
        metadata = result.get("metadata", {})
        similarity = result.get("similarity_score", 0)
        
        summary = f"""
结果 {i}:
- 类别: {metadata.get('category', '未知')}
- 类型: {metadata.get('type', '未知')}
- 数据集: {metadata.get('split', '未知')}
- 相似度: {similarity:.2%}
"""
        results_summary.append(summary.strip())
    
    results_text = "\n\n".join(results_summary)
    
    prompt = f"""你是一位工业异常检测专家。请基于以下信息，对查询的异常情况进行专业分析和判断。

**用户查询**: {query}

**检索到的相似样本**:
{results_text}

请提供以下内容的专业分析：

1. **异常类型判断**: 根据检索结果，判断最可能的异常类型
2. **严重程度评估**: 评估异常的严重程度（轻微/中等/严重）
3. **置信度**: 给出判断的置信度（0-100%）
4. **相似案例分析**: 分析检索到的相似案例的共同特征
5. **建议措施**: 提供针对性的处理建议或检查要点

请以结构化的方式输出，使用以下格式：

【异常类型】
<异常类型名称>

【严重程度】
<轻微/中等/严重>

【置信度】
<百分比>

【分析说明】
<详细分析>

【建议措施】
<具体建议>
"""
    
    return prompt


def _parse_analysis_result(analysis_text: str) -> Dict[str, Any]:
    """
    解析 LLM 生成的分析结果，提取结构化信息
    """
    result = {
        "anomaly_type": "未知",
        "severity": "未知",
        "confidence": 0.0,
        "analysis": "",
        "recommendations": ""
    }
    
    try:
        # 提取异常类型
        anomaly_match = re.search(r'【异常类型】\s*\n\s*(.+?)(?:\n|$)', analysis_text)
        if anomaly_match:
            result["anomaly_type"] = anomaly_match.group(1).strip()
        
        # 提取严重程度
        severity_match = re.search(r'【严重程度】\s*\n\s*(.+?)(?:\n|$)', analysis_text)
        if severity_match:
            result["severity"] = severity_match.group(1).strip()
        
        # 提取置信度
        confidence_match = re.search(r'【置信度】\s*\n\s*(\d+(?:\.\d+)?)', analysis_text)
        if confidence_match:
            result["confidence"] = float(confidence_match.group(1))
        
        # 提取分析说明
        analysis_match = re.search(r'【分析说明】\s*\n\s*(.+?)(?=【|$)', analysis_text, re.DOTALL)
        if analysis_match:
            result["analysis"] = analysis_match.group(1).strip()
        
        # 提取建议措施
        recommendations_match = re.search(r'【建议措施】\s*\n\s*(.+?)$', analysis_text, re.DOTALL)
        if recommendations_match:
            result["recommendations"] = recommendations_match.group(1).strip()
    
    except Exception as e:
        print(f"解析分析结果时出错: {e}")
    
    return result
