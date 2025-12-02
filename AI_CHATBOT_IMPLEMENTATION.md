# AI Chatbot Implementation Summary

## Overview
This document describes the implementation of an LLM-powered chatbot interface integrated into the Frappe LMS user profile section. The implementation features an extensible agentic backend architecture designed to accommodate future enhancements with course content and student knowledge state integration.

**IMPORTANT**: This implementation now includes **LangGraph integration** for advanced workflow-based conversations. See [LANGGRAPH_INTEGRATION.md](./LANGGRAPH_INTEGRATION.md) for detailed information about the LangGraph implementation.

## Architecture

### Backend Components

#### 1. Agent Framework (`lms/lms/agents/`)
An extensible agent system that allows different specialized agents to provide context to the LLM:

- **`base_agent.py`**: Abstract base class defining the agent interface
  - `BaseAgent`: Abstract class with `get_context()` and `process()` methods
  - `AgentRegistry`: Manages multiple agents and collects their contexts

- **`llm_client.py`**: OpenAI API wrapper
  - Handles API key configuration from site config or environment
  - Supports both streaming and non-streaming responses
  - Includes error handling and logging

- **`chat_agent.py`**: Main conversational agent (simple implementation)
  - Implements the base conversational AI functionality
  - Manages conversation history and context
  - Includes `CourseContentAgent` for course context and `StudentKnowledgeAgent` (placeholder)

- **`langgraph_agent.py`**: LangGraph-based workflow agent (recommended)
  - State machine approach to conversation processing
  - Modular nodes for context gathering and response generation
  - Better extensibility and debugging capabilities
  - See [LANGGRAPH_INTEGRATION.md](./LANGGRAPH_INTEGRATION.md) for details

#### 2. Frappe DocTypes
Two new doctypes for data persistence:

- **`LMS Chat Session`** (`lms/lms/doctype/lms_chat_session/`)
  - Fields: user, title, created_at, modified_at
  - Auto-named: CHAT-####
  - Tracks individual chat conversations per user

- **`LMS Chat Message`** (`lms/lms/doctype/lms_chat_message/`)
  - Fields: session, role (user/assistant/system), content, timestamp, metadata (JSON)
  - Auto-named: MSG-#####
  - Stores individual messages with support for extensible metadata

#### 3. Backend API (`lms/lms/api.py`)
Seven whitelisted API methods:

- `create_chat_session(title)`: Creates a new chat session
- `get_chat_sessions(limit)`: Retrieves user's chat sessions
- `get_chat_messages(session_id, limit)`: Fetches messages for a session
- `send_chat_message(session_id, message, context_limit, use_langgraph)`: Sends message and gets AI response
  - **New parameter**: `use_langgraph` (default: True) - Choose between LangGraph and simple agent
- `delete_chat_session(session_id)`: Deletes a session and its messages
- `edit_chat_message(message_id, new_content)`: Edit a user message
- `delete_chat_message(message_id)`: Delete a specific message

All methods include proper permission checks and user validation.

### Frontend Components

#### 1. Pinia Store (`frontend/src/stores/chat.js`)
State management for chat functionality:
- Manages current session and messages
- Handles loading states
- Provides methods for CRUD operations on sessions and messages
- Uses frappe-ui's `createResource` for API calls

#### 2. UI Components (`frontend/src/components/Chat/`)

- **`ChatMessage.vue`**:
  - Displays individual messages with user/assistant avatars
  - Renders markdown for assistant messages
  - Shows relative timestamps
  - Responsive layout with user messages on right, assistant on left

- **`ChatInput.vue`**:
  - Multi-line textarea with character counter
  - Enter to send, Shift+Enter for newline
  - Disabled states during sending
  - Send button with loading state

- **`ChatSessionList.vue`**:
  - Sidebar showing all chat sessions
  - New chat button
  - Session selection and deletion
  - Formatted dates with relative time display
  - Highlights current active session

#### 3. Main Page (`frontend/src/pages/ProfileAIAssistant.vue`)
Complete chat interface:
- Responsive layout with sidebar (hidden on mobile)
- Empty state with suggestions for first-time users
- Auto-scrolling message area
- Mobile drawer for session list
- Loading indicators for messages and sending states
- Suggestion prompts to help users get started

#### 4. Profile Integration
Updated existing files to add AI Assistant tab:
- **`frontend/src/pages/Profile.vue`**: Added "AI Assistant" tab button (visible only to session user)
- **`frontend/src/router.js`**: Added route for `ProfileAIAssistant` page

## Extensibility Features

### 1. Agent Registry System
The `ChatAgent` includes an `AgentRegistry` that allows registering additional agents:

```python
# Example: Adding a course content agent
course_agent = CourseContentAgent()
chat_agent.register_agent(course_agent)
```

### 2. Context Injection
Agents can provide specialized context through the `get_context()` method:
- Course enrollment information
- Current lesson/chapter
- Quiz performance
- Knowledge gaps
- Learning progress

### 3. Metadata Storage
The `metadata` JSON field in `LMS Chat Message` allows storing:
- Referenced courses/lessons
- Student performance context
- Agent-specific information
- Any structured data for future analysis

### 4. Placeholder Agents
Two example agents are included as templates:
- `CourseContentAgent`: For providing course-related context
- `StudentKnowledgeAgent`: For tracking and providing student knowledge state

## Configuration

### Environment Setup

1. **OpenAI API Key**: Set in one of these ways (in order of precedence):
   - **Site config** (Recommended for production):
     ```bash
     bench --site [site-name] set-config openai_api_key YOUR_KEY
     ```
   - **Environment variable in `.env`**: The code will automatically load from `apps/lms/.env` file
   - **System environment variable**: Set `OPENAI_API_KEY` in your shell

   Note: The `.env` file approach works for development, but site config is recommended for production.

2. **Python Dependencies**: Added to `pyproject.toml`:
   ```toml
   dependencies = [
       "openai~=1.0",
       "langchain~=0.1.0",
       "langgraph~=0.0.20",
       "langchain-openai~=0.0.5",
   ]
   ```

   The LangChain and LangGraph dependencies enable the advanced workflow-based agent implementation.

3. **Install dependencies**:
   ```bash
   cd ../../  # Go to frappe-bench root
   bench setup requirements
   ```

4. **Install doctypes**:
   ```bash
   bench --site [site-name] migrate
   ```

## Usage

### For Users
1. Navigate to your profile (click on user avatar → Profile)
2. Click on the "AI Assistant" tab
3. Click "Start New Chat" or select an existing session
4. Type a message and press Enter to send
5. The AI assistant will respond with helpful information

### For Developers

#### Adding a New Agent
```python
from lms.lms.agents.base_agent import BaseAgent

class MyCustomAgent(BaseAgent):
    def __init__(self):
        super().__init__("my_custom_agent")

    def get_context(self, user, session_data):
        # Return relevant context
        return {"type": "custom", "data": "..."}

    def process(self, message, context):
        # Optional: process messages directly
        return ""

# Register the agent
from lms.lms.agents.chat_agent import ChatAgent
chat_agent = ChatAgent()
chat_agent.register_agent(MyCustomAgent())
```

#### Accessing Chat History
```python
import frappe

# Get user's sessions
sessions = frappe.get_all(
    "LMS Chat Session",
    filters={"user": "user@example.com"},
    fields=["name", "title", "created_at"]
)

# Get messages from a session
messages = frappe.get_all(
    "LMS Chat Message",
    filters={"session": "CHAT-0001"},
    fields=["role", "content", "timestamp", "metadata"],
    order_by="timestamp asc"
)
```

## Security Considerations

1. **Permission Checks**: All API methods verify user ownership of sessions
2. **Content Sanitization**: Assistant messages are sanitized with DOMPurify
3. **Rate Limiting**: Consider adding rate limits for API calls
4. **API Key Security**: API key is stored in site config, never exposed to frontend

## Future Enhancements

### Short Term
1. Add streaming responses for real-time message display
2. Implement rate limiting on message sending
3. Add conversation export functionality
4. Include typing indicators

### Medium Term
1. Implement `CourseContentAgent` to provide:
   - Current course context
   - Lesson content and objectives
   - Related learning materials

2. Implement `StudentKnowledgeAgent` to provide:
   - Quiz performance analysis
   - Learning progress tracking
   - Personalized recommendations
   - Knowledge gap identification

3. Add conversation search functionality
4. Implement conversation sharing between instructors and students

### Long Term
1. Multi-modal support (images, files)
2. Voice input/output
3. Integration with course assessments
4. Automated tutoring features
5. Analytics dashboard for chat usage and effectiveness

## Testing

### Manual Testing Steps

1. **Session Creation**:
   ```bash
   # From browser console on profile page
   await $chat.createSession()
   ```

2. **Send Message**:
   - Type a message in the chat input
   - Press Enter or click Send
   - Verify response appears

3. **Session Management**:
   - Create multiple sessions
   - Switch between sessions
   - Delete a session
   - Verify session list updates

4. **Error Handling**:
   - Try sending with invalid API key
   - Test with network disconnection
   - Verify error messages display properly

### API Testing
```python
# In Frappe console
from lms.lms.api import create_chat_session, send_chat_message

# Create session
session = create_chat_session("Test Chat")

# Send message
result = send_chat_message(
    session_id=session["name"],
    message="What is machine learning?"
)

print(result["assistant_message"]["content"])
```

## Files Created/Modified

### New Files (20):

**Backend**:
- `lms/lms/agents/__init__.py`
- `lms/lms/agents/base_agent.py` - Abstract base classes for agents
- `lms/lms/agents/llm_client.py` - OpenAI API wrapper
- `lms/lms/agents/chat_agent.py` - Simple agent implementation with CourseContentAgent
- `lms/lms/agents/langgraph_agent.py` - **NEW**: LangGraph workflow implementation
- `lms/lms/doctype/lms_chat_session/lms_chat_session.json`
- `lms/lms/doctype/lms_chat_session/lms_chat_session.py`
- `lms/lms/doctype/lms_chat_session/__init__.py`
- `lms/lms/doctype/lms_chat_message/lms_chat_message.json`
- `lms/lms/doctype/lms_chat_message/lms_chat_message.py`
- `lms/lms/doctype/lms_chat_message/__init__.py`

**Frontend**:
- `frontend/src/stores/chat.js` - Pinia store for chat state
- `frontend/src/components/Chat/ChatMessage.vue` - Message display with edit/delete
- `frontend/src/components/Chat/ChatInput.vue` - Message input component
- `frontend/src/components/Chat/ChatSessionList.vue` - Session sidebar
- `frontend/src/pages/ProfileAIAssistant.vue` - Main chat page

**Documentation**:
- `AI_CHATBOT_IMPLEMENTATION.md` - This file
- `COURSE_CONTEXT_AGENT.md` - Course context agent documentation
- `CHAT_EDIT_DELETE_FEATURE.md` - Edit/delete feature documentation
- `LANGGRAPH_INTEGRATION.md` - **NEW**: LangGraph implementation guide

### Modified Files (4):
- `pyproject.toml` - Added openai, langchain, langgraph, langchain-openai dependencies
- `lms/lms/api.py` - Added 7 chat API methods (including edit/delete and LangGraph support)
- `frontend/src/pages/Profile.vue` - Added AI Assistant tab
- `frontend/src/router.js` - Added ProfileAIAssistant route

## Known Limitations

1. **Non-streaming**: Current implementation doesn't stream responses (can be added)
2. **Context Window**: Limited to last 10 messages by default
3. **No File Attachments**: Only text messages supported currently
4. **Single Model**: Hardcoded to use gpt-4o-mini (configurable via code)
5. **No Conversation Analytics**: No built-in tracking of usage metrics

## Troubleshooting

### "OpenAI API key not configured"
- Ensure API key is set in site config or environment
- Check `.env` file in the app root
- Verify key has proper permissions

### Chat not loading
- Check browser console for JavaScript errors
- Verify backend API methods are accessible
- Check network tab for failed API calls

### Messages not sending
- Verify OpenAI API key is valid and has credits
- Check Frappe error logs: `bench --site [site] console`
- Look for errors in browser console

### Doctypes not found
- Run migrations: `bench --site [site] migrate`
- Verify doctype JSON files are present
- Clear cache: `bench --site [site] clear-cache`

## Deployment Checklist

- [ ] Install openai Python package
- [ ] Set OpenAI API key in production
- [ ] Run migrations to create doctypes
- [ ] Build frontend assets: `yarn build`
- [ ] Test chat functionality in production
- [ ] Set up monitoring for API usage
- [ ] Configure rate limiting if needed
- [ ] Review and adjust system prompt for your use case

## Support

For issues or questions:
- Check Frappe LMS documentation
- Review OpenAI API documentation
- Check error logs in Frappe
- Refer to this document for architecture details
