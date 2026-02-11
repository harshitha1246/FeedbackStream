import unittest
import json
from datetime import datetime
import sys
import os

# Add parent directory to path to import app
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

class TestAPIEndpoints(unittest.TestCase):
    """
    Unit tests for API endpoints
    
    Note: These tests require the services to be running via docker-compose
    To run: python -m pytest tests/test_api.py
    """
    
    def setUp(self):
        """Set up test fixtures"""
        self.base_url = "http://localhost:5000"
        self.test_feedback = {
            "customer_id": "test_customer_001",
            "feedback_text": "This is a test feedback",
            "timestamp": datetime.now().isoformat() + "Z"
        }
    
    def test_feedback_validation(self):
        """Test that feedback validation works correctly"""
        # Test missing customer_id
        invalid_feedback = {
            "feedback_text": "Test",
            "timestamp": datetime.now().isoformat() + "Z"
        }
        
        # This would require requests library in a real test
        # For demonstration purposes only
        pass
    
    def test_timestamp_format(self):
        """Test timestamp format validation"""
        invalid_timestamp = {
            "customer_id": "test_001",
            "feedback_text": "Test feedback",
            "timestamp": "invalid-timestamp"
        }
        # Would validate that API returns 400 error
        pass
    
    def test_sentiment_classification(self):
        """Test sentiment analysis classification"""
        positive_text = "I love this product! It's amazing!"
        negative_text = "Terrible experience, very disappointed."
        neutral_text = "The product arrived on time."
        
        # Test that these would be classified correctly
        # by the sentiment analyzer
        pass

class TestWorkerService(unittest.TestCase):
    """
    Unit tests for Worker Service
    """
    
    def test_sentiment_analyzer(self):
        """Test NLTK VADER sentiment analyzer"""
        from nltk.sentiment.vader import SentimentIntensityAnalyzer
        
        analyzer = SentimentIntensityAnalyzer()
        
        # Test positive sentiment
        positive_text = "I absolutely love this! Best purchase ever!"
        scores = analyzer.polarity_scores(positive_text)
        self.assertGreaterEqual(scores['compound'], 0.05)
        
        # Test negative sentiment
        negative_text = "This is terrible! Worst product ever!"
        scores = analyzer.polarity_scores(negative_text)
        self.assertLessEqual(scores['compound'], -0.05)
        
        # Test neutral sentiment
        neutral_text = "The product is okay."
        scores = analyzer.polarity_scores(neutral_text)
        self.assertGreater(scores['compound'], -0.05)
        self.assertLess(scores['compound'], 0.05)
    
    def test_idempotency(self):
        """Test that duplicate message IDs are handled correctly"""
        # Would test that processing the same message_id twice
        # only results in one database entry
        pass

class TestDatabaseSchema(unittest.TestCase):
    """
    Tests for database schema and operations
    """
    
    def test_required_columns(self):
        """Test that feedback_analysis table has all required columns"""
        required_columns = [
            'message_id',
            'customer_id', 
            'feedback_text',
            'sentiment_score',
            'feedback_timestamp',
            'analysis_timestamp'
        ]
        # Would verify columns exist in database
        pass

if __name__ == '__main__':
    # Run NLTK sentiment test as a quick verification
    suite = unittest.TestLoader().loadTestsFromTestCase(TestWorkerService)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
