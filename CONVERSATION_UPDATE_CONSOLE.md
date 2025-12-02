# Update Conversations from Bench Console

Since running standalone scripts with Frappe is tricky, here's how to update conversations directly from the Frappe console.

## Start Console

```bash
cd /path/to/frappe-bench
bench --site agentic console
```

## List All Sessions

```python
sessions = frappe.get_all(
    "LMS Chat Session",
    fields=["name", "title", "user", "creation"],
    order_by="creation desc",
    limit=20
)

for s in sessions:
    print(f"{s.name:<15} {s.title[:40]:<42} {s.user:<25} {str(s.creation)[:16]}")
```

## View a Conversation

```python
session_id = "CHAT-0001"  # Change this

session = frappe.get_doc("LMS Chat Session", session_id)
messages = frappe.get_all(
    "LMS Chat Message",
    filters={"session": session_id},
    fields=["name", "role", "content", "timestamp"],
    order_by="timestamp asc"
)

print(f"\nSession: {session.name}")
print(f"Title: {session.title}")
print(f"User: {session.user}")
print(f"Messages: {len(messages)}\n")

for i, msg in enumerate(messages, 1):
    print(f"[{i}] {msg.role.upper()} - {msg.timestamp}")
    print(f"    {msg.content[:150]}{'...' if len(msg.content) > 150 else ''}\n")
```

## Export Conversation to JSON

```python
import json

session_id = "CHAT-0001"  # Change this

messages = frappe.get_all(
    "LMS Chat Message",
    filters={"session": session_id},
    fields=["role", "content"],
    order_by="timestamp asc"
)

conversation = [{"role": m.role, "content": m.content} for m in messages]
json_str = json.dumps(conversation, indent=2)

# Print to copy-paste
print(json_str)

# Or save to file
with open("/tmp/conversation.json", "w") as f:
    f.write(json_str)
print("\nSaved to /tmp/conversation.json")
```

## Update Conversation from JSON

```python
import json

session_id = "CHAT-0001"  # Change this

# Either load from file:
with open("/tmp/conversation.json") as f:
    new_messages = json.load(f)

# Or define inline:
new_messages = [
    {"role": "user", "content": "What is Python?"},
    {"role": "assistant", "content": "Python is a programming language..."},
    {"role": "user", "content": "How do I learn it?"},
    {"role": "assistant", "content": "Start with the basics..."}
]

# Get existing messages
existing = frappe.get_all("LMS Chat Message", filters={"session": session_id}, fields=["name"])

print(f"Current messages: {len(existing)}")
print(f"New messages: {len(new_messages)}")
confirm = input(f"Delete {len(existing)} and create {len(new_messages)} messages? [y/N]: ")

if confirm.lower() == 'y':
    # Delete existing
    for msg in existing:
        frappe.delete_doc("LMS Chat Message", msg.name, force=1)
    print(f"Deleted {len(existing)} messages")

    # Create new
    for msg_data in new_messages:
        new_msg = frappe.get_doc({
            "doctype": "LMS Chat Message",
            "session": session_id,
            "role": msg_data["role"],
            "content": msg_data["content"]
        })
        new_msg.insert()

    frappe.db.commit()
    print(f"Created {len(new_messages)} messages")
    print("✓ Done!")
else:
    print("Cancelled")
```

## Quick Update (One-Liner Style)

```python
# Define your conversation
session_id = "CHAT-0001"
new_conv = [
    {"role": "user", "content": "Hello!"},
    {"role": "assistant", "content": "Hi! How can I help you today?"},
]

# Delete old, create new
[frappe.delete_doc("LMS Chat Message", m.name, force=1) for m in frappe.get_all("LMS Chat Message", filters={"session": session_id}, fields=["name"])]
[frappe.get_doc({"doctype": "LMS Chat Message", "session": session_id, "role": m["role"], "content": m["content"]}).insert() for m in new_conv]
frappe.db.commit()
print(f"✓ Updated {session_id} with {len(new_conv)} messages")
```

## Complete Example Workflow

```python
import json

# 1. List sessions to find the one you want
sessions = frappe.get_all("LMS Chat Session", fields=["name", "title"], limit=10)
for s in sessions:
    print(f"{s.name} - {s.title}")

# 2. Pick a session
session_id = "CHAT-0003"  # from the list above

# 3. Export current conversation
current_messages = frappe.get_all(
    "LMS Chat Message",
    filters={"session": session_id},
    fields=["role", "content"],
    order_by="timestamp asc"
)
print(json.dumps([{"role": m.role, "content": m.content} for m in current_messages], indent=2))

# 4. Define new conversation
new_conversation = [
    {
        "role": "user",
        "content": "I'm struggling with Python lists. Can you help?"
    },
    {
        "role": "assistant",
        "content": "Of course! You're currently on 'Lists and Tuples' in your Introduction to Python course (45% complete). What specific part are you having trouble with?"
    },
    {
        "role": "user",
        "content": "How do I add items to a list?"
    },
    {
        "role": "assistant",
        "content": "There are several ways:\n\n1. **append()** - adds one item:\n   my_list.append(4)\n\n2. **insert()** - adds at position:\n   my_list.insert(0, 'first')\n\n3. **extend()** - adds multiple:\n   my_list.extend([5, 6])\n\nTry these in your exercises!"
    }
]

# 5. Update (with confirmation)
existing = frappe.get_all("LMS Chat Message", filters={"session": session_id}, fields=["name"])
print(f"\nWill delete {len(existing)} and create {len(new_conversation)} messages")
confirm = input("Continue? [y/N]: ")

if confirm.lower() == 'y':
    for msg in existing:
        frappe.delete_doc("LMS Chat Message", msg.name, force=1)

    for msg_data in new_conversation:
        frappe.get_doc({
            "doctype": "LMS Chat Message",
            "session": session_id,
            "role": msg_data["role"],
            "content": msg_data["content"]
        }).insert()

    frappe.db.commit()
    print(f"✓ Updated! View at http://yoursite/profile/ai-assistant")
```

## Tips

1. **Always export before updating** - Keep a backup!
2. **Use `/tmp/` for file operations** - It's writable without permissions
3. **Commit after changes** - `frappe.db.commit()`
4. **Test with small changes first** - Try with 1-2 messages before doing a full conversation

## Common Patterns

### Copy conversation from one session to another

```python
source_id = "CHAT-0001"
target_id = "CHAT-0002"

source_messages = frappe.get_all(
    "LMS Chat Message",
    filters={"session": source_id},
    fields=["role", "content"],
    order_by="timestamp asc"
)

for msg in source_messages:
    frappe.get_doc({
        "doctype": "LMS Chat Message",
        "session": target_id,
        "role": msg.role,
        "content": msg.content
    }).insert()

frappe.db.commit()
print(f"Copied {len(source_messages)} messages from {source_id} to {target_id}")
```

### Find sessions by keyword in messages

```python
keyword = "python"  # search term

sessions_with_keyword = set()
messages = frappe.get_all(
    "LMS Chat Message",
    filters=[["content", "like", f"%{keyword}%"]],
    fields=["session", "content"]
)

for msg in messages:
    sessions_with_keyword.add(msg.session)

print(f"Found '{keyword}' in {len(sessions_with_keyword)} sessions:")
for session_id in sessions_with_keyword:
    session = frappe.get_doc("LMS Chat Session", session_id)
    print(f"  {session.name} - {session.title}")
```

### Bulk edit assistant responses

```python
session_id = "CHAT-0001"

# Get all assistant messages
assistant_msgs = frappe.get_all(
    "LMS Chat Message",
    filters={"session": session_id, "role": "assistant"},
    fields=["name", "content"]
)

# Edit them (example: add a signature)
for msg in assistant_msgs:
    doc = frappe.get_doc("LMS Chat Message", msg.name)
    doc.content = msg.content + "\n\n---\nYour AI Learning Assistant"
    doc.save()

frappe.db.commit()
print(f"Updated {len(assistant_msgs)} assistant messages")
```

## Troubleshooting

**"Session not found"**
```python
# List all sessions
frappe.get_all("LMS Chat Session", fields=["name"])
```

**"Permission denied"**
```python
# Check if you're logged in
print(frappe.session.user)

# If not, set user context
frappe.set_user("Administrator")
```

**Changes not showing in UI**
- Make sure you called `frappe.db.commit()`
- Refresh the browser page
- Check the correct session ID

