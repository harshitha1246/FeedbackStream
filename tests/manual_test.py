import requests
import json
import time
from datetime import datetime

# Configuration
API_BASE_URL = "http://localhost:5000"

def print_section(title):
    """Print a formatted section header"""
    print("\n" + "="*60)
    print(f" {title}")
    print("="*60 + "\n")

def test_health_check():
    """Test the health check endpoint"""
    print_section("Testing Health Check")
    
    try:
        response = requests.get(f"{API_BASE_URL}/health")
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_submit_feedback():
    """Test submitting feedback"""
    print_section("Testing Feedback Submission")
    
    test_feedbacks = [
        {
            "customer_id": "customer_001",
            "feedback_text": "This product is absolutely amazing! I love it!",
            "timestamp": datetime.now().isoformat() + "Z"
        },
        {
            "customer_id": "customer_002",
            "feedback_text": "Terrible experience. Very disappointed with the quality.",
            "timestamp": datetime.now().isoformat() + "Z"
        },
        {
            "customer_id": "customer_003",
            "feedback_text": "The product arrived on time. It's okay.",
            "timestamp": datetime.now().isoformat() + "Z"
        }
    ]
    
    message_ids = []
    
    for feedback in test_feedbacks:
        try:
            print(f"\nSubmitting: '{feedback['feedback_text'][:50]}...'")
            response = requests.post(
                f"{API_BASE_URL}/feedback",
                json=feedback,
                headers={"Content-Type": "application/json"}
            )
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 202:
                result = response.json()
                print(f"Message ID: {result['message_id']}")
                message_ids.append(result['message_id'])
            else:
                print(f"Response: {json.dumps(response.json(), indent=2)}")
        except Exception as e:
            print(f"Error: {e}")
    
    return message_ids

def test_get_feedback_by_id(message_ids):
    """Test retrieving feedback by message ID"""
    print_section("Testing Get Feedback by ID")
    
    # Wait for worker to process
    print("Waiting 5 seconds for worker to process feedback...")
    time.sleep(5)
    
    for message_id in message_ids:
        try:
            print(f"\nRetrieving feedback: {message_id}")
            response = requests.get(f"{API_BASE_URL}/feedback/{message_id}")
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"Customer: {result['customer_id']}")
                print(f"Sentiment: {result['sentiment_score']}")
                print(f"Text: {result['feedback_text'][:60]}...")
            else:
                print(f"Response: {json.dumps(response.json(), indent=2)}")
        except Exception as e:
            print(f"Error: {e}")

def test_get_feedback_by_sentiment():
    """Test retrieving feedback by sentiment"""
    print_section("Testing Get Feedback by Sentiment")
    
    sentiments = ['positive', 'negative', 'neutral']
    
    for sentiment in sentiments:
        try:
            print(f"\nRetrieving {sentiment} feedback:")
            response = requests.get(
                f"{API_BASE_URL}/feedback",
                params={'sentiment': sentiment, 'page': 1, 'limit': 5}
            )
            print(f"Status Code: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"Total {sentiment} feedback: {result['total']}")
                print(f"Showing {len(result['results'])} results")
                
                for idx, feedback in enumerate(result['results'], 1):
                    print(f"\n  {idx}. Customer: {feedback['customer_id']}")
                    print(f"     Text: {feedback['feedback_text'][:50]}...")
                    print(f"     Analyzed: {feedback['analysis_timestamp']}")
            else:
                print(f"Response: {json.dumps(response.json(), indent=2)}")
        except Exception as e:
            print(f"Error: {e}")

def test_error_handling():
    """Test error handling"""
    print_section("Testing Error Handling")
    
    # Test 1: Missing required field
    print("\n1. Testing missing required field:")
    try:
        response = requests.post(
            f"{API_BASE_URL}/feedback",
            json={"customer_id": "test"},
            headers={"Content-Type": "application/json"}
        )
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 2: Invalid timestamp
    print("\n2. Testing invalid timestamp:")
    try:
        response = requests.post(
            f"{API_BASE_URL}/feedback",
            json={
                "customer_id": "test",
                "feedback_text": "test",
                "timestamp": "not-a-valid-timestamp"
            },
            headers={"Content-Type": "application/json"}
        )
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 3: Invalid message ID format
    print("\n3. Testing invalid message ID:")
    try:
        response = requests.get(f"{API_BASE_URL}/feedback/not-a-valid-uuid")
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test 4: Invalid sentiment parameter
    print("\n4. Testing invalid sentiment parameter:")
    try:
        response = requests.get(
            f"{API_BASE_URL}/feedback",
            params={'sentiment': 'invalid'}
        )
        print(f"Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    except Exception as e:
        print(f"Error: {e}")

def main():
    """Run all tests"""
    print("\n" + "="*60)
    print(" FeedbackStream API Testing Script")
    print(" Make sure docker-compose services are running!")
    print("="*60)
    
    # Test health check
    if not test_health_check():
        print("\n❌ Health check failed. Make sure services are running.")
        print("Run: docker-compose up -d")
        return
    
    print("\n✅ Health check passed!")
    
    # Test feedback submission
    message_ids = test_submit_feedback()
    
    if not message_ids:
        print("\n❌ No feedback was submitted successfully.")
        return
    
    print(f"\n✅ Successfully submitted {len(message_ids)} feedback entries!")
    
    # Test retrieval by ID
    test_get_feedback_by_id(message_ids)
    
    # Test retrieval by sentiment
    test_get_feedback_by_sentiment()
    
    # Test error handling
    test_error_handling()
    
    print_section("Testing Complete")
    print("✅ All tests completed!")
    print("\nNote: This script demonstrates API functionality.")
    print("For production, use proper unit and integration tests.")

if __name__ == "__main__":
    main()
