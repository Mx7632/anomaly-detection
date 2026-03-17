"""
Integration tests for the Agentic Workflow

Tests the complete workflow including:
- Text-based queries
- Image-based queries
- Multi-round retrieval
- Self-criticism and query reconstruction
"""

import unittest
import os
import tempfile
from typing import Optional

from rag_service import RagService
from agent_workflow import AnomalyDetectionAgent, AgentWorkflowResult


class TestAnomalyDetectionAgent(unittest.TestCase):
    """Test suite for AnomalyDetectionAgent"""
    
    @classmethod
    def setUpClass(cls):
        """Initialize RAG service once for all tests"""
        try:
            cls.rag_service = RagService()
        except RuntimeError as e:
            raise RuntimeError(
                f"Failed to initialize RAG service. "
                f"Make sure vector store exists at the configured path. Error: {e}"
            )
    
    def setUp(self):
        """Initialize agent for each test"""
        self.agent = AnomalyDetectionAgent(
            rag_service=self.rag_service,
            model="qwen3.5-plus"
        )
    
    def test_agent_initialization(self):
        """Test that agent initializes correctly"""
        self.assertIsNotNone(self.agent)
        self.assertEqual(self.agent.max_rounds, 3)
        self.assertEqual(self.agent.similarity_threshold, 0.5)
    
    def test_text_query_workflow(self):
        """Test agent workflow with text query"""
        query = "Circular pit defect on fabric"
        
        result = self.agent.run(query=query, k=5)
        
        # Verify result structure
        self.assertIsInstance(result, AgentWorkflowResult)
        self.assertEqual(result.initial_query, query)
        self.assertIsNone(result.image_path)
        self.assertGreater(len(result.rounds), 0)
        self.assertIsNotNone(result.final_result)
        self.assertGreaterEqual(result.confidence_score, 0.0)
        self.assertLessEqual(result.confidence_score, 1.0)
    
    def test_multiple_rounds(self):
        """Test that agent performs multiple retrieval rounds"""
        query = "Linear scratch on metal surface"
        
        result = self.agent.run(query=query, k=5)
        
        # Verify multiple rounds were executed
        self.assertGreater(len(result.rounds), 0)
        
        # Verify each round has required fields
        for round_info in result.rounds:
            self.assertGreater(round_info.round_num, 0)
            self.assertIsNotNone(round_info.query)
            self.assertGreater(len(round_info.results), 0)
            self.assertIsNotNone(round_info.top_result)
            self.assertIsNotNone(round_info.agent_thought)
    
    def test_self_criticism(self):
        """Test self-criticism mechanism"""
        query = "Defect on surface"
        
        # Get initial results
        results = self.rag_service.search_text(query=query, k=1)
        self.assertGreater(len(results), 0)
        
        top_doc, top_score = results[0]
        
        # Perform self-criticism
        thought, should_continue = self.agent._self_criticize(
            original_query=query,
            image_path=None,
            top_result=top_doc,
            similarity_score=top_score,
            round_num=1
        )
        
        # Verify thought is generated
        self.assertIsNotNone(thought)
        self.assertGreater(len(thought), 0)
        self.assertIsInstance(should_continue, bool)
    
    def test_query_reconstruction(self):
        """Test query reconstruction mechanism"""
        original_query = "Defect on surface"
        
        # Get a result to base reconstruction on
        results = self.rag_service.search_text(query=original_query, k=1)
        self.assertGreater(len(results), 0)
        
        top_doc, _ = results[0]
        thought = "The result doesn't match the input characteristics"
        
        # Reconstruct query
        new_query = self.agent._reconstruct_query(
            original_query=original_query,
            top_result=top_doc,
            thought=thought
        )
        
        # Verify new query is generated and different
        self.assertIsNotNone(new_query)
        self.assertGreater(len(new_query), 0)
        # New query might be different from original
        # (but not guaranteed due to LLM variability)
    
    def test_confidence_calculation(self):
        """Test confidence score calculation"""
        query = "Defect on surface"
        
        result = self.agent.run(query=query, k=5)
        
        # Verify confidence is calculated
        self.assertGreaterEqual(result.confidence_score, 0.0)
        self.assertLessEqual(result.confidence_score, 1.0)
        
        # Confidence should be higher with more rounds (persistence bonus)
        if len(result.rounds) > 1:
            # With multiple rounds, confidence should be boosted
            final_similarity = result.rounds[-1].top_result[1]
            self.assertGreaterEqual(result.confidence_score, final_similarity)
    
    def test_workflow_summary_generation(self):
        """Test workflow summary generation"""
        query = "Defect on surface"
        
        result = self.agent.run(query=query, k=5)
        
        # Verify summary is generated
        self.assertIsNotNone(result.workflow_summary)
        self.assertGreater(len(result.workflow_summary), 0)
        
        # Summary should mention number of rounds
        self.assertIn(str(len(result.rounds)), result.workflow_summary)
    
    def test_max_rounds_limit(self):
        """Test that agent respects max_rounds limit"""
        self.agent.max_rounds = 2
        query = "Defect on surface"
        
        result = self.agent.run(query=query, k=5)
        
        # Verify max rounds is respected
        self.assertLessEqual(len(result.rounds), 2)
    
    def test_similarity_threshold(self):
        """Test similarity threshold configuration"""
        self.agent.similarity_threshold = 0.9  # High threshold
        query = "Defect on surface"
        
        result = self.agent.run(query=query, k=5)
        
        # With high threshold, should stop early or have fewer rounds
        # (depending on whether results meet threshold)
        self.assertIsNotNone(result)
    
    def test_empty_query_raises_error(self):
        """Test that empty query raises error"""
        with self.assertRaises(ValueError):
            self.agent.run(query=None, image_path=None)
    
    def test_result_structure(self):
        """Test that final result has correct structure"""
        query = "Defect on surface"
        
        result = self.agent.run(query=query, k=5)
        
        # Verify final result structure
        self.assertIsNotNone(result.final_result)
        final_doc, final_score = result.final_result
        
        # Verify document has metadata
        self.assertIsNotNone(final_doc.metadata)
        self.assertIn("category", final_doc.metadata)
        self.assertIn("type", final_doc.metadata)
        
        # Verify score is valid
        self.assertGreaterEqual(final_score, 0.0)
        self.assertLessEqual(final_score, 1.0)


class TestAgentWorkflowFormatting(unittest.TestCase):
    """Test suite for workflow result formatting"""
    
    @classmethod
    def setUpClass(cls):
        """Initialize RAG service"""
        try:
            cls.rag_service = RagService()
        except RuntimeError as e:
            raise RuntimeError(f"Failed to initialize RAG service: {e}")
    
    def test_format_workflow_result(self):
        """Test formatting of workflow result"""
        from agent_workflow import format_workflow_result
        
        agent = AnomalyDetectionAgent(rag_service=self.rag_service)
        result = agent.run(query="Defect on surface", k=5)
        
        formatted = format_workflow_result(result)
        
        # Verify formatted result structure
        self.assertIn("initial_query", formatted)
        self.assertIn("image_path", formatted)
        self.assertIn("rounds", formatted)
        self.assertIn("final_result", formatted)
        self.assertIn("confidence_score", formatted)
        self.assertIn("workflow_summary", formatted)
        
        # Verify rounds are formatted correctly
        self.assertIsInstance(formatted["rounds"], list)
        for round_info in formatted["rounds"]:
            self.assertIn("round", round_info)
            self.assertIn("query", round_info)
            self.assertIn("top_result", round_info)
            self.assertIn("thought", round_info)
            self.assertIn("action", round_info)
            self.assertIn("num_results", round_info)
        
        # Verify final result is formatted correctly
        final = formatted["final_result"]
        self.assertIn("category", final)
        self.assertIn("type", final)
        self.assertIn("similarity", final)
        self.assertIn("content", final)


class TestAgentWorkflowIntegration(unittest.TestCase):
    """Integration tests for complete workflows"""
    
    @classmethod
    def setUpClass(cls):
        """Initialize RAG service"""
        try:
            cls.rag_service = RagService()
        except RuntimeError as e:
            raise RuntimeError(f"Failed to initialize RAG service: {e}")
    
    def test_complete_workflow_text_to_result(self):
        """Test complete workflow from text query to final result"""
        agent = AnomalyDetectionAgent(rag_service=self.rag_service)
        
        query = "Circular pit defect on fabric surface"
        result = agent.run(query=query, k=5)
        
        # Verify complete workflow
        self.assertIsNotNone(result)
        self.assertEqual(result.initial_query, query)
        self.assertGreater(len(result.rounds), 0)
        self.assertIsNotNone(result.final_result)
        self.assertGreater(result.confidence_score, 0.0)
    
    def test_workflow_with_dataset_filter(self):
        """Test workflow with dataset filtering"""
        agent = AnomalyDetectionAgent(rag_service=self.rag_service)
        
        query = "Defect on surface"
        result = agent.run(query=query, k=5, dataset_id="mvtec")
        
        # Verify results are filtered
        self.assertIsNotNone(result)
        if result.final_result:
            final_doc, _ = result.final_result
            # Category should start with dataset_id
            category = final_doc.metadata.get("category", "")
            self.assertTrue(category.startswith("mvtec") or category == "")
    
    def test_workflow_with_custom_k(self):
        """Test workflow with custom k parameter"""
        agent = AnomalyDetectionAgent(rag_service=self.rag_service)
        
        query = "Defect on surface"
        result = agent.run(query=query, k=10)
        
        # Verify results are retrieved
        self.assertIsNotNone(result)
        for round_info in result.rounds:
            # Each round should have up to k results
            self.assertLessEqual(len(round_info.results), 10)


def run_tests():
    """Run all tests"""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test classes
    suite.addTests(loader.loadTestsFromTestCase(TestAnomalyDetectionAgent))
    suite.addTests(loader.loadTestsFromTestCase(TestAgentWorkflowFormatting))
    suite.addTests(loader.loadTestsFromTestCase(TestAgentWorkflowIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    import sys
    success = run_tests()
    sys.exit(0 if success else 1)
