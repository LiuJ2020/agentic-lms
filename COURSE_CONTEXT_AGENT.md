# Course Context Agent Implementation

## Overview
The CourseContentAgent is now fully implemented and automatically integrated into the chatbot. It provides the LLM with real-time information about the user's enrolled courses, progress, and current learning state.

## What It Does

The CourseContentAgent retrieves and provides the following context to the AI assistant:

### Course Information
For each enrolled course, the agent provides:
- **Course title** and internal name
- **Progress percentage** (0-100%)
- **Current lesson** the user is on (if any)
- **User's role** in the course (Student, Instructor, etc.)
- **Chapter count** - Total number of chapters in the course
- **Lesson count** - Total number of lessons in the course
- **Current lesson title** - Name of the lesson they're currently studying

### Summary Statistics
- **Total enrolled courses**
- **Courses in progress** (progress > 0% and < 100%)
- **Completed courses** (progress = 100%)

## Implementation Details

### Agent Location
- File: `lms/lms/agents/chat_agent.py`
- Class: `CourseContentAgent`
- Base: Extends `BaseAgent` from the agent framework

### How It Works

1. **Automatic Registration**: When a user sends a chat message, the `send_chat_message` API automatically creates and registers the `CourseContentAgent`

2. **Context Collection**: The agent queries the following Frappe DocTypes:
   - `LMS Enrollment` - Gets user's course enrollments
   - `LMS Course` - Gets course details
   - `Course Lesson` - Gets current lesson information
   - `Course Chapter` - Counts chapters in each course

3. **Context Injection**: The collected context is automatically added to the system prompt sent to the LLM

4. **Error Handling**: If there's any error retrieving course data, the agent logs it but continues with empty context (graceful degradation)

### API Integration

The integration happens in [api.py](lms/lms/api.py:1805-1812):

```python
# Get AI response with course context
agent = ChatAgent()

# Register CourseContentAgent to provide course context
from lms.lms.agents.chat_agent import CourseContentAgent

course_agent = CourseContentAgent()
agent.register_agent(course_agent)

try:
    response_text = agent.process(message, context)
```

### System Prompt Enhancement

The system prompt has been updated to instruct the LLM to use course context:

```
You have access to the user's enrolled courses, their progress, and current lessons through the
course_content context. Use this information to provide personalized, relevant answers.

When answering questions:
- Reference the user's specific courses when relevant
- Provide personalized guidance based on their progress
...
```

## Example Context Structure

Here's what the course context looks like when sent to the LLM:

```json
{
  "type": "course_content",
  "total_courses": 3,
  "in_progress_count": 2,
  "completed_count": 1,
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
    },
    {
      "title": "Advanced JavaScript",
      "name": "advanced-js",
      "progress": 100,
      "current_lesson": null,
      "role": "Student",
      "chapter_count": 8,
      "lesson_count": 32
    },
    {
      "title": "Web Development Fundamentals",
      "name": "web-dev-101",
      "progress": 15,
      "current_lesson": "LESSON-0105",
      "current_lesson_title": "HTML Basics",
      "role": "Student",
      "chapter_count": 12,
      "lesson_count": 60
    }
  ]
}
```

## Example Interactions

### User: "What courses am I taking?"

The AI can now respond with:
> "You're currently enrolled in 3 courses:
>
> 1. **Introduction to Python** - You're 45% complete and currently on the 'Functions and Methods' lesson
> 2. **Advanced JavaScript** - Completed! Great job finishing this course
> 3. **Web Development Fundamentals** - You've just started (15% complete) and are on 'HTML Basics'
>
> Would you like help with any of these courses?"

### User: "Help me with my current lesson"

The AI can identify which lesson the user is currently on and provide targeted assistance.

### User: "What should I focus on next?"

The AI can provide personalized recommendations based on the user's progress across all courses.

## Configuration

### No Configuration Required
The CourseContentAgent is **automatically enabled** for all users. No additional setup is needed beyond the initial chatbot installation.

### Customization Options

If you want to customize what data is retrieved, edit `CourseContentAgent.get_context()` in [chat_agent.py](lms/lms/agents/chat_agent.py:160-241):

```python
# Add more fields to the query
enrollments = frappe.get_all(
    "LMS Enrollment",
    filters={"member": user},
    fields=[
        "name",
        "course",
        "progress",
        "current_lesson",
        "member_type",
        # Add your custom fields here
    ],
)
```

## Performance Considerations

### Database Queries
The agent makes the following queries per chat message:
- 1 query to get all enrollments for the user
- N queries to get course details (where N = number of enrolled courses)
- N queries to get chapter counts
- N queries to get lesson counts
- Up to N queries to get current lesson titles (if user has current lessons)

### Optimization Strategies

For users with many courses, you might want to:

1. **Limit courses returned**:
```python
enrollments = frappe.get_all(
    "LMS Enrollment",
    filters={"member": user},
    fields=[...],
    limit=5,  # Only get 5 most recent
    order_by="modified desc"
)
```

2. **Cache course context**:
Store course context in the chat session metadata and refresh periodically instead of on every message.

3. **Use selective context**:
Only include in-progress courses:
```python
filters={"member": user, "progress": [">", 0], "progress": ["<", 100]}
```

## Extending the Agent

### Adding Quiz/Assignment Data

You can extend the agent to include quiz performance:

```python
# In get_context() method
for enrollment in enrollments:
    # ... existing code ...

    # Get quiz submissions
    quizzes = frappe.get_all(
        "LMS Quiz Submission",
        filters={"member": user, "course": enrollment.course},
        fields=["quiz", "score", "percentage"]
    )
    course_info["quiz_scores"] = quizzes
```

### Adding Batch Information

Include batch/cohort information:

```python
# Get batch info
if enrollment.batch_old:
    batch = frappe.get_doc("LMS Batch Old", enrollment.batch_old)
    course_info["batch_name"] = batch.title
    course_info["batch_dates"] = {
        "start": batch.start_date,
        "end": batch.end_date
    }
```

## Troubleshooting

### Agent Not Providing Course Info

**Check Error Logs**:
```bash
# From frappe-bench directory
bench --site [site-name] console

# In Python console
import frappe
logs = frappe.get_all("Error Log",
    filters={"error": ["like", "%CourseContentAgent%"]},
    fields=["name", "error"],
    limit=5
)
for log in logs:
    print(log.error)
```

**Common Issues**:
1. User has no enrollments → Agent returns empty context (normal)
2. DocType not found → Run migrations: `bench --site [site] migrate`
3. Permission errors → Check user roles and permissions

### Context Not Appearing in Responses

**Verify context is being collected**:
Add temporary logging in the agent:
```python
def get_context(self, user: str, session_data: dict) -> dict:
    context = {...}
    # ... collect data ...

    # Temporary debug log
    frappe.log_error(f"Course context: {json.dumps(context)}", "Debug Course Context")

    return context
```

**Check system prompt**:
The context appears in the system message as JSON. The LLM must be instructed to use it (which our updated prompt does).

## Future Enhancements

### Planned Features
1. **Lesson Content Snippets**: Include relevant lesson excerpts
2. **Quiz Performance Analysis**: Track areas where user struggles
3. **Peer Comparison**: Anonymized comparison with other students
4. **Time-based Insights**: Study patterns and recommendations
5. **Assignment Status**: Track pending and completed assignments

### Integration Opportunities
- Connect with calendar for deadline reminders
- Integrate with discussion forums for Q&A context
- Link with certificate progress tracking
- Combine with instructor feedback

## Testing

### Manual Test

1. **Enroll in a course** (or verify you're enrolled)
2. **Open AI Assistant** in your profile
3. **Ask**: "What courses am I enrolled in?"
4. **Verify** the response includes your actual course data

### Programmatic Test

```python
# In Frappe console
from lms.lms.agents.chat_agent import CourseContentAgent

agent = CourseContentAgent()
context = agent.get_context("user@example.com", {})

print(f"Total courses: {context['total_courses']}")
print(f"Courses: {[c['title'] for c in context['enrolled_courses']]}")
```

## Summary

✅ **CourseContentAgent is fully implemented**
✅ **Automatically enabled for all chat interactions**
✅ **Provides personalized course context to the AI**
✅ **Handles errors gracefully**
✅ **Ready for production use**

The AI assistant now has full access to the user's course enrollment information and can provide personalized, context-aware responses about their learning journey!
