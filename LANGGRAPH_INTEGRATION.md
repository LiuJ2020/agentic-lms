# LangGraph Integration Guide

## Overview

This document describes the integration of LangGraph into the LMS chatbot, providing a more sophisticated workflow-based approach to AI conversations compared to the simple agent registry pattern.

## What is LangGraph?

LangGraph is a library for building stateful, multi-actor applications with LLMs. It extends LangChain with the ability to create cyclic graphs and maintain state throughout the conversation workflow. This is particularly useful for:

- **Complex workflows**: Multi-step reasoning with branching logic
- **State management**: Tracking context across multiple processing nodes
- **Modular design**: Separating concerns into distinct processing nodes
- **Extensibility**: Easy to add new processing steps or agents

## Architecture

### State Machine Design

The LangGraph implementation uses a state machine with the following nodes:

```
Entry
  ↓
gather_course_context
  ↓
gather_knowledge_context
  ↓
generate_response
  ↓
End
```

### State Structure

The conversation state is defined as a TypedDict:

```python
class ConversationState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    user: str
    course_context: dict
    knowledge_context: dict
    next_action: str
```

- **messages**: Conversation history using LangChain message types
- **user**: User email/identifier
- **course_context**: Course enrollment and progress information
- **knowledge_context**: Student knowledge state (placeholder)
- **next_action**: Control flow variable for future conditional routing

### Processing Nodes

#### 1. gather_course_context

**Purpose**: Retrieve all course-related information for the user

**Data Retrieved**:
- All course enrollments
- Course titles and introductions
- Progress percentages
- Current lessons with previews
- Chapter and lesson counts

**Example Output**:
```python
{
    "enrolled_courses": [
        {
            "title": "Introduction to Python",
            "short_introduction": "Learn Python basics...",
            "progress": 45,
            "current_lesson": "LESSON-0023",
            "current_lesson_title": "Lists and Tuples",
            "current_lesson_body": "In this lesson we'll explore...",
            "total_chapters": 8,
            "total_lessons": 42
        }
    ],
    "total_courses": 1
}
```

#### 2. gather_knowledge_context

**Purpose**: Retrieve student knowledge state and learning analytics

**Current Status**: Placeholder implementation

**Future Data** (to be implemented):
- Quiz scores and performance trends
- Assignment completion rates
- Identified knowledge gaps
- Learning style preferences
- Time spent on different topics
- Struggling concepts

#### 3. generate_response

**Purpose**: Generate AI response using all gathered context

**Process**:
1. Build comprehensive system prompt with all context
2. Combine with conversation history
3. Call OpenAI API via LangChain ChatOpenAI
4. Return generated response

## Implementation Files

### lms/lms/agents/langgraph_agent.py

Main implementation file containing:

- **ConversationState**: TypedDict defining state structure
- **LangGraphChatAgent**: Main agent class
  - `__init__()`: Initialize LLM and build workflow
  - `_build_workflow()`: Construct the StateGraph
  - `_gather_course_context()`: Node for course context
  - `_gather_knowledge_context()`: Node for knowledge state
  - `_generate_response()`: Node for LLM response
  - `_build_system_prompt()`: Create context-aware system prompt
  - `process_message()`: Main entry point for processing messages

### lms/lms/api.py

Updated `send_chat_message()` function:
- New parameter: `use_langgraph` (default: True)
- Conditional logic to choose between LangGraph and simple agent
- Proper error handling for both implementations

## Usage

### Basic Usage

The LangGraph implementation is now the default. No changes required to the frontend:

```javascript
// Frontend automatically uses LangGraph
await chatStore.sendMessage("How do I get started with this course?")
```

### Switching Between Implementations

To use the simple agent instead of LangGraph:

```javascript
// In the frontend store (chat.js), modify sendMessageResource:
const sendMessageResource = createResource({
    url: 'lms.lms.api.send_chat_message',
    makeParams(values) {
        return {
            session_id: values.session_id,
            message: values.message,
            use_langgraph: false  // Set to false for simple agent
        }
    }
})
```

### Direct API Usage

```python
# From Python console or custom scripts
import frappe

# Using LangGraph (default)
result = frappe.call(
    'lms.lms.api.send_chat_message',
    session_id='CHAT-0001',
    message='What should I focus on next?',
    use_langgraph=True
)

# Using simple agent
result = frappe.call(
    'lms.lms.api.send_chat_message',
    session_id='CHAT-0001',
    message='What should I focus on next?',
    use_langgraph=False
)
```

## Advantages Over Simple Agent

| Feature | Simple Agent | LangGraph |
|---------|-------------|-----------|
| State Management | Manual context passing | Built-in state machine |
| Workflow Visualization | None | Graph visualization possible |
| Conditional Routing | Limited | Advanced with conditional edges |
| Extensibility | Registry pattern | Node-based architecture |
| Debugging | Basic logging | State inspection at each node |
| Complex Workflows | Difficult | Natural fit |
| Type Safety | Basic | TypedDict for state |

## Extending the Workflow

### Adding a New Node

Example: Adding a "quiz_recommendation" node

```python
def _recommend_quiz(self, state: ConversationState) -> ConversationState:
    """Node to recommend relevant quizzes."""

    # Access course context from state
    courses = state["course_context"]["enrolled_courses"]

    # Your logic here
    recommendations = []
    for course in courses:
        if course["progress"] > 25 and course["progress"] < 75:
            # Recommend quizzes for in-progress courses
            quizzes = frappe.get_all(
                "LMS Quiz",
                filters={"course": course["title"]},
                fields=["name", "title", "difficulty"]
            )
            recommendations.extend(quizzes)

    # Add to state
    state["quiz_recommendations"] = recommendations
    return state

# In _build_workflow():
workflow.add_node("recommend_quiz", self._recommend_quiz)
workflow.add_edge("gather_knowledge_context", "recommend_quiz")
workflow.add_edge("recommend_quiz", "generate_response")
```

### Adding Conditional Routing

Example: Route based on user's progress

```python
def should_give_encouragement(state: ConversationState) -> str:
    """Determine if user needs encouragement."""
    courses = state["course_context"]["enrolled_courses"]

    # Check if user is struggling (low progress)
    if any(c["progress"] < 20 for c in courses):
        return "encouragement"
    else:
        return "standard_response"

# In _build_workflow():
workflow.add_conditional_edges(
    "gather_knowledge_context",
    should_give_encouragement,
    {
        "encouragement": "provide_encouragement",
        "standard_response": "generate_response"
    }
)
```

## Debugging

### Enable Verbose Logging

```python
import logging

# In your site's common_site_config.json or for testing:
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('lms.lms.agents.langgraph_agent')
logger.setLevel(logging.DEBUG)
```

### Inspect State at Each Node

You can add state inspection to any node:

```python
def _gather_course_context(self, state: ConversationState) -> ConversationState:
    logger.info(f"State before gathering: {state.keys()}")

    # ... node logic ...

    logger.info(f"Course context gathered: {state['course_context']}")
    return state
```

### Test Workflow Directly

```python
from lms.lms.agents.langgraph_agent import LangGraphChatAgent

agent = LangGraphChatAgent()

# Test with sample data
conversation_history = [
    {"role": "user", "content": "Hello"},
    {"role": "assistant", "content": "Hi! How can I help you?"}
]

response = agent.process_message(
    user="test@example.com",
    message="What course should I start with?",
    conversation_history=conversation_history
)

print(response)
```

## Performance Considerations

### Node Execution Time

Each node adds latency to the response. Current workflow:
- **gather_course_context**: 100-500ms (depends on enrollment count)
- **gather_knowledge_context**: <50ms (placeholder)
- **generate_response**: 1000-3000ms (OpenAI API call)

**Total**: ~1-4 seconds per message

### Optimization Strategies

1. **Parallel Node Execution**: Use `add_edge` for parallel paths where possible
2. **Caching**: Cache course context if unchanged within a session
3. **Lazy Loading**: Only gather context when needed (conditional routing)
4. **Database Optimization**: Use proper indexes on LMS Enrollment, Course tables

## Future Enhancements

### 1. Streaming Responses

LangGraph supports streaming. Update the `generate_response` node:

```python
def _generate_response_stream(self, state: ConversationState):
    """Stream response chunks."""
    for chunk in self.llm.stream(messages):
        yield chunk
```

### 2. Multi-Agent Collaboration

Add multiple specialized agents that can communicate:

```python
workflow.add_node("math_tutor_agent", math_agent)
workflow.add_node("writing_coach_agent", writing_agent)

# Route based on question type
workflow.add_conditional_edges(
    "classify_question",
    determine_subject,
    {
        "math": "math_tutor_agent",
        "writing": "writing_coach_agent"
    }
)
```

### 3. Human-in-the-Loop

Add approval steps for critical actions:

```python
workflow.add_node("await_approval", human_approval_node)
workflow.add_conditional_edges(
    "suggest_course_change",
    check_needs_approval,
    {
        "approve": "await_approval",
        "auto_proceed": "apply_changes"
    }
)
```

### 4. Memory Integration

Use LangChain memory components:

```python
from langchain.memory import ConversationBufferMemory

class LangGraphChatAgent:
    def __init__(self):
        self.memory = ConversationBufferMemory()
        # ... rest of initialization
```

## Troubleshooting

### "ModuleNotFoundError: No module named 'langgraph'"

**Solution**:
```bash
cd /path/to/frappe-bench
bench setup requirements
```

### "ImportError: cannot import name 'add_messages'"

**Solution**: Update langchain to latest version:
```bash
cd /path/to/frappe-bench
./env/bin/pip install --upgrade langchain langgraph
```

### Workflow Not Executing

**Check**:
1. Verify all nodes are added to workflow
2. Ensure edges connect properly (no orphaned nodes)
3. Check that workflow is compiled: `workflow.compile()`
4. Review logs for error messages

### Context Not Being Used

**Debug Steps**:
1. Add logging in each node to verify execution
2. Check `course_context` in state after gathering
3. Verify system prompt includes context
4. Test with simplified system prompt

### API Returns "Internal Server Error"

**Check**:
1. Frappe error logs: `bench --site [site] console` → check `Error Log`
2. Python logs in terminal where bench is running
3. OpenAI API key is correctly configured
4. All dependencies are installed

## Comparison: When to Use Each Implementation

### Use LangGraph When:
- You need complex, multi-step workflows
- Conditional logic based on context is important
- You want to visualize the conversation flow
- Multiple specialized agents need to collaborate
- State management across nodes is critical
- You're building a production-ready system

### Use Simple Agent When:
- Quick prototyping or testing
- Simple context injection is sufficient
- Performance is critical (fewer abstraction layers)
- You're learning the codebase
- Debugging simple issues
- You don't need complex routing

## Testing

### Unit Tests

```python
import unittest
from lms.lms.agents.langgraph_agent import LangGraphChatAgent

class TestLangGraphAgent(unittest.TestCase):
    def setUp(self):
        self.agent = LangGraphChatAgent()

    def test_process_message(self):
        response = self.agent.process_message(
            user="test@example.com",
            message="Hello",
            conversation_history=[]
        )
        self.assertIsInstance(response, str)
        self.assertGreater(len(response), 0)

    def test_course_context_gathering(self):
        state = {
            "messages": [],
            "user": "student@example.com",
            "course_context": {},
            "knowledge_context": {},
            "next_action": ""
        }
        result = self.agent._gather_course_context(state)
        self.assertIn("course_context", result)
        self.assertIn("enrolled_courses", result["course_context"])
```

### Integration Tests

```python
def test_full_conversation_flow():
    """Test complete conversation with LangGraph."""
    import frappe

    # Create test session
    session = frappe.get_doc({
        "doctype": "LMS Chat Session",
        "user": "test@example.com",
        "title": "Test Chat"
    })
    session.insert()

    # Send message
    result = frappe.call(
        'lms.lms.api.send_chat_message',
        session_id=session.name,
        message='What courses am I enrolled in?',
        use_langgraph=True
    )

    # Verify response
    assert result["assistant_message"]["content"]
    assert "course" in result["assistant_message"]["content"].lower()

    # Cleanup
    frappe.delete_doc("LMS Chat Session", session.name)
```

## Migration Path

If you're currently using the simple agent and want to migrate:

### Step 1: Test in Parallel
Run both implementations side-by-side with A/B testing:
```python
# Send same message to both implementations
response_simple = send_chat_message(session_id, message, use_langgraph=False)
response_langgraph = send_chat_message(session_id, message, use_langgraph=True)

# Compare responses
```

### Step 2: Gradual Rollout
1. Enable LangGraph for specific users
2. Monitor error rates and response quality
3. Gradually increase percentage of users
4. Full migration once stable

### Step 3: Deprecate Simple Agent
Once LangGraph is stable, you can remove the simple agent code or keep it for fallback.

## Resources

- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [LangChain Documentation](https://python.langchain.com/)
- [LangGraph Tutorials](https://github.com/langchain-ai/langgraph/tree/main/examples)
- [State Machine Patterns](https://en.wikipedia.org/wiki/Finite-state_machine)

## Support

For issues or questions:
1. Check this documentation
2. Review LangGraph examples in their GitHub repo
3. Check Frappe error logs
4. Enable debug logging to trace execution
5. Test nodes individually before full workflow

## Conclusion

The LangGraph integration provides a powerful, extensible framework for building sophisticated AI conversation workflows. It's particularly well-suited for the LMS use case where we need to:
- Gather context from multiple sources (courses, knowledge state)
- Make intelligent routing decisions
- Maintain state across complex workflows
- Scale to more advanced features in the future

The state machine approach makes it easy to reason about the conversation flow, debug issues, and extend functionality without touching existing code.
