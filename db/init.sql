CREATE DATABASE IF NOT EXISTS feedback_db;
USE feedback_db;

CREATE TABLE IF NOT EXISTS feedback_analysis (
    message_id VARCHAR(36) PRIMARY KEY,
    customer_id VARCHAR(255) NOT NULL,
    feedback_text TEXT NOT NULL,
    sentiment_score VARCHAR(50) NOT NULL,
    feedback_timestamp DATETIME NOT NULL,
    analysis_timestamp DATETIME NOT NULL,
    INDEX idx_customer_id (customer_id),
    INDEX idx_sentiment (sentiment_score),
    INDEX idx_feedback_timestamp (feedback_timestamp)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
