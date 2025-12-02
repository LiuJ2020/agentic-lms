# Conversation Update Script Guide

This guide explains how to use the `update_conversation.py` script to manage chat conversations from the command line.

## Overview

The script allows you to:
- ✅ List all chat sessions
- ✅ View conversation contents
- ✅ Export conversations to JSON
- ✅ Update entire conversations (including bot messages)
- ✅ Build conversations interactively

## Location

**Script**: [apps/lms/update_conversation.py](update_conversation.py)
**Example JSON**: [apps/lms/example_conversation.json](example_conversation.json)

## Quick Start

### 1. List All Sessions

```bash
cd /path/to/frappe-bench/apps/lms
python update_conversation.py --list
```

**Output**:
```
================================================================================
Session ID      Title                          User                 Created
================================================================================
CHAT-0003       What is Python and why...      student@example.com  2024-01-15 14:30
CHAT-0002       How do I get started?          student@example.com  2024-01-14 10:15
CHAT-0001       New Chat                       student@example.com  2024-01-13 09:00
================================================================================
```

### 2. View a Conversation

```bash
python update_conversation.py --session CHAT-0001 --view
```

**Output**:
```
================================================================================
Session: CHAT-0001
Title: New Chat
User: student@example.com
Messages: 4
================================================================================

[1] USER (MSG-00001) - 2024-01-13 09:00:15
    What is Python?

[2] ASSISTANT (MSG-00002) - 2024-01-13 09:00:18
    Python is a high-level programming language...

[3] USER (MSG-00003) - 2024-01-13 09:05:22
    How do I learn it?

[4] ASSISTANT (MSG-00004) - 2024-01-13 09:05:25
    Start with the basics. I recommend...

================================================================================
```

### 3. Export to JSON

```bash
python update_conversation.py --session CHAT-0001 --export my_conversation.json
```

Creates a JSON file:
```json
[
  {
    "role": "user",
    "content": "What is Python?"
  },
  {
    "role": "assistant",
    "content": "Python is a high-level programming language..."
  }
]
```

### 4. Update from JSON File

```bash
python update_conversation.py --session CHAT-0001 --file example_conversation.json
```

**What happens**:
1. Shows current vs new message count
2. Asks for confirmation (deletes existing messages!)
3. Deletes all existing messages in the session
4. Creates new messages from JSON
5. Updates session title if needed

**Output**:
```
Updating session: CHAT-0001
Current messages: 4
New messages: 8

This will DELETE 4 existing messages and replace with 8 new ones.
Continue? [y/N]: y

Deleted 4 existing messages
Created 8 new messages
✓ Conversation updated successfully!
```

### 5. Interactive Mode

```bash
python update_conversation.py --session CHAT-0001 --interactive
```

**Interactive prompt**:
```
================================================================================
INTERACTIVE CONVERSATION BUILDER
================================================================================
Enter messages one by one. Type 'done' when finished.
Format: <role>: <content>
Roles: user, assistant, system

Example:
  user: What is Python?
  assistant: Python is a programming language...
================================================================================

Message 1 (or 'done'): user: What is machine learning?
  ✓ Added user message (26 chars)

Message 2 (or 'done'): assistant: Machine learning is a subset of AI...
  ✓ Added assistant message (42 chars)

Message 3 (or 'done'): done

================================================================================
SUMMARY
================================================================================
1. [user] What is machine learning?
2. [assistant] Machine learning is a subset of AI...
================================================================================

This will DELETE 0 existing messages and replace with 2 new ones.
Continue? [y/N]: y
```

## JSON Format

The script expects a JSON array of message objects:

```json
[
  {
    "role": "user",
    "content": "Your message here"
  },
  {
    "role": "assistant",
    "content": "Bot response here"
  },
  {
    "role": "system",
    "content": "System message (optional)"
  }
]
```

**Valid Roles**:
- `user` - Messages from the user
- `assistant` - Messages from the AI chatbot
- `system` - System messages (rare, for special instructions)

## Advanced Usage

### Filter Sessions by User

```bash
python update_conversation.py --list --user student@example.com
```

### Specify Site

If you have multiple sites:

```bash
python update_conversation.py --site mysite.localhost --list
```

### Chain Commands (Export → Edit → Import)

```bash
# 1. Export current conversation
python update_conversation.py --session CHAT-0001 --export backup.json

# 2. Edit the JSON file with your text editor
nano backup.json

# 3. Import the modified conversation
python update_conversation.py --session CHAT-0001 --file backup.json
```

## Use Cases

### 1. Create Training Data

Build conversations to test the chatbot:

```bash
# Create a conversation from scratch
python update_conversation.py --session CHAT-0001 --file training_data.json
```

### 2. Fix Bot Responses

If the bot gave a bad response, you can replace the entire conversation:

```bash
# Export, edit assistant messages, re-import
python update_conversation.py --session CHAT-0001 --export fix.json
# Edit fix.json...
python update_conversation.py --session CHAT-0001 --file fix.json
```

### 3. Test Different Scenarios

Create multiple JSON files with different conversation patterns:

```bash
python update_conversation.py --session CHAT-0001 --file scenario_beginner.json
# Test...
python update_conversation.py --session CHAT-0001 --file scenario_advanced.json
# Test...
```

### 4. Migrate Conversations

Export from one session and import to another:

```bash
# Export
python update_conversation.py --session CHAT-0001 --export conv.json

# Import to different session
python update_conversation.py --session CHAT-0002 --file conv.json
```

### 5. Generate Demo Data

Use interactive mode to create sample conversations for demos:

```bash
python update_conversation.py --session CHAT-DEMO --interactive
```

## Tips & Tricks

### 1. Always Backup First

```bash
# Before updating, export the current conversation
python update_conversation.py --session CHAT-0001 --export backup_$(date +%Y%m%d_%H%M%S).json
```

### 2. Use Version Control for JSON Files

```bash
git add example_conversation.json
git commit -m "Add example conversation"
```

### 3. Validate JSON Before Importing

Use `jq` to validate and pretty-print:

```bash
cat conversation.json | jq .
```

### 4. Create Templates

Save common conversation patterns:

```
conversations/
  ├── template_getting_started.json
  ├── template_course_help.json
  └── template_troubleshooting.json
```

### 5. Batch Operations

Create a shell script for multiple updates:

```bash
#!/bin/bash
for session in CHAT-0001 CHAT-0002 CHAT-0003; do
    python update_conversation.py --session $session --file template.json
done
```

## Error Handling

### "Session not found"

```
Error: Session 'CHAT-0001' not found
```

**Solution**: List sessions to find the correct ID:
```bash
python update_conversation.py --list
```

### "Invalid JSON"

```
Error: Invalid JSON in file: Expecting ',' delimiter: line 5 column 3
```

**Solution**: Validate your JSON:
```bash
cat conversation.json | jq .
```

### "Invalid role"

```
Warning: Invalid role 'bot' at index 1. Must be 'user', 'assistant', or 'system'
```

**Solution**: Use only valid roles: `user`, `assistant`, or `system`

### Permission Denied

```
PermissionError: [Errno 13] Permission denied
```

**Solution**: Make sure you have write access or use sudo (not recommended for production)

## Safety Features

### 1. Confirmation Required

The script ALWAYS asks for confirmation before deleting messages:

```
This will DELETE 4 existing messages and replace with 8 new ones.
Continue? [y/N]:
```

Type `y` to confirm, anything else cancels.

### 2. Validation

- Checks if session exists
- Validates JSON structure
- Validates message roles
- Ensures content is not empty

### 3. Database Transaction

Uses `frappe.db.commit()` to ensure atomicity - either all messages are updated or none are.

## Limitations

1. **Destructive Operation**: Deletes ALL existing messages (by design)
2. **No Undo**: Once committed, you can't undo (keep backups!)
3. **Session Integrity**: Doesn't validate conversation coherence
4. **No Partial Updates**: Updates entire conversation, not individual messages

For partial updates, use the UI edit feature or the `edit_chat_message` API.

## Comparison with UI Editing

| Feature | UI Edit | Script Update |
|---------|---------|---------------|
| **Edit single user message** | ✅ Yes | ❌ No (updates all) |
| **Edit bot messages** | ❌ No | ✅ Yes |
| **Batch operations** | ❌ No | ✅ Yes |
| **Version control** | ❌ No | ✅ Yes (JSON) |
| **Interactive** | ✅ Yes | ⚠️ Limited |
| **Safe for end users** | ✅ Yes | ⚠️ Requires care |

## Example Workflow

### Creating a Test Conversation

```bash
# 1. Create a new session via UI or console
# (Or use an existing one)

# 2. List sessions to get ID
python update_conversation.py --list

# 3. Create conversation JSON
cat > test_conv.json << 'EOF'
[
  {
    "role": "user",
    "content": "I'm stuck on the Python lesson about lists"
  },
  {
    "role": "assistant",
    "content": "I can help! You're currently on 'Lists and Tuples' in your Introduction to Python course. What specific part are you having trouble with?"
  },
  {
    "role": "user",
    "content": "How do I add items to a list?"
  },
  {
    "role": "assistant",
    "content": "There are several ways to add items to a list in Python:\n\n1. **append()** - adds one item to the end:\n   ```python\n   my_list = [1, 2, 3]\n   my_list.append(4)  # [1, 2, 3, 4]\n   ```\n\n2. **insert()** - adds item at specific position:\n   ```python\n   my_list.insert(0, 0)  # [0, 1, 2, 3, 4]\n   ```\n\n3. **extend()** - adds multiple items:\n   ```python\n   my_list.extend([5, 6])  # [0, 1, 2, 3, 4, 5, 6]\n   ```\n\nTry these out in your course exercises!"
  }
]
EOF

# 4. Update the conversation
python update_conversation.py --session CHAT-0001 --file test_conv.json

# 5. Verify it worked
python update_conversation.py --session CHAT-0001 --view
```

## Troubleshooting

### Script Can't Find Frappe

**Error**: `ModuleNotFoundError: No module named 'frappe'`

**Solution**: Run from the correct directory:
```bash
cd /path/to/frappe-bench/apps/lms
python update_conversation.py --list
```

### Can't Find Site

**Error**: `Could not find site`

**Solution**: Specify site explicitly:
```bash
python update_conversation.py --site learning.agentic --list
```

### Database Not Committed

**Issue**: Changes don't appear in UI

**Solution**: The script calls `frappe.db.commit()`, but if you see issues:
1. Check for errors in the output
2. Refresh the browser page
3. Try with a different session

## Security Considerations

⚠️ **Important**: This script has direct database access and can:
- Delete all messages in a conversation
- Create messages as any role (user/assistant/system)
- Bypass normal permission checks

**Recommendations**:
1. ✅ Use for development/testing only
2. ✅ Keep backups of important conversations
3. ✅ Don't expose to end users
4. ✅ Validate JSON from untrusted sources
5. ✅ Use version control for conversation templates

## Related Documentation

- [Chat Edit/Delete Feature](CHAT_EDIT_DELETE_FEATURE.md) - UI-based editing
- [AI Chatbot Implementation](AI_CHATBOT_IMPLEMENTATION.md) - Overall architecture
- [LangGraph Integration](LANGGRAPH_INTEGRATION.md) - How conversations are processed

## Support

For issues with the script:
1. Check this guide
2. Verify JSON format with `jq`
3. List sessions to ensure IDs are correct
4. Check Frappe error logs if database issues occur

---

**Remember**: This is a powerful tool for managing conversations programmatically. Use it wisely! 🚀
