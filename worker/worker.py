from kafka import KafkaConsumer
from kafka.errors import KafkaError
import json
import os
import logging
import time
import pymysql
from datetime import datetime
from nltk.sentiment.vader import SentimentIntensityAnalyzer
import nltk

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configuration from environment variables
KAFKA_BROKER = os.getenv('KAFKA_BROKER', 'kafka:9092')
MYSQL_HOST = os.getenv('MYSQL_HOST', 'mysql')
MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'feedback_db')
MYSQL_USER = os.getenv('MYSQL_USER', 'root')
MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', 'root_password')

# Download NLTK data if not already present
try:
    nltk.data.find('sentiment/vader_lexicon.zip')
    logger.info("VADER lexicon already downloaded")
except LookupError:
    logger.info("Downloading VADER lexicon...")
    nltk.download('vader_lexicon')
    logger.info("VADER lexicon downloaded successfully")

# Initialize sentiment analyzer
analyzer = SentimentIntensityAnalyzer()

def get_db_connection():
    """Create and return a database connection with retry logic"""
    max_retries = 5
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            connection = pymysql.connect(
                host=MYSQL_HOST,
                user=MYSQL_USER,
                password=MYSQL_PASSWORD,
                database=MYSQL_DATABASE,
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor
            )
            logger.info(f"Successfully connected to MySQL at {MYSQL_HOST}")
            return connection
        except pymysql.Error as e:
            retry_count += 1
            logger.warning(f"Failed to connect to MySQL (attempt {retry_count}/{max_retries}): {e}")
            if retry_count < max_retries:
                time.sleep(3)
            else:
                logger.error("Max retries reached. Could not connect to MySQL.")
                raise

def analyze_sentiment(text):
    """
    Analyze sentiment of the given text using VADER
    
    Returns:
        str: 'positive', 'negative', or 'neutral'
    """
    try:
        scores = analyzer.polarity_scores(text)
        compound_score = scores['compound']
        
        # Classify based on compound score
        if compound_score >= 0.05:
            return 'positive'
        elif compound_score <= -0.05:
            return 'negative'
        else:
            return 'neutral'
    except Exception as e:
        logger.error(f"Error analyzing sentiment: {e}")
        return 'neutral'  # Default to neutral on error

def store_feedback_analysis(feedback_data, sentiment):
    """
    Store feedback analysis in MySQL database with idempotent insert
    
    Args:
        feedback_data: Dictionary containing feedback information
        sentiment: Sentiment classification result
    """
    connection = None
    try:
        connection = get_db_connection()
        
        with connection.cursor() as cursor:
            # Check if message already exists (idempotency check)
            check_sql = "SELECT message_id FROM feedback_analysis WHERE message_id = %s"
            cursor.execute(check_sql, (feedback_data['message_id'],))
            existing = cursor.fetchone()
            
            if existing:
                logger.info(f"Message {feedback_data['message_id']} already processed. Skipping duplicate.")
                return True
            
            # Parse feedback timestamp
            timestamp_str = feedback_data['feedback_timestamp'].replace('Z', '+00:00')
            feedback_timestamp = datetime.fromisoformat(timestamp_str)
            
            # Insert new feedback analysis
            insert_sql = """
                INSERT INTO feedback_analysis 
                (message_id, customer_id, feedback_text, sentiment_score, 
                 feedback_timestamp, analysis_timestamp)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            
            cursor.execute(insert_sql, (
                feedback_data['message_id'],
                feedback_data['customer_id'],
                feedback_data['feedback_text'],
                sentiment,
                feedback_timestamp,
                datetime.now()
            ))
            
            connection.commit()
            logger.info(f"Successfully stored analysis for message {feedback_data['message_id']} with sentiment: {sentiment}")
            return True
            
    except pymysql.Error as e:
        logger.error(f"Database error while storing feedback: {e}")
        if connection:
            connection.rollback()
        return False
    except Exception as e:
        logger.error(f"Unexpected error while storing feedback: {e}")
        if connection:
            connection.rollback()
        return False
    finally:
        if connection:
            connection.close()

def process_feedback_message(message):
    """
    Process a single feedback message: analyze sentiment and store results
    
    Args:
        message: Kafka message containing feedback data
    """
    try:
        feedback_data = message.value
        
        # Validate message structure
        required_fields = ['message_id', 'customer_id', 'feedback_text', 'feedback_timestamp']
        missing_fields = [field for field in required_fields if field not in feedback_data]
        
        if missing_fields:
            logger.error(f"Malformed message missing fields {missing_fields}: {feedback_data}")
            return
        
        logger.info(f"Processing feedback message {feedback_data['message_id']} from customer {feedback_data['customer_id']}")
        
        # Perform sentiment analysis
        sentiment = analyze_sentiment(feedback_data['feedback_text'])
        
        # Store results in database
        success = store_feedback_analysis(feedback_data, sentiment)
        
        if success:
            logger.info(f"Successfully processed message {feedback_data['message_id']}")
        else:
            logger.warning(f"Failed to process message {feedback_data['message_id']}")
            
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse message JSON: {e}")
    except KeyError as e:
        logger.error(f"Missing expected field in message: {e}")
    except Exception as e:
        logger.error(f"Unexpected error processing message: {e}")

def initialize_kafka_consumer():
    """Initialize and return Kafka consumer with retry logic"""
    max_retries = 10
    retry_count = 0
    
    while retry_count < max_retries:
        try:
            consumer = KafkaConsumer(
                'customer_feedback_events',
                bootstrap_servers=[KAFKA_BROKER],
                auto_offset_reset='earliest',
                enable_auto_commit=True,
                group_id='sentiment_analyzer_group',
                value_deserializer=lambda x: json.loads(x.decode('utf-8')),
                max_poll_records=10
            )
            logger.info(f"Successfully connected to Kafka consumer at {KAFKA_BROKER}")
            return consumer
        except KafkaError as e:
            retry_count += 1
            logger.warning(f"Failed to initialize Kafka consumer (attempt {retry_count}/{max_retries}): {e}")
            if retry_count < max_retries:
                time.sleep(5)
            else:
                logger.error("Max retries reached. Could not initialize Kafka consumer.")
                raise

def main():
    """Main worker loop"""
    logger.info("Starting Feedback Worker Service...")
    
    # Initialize Kafka consumer
    consumer = initialize_kafka_consumer()
    
    logger.info("Worker is ready and listening for messages...")
    
    try:
        # Continuously poll for messages
        for message in consumer:
            process_feedback_message(message)
            
    except KeyboardInterrupt:
        logger.info("Received shutdown signal. Closing consumer...")
    except Exception as e:
        logger.error(f"Fatal error in worker main loop: {e}")
    finally:
        consumer.close()
        logger.info("Worker service shut down gracefully")

if __name__ == '__main__':
    main()
