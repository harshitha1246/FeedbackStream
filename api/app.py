from flask import Flask, request, jsonify
from flask_cors import CORS
from kafka import KafkaProducer
from kafka.errors import KafkaError
import uuid
import json
import os
import logging
from datetime import datetime
import pymysql
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Enable CORS for all routes
CORS(app, resources={r"/*": {"origins": "*"}})

# Configuration from environment variables
KAFKA_BROKER = os.getenv('KAFKA_BROKER', 'kafka:9092')
MYSQL_HOST = os.getenv('MYSQL_HOST', 'mysql')
MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'feedback_db')
MYSQL_USER = os.getenv('MYSQL_USER', 'root')
MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', 'root_password')

# Initialize Kafka producer with retry logic
producer = None

def get_kafka_producer():
    """Initialize and return Kafka producer with connection retry"""
    global producer
    if producer is None:
        max_retries = 5
        retry_count = 0
        while retry_count < max_retries:
            try:
                producer = KafkaProducer(
                    bootstrap_servers=KAFKA_BROKER,
                    value_serializer=lambda v: json.dumps(v).encode('utf-8'),
                    acks='all',
                    retries=3,
                    max_in_flight_requests_per_connection=1
                )
                logger.info(f"Successfully connected to Kafka at {KAFKA_BROKER}")
                return producer
            except KafkaError as e:
                retry_count += 1
                logger.warning(f"Failed to connect to Kafka (attempt {retry_count}/{max_retries}): {e}")
                if retry_count < max_retries:
                    time.sleep(2)
                else:
                    logger.error("Max retries reached. Could not connect to Kafka.")
                    raise
    return producer

def get_db_connection():
    """Create and return a database connection"""
    try:
        connection = pymysql.connect(
            host=MYSQL_HOST,
            user=MYSQL_USER,
            password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE,
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        return connection
    except pymysql.Error as e:
        logger.error(f"Database connection error: {e}")
        raise

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Check Kafka connection
        prod = get_kafka_producer()
        
        # Check database connection
        conn = get_db_connection()
        conn.close()
        
        return jsonify({
            'status': 'healthy',
            'kafka': 'connected',
            'database': 'connected'
        }), 200
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 503

@app.route('/feedback', methods=['POST'])
def submit_feedback():
    """
    Submit customer feedback for processing
    
    Expected JSON payload:
    {
        "customer_id": "string",
        "feedback_text": "string",
        "timestamp": "ISO 8601 timestamp"
    }
    """
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data:
            return jsonify({'error': 'Request body must be JSON'}), 400
        
        required_fields = ['customer_id', 'feedback_text', 'timestamp']
        missing_fields = [field for field in required_fields if field not in data]
        
        if missing_fields:
            return jsonify({
                'error': 'Missing required fields',
                'missing': missing_fields
            }), 400
        
        # Validate field types and content
        if not isinstance(data['customer_id'], str) or not data['customer_id'].strip():
            return jsonify({'error': 'customer_id must be a non-empty string'}), 400
        
        if not isinstance(data['feedback_text'], str) or not data['feedback_text'].strip():
            return jsonify({'error': 'feedback_text must be a non-empty string'}), 400
        
        # Validate timestamp format (ISO 8601)
        try:
            # Handle both with and without 'Z' suffix
            timestamp_str = data['timestamp'].replace('Z', '+00:00')
            parsed_timestamp = datetime.fromisoformat(timestamp_str)
        except (ValueError, AttributeError) as e:
            return jsonify({
                'error': 'Invalid timestamp format. Expected ISO 8601 format',
                'example': '2026-02-10T12:00:00Z'
            }), 400
        
        # Generate unique message ID
        message_id = str(uuid.uuid4())
        
        # Prepare feedback event
        feedback_event = {
            'message_id': message_id,
            'customer_id': data['customer_id'].strip(),
            'feedback_text': data['feedback_text'].strip(),
            'feedback_timestamp': data['timestamp']
        }
        
        # Publish to Kafka
        try:
            prod = get_kafka_producer()
            future = prod.send('customer_feedback_events', feedback_event)
            
            # Wait for acknowledgment with timeout
            record_metadata = future.get(timeout=10)
            
            logger.info(f"Published feedback {message_id} to Kafka topic: {record_metadata.topic}, partition: {record_metadata.partition}")
            
            return jsonify({
                'message': 'Feedback received for processing',
                'message_id': message_id
            }), 202
            
        except KafkaError as e:
            logger.error(f"Failed to publish to Kafka: {e}")
            return jsonify({
                'error': 'Failed to queue feedback for processing',
                'details': str(e)
            }), 503
            
    except Exception as e:
        logger.error(f"Unexpected error in submit_feedback: {e}")
        return jsonify({
            'error': 'Internal server error',
            'details': str(e)
        }), 500

@app.route('/feedback/<message_id>', methods=['GET'])
def get_feedback(message_id):
    """
    Retrieve feedback analysis by message_id
    """
    try:
        # Validate UUID format
        try:
            uuid.UUID(message_id)
        except ValueError:
            return jsonify({'error': 'Invalid message_id format'}), 400
        
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                sql = """
                    SELECT message_id, customer_id, feedback_text, 
                           sentiment_score, feedback_timestamp, analysis_timestamp
                    FROM feedback_analysis 
                    WHERE message_id = %s
                """
                cursor.execute(sql, (message_id,))
                result = cursor.fetchone()
                
                if result:
                    # Convert datetime objects to ISO format strings
                    result['feedback_timestamp'] = result['feedback_timestamp'].isoformat()
                    result['analysis_timestamp'] = result['analysis_timestamp'].isoformat()
                    
                    return jsonify(result), 200
                else:
                    return jsonify({
                        'error': 'Feedback not found',
                        'message_id': message_id
                    }), 404
        finally:
            connection.close()
            
    except pymysql.Error as e:
        logger.error(f"Database error in get_feedback: {e}")
        return jsonify({
            'error': 'Database error',
            'details': str(e)
        }), 500
    except Exception as e:
        logger.error(f"Unexpected error in get_feedback: {e}")
        return jsonify({
            'error': 'Internal server error',
            'details': str(e)
        }), 500

@app.route('/feedback', methods=['GET'])
def get_feedback_by_sentiment():
    """
    Retrieve feedback filtered by sentiment
    
    Query parameters:
    - sentiment: positive/negative/neutral (required)
    - page: page number (default: 1)
    - limit: results per page (default: 10, max: 100)
    """
    try:
        sentiment = request.args.get('sentiment', '').lower()
        
        # Validate sentiment parameter
        valid_sentiments = ['positive', 'negative', 'neutral']
        if sentiment not in valid_sentiments:
            return jsonify({
                'error': 'Invalid or missing sentiment parameter',
                'valid_values': valid_sentiments
            }), 400
        
        # Pagination parameters
        try:
            page = int(request.args.get('page', 1))
            limit = int(request.args.get('limit', 10))
            
            if page < 1:
                page = 1
            if limit < 1 or limit > 100:
                limit = 10
                
        except ValueError:
            return jsonify({'error': 'Invalid pagination parameters'}), 400
        
        offset = (page - 1) * limit
        
        connection = get_db_connection()
        try:
            with connection.cursor() as cursor:
                # Get total count
                count_sql = """
                    SELECT COUNT(*) as total 
                    FROM feedback_analysis 
                    WHERE sentiment_score = %s
                """
                cursor.execute(count_sql, (sentiment,))
                total = cursor.fetchone()['total']
                
                # Get paginated results
                sql = """
                    SELECT message_id, customer_id, feedback_text, 
                           sentiment_score, feedback_timestamp, analysis_timestamp
                    FROM feedback_analysis 
                    WHERE sentiment_score = %s
                    ORDER BY analysis_timestamp DESC
                    LIMIT %s OFFSET %s
                """
                cursor.execute(sql, (sentiment, limit, offset))
                results = cursor.fetchall()
                
                # Convert datetime objects to ISO format
                for result in results:
                    result['feedback_timestamp'] = result['feedback_timestamp'].isoformat()
                    result['analysis_timestamp'] = result['analysis_timestamp'].isoformat()
                
                return jsonify({
                    'sentiment': sentiment,
                    'total': total,
                    'page': page,
                    'limit': limit,
                    'results': results
                }), 200
        finally:
            connection.close()
            
    except pymysql.Error as e:
        logger.error(f"Database error in get_feedback_by_sentiment: {e}")
        return jsonify({
            'error': 'Database error',
            'details': str(e)
        }), 500
    except Exception as e:
        logger.error(f"Unexpected error in get_feedback_by_sentiment: {e}")
        return jsonify({
            'error': 'Internal server error',
            'details': str(e)
        }), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    logger.info("Starting Feedback API service...")
    app.run(host='0.0.0.0', port=5000, debug=False)
