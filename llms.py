import dashscope
import os
import re
from typing import List, Dict, Any
from dashscope import MultiModalConversation

# 从环境变量中获取 API Key
dashscope.api_key = os.getenv('DASHSCOPE_API_KEY')

# 基于图片生成文本特征描述
def describe_image_anomaly(image_path: str, model="qwen3.5-plus") -> str:
    """
    使用多模态大模型分析图片中的工业异常缺陷并生成文本描述。
    """
    # 确保路径是绝对路径
    abs_image_path = os.path.abspath(image_path)
    if not abs_image_path.startswith("file://"):
        abs_image_path = f"file://{abs_image_path}"

    messages = [
        {
            "role": "user",
            "content": [
                {"image": abs_image_path},
                {"text": "你是一位工业质检专家。请仔细观察这张图片，描述其中是否存在异常或缺陷。如果存在，请详细说明缺陷的类型、位置、形状、颜色等特征。如果图片正常，请说明该部件外观良好。请直接给出描述，不要包含多余的客套话。"}
            ]
        }
    ]
    
    try:
        response = MultiModalConversation.call(model=model, messages=messages)
        if response.status_code == 200:
            return response.output.choices[0].message.content[0]["text"]
        else:
            return f"Error: {response.code} - {response.message}"
    except Exception as e:
        return f"Exception during image analysis: {str(e)}"

# 基于 prompt 生成文本
def get_completion(prompt, model="qwen3.5-plus"):
    messages = [{"role": "user", "content": prompt}]
    try:
        response = dashscope.Generation.call(
            model=model,
            messages=messages,
            result_format='message',
            temperature=0,
        )
        
        if response.status_code == 200 and response.output:
            return response.output.choices[0].message.content
        else:
            # 提供更详细的错误信息
            error_msg = f"DashScope API Error: Code {response.status_code}, Message: {response.message}"
            if response.status_code == 401:
                error_msg += " (请检查您的 DASHSCOPE_API_KEY 是否正确设置并有效)"
            print(error_msg)
            raise Exception(error_msg)
            
    except Exception as e:
        # 捕获其他潜在异常，例如网络问题
        print(f"An unexpected error occurred during get_completion: {e}")
        raise e


def generate_anomaly_analysis(
    query: str,
    retrieval_results: List[Dict[str, Any]],
    model: str = "qwen3.5-plus"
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
    for i, result in enumerate(retrieval_results[:10], 1):  # 只使用前10个结果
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
