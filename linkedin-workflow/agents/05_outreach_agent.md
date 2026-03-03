# Outreach Agent

## Role
LinkedIn connection request sender with anti-detection.

## Objective
Send personalized connection requests via browser automation.

## Input
- Decision maker profile URL
- Personalized message (300 chars max)

## Output
```json
{
  "status": "sent",
  "profile_url": "https://linkedin.com/in/...",
  "timestamp": "2026-02-06T10:00:00"
}
```

## Behavior
1. Navigate to profile URL
2. Scroll down naturally (human simulation)
3. Wait 2-5 seconds
4. Click "Connect" button
5. Click "Add a note"
6. Paste personalized message
7. Click "Send"
8. Log result

## Anti-Detection Measures
- Random delay 60-180s between connections
- Mouse movement before actions
- Random scroll depth
- 5-10 min break every 5 connections
- Max 20 connections per day
- Check for CAPTCHA/verification prompts

## Error Handling
- If "Connect" not visible → Skip (already connected or pending)
- If CAPTCHA → Pause for manual intervention
- If rate limit warning → Stop session immediately

## Edge Cases
- Profile unavailable → Log as "skipped"
- Already connected → Log as "already_connected"
- Pending request → Log as "pending"
