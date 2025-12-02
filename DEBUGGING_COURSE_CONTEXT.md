# Debugging Course Context Agent

## Overview
I've added comprehensive logging to help you verify that the CourseContentAgent is working correctly and retrieving course information.

## Steps to Debug

### 1. Restart the Bench Server
After adding the logging, restart the server to load the updated code:

```bash
cd ../../  # Go to frappe-bench root
bench restart
```

### 2. Send a Test Message
1. Go to your AI Assistant tab in your profile
2. Send a message like "What courses am I taking?"
3. Wait for the response

### 3. Check the Error Logs

The logging uses Frappe's error log system. Here's how to check it:

#### Option A: Via Frappe Desk UI
1. Open Frappe desk: `http://learning.agentic:8000/app`
2. Search for "Error Log" in the search bar
3. Click on "Error Log" to see the list
4. Look for recent logs with these titles:
   - **"API Debug"** - Confirms agent registration
   - **"Course Context Debug"** - Shows enrollments found and final context
   - **"Chat Context Debug"** - Confirms context sent to LLM

#### Option B: Via Frappe Console
```bash
cd ../../  # Go to frappe-bench root
bench --site learning.agentic console
```

Then in the Python console:
```python
# Get recent debug logs
import frappe

# Check API debug logs
api_logs = frappe.get_all(
    "Error Log",
    filters={"error": ["like", "%API Debug%"]},
    fields=["name", "error", "creation"],
    order_by="creation desc",
    limit=5
)

for log in api_logs:
    print(f"\n=== {log.creation} ===")
    print(log.error)

# Check course context logs
course_logs = frappe.get_all(
    "Error Log",
    filters={"error": ["like", "%Course Context Debug%"]},
    fields=["name", "error", "creation"],
    order_by="creation desc",
    limit=5
)

for log in course_logs:
    print(f"\n=== {log.creation} ===")
    print(log.error)

# Check chat context logs
chat_logs = frappe.get_all(
    "Error Log",
    filters={"error": ["like", "%Chat Context Debug%"]},
    fields=["name", "error", "creation"],
    order_by="creation desc",
    limit=5
)

for log in chat_logs:
    print(f"\n=== {log.creation} ===")
    print(log.error)
```

#### Option C: Via Command Line
```bash
cd ../../  # Go to frappe-bench root

# Check error log database directly
bench --site learning.agentic mariadb

# Then in MySQL:
SELECT creation, error
FROM `tabError Log`
WHERE error LIKE '%Course Context Debug%'
ORDER BY creation DESC
LIMIT 5\G

SELECT creation, error
FROM `tabError Log`
WHERE error LIKE '%API Debug%'
ORDER BY creation DESC
LIMIT 5\G
```

## What to Look For

### 1. API Debug Log
Should appear after every message you send:
```
API: Registered CourseContentAgent for user your@email.com
```

**If you DON'T see this**: The code didn't load properly. Try:
- `bench restart`
- Clear cache: `bench --site learning.agentic clear-cache`

### 2. Course Context Debug - Enrollments
Should show how many courses you're enrolled in:
```
CourseContentAgent: Found 3 enrollments for user your@email.com
```

**If it shows 0 enrollments**: You're not enrolled in any courses. Enroll in a course first!

**To check your enrollments manually**:
```python
# In Frappe console
import frappe
enrollments = frappe.get_all(
    "LMS Enrollment",
    filters={"member": frappe.session.user},
    fields=["name", "course", "progress"]
)
print(f"Found {len(enrollments)} enrollments:")
for e in enrollments:
    print(f"  - {e.course}: {e.progress}%")
```

### 3. Course Context Debug - Final Context
Should show the complete context being gathered:
```json
CourseContentAgent: Final context:
{
  "type": "course_content",
  "enrolled_courses": [
    {
      "title": "Introduction to Python",
      "name": "intro-python",
      "progress": 45,
      "current_lesson": "LESSON-0023",
      "current_lesson_title": "Functions and Methods",
      "role": "Student",
      "chapter_count": 10,
      "lesson_count": 45
    }
  ],
  "total_courses": 1,
  "in_progress_count": 1,
  "completed_count": 0
}
```

**If you see empty arrays**: There's an issue retrieving course data. Check:
- Do the courses exist?
- Is the DocType structure correct?
- Run: `bench --site learning.agentic migrate`

### 4. Chat Context Debug
Should confirm context is being sent to LLM:
```
ChatAgent: Sending 1 context(s) to LLM
```

**If you DON'T see this**: The agent context isn't being added. This means there's an issue in the agent registry.

## Common Issues and Solutions

### Issue 1: "Found 0 enrollments"
**Cause**: You're not enrolled in any courses.

**Solution**: Enroll in a course:
1. Go to the LMS courses page
2. Find a course
3. Click "Enroll" or "Join"

**Or create a test enrollment**:
```python
# In Frappe console
import frappe

# Create an enrollment
enrollment = frappe.get_doc({
    "doctype": "LMS Enrollment",
    "member": frappe.session.user,
    "course": "YOUR_COURSE_NAME",  # Replace with actual course name
    "member_type": "Student",
    "progress": 25
})
enrollment.insert()
frappe.db.commit()
print(f"Created enrollment: {enrollment.name}")
```

### Issue 2: Context shows but AI doesn't use it
**Cause**: The LLM might not be interpreting the JSON context properly.

**Solution**: Check the actual system prompt being sent. Add this logging:

```python
# In chat_agent.py, in _build_messages():
messages.append({"role": "system", "content": system_content})

# Add this line right after:
frappe.log_error(f"System prompt:\n{system_content}", "System Prompt Debug")
```

Then check if the course context is actually in the system prompt.

### Issue 3: Error in CourseContentAgent
**Cause**: Issue retrieving course data.

**Check error logs**:
```python
# In Frappe console
import frappe
errors = frappe.get_all(
    "Error Log",
    filters={"error": ["like", "%CourseContentAgent Error%"]},
    fields=["name", "error", "creation"],
    order_by="creation desc",
    limit=5
)

for log in errors:
    print(f"\n=== {log.creation} ===")
    print(log.error)
```

### Issue 4: Agent not registered
**Cause**: Import error or code not loading.

**Test manually**:
```python
# In Frappe console
from lms.lms.agents.chat_agent import ChatAgent, CourseContentAgent

agent = ChatAgent()
course_agent = CourseContentAgent()
agent.register_agent(course_agent)

# Verify registration
print(f"Registered agents: {list(agent.registry.agents.keys())}")
# Should show: ['course_content_agent']

# Test getting context
context = course_agent.get_context(frappe.session.user, {})
print(f"Context: {context}")
```

## Manual Test of Full Flow

Here's how to manually test the entire flow:

```python
# In Frappe console
import frappe
from lms.lms.agents.chat_agent import ChatAgent, CourseContentAgent

# Create agent
agent = ChatAgent()

# Register course agent
course_agent = CourseContentAgent()
agent.register_agent(course_agent)

# Build context
context = {
    "session_id": "test",
    "conversation_history": []
}

# Process a message
message = "What courses am I taking?"
response = agent.process(message, context)

print(f"\nResponse: {response}")
```

## Expected Flow

When everything is working, here's what should happen:

1. **User sends message** → `send_chat_message()` API is called
2. **API Debug log appears** → "Registered CourseContentAgent"
3. **CourseContentAgent.get_context()** is called
4. **First Course Context log** → "Found X enrollments"
5. **Agent queries courses** → Gets titles, progress, lessons
6. **Second Course Context log** → "Final context: {...}"
7. **ChatAgent._build_messages()** is called
8. **Chat Context log** → "Sending 1 context(s) to LLM"
9. **LLM receives system prompt** → Including course context JSON
10. **LLM generates response** → Using the course information
11. **Response returned** → Should mention actual courses

## Removing Debug Logs

Once you've confirmed everything works, you can remove the debug logs:

1. Open `lms/lms/agents/chat_agent.py`
2. Remove or comment out all `frappe.log_error()` calls with "Debug" in the title
3. Do the same in `lms/lms/api.py`
4. Restart: `bench restart`

Or keep them and just change to use `frappe.logger()` for less intrusive logging:

```python
# Instead of:
frappe.log_error("message", "Debug")

# Use:
import logging
logger = logging.getLogger(__name__)
logger.info("message")
```

## Quick Checklist

- [ ] Bench server restarted after adding logging
- [ ] Sent a test message through AI Assistant
- [ ] Checked Error Log for "API Debug" entries
- [ ] Checked Error Log for "Course Context Debug" entries
- [ ] Verified you have enrollments: `frappe.get_all("LMS Enrollment", {"member": frappe.session.user})`
- [ ] Verified course context contains data (not empty arrays)
- [ ] Checked "Chat Context Debug" to confirm context sent to LLM
- [ ] Tested manually in console if needed

## Next Steps

After confirming the agent is working:

1. **If context is empty**: Enroll in some courses first
2. **If context has data but AI doesn't use it**: The LLM needs better prompting or the context format needs adjustment
3. **If you see errors**: Check the specific error message and troubleshoot that DocType/field

---

Let me know what you find in the logs and I can help troubleshoot further!
