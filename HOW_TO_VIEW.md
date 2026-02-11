# FeedbackStream - HOW TO SEE IT RUNNING LIVE

## 🎯 QUICK ACCESS POINTS

### **API Endpoints**
```
Health Check:        http://localhost:5000/health
Submit Feedback:     POST http://localhost:5000/feedback
Get Result:          GET http://localhost:5000/feedback/{message_id}
Filter by Sentiment: GET http://localhost:5000/feedback?sentiment=positive
```

### **Database Access**
```
Host:     localhost
Port:     3306
User:     root
Password: root_password
Database: feedback_db
```

### **Message Queue**
```
Kafka: localhost:9092
Topic: customer_feedback_events
```

---

## 📱 HOW TO SEE IT IN ACTION (4 WAYS)

### **WAY 1: PowerShell Commands (Easiest)**

```powershell
# ✅ Step 1: See if API is alive
Invoke-RestMethod http://localhost:5000/health -Method GET

# ✅ Step 2: Submit feedback
$feedback = @{
    customer_id = "user_123"
    feedback_text = "Great product!"
    timestamp = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
} | ConvertTo-Json

$response = Invoke-RestMethod http://localhost:5000/feedback `
    -Method POST `
    -Body $feedback `
    -ContentType "application/json"

$messageId = $response.message_id

# ✅ Step 3: Wait 2 seconds for worker to process
Start-Sleep -Seconds 2

# ✅ Step 4: See the result
Invoke-RestMethod "http://localhost:5000/feedback/$messageId" -Method GET
```

---

### **WAY 2: Browser (Visual)**

1. **Check Health:** Open browser → `http://localhost:5000/health`
2. **See All Positive:** `http://localhost:5000/feedback?sentiment=positive`
3. **See All Negative:** `http://localhost:5000/feedback?sentiment=negative`
4. **See All Neutral:** `http://localhost:5000/feedback?sentiment=neutral`

---

### **WAY 3: View Logs in Real-Time**

```bash
# ✅ Watch Worker processing messages
docker logs -f feedback-worker

# Output will show:
# - Received message
# - Analyzed sentiment
# - Stored in database

# ✅ Watch API receiving requests
docker logs -f feedback-api

# Output will show:
# - POST requests
# - GET requests
# - Responses sent
```

---

### **WAY 4: Database Query**

```bash
# Connect to MySQL
docker exec -it mysql mysql -u root -proot_password feedback_db

# Inside MySQL:
SELECT * FROM feedback_analysis;

# See specific sentiment
SELECT * FROM feedback_analysis WHERE sentiment_score = 'positive';

# Count by sentiment
SELECT sentiment_score, COUNT(*) FROM feedback_analysis GROUP BY sentiment_score;
```

---

## 🔍 WHAT YOU'LL SEE

### **In PowerShell/Browser:**
```json
{
  "analysis_timestamp": "2026-02-11T18:17:57",
  "customer_id": "user_123",
  "feedback_text": "Great product!",
  "feedback_timestamp": "2026-02-11T18:17:56",
  "message_id": "5fbdb66e-8d3a-4c2d-9754-ef243048fcba",
  "sentiment_score": "positive"
}
```

### **In Worker Logs:**
```
2026-02-11 18:17:56 - Processing feedback message 5fbdb66e...
2026-02-11 18:17:57 - Successfully processed message 5fbdb66e with sentiment: positive
2026-02-11 18:17:57 - Successfully stored analysis for message 5fbdb66e
```

### **In API Logs:**
```
2026-02-11 18:17:56 - POST /feedback - Published feedback 5fbdb66e to Kafka
2026-02-11 18:17:57 - GET /feedback/5fbdb66e - Retrieved result from database
```

---

## 💻 SUGGESTED ORDER TO SEE EVERYTHING

### **First Time Viewing:**
1. **Terminal 1:** Open logs
   ```bash
   docker logs -f feedback-worker
   ```

2. **Terminal 2:** Submit feedback
   ```bash
   # Run PowerShell commands from WAY 1
   ```

3. **Watch Terminal 1:** See worker processing in real-time!

---

## 🚀 COMMON TASKS

### **Test with Multiple Feedbacks**
```powershell
$feedback_texts = @(
    "This is the best product ever!",
    "Terrible, waste of money",
    "It's okay, works as expected"
)

foreach ($text in $feedback_texts) {
    $feedback = @{
        customer_id = "test_user_$(Get-Random)"
        feedback_text = $text
        timestamp = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
    } | ConvertTo-Json

    Invoke-RestMethod http://localhost:5000/feedback `
        -Method POST `
        -Body $feedback `
        -ContentType "application/json" | Out-Null
    
    Write-Host "Submitted: $text"
    Start-Sleep -Seconds 1
}
```

### **View All Data**
```bash
# In MySQL
sqlite> SELECT customer_id, feedback_text, sentiment_score FROM feedback_analysis;
```

### **Real-Time Monitoring Dashboard**
```bash
# Watch all services
docker stats

# Watch just worker CPU
docker stats feedback-worker
```

---

## 📊 SYSTEM ARCHITECTURE VISUALIZATION

```
┌──────────────────────┐
│   Your PowerShell    │
│   or Browser         │
└──────────┬───────────┘
           │ HTTP Request
           ▼
┌──────────────────────────────┐
│   Flask API (localhost:5000) │ ◄─ See responses here
│   - Validates input          │
│   - Produces to Kafka        │
└──────────┬───────────────────┘
           │ Publishes Message
           ▼
┌──────────────────────────────┐
│   Kafka (localhost:9092)     │
│   - Message Queue            │
│   - Topic: customer_feedback  │
└──────────┬───────────────────┘
           │ Consumes Message
           ▼
┌──────────────────────────────┐
│  Worker (background)         │ ◄─ Watch logs here
│  - Analyzes sentiment        │
│  - VADER NLTK                │
└──────────┬───────────────────┘
           │ Saves Result
           ▼
┌──────────────────────────────┐
│   MySQL (localhost:3306)     │ ◄─ Query database here
│   - Persists feedback        │
│   - Stores sentiment scores  │
└──────────────────────────────┘
```

---

## ✅ QUICK START CHECKLIST

- [ ] Services running? → `docker ps`
- [ ] API healthy? → `http://localhost:5000/health`
- [ ] Terminal open for logs? → `docker logs -f feedback-worker`
- [ ] Ready to submit? → Use PowerShell commands above
- [ ] Submitted feedback? → Check logs for processing
- [ ] Retrieved result? → See sentiment detected
- [ ] Check database? → Use MySQL commands

---

**Everything is working!** Pick any of the 4 ways above and start exploring! 🚀
