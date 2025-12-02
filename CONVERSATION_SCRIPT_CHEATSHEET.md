# Conversation Update Script - Quick Reference

## Location
```bash
cd /path/to/frappe-bench/apps/lms
```

## Common Commands

### List All Sessions
```bash
python update_conversation.py --list
```

### View a Conversation
```bash
python update_conversation.py --session CHAT-0001 --view
```

### Export to JSON
```bash
python update_conversation.py --session CHAT-0001 --export my_backup.json
```

### Update from JSON
```bash
python update_conversation.py --session CHAT-0001 --file conversation.json
```

### Interactive Mode
```bash
python update_conversation.py --session CHAT-0001 --interactive
```

## JSON Format
```json
[
  {"role": "user", "content": "Your question here"},
  {"role": "assistant", "content": "Bot response here"},
  {"role": "user", "content": "Follow-up question"},
  {"role": "assistant", "content": "Another response"}
]
```

**Valid Roles**: `user`, `assistant`, `system`

## Quick Workflow

### 1. Backup → Edit → Restore
```bash
# Backup
python update_conversation.py --session CHAT-0001 --export backup.json

# Edit backup.json in your text editor
nano backup.json

# Restore
python update_conversation.py --session CHAT-0001 --file backup.json
```

### 2. Create New Conversation
```bash
# Create JSON file
cat > new_conv.json << 'EOF'
[
  {"role": "user", "content": "Hello!"},
  {"role": "assistant", "content": "Hi! How can I help?"}
]
EOF

# Upload to session
python update_conversation.py --session CHAT-0001 --file new_conv.json
```

### 3. Find Session ID
```bash
# List all sessions with their IDs
python update_conversation.py --list

# Filter by user
python update_conversation.py --list --user student@example.com
```

## Interactive Mode Format
```
Message 1 (or 'done'): user: What is Python?
Message 2 (or 'done'): assistant: Python is a programming language...
Message 3 (or 'done'): done
```

## Tips

- ⚠️ **WARNING**: Updates DELETE all existing messages
- ✅ Always backup before updating: `--export backup.json`
- ✅ Validate JSON: `cat file.json | jq .`
- ✅ Script asks for confirmation before deleting

## Files
- **Script**: `apps/lms/update_conversation.py`
- **Example**: `apps/lms/example_conversation.json`
- **Full Guide**: `apps/lms/CONVERSATION_UPDATE_GUIDE.md`
