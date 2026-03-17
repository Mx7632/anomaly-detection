"""
Agentic Workflow for Anomaly Detection RAG

This module implements an intelligent agent that performs multi-round retrieval
with self-correction and query reconstruction capabilities.

Workflow:
1. Initial Retrieval: Agent observes image/query and performs initial search
2. Self-Criticism: Agent analyzes top-1 result and evaluates relevance
3. Thought: Agent reasons about whether the result matches the input
4. Query Reconstruction: If mismatch detected, agent reformulates the query
5. Second Retrieval: Agent performs refined search with new query
6. Final Confirmation: Agent confirms the best matching case
"""

from typing import List, Optional, Tuple, Dict, Any
import os
from dataclasses import dataclass

from langchain_core.documents import Document

from rag_service import RagService
from llms import get_completion, describe_image_anomaly


@dataclass
class RetrievalRound:
    """Represents a single retrieval round in the agent workflow"""
    round_num: int
    query: str
    results: List[Tuple[Document, float]]
    top_result: Optional[Tuple[Document, float]]
    agent_thought: str
    action_taken: str


@dataclass
class AgentWorkflowResult:
    """Final result from the agent workflow"""
    initial_query: str
    image_path: Optional[str]
    rounds: List[RetrievalRound]
    final_result: Tuple[Document, float]
    confidence_score: float
    workflow_summary: str


class AnomalyDetectionAgent:
    """
    Intelligent agent for anomaly detection with self-correction capability.
    
    The agent performs iterative retrieval with self-criticism to find the most
    relevant anomaly case, rather than relying on a single probabilistic search.
    """
    
    def __init__(self, rag_service: RagService, model: str = "qwen3.5-plus"):
        """
        Initialize the agent.
        
        Args:
            rag_service: The RAG service instance for retrieval
            model: LLM model to use for reasoning and query reconstruction
        """
        self.rag_service = rag_service
        self.model = model
        self.max_rounds = 3  # Maximum number of retrieval rounds
        self.similarity_threshold = 0.5  # Threshold for considering a match
    
    def run(self, query: Optional[str] = None, image_path: Optional[str] = None,
            k: int = 5, dataset_id: Optional[str] = None) -> AgentWorkflowResult:
        """
        Execute the agentic workflow for anomaly detection.
        
        Args:
            query: Optional text query describing the anomaly
            image_path: Optional path to the anomaly image
            k: Number of results to retrieve per round
            dataset_id: Optional dataset filter
        
        Returns:
            AgentWorkflowResult containing all rounds and final result
        """
        if not query and not image_path:
            raise ValueError("Either query or image_path must be provided")
        
        # Store original inputs
        original_query = query
        original_image_path = image_path
        
        # If image provided, generate initial text description
        if image_path and not query:
            print(f"[Agent] Analyzing image: {image_path}")
            query = describe_image_anomaly(image_path, model=self.model)
            print(f"[Agent] Generated description: {query[:100]}...")
        
        rounds: List[RetrievalRound] = []
        current_query = query
        
        # Iterative retrieval with self-correction
        for round_num in range(1, self.max_rounds + 1):
            print(f"\n{'='*60}")
            print(f"[Agent] Round {round_num}: Retrieval")
            print(f"{'='*60}")
            print(f"Query: {current_query[:100]}...")
            
            # Perform retrieval
            results = self.rag_service.search_hybrid(
                query=current_query,
                image_path=image_path if round_num == 1 else None,  # Only use image in first round
                k=k,
                dataset_id=dataset_id
            )
            
            if not results:
                print("[Agent] No results found!")
                break
            
            top_result = results[0]
            top_doc, top_score = top_result
            
            print(f"[Agent] Top result similarity: {top_score:.2%}")
            print(f"[Agent] Category: {top_doc.metadata.get('category', 'unknown')}")
            print(f"[Agent] Type: {top_doc.metadata.get('type', 'unknown')}")
            
            # Self-criticism: Analyze if the result matches the input
            thought, should_continue = self._self_criticize(
                original_query=query,
                image_path=image_path,
                top_result=top_doc,
                similarity_score=top_score,
                round_num=round_num
            )
            
            print(f"[Agent] Thought: {thought}")
            
            # Record this round
            round_result = RetrievalRound(
                round_num=round_num,
                query=current_query,
                results=results,
                top_result=top_result,
                agent_thought=thought,
                action_taken=""
            )
            rounds.append(round_result)
            
            # If satisfied with result, stop
            if not should_continue or round_num >= self.max_rounds:
                print(f"[Agent] Final result confirmed at round {round_num}")
                break
            
            # Query reconstruction: Generate new query based on analysis
            print(f"[Agent] Reconstructing query for next round...")
            new_query = self._reconstruct_query(
                original_query=query,
                top_result=top_doc,
                thought=thought
            )
            
            print(f"[Agent] New query: {new_query[:100]}...")
            round_result.action_taken = f"Query reconstructed: {new_query[:50]}..."
            current_query = new_query
        
        # Prepare final result
        if rounds:
            final_result = rounds[-1].top_result
            final_confidence = self._calculate_confidence(rounds)
            workflow_summary = self._generate_summary(rounds)
        else:
            final_result = None
            final_confidence = 0.0
            workflow_summary = "No results found"
        
        return AgentWorkflowResult(
            initial_query=original_query or "Image-based query",
            image_path=original_image_path,
            rounds=rounds,
            final_result=final_result,
            confidence_score=final_confidence,
            workflow_summary=workflow_summary
        )
    
    def _self_criticize(self, original_query: str, image_path: Optional[str],
                       top_result: Document, similarity_score: float,
                       round_num: int) -> Tuple[str, bool]:
        """
        Perform self-criticism on the retrieved result.
        
        Returns:
            (thought: str, should_continue: bool)
            - thought: Agent's reasoning about the result
            - should_continue: Whether to perform another retrieval round
        """
        # Build criticism prompt
        prompt = f"""你是一位工业异常检测专家。请评估以下检索结果是否与查询相匹配。

原始查询: {original_query}

检索到的结果:
- 类别: {top_result.metadata.get('category', '未知')}
- 类型: {top_result.metadata.get('type', '未知')}
- 相似度: {similarity_score:.2%}
- 描述: {top_result.page_content[:200]}

请回答以下问题:
1. 这个结果是否与查询描述的异常相匹配? (是/否)
2. 如果不匹配，主要差异是什么?
3. 是否需要调整查询策略进行二次搜索? (是/否)

请简洁地回答，不超过100字。"""
        
        try:
            response = get_completion(prompt, model=self.model)
            
            # Simple heuristic: if similarity is high enough, consider it a match
            should_continue = similarity_score < self.similarity_threshold and round_num < self.max_rounds
            
            return response, should_continue
        
        except Exception as e:
            print(f"[Agent] Error during self-criticism: {e}")
            return f"Error: {str(e)}", False
    
    def _reconstruct_query(self, original_query: str, top_result: Document,
                          thought: str) -> str:
        """
        Reconstruct the query based on self-criticism.
        
        Returns:
            New query string for the next retrieval round
        """
        prompt = f"""你是一位工业异常检测专家。基于以下信息，重新构造搜索查询以找到更匹配的异常案例。

原始查询: {original_query}

上一轮检索结果:
- 类别: {top_result.metadata.get('category', '未知')}
- 类型: {top_result.metadata.get('type', '未知')}

代理的思考: {thought}

请生成一个新的、更具体的查询描述，重点关注形状、纹理、位置等特征。
只返回新的查询文本，不要包含其他说明。"""
        
        try:
            new_query = get_completion(prompt, model=self.model)
            return new_query.strip()
        except Exception as e:
            print(f"[Agent] Error during query reconstruction: {e}")
            return original_query
    
    def _calculate_confidence(self, rounds: List[RetrievalRound]) -> float:
        """
        Calculate overall confidence score based on retrieval rounds.
        
        Returns:
            Confidence score (0-1)
        """
        if not rounds:
            return 0.0
        
        # Use the final round's top result similarity as base confidence
        final_round = rounds[-1]
        if final_round.top_result:
            _, similarity = final_round.top_result
            # Boost confidence if we went through multiple rounds (shows persistence)
            boost = min(0.1, (len(rounds) - 1) * 0.05)
            return min(1.0, similarity + boost)
        
        return 0.0
    
    def _generate_summary(self, rounds: List[RetrievalRound]) -> str:
        """
        Generate a summary of the workflow.
        
        Returns:
            Summary string describing the workflow
        """
        if not rounds:
            return "No retrieval rounds completed"
        
        summary_parts = [
            f"Completed {len(rounds)} retrieval round(s)",
            f"Final result: {rounds[-1].top_result[0].metadata.get('type', 'unknown')} "
            f"(similarity: {rounds[-1].top_result[1]:.2%})"
        ]
        
        if len(rounds) > 1:
            summary_parts.append(f"Query was reconstructed {len(rounds) - 1} time(s)")
        
        return " | ".join(summary_parts)


def format_workflow_result(result: AgentWorkflowResult) -> Dict[str, Any]:
    """
    Format the agent workflow result for API response.
    
    Returns:
        Dictionary suitable for JSON serialization
    """
    formatted_rounds = []
    for round_info in result.rounds:
        formatted_rounds.append({
            "round": round_info.round_num,
            "query": round_info.query,
            "top_result": {
                "category": round_info.top_result[0].metadata.get("category") if round_info.top_result else None,
                "type": round_info.top_result[0].metadata.get("type") if round_info.top_result else None,
                "similarity": round_info.top_result[1] if round_info.top_result else None,
            },
            "thought": round_info.agent_thought,
            "action": round_info.action_taken,
            "num_results": len(round_info.results)
        })
    
    final_doc, final_score = result.final_result if result.final_result else (None, 0.0)
    
    return {
        "initial_query": result.initial_query,
        "image_path": result.image_path,
        "rounds": formatted_rounds,
        "final_result": {
            "category": final_doc.metadata.get("category") if final_doc else None,
            "type": final_doc.metadata.get("type") if final_doc else None,
            "similarity": final_score,
            "content": final_doc.page_content if final_doc else None,
        },
        "confidence_score": result.confidence_score,
        "workflow_summary": result.workflow_summary
    }
