"""
测试 LLM 异常检测分析功能

使用方法:
1. 设置环境变量: set DASHSCOPE_API_KEY=your_api_key
2. 启动后端: python api_server.py
3. 运行测试: python test_llm_analysis.py
"""

import requests
import json
import os

BASE_URL = "http://127.0.0.1:8000"

def test_analyze_text():
    print("=" * 60)
    print("测试 1: 文本查询 + LLM 分析")
    print("=" * 60)
    
    params = {
        "query": "电缆出现弯曲和断裂",
        "k": 5,
        "threshold": 0.5
    }
    
    response = requests.post(f"{BASE_URL}/analyze", params=params)
    print(f"状态码: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        
        print(f"\n查询: {data['query']}")
        print(f"检索结果数: {data['total_results']}")
        
        llm_analysis = data['llm_analysis']
        print("\n=== LLM 分析结果 ===")
        print(f"异常类型: {llm_analysis.get('anomaly_type', 'N/A')}")
        print(f"严重程度: {llm_analysis.get('severity', 'N/A')}")
        print(f"置信度: {llm_analysis.get('confidence', 0)}%")
        print(f"\n分析说明:\n{llm_analysis.get('analysis', 'N/A')}")
        print(f"\n建议措施:\n{llm_analysis.get('recommendations', 'N/A')}")
        
        if llm_analysis.get('raw_analysis'):
            print("\n=== 完整分析报告 ===")
            print(llm_analysis['raw_analysis'])
    else:
        print(f"错误: {response.text}")
    
    print()

def test_analyze_with_different_queries():
    print("=" * 60)
    print("测试 2: 多种查询场景")
    print("=" * 60)
    
    test_queries = [
        "瓶子表面有划痕",
        "金属螺母出现裂纹",
        "木材表面有污渍和变色",
    ]
    
    for i, query in enumerate(test_queries, 1):
        print(f"\n--- 场景 {i}: {query} ---")
        
        params = {
            "query": query,
            "k": 3,
            "model": "qwen-turbo-latest"
        }
        
        response = requests.post(f"{BASE_URL}/analyze", params=params)
        
        if response.status_code == 200:
            data = response.json()
            llm_analysis = data['llm_analysis']
            
            print(f"✓ 异常类型: {llm_analysis.get('anomaly_type', 'N/A')}")
            print(f"✓ 严重程度: {llm_analysis.get('severity', 'N/A')}")
            print(f"✓ 置信度: {llm_analysis.get('confidence', 0)}%")
        else:
            print(f"✗ 分析失败: {response.status_code}")
    
    print()

def test_analyze_with_dataset_filter():
    print("=" * 60)
    print("测试 3: 带数据集过滤的分析")
    print("=" * 60)
    
    params = {
        "query": "表面缺陷检测",
        "k": 5,
        "dataset_id": "bottle",
        "threshold": 0.6
    }
    
    response = requests.post(f"{BASE_URL}/analyze", params=params)
    
    if response.status_code == 200:
        data = response.json()
        
        print(f"查询: {data['query']}")
        print(f"数据集过滤: bottle")
        print(f"检索结果数: {data['total_results']}")
        
        # 检查所有结果是否都来自 bottle 类别
        categories = [r['metadata'].get('category') for r in data['retrieval_results']]
        print(f"结果类别: {set(categories)}")
        
        llm_analysis = data['llm_analysis']
        print(f"\nLLM 判断: {llm_analysis.get('anomaly_type', 'N/A')}")
    else:
        print(f"错误: {response.text}")
    
    print()

def test_analyze_image():
    print("=" * 60)
    print("测试 4: 图像查询 + LLM 分析")
    print("=" * 60)
    print("⚠️  需要提供图像文件路径才能测试")
    print("示例代码:")
    print("""
    image_path = "path/to/test/image.png"
    with open(image_path, 'rb') as f:
        files = {'file': f}
        params = {'k': 5}
        response = requests.post(f"{BASE_URL}/analyze", files=files, params=params)
        data = response.json()
        print(data['llm_analysis'])
    """)
    print()

def check_api_key():
    """检查 API Key 是否设置"""
    api_key = os.getenv('DASHSCOPE_API_KEY')
    if not api_key:
        print("⚠️  警告: 未设置 DASHSCOPE_API_KEY 环境变量")
        print("请先设置: set DASHSCOPE_API_KEY=your_api_key (Windows)")
        print("或: export DASHSCOPE_API_KEY=your_api_key (Linux/Mac)")
        return False
    else:
        print(f"✓ API Key 已设置: {api_key[:10]}...")
        return True

def main():
    print("\n" + "=" * 60)
    print("🤖 LLM 异常检测分析功能测试")
    print("=" * 60 + "\n")
    
    # 检查 API Key
    if not check_api_key():
        print("\n请设置 API Key 后重试")
        return
    
    try:
        # 测试健康检查
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code != 200:
            print("❌ 后端服务未启动")
            print("请先启动: python api_server.py")
            return
        
        print("✓ 后端服务正常\n")
        
        # 运行测试
        test_analyze_text()
        test_analyze_with_different_queries()
        test_analyze_with_dataset_filter()
        test_analyze_image()
        
        print("=" * 60)
        print("✅ 所有测试完成！")
        print("=" * 60)
        
    except requests.exceptions.ConnectionError:
        print("❌ 错误: 无法连接到后端服务器")
        print("请先启动后端: python api_server.py")
    except Exception as e:
        print(f"❌ 测试失败: {e}")

if __name__ == "__main__":
    main()

