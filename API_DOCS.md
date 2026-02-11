# FeedbackStream API Documentation

## Overview

The FeedbackStream API provides RESTful endpoints for submitting customer feedback and retrieving sentiment analysis results. All responses are in JSON format.

## Base URL

```
http://localhost:5000
```

## Authentication

Currently, no authentication is required. This is suitable for development and testing environments.

## Response Formats

### Success Response
```json
{
  "data": {},
  "message": "Success message"
}
```

### Error Response
```json
{
  "error": "Error description",
  "details": "Additional error information"
}
```

## Endpoints

---

### 1. Health Check

Check the health status of the API service and its dependencies.

**URL**: `/health`

**Method**: `GET`

**Success Response**

- **Code**: 200 OK
- **Content**:
  ```json
  {
    "status": "healthy",
    "kafka": "connected",
    "database": "connected"
  }
  ```

**Error Response**

- **Code**: 503 Service Unavailable
- **Content**:
  ```json
  {
    "status": "unhealthy",
    "error": "Connection failure details"
  }
  ```

**Example Request**
```bash
curl -X GET http://localhost:5000/health
```

---

### 2. Submit Feedback

Submit customer feedback for asynchronous sentiment analysis.

**URL**: `/feedback`

**Method**: `POST`

**Headers**
```
Content-Type: application/json
```

**Request Body**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| customer_id | string | Yes | Unique customer identifier |
| feedback_text | string | Yes | Customer feedback content (max 10,000 chars) |
| timestamp | string | Yes | ISO 8601 formatted timestamp |

**Request Example**
```json
{
  "customer_id": "customer_12345",
  "feedback_text": "The product quality exceeded my expectations!",
  "timestamp": "2026-02-10T14:30:00Z"
}
```

**Success Response**

- **Code**: 202 Accepted
- **Content**:
  ```json
  {
    "message": "Feedback received for processing",
    "message_id": "a3f2b8c4-1234-5678-90ab-cdef12345678"
  }
  ```

**Error Responses**

- **Code**: 400 Bad Request
  ```json
  {
    "error": "Missing required fields",
    "missing": ["customer_id"]
  }
  ```

- **Code**: 400 Bad Request (Invalid Timestamp)
  ```json
  {
    "error": "Invalid timestamp format. Expected ISO 8601 format",
    "example": "2026-02-10T12:00:00Z"
  }
  ```

- **Code**: 503 Service Unavailable
  ```json
  {
    "error": "Failed to queue feedback for processing",
    "details": "Kafka connection error"
  }
  ```

**Example Requests**

Using cURL:
```bash
curl -X POST http://localhost:5000/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "customer_001",
    "feedback_text": "Great experience! Highly recommend.",
    "timestamp": "2026-02-10T15:00:00Z"
  }'
```

Using Python:
```python
import requests

response = requests.post(
    'http://localhost:5000/feedback',
    json={
        'customer_id': 'customer_001',
        'feedback_text': 'Great experience! Highly recommend.',
        'timestamp': '2026-02-10T15:00:00Z'
    }
)
print(response.json())
```

Using JavaScript (fetch):
```javascript
fetch('http://localhost:5000/feedback', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    customer_id: 'customer_001',
    feedback_text: 'Great experience! Highly recommend.',
    timestamp: new Date().toISOString()
  })
})
.then(response => response.json())
.then(data => console.log(data));
```

---

### 3. Get Feedback by ID

Retrieve a specific feedback entry and its sentiment analysis by message ID.

**URL**: `/feedback/:message_id`

**Method**: `GET`

**URL Parameters**

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| message_id | UUID | Yes | Unique message identifier returned from POST /feedback |

**Success Response**

- **Code**: 200 OK
- **Content**:
  ```json
  {
    "message_id": "a3f2b8c4-1234-5678-90ab-cdef12345678",
    "customer_id": "customer_12345",
    "feedback_text": "The product quality exceeded my expectations!",
    "sentiment_score": "positive",
    "feedback_timestamp": "2026-02-10T14:30:00",
    "analysis_timestamp": "2026-02-10T14:30:12"
  }
  ```

**Error Responses**

- **Code**: 400 Bad Request
  ```json
  {
    "error": "Invalid message_id format"
  }
  ```

- **Code**: 404 Not Found
  ```json
  {
    "error": "Feedback not found",
    "message_id": "a3f2b8c4-1234-5678-90ab-cdef12345678"
  }
  ```

**Example Requests**

Using cURL:
```bash
curl -X GET http://localhost:5000/feedback/a3f2b8c4-1234-5678-90ab-cdef12345678
```

Using Python:
```python
import requests

message_id = "a3f2b8c4-1234-5678-90ab-cdef12345678"
response = requests.get(f'http://localhost:5000/feedback/{message_id}')
print(response.json())
```

---

### 4. Get Feedback by Sentiment

Retrieve all feedback entries filtered by sentiment classification with pagination support.

**URL**: `/feedback`

**Method**: `GET`

**Query Parameters**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| sentiment | string | Yes | - | Filter by sentiment: `positive`, `negative`, or `neutral` |
| page | integer | No | 1 | Page number (minimum: 1) |
| limit | integer | No | 10 | Results per page (minimum: 1, maximum: 100) |

**Success Response**

- **Code**: 200 OK
- **Content**:
  ```json
  {
    "sentiment": "positive",
    "total": 45,
    "page": 1,
    "limit": 10,
    "results": [
      {
        "message_id": "a3f2b8c4-1234-5678-90ab-cdef12345678",
        "customer_id": "customer_12345",
        "feedback_text": "Excellent product!",
        "sentiment_score": "positive",
        "feedback_timestamp": "2026-02-10T14:30:00",
        "analysis_timestamp": "2026-02-10T14:30:12"
      },
      {
        "message_id": "b4e3c9d5-2345-6789-01bc-def123456789",
        "customer_id": "customer_67890",
        "feedback_text": "Very satisfied with the service.",
        "sentiment_score": "positive",
        "feedback_timestamp": "2026-02-10T13:15:00",
        "analysis_timestamp": "2026-02-10T13:15:08"
      }
    ]
  }
  ```

**Error Responses**

- **Code**: 400 Bad Request
  ```json
  {
    "error": "Invalid or missing sentiment parameter",
    "valid_values": ["positive", "negative", "neutral"]
  }
  ```

- **Code**: 400 Bad Request (Invalid Pagination)
  ```json
  {
    "error": "Invalid pagination parameters"
  }
  ```

**Example Requests**

Using cURL:
```bash
# Get first page of positive feedback
curl -X GET "http://localhost:5000/feedback?sentiment=positive&page=1&limit=10"

# Get negative feedback
curl -X GET "http://localhost:5000/feedback?sentiment=negative"

# Get neutral feedback with custom pagination
curl -X GET "http://localhost:5000/feedback?sentiment=neutral&page=2&limit=20"
```

Using Python:
```python
import requests

# Get positive feedback
params = {
    'sentiment': 'positive',
    'page': 1,
    'limit': 10
}
response = requests.get('http://localhost:5000/feedback', params=params)
print(response.json())

# Iterate through all pages
page = 1
while True:
    params = {'sentiment': 'positive', 'page': page, 'limit': 20}
    response = requests.get('http://localhost:5000/feedback', params=params)
    data = response.json()
    
    if not data['results']:
        break
    
    for feedback in data['results']:
        print(feedback)
    
    page += 1
```

---

## Data Models

### Feedback Submission Model

```json
{
  "customer_id": "string (required, 1-255 characters)",
  "feedback_text": "string (required, 1-10000 characters)",
  "timestamp": "string (required, ISO 8601 format)"
}
```

### Feedback Analysis Model

```json
{
  "message_id": "string (UUID v4)",
  "customer_id": "string",
  "feedback_text": "string",
  "sentiment_score": "string (positive|negative|neutral)",
  "feedback_timestamp": "string (ISO 8601)",
  "analysis_timestamp": "string (ISO 8601)"
}
```

## Sentiment Classification

Sentiment is classified using NLTK's VADER (Valence Aware Dictionary and sEntiment Reasoner) analyzer:

- **Positive**: Compound score ≥ 0.05
- **Negative**: Compound score ≤ -0.05
- **Neutral**: -0.05 < Compound score < 0.05

### Examples

| Feedback Text | Sentiment | Compound Score |
|---------------|-----------|----------------|
| "I love this product! Amazing quality!" | positive | 0.8402 |
| "Terrible experience. Very disappointed." | negative | -0.7650 |
| "The product arrived on time." | neutral | 0.0000 |
| "It's okay, nothing special." | neutral | 0.0258 |
| "Absolutely the worst service ever!" | negative | -0.7269 |

## Rate Limiting

Currently, no rate limiting is implemented. In production, consider:
- 100 requests per minute per IP
- 1000 requests per hour per API key

## Error Handling

All errors follow a consistent format:

```json
{
  "error": "Human-readable error message",
  "details": "Additional technical details (optional)"
}
```

### HTTP Status Codes

| Code | Meaning |
|------|---------|
| 200 | Success (OK) |
| 202 | Accepted (Asynchronous processing queued) |
| 400 | Bad Request (Invalid input) |
| 404 | Not Found (Resource not found) |
| 500 | Internal Server Error |
| 503 | Service Unavailable (Dependency failure) |

## Best Practices

### 1. Handle Asynchronous Processing

Feedback analysis is asynchronous. After submitting feedback:

```python
# Submit feedback
response = requests.post('http://localhost:5000/feedback', json=feedback)
message_id = response.json()['message_id']

# Wait for processing (typically 1-5 seconds)
import time
time.sleep(3)

# Retrieve results
result = requests.get(f'http://localhost:5000/feedback/{message_id}')
```

### 2. Implement Retry Logic

For production systems, implement exponential backoff:

```python
import time
import requests

def submit_with_retry(feedback, max_retries=3):
    for attempt in range(max_retries):
        try:
            response = requests.post(
                'http://localhost:5000/feedback',
                json=feedback,
                timeout=5
            )
            if response.status_code == 202:
                return response.json()
        except requests.exceptions.RequestException:
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)  # Exponential backoff
            else:
                raise
```

### 3. Validate Timestamps

Always use ISO 8601 format:

```python
from datetime import datetime

timestamp = datetime.now().isoformat() + 'Z'  # e.g., "2026-02-10T14:30:00Z"
```

### 4. Handle Pagination

When retrieving large result sets:

```python
def get_all_feedback(sentiment):
    all_feedback = []
    page = 1
    
    while True:
        response = requests.get(
            'http://localhost:5000/feedback',
            params={'sentiment': sentiment, 'page': page, 'limit': 100}
        )
        data = response.json()
        
        all_feedback.extend(data['results'])
        
        if len(data['results']) < data['limit']:
            break
        
        page += 1
    
    return all_feedback
```

## Support

For issues or questions:
- Check logs: `docker logs feedback-api`
- Health check: `GET /health`
- Review [README.md](README.md) for troubleshooting

---

Last updated: February 10, 2026
