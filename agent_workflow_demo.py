"""
Demo script for the Agentic Workflow in Anomaly Detection RAG

This script demonstrates how to use the AnomalyDetectionAgent for
iterative retrieval with self-correction.
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from rag_service import RagService
from agent_workflow import AnomalyDetectionAgent, format_workflow_result
import json


def demo_text_query():
    """Demo: Text-based query with agent workflow"""
    print("\n" + "="*70)
    print("DEMO 1: Text-based Anomaly Detection with Agent Workflow")
    print("="*70)
    
    # Initialize services
    rag_service = RagService()
    agent = AnomalyDetectionAgent(rag_service=rag_service, model="qwen3.5-plus")
    
    # Example query
    query = "Linear scratch on metal surface with parallel lines"
    
    print(f"\nInitial Query: {query}")
    print("\nStarting agent workflow...\n")
    
    # Run agent workflow
    result = agent.run(query=query, k=5)
    
    # Display results
    print("\n" + "="*70)
    print("WORKFLOW RESULTS")
    print("="*70)
    
    for round_info in result.rounds:
        print(f"\nRound {round_info.round_num}:")
        print(f"  Query: {round_info.query[:80]}...")
        if round_info.top_result:
            doc, score = round_info.top_result
            print(f"  Top Result: {doc.metadata.get('type', 'unknown')} "
                  f"(similarity: {score:.2%})")
        print(f"  Thought: {round_info.agent_thought[:100]}...")
        if round_info.action_taken:
            print(f"  Action: {round_info.action_taken}")
    
    print(f"\nFinal Confidence: {result.confidence_score:.2%}")
    print(f"Summary: {result.workflow_summary}")
    
    # Return formatted result
    return format_workflow_result(result)


def demo_image_query(image_path: str):
    """Demo: Image-based query with agent workflow"""
    print("\n" + "="*70)
    print("DEMO 2: Image-based Anomaly Detection with Agent Workflow")
    print("="*70)
    
    if not os.path.exists(image_path):
        print(f"Image not found: {image_path}")
        return None
    
    # Initialize services
    rag_service = RagService()
    agent = AnomalyDetectionAgent(rag_service=rag_service, model="qwen3.5-plus")
    
    print(f"\nImage Path: {image_path}")
    print("\nStarting agent workflow...\n")
    
    # Run agent workflow
    result = agent.run(image_path=image_path, k=5)
    
    # Display results
    print("\n" + "="*70)
    print("WORKFLOW RESULTS")
    print("="*70)
    
    for round_info in result.rounds:
        print(f"\nRound {round_info.round_num}:")
        print(f"  Query: {round_info.query[:80]}...")
        if round_info.top_result:
            doc, score = round_info.top_result
            print(f"  Top Result: {doc.metadata.get('type', 'unknown')} "
                  f"(similarity: {score:.2%})")
        print(f"  Thought: {round_info.agent_thought[:100]}...")
        if round_info.action_taken:
            print(f"  Action: {round_info.action_taken}")
    
    print(f"\nFinal Confidence: {result.confidence_score:.2%}")
    print(f"Summary: {result.workflow_summary}")
    
    # Return formatted result
    return format_workflow_result(result)


def demo_comparison():
    """Demo: Compare single-round vs multi-round retrieval"""
    print("\n" + "="*70)
    print("DEMO 3: Single-Round vs Multi-Round Retrieval Comparison")
    print("="*70)
    
    rag_service = RagService()
    
    query = "Circular pit defect on fabric surface"
    
    print(f"\nQuery: {query}\n")
    
    # Single-round retrieval (traditional approach)
    print("Single-Round Retrieval (Traditional):")
    print("-" * 40)
    single_results = rag_service.search_text(query=query, k=3)
    for i, (doc, score) in enumerate(single_results, 1):
        print(f"{i}. {doc.metadata.get('type', 'unknown')} "
              f"(similarity: {score:.2%})")
    
    # Multi-round retrieval with agent (agentic approach)
    print("\nMulti-Round Retrieval (Agentic):")
    print("-" * 40)
    agent = AnomalyDetectionAgent(rag_service=rag_service, model="qwen3.5-plus")
    result = agent.run(query=query, k=3)
    
    if result.final_result:
        doc, score = result.final_result
        print(f"Final: {doc.metadata.get('type', 'unknown')} "
              f"(similarity: {score:.2%})")
        print(f"Rounds: {len(result.rounds)}")
        print(f"Confidence: {result.confidence_score:.2%}")


def main():
    """Run all demos"""
    print("\n" + "="*70)
    print("AGENTIC WORKFLOW DEMONSTRATION")
    print("Anomaly Detection with Self-Correction and Query Reconstruction")
    print("="*70)
    
    try:
        # Demo 1: Text-based query
        result1 = demo_text_query()
        
        # Demo 3: Comparison
        demo_comparison()
        
        # Demo 2: Image-based query (if image exists)
        # Uncomment and provide a valid image path
        # result2 = demo_image_query("path/to/image.png")
        
        print("\n" + "="*70)
        print("DEMOS COMPLETED")
        print("="*70)
        
    except Exception as e:
        print(f"\nError during demo: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
