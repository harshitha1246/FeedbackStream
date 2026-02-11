# FeedbackStream - Event-Driven Customer Feedback Analysis Service

An event-driven microservice for real-time customer feedback analysis using Apache Kafka, Flask, and NLTK sentiment analysis.

## 📋 Project Overview

FeedbackStream is a scalable, event-driven architecture designed to efficiently process customer feedback at scale. The system decouples feedback ingestion from processing, allowing rapid API responses while performing asynchronous sentiment analysis through dedicated worker services. This architecture ensures high availability, scalability, and resilience against traffic spikes.

### Key Features

- **Asynchronous Processing**: Feedback ingestion and analysis are completely decoupled via Kafka
- **Real-time Sentiment Analysis**: Uses NLTK's VADER analyzer for sentiment classification
- **Idempotent Processing**: Prevents duplicate processing of the same feedback
- **Scalable Architecture**: Independent scaling of API and worker services
- **Comprehensive API**: RESTful endpoints for submission and retrieval
- **Containerized Deployment**: Complete Docker Compose orchestration

## 🏗️ Architecture

```
┌──────────────┐         ┌──────────────┐         ┌──────────────┐
│              │         │              │         │              │
│   Client     │────────▶│  Flask API   │────────▶│    Kafka     │
│              │  POST   │              │ Produce │   Broker     │
└──────────────┘         └──────────────┘         └──────┬───────┘
                                │                         │
                                │ GET                     │ Subscribe
                                ▼                         ▼
                         ┌──────────────┐         ┌──────────────┐
                         │              │         │              │
                         │    MySQL     │◀────────│    Worker    │
                         │   Database   │  Store  │   Service    │
                         │              │         │   (NLTK)     │
                         └──────────────┘         └──────────────┘
```

### Component Description

1. **Flask API**: REST API accepting feedback submissions and serving retrieval requests
2. **Apache Kafka**: Message broker enabling asynchronous event-driven processing
3. **Worker Service**: Consumes messages, performs sentiment analysis, stores results
4. **MySQL Database**: Persistent storage for feedback and analysis results
5. **Zookeeper**: Coordinates Kafka broker (required for Kafka operation)

## 🚀 Quick Start

### Prerequisites

- Docker (v20.10 or higher)
- Docker Compose (v2.0 or higher)
- 4GB RAM minimum
- Ports available: 5000, 9092, 2181, 3306

### Installation

1. **Clone the repository**
   ```bash
   git clone <your-repository-url>
   cd FeedbackStream
   ```

2. **Start all services**
   ```bash
   docker-compose up --build
   ```

   This command will:
   - Build the API and Worker Docker images
   - Pull Kafka, Zookeeper, and MySQL images
   - Initialize the database schema
   - Start all services with health checks

3. **Verify services are running**
   ```bash
   # Check API health
   curl http://localhost:5000/health
   
   # Expected response:
   # {"status":"healthy","kafka":"connected","database":"connected"}
   ```

### Stopping Services

```bash
docker-compose down

# To remove volumes and data:
docker-compose down -v
```

## 📡 API Documentation

### Base URL
```
http://localhost:5000
```

### Endpoints

#### 1. Submit Feedback

Submit customer feedback for asynchronous processing.

**Endpoint**: `POST /feedback`

**Request Body**:
```json
{
  "customer_id": "customer_12345",
  "feedback_text": "This product is amazing! I love it.",
  "timestamp": "2026-02-10T12:30:00Z"
}
```

**Response** (202 Accepted):
```json
{
  "message": "Feedback received for processing",
  "message_id": "a3f2b8c4-1234-5678-90ab-cdef12345678"
}
```

**Error Responses**:
- `400 Bad Request`: Missing or invalid fields
- `503 Service Unavailable`: Kafka connection failure

**Example using cURL**:
```bash
curl -X POST http://localhost:5000/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "customer_001",
    "feedback_text": "Great service and friendly staff!",
    "timestamp": "2026-02-10T14:30:00Z"
  }'
```

#### 2. Get Feedback by Message ID

Retrieve specific feedback and its sentiment analysis.

**Endpoint**: `GET /feedback/{message_id}`

**Response** (200 OK):
```json
{
  "message_id": "a3f2b8c4-1234-5678-90ab-cdef12345678",
  "customer_id": "customer_12345",
  "feedback_text": "This product is amazing! I love it.",
  "sentiment_score": "positive",
  "feedback_timestamp": "2026-02-10T12:30:00",
  "analysis_timestamp": "2026-02-10T12:30:15"
}
```

**Error Responses**:
- `400 Bad Request`: Invalid message_id format
- `404 Not Found`: Feedback not found

**Example using cURL**:
```bash
curl http://localhost:5000/feedback/a3f2b8c4-1234-5678-90ab-cdef12345678
```

#### 3. Get Feedback by Sentiment

Retrieve all feedback filtered by sentiment classification.

**Endpoint**: `GET /feedback?sentiment={sentiment}&page={page}&limit={limit}`

**Query Parameters**:
- `sentiment` (required): `positive`, `negative`, or `neutral`
- `page` (optional): Page number (default: 1)
- `limit` (optional): Results per page (default: 10, max: 100)

**Response** (200 OK):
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
      "feedback_text": "This product is amazing!",
      "sentiment_score": "positive",
      "feedback_timestamp": "2026-02-10T12:30:00",
      "analysis_timestamp": "2026-02-10T12:30:15"
    }
  ]
}
```

**Error Responses**:
- `400 Bad Request`: Invalid sentiment parameter

**Example using cURL**:
```bash
curl "http://localhost:5000/feedback?sentiment=positive&page=1&limit=5"
```

#### 4. Health Check

Check API service health and dependencies.

**Endpoint**: `GET /health`

**Response** (200 OK):
```json
{
  "status": "healthy",
  "kafka": "connected",
  "database": "connected"
}
```

## 🗄️ Database Schema

### Table: feedback_analysis

| Column | Type | Description |
|--------|------|-------------|
| message_id | VARCHAR(36) | Primary key, UUID |
| customer_id | VARCHAR(255) | Customer identifier |
| feedback_text | TEXT | Original feedback content |
| sentiment_score | VARCHAR(50) | Sentiment: positive/negative/neutral |
| feedback_timestamp | DATETIME | When feedback was submitted |
| analysis_timestamp | DATETIME | When analysis was completed |

**Indexes**:
- Primary key on `message_id`
- Index on `customer_id`
- Index on `sentiment_score`
- Index on `feedback_timestamp`

## 🔧 Configuration

Environment variables can be configured in `docker-compose.yml` or via `.env` file.

| Variable | Default | Description |
|----------|---------|-------------|
| KAFKA_BROKER | kafka:9092 | Kafka broker address |
| MYSQL_HOST | mysql | MySQL host address |
| MYSQL_DATABASE | feedback_db | Database name |
| MYSQL_USER | root | Database user |
| MYSQL_PASSWORD | root_password | Database password |

See `.env.example` for a complete list of configurable variables.

## 🔒 Design Decisions

### Why Kafka?

- **Decoupling**: API and worker services can scale independently
- **Reliability**: Messages are persisted; no data loss on worker failures
- **Scalability**: Multiple workers can consume from the same topic
- **Backpressure handling**: Queue absorbs traffic spikes

### Idempotency Strategy

The worker checks if a `message_id` exists before inserting. This prevents duplicate processing if:
- Kafka rebalances and reassigns partitions
- Worker restarts before committing offset
- Manual replay of messages

### Sentiment Analysis Choice

NLTK's VADER (Valence Aware Dictionary and sEntiment Reasoner):
- Pre-trained for social media and short text
- No training required
- Lightweight and fast
- Particularly good for customer feedback

### Error Handling

- **API**: Validates input, returns appropriate HTTP status codes
- **Worker**: Logs malformed messages, continues processing
- **Database**: Transactions ensure consistency
- **Kafka**: Retries and acknowledgment configured for reliability

## 🧪 Testing

### Manual Testing with cURL

1. **Submit feedback**:
```bash
curl -X POST http://localhost:5000/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "customer_id": "test_customer",
    "feedback_text": "Excellent product quality!",
    "timestamp": "2026-02-10T15:00:00Z"
  }'
```

2. **Wait a few seconds for processing**

3. **Retrieve by sentiment**:
```bash
curl "http://localhost:5000/feedback?sentiment=positive"
```

### Testing with Python

```python
import requests
import json

# Submit feedback
response = requests.post(
    'http://localhost:5000/feedback',
    json={
        'customer_id': 'customer_001',
        'feedback_text': 'The service was terrible!',
        'timestamp': '2026-02-10T15:00:00Z'
    }
)
print(response.json())
# {'message': 'Feedback received for processing', 'message_id': '...'}

# Retrieve specific feedback
message_id = response.json()['message_id']
result = requests.get(f'http://localhost:5000/feedback/{message_id}')
print(result.json())
```

## 📊 Monitoring

### View Logs

```bash
# API logs
docker logs feedback-api

# Worker logs
docker logs feedback-worker

# Kafka logs
docker logs kafka

# MySQL logs
docker logs mysql
```

### Check Service Status

```bash
docker-compose ps
```

## 🐛 Troubleshooting

### Services Won't Start

**Issue**: Containers exit immediately or fail health checks

**Solutions**:
- Ensure ports 5000, 9092, 2181, 3306 are available
- Check Docker has sufficient resources (4GB RAM minimum)
- View logs: `docker-compose logs <service-name>`

### API Returns 503 Errors

**Issue**: Cannot connect to Kafka or MySQL

**Solutions**:
- Wait for services to complete health checks (30-60 seconds)
- Verify services are healthy: `docker-compose ps`
- Restart services: `docker-compose restart`

### Worker Not Processing Messages

**Issue**: Feedback submitted but not appearing in database

**Solutions**:
- Check worker logs: `docker logs feedback-worker`
- Verify Kafka topic exists: 
  ```bash
  docker exec kafka kafka-topics.sh --bootstrap-server localhost:9092 --list
  ```
- Ensure worker is consuming: look for "Processing feedback message" in logs

### Database Connection Refused

**Issue**: API or worker cannot connect to MySQL

**Solutions**:
- MySQL may still be initializing; wait 30 seconds
- Check MySQL health: `docker exec mysql mysqladmin ping -h localhost -u root -proot_password`
- Verify init.sql ran successfully: check MySQL logs

## 🚀 Future Enhancements

- **Dead Letter Queue**: Handle permanently failed messages
- **Metrics Dashboard**: Prometheus + Grafana for monitoring
- **Authentication**: JWT-based API authentication
- **Advanced Analytics**: More sophisticated NLP models
- **Rate Limiting**: Prevent API abuse
- **Multiple Kafka Partitions**: Improved parallel processing
- **Caching Layer**: Redis for frequently accessed data

## 📝 Project Structure

```
FeedbackStream/
├── api/
│   ├── app.py                 # Flask application
│   ├── Dockerfile             # API container definition
│   └── requirements.txt       # Python dependencies
├── worker/
│   ├── worker.py              # Kafka consumer & sentiment analysis
│   ├── Dockerfile             # Worker container definition
│   └── requirements.txt       # Python dependencies
├── db/
│   └── init.sql               # Database schema initialization
├── tests/
│   └── (test files)
├── docker-compose.yml         # Service orchestration
├── .env.example               # Environment variables template
└── README.md                  # This file
```

## 📄 License

This project is created for educational purposes as part of a technical assessment.

## 👤 Author

Harshitha Pasumarthi

---

**Note**: This is a demonstration project showcasing event-driven architecture, microservices, and real-time data processing capabilities.
