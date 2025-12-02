# Chat Message Edit & Delete Feature

## Overview
Users can now edit and delete their chat messages directly from the AI Assistant interface. This feature provides better control over conversation history.

## Features Added

### 1. Edit Messages
- **Who can edit**: Only the message author (user messages only, not AI responses)
- **How to edit**:
  1. Hover over your message
  2. Click the **Edit** icon (pencil)
  3. Modify the text in the textarea
  4. Click **Save** to update or **Cancel** to discard changes
- **UI feedback**: Inline editing with save/cancel buttons

### 2. Delete Messages
- **Who can delete**: Only the message author
- **How to delete**:
  1. Hover over your message
  2. Click the **Delete** icon (trash)
  3. Confirm deletion in the dialog
- **Effect**: Message is permanently removed from the conversation

## Technical Implementation

### Backend API Endpoints

#### Edit Message
**Endpoint**: `lms.lms.api.edit_chat_message`
**File**: [api.py](lms/lms/api.py:1872-1900)

```python
@frappe.whitelist()
def edit_chat_message(message_id, new_content):
    """Edit a chat message (user messages only)"""
```

**Parameters**:
- `message_id`: Name of the message to edit
- `new_content`: New text content

**Returns**: Updated message document

**Security**:
- Verifies user owns the session
- Only allows editing user messages (not assistant messages)
- Checks write permissions

#### Delete Message
**Endpoint**: `lms.lms.api.delete_chat_message`
**File**: [api.py](lms/lms/api.py:1903-1925)

```python
@frappe.whitelist()
def delete_chat_message(message_id):
    """Delete a chat message"""
```

**Parameters**:
- `message_id`: Name of the message to delete

**Returns**: Success message

**Security**:
- Verifies user owns the session
- Checks delete permissions

### Frontend Components

#### ChatMessage Component
**File**: [ChatMessage.vue](frontend/src/components/Chat/ChatMessage.vue:1)

**New Features**:
- **Edit mode**: Inline textarea with save/cancel buttons
- **Action buttons**: Edit and delete icons that appear on hover
- **State management**: `isEditing` and `editedContent` local state
- **Events**: Emits `@edit` and `@delete` events to parent

**UI Behavior**:
- Buttons only show for user messages
- Buttons appear on hover (hidden by default)
- Edit mode shows textarea with original content
- Confirmation dialog for delete action

#### Chat Store
**File**: [chat.js](frontend/src/stores/chat.js:1)

**New Methods**:
```javascript
editMessage(messageId, newContent)  // Edit a message
deleteMessage(messageId)             // Delete a message
```

**New Resources**:
- `editMessageResource` - Handles edit API calls
- `deleteMessageResource` - Handles delete API calls

**State Updates**:
- Edit: Updates message in local `messages` array
- Delete: Removes message from local `messages` array

#### ProfileAIAssistant Page
**File**: [ProfileAIAssistant.vue](frontend/src/pages/ProfileAIAssistant.vue:1)

**New Handlers**:
```javascript
handleEditMessage(messageId, newContent)  // Triggered when user saves edit
handleDeleteMessage(messageId)             // Triggered when user confirms delete
```

## Usage Examples

### Editing a Message

1. **User sends**: "What courses am I taking?"
2. **Realizes typo**, hovers over message
3. **Clicks edit icon**
4. **Changes to**: "What courses am I currently enrolled in?"
5. **Clicks Save**
6. **Message updates** instantly in the UI

### Deleting a Message

1. **User sends**: Accidental message or duplicate
2. **Hovers over message**
3. **Clicks delete icon**
4. **Confirms** in dialog
5. **Message disappears** from conversation

## Limitations & Considerations

### What CAN Be Edited/Deleted
✅ User's own messages
✅ Messages in sessions they own
✅ Text content only

### What CANNOT Be Edited/Deleted
❌ AI assistant responses (read-only)
❌ Messages in other users' sessions
❌ Message metadata (timestamp, role, etc.)

### Important Notes

1. **No Re-generation**: Editing a user message does NOT trigger a new AI response
   - If you want a new response, send it as a new message
   - The AI's previous response remains unchanged

2. **Conversation Context**: Be careful when deleting messages
   - Subsequent AI responses may reference deleted messages
   - This could make the conversation appear disconnected

3. **No Edit History**: Edits are direct overwrites
   - No version history or "edited" indicator
   - Original message content is lost

4. **Permanent Deletion**: Deleted messages cannot be recovered
   - Consider if you want to keep the conversation flow intact

## Future Enhancements

### Potential Features
1. **Edit History**: Track all edits with timestamps
2. **"Edited" Indicator**: Show when a message has been modified
3. **Regenerate Response**: Option to regenerate AI response after edit
4. **Soft Delete**: Move to trash instead of permanent delete
5. **Bulk Operations**: Select and delete multiple messages
6. **Edit Assistant Messages**: For moderators/instructors only
7. **Undo Delete**: Short-lived undo window

### UX Improvements
1. **Toast Notifications**: Success/error feedback
2. **Loading States**: Show spinner while saving
3. **Keyboard Shortcuts**: Esc to cancel edit, Ctrl+Enter to save
4. **Mobile Gestures**: Swipe actions for edit/delete on mobile

## Testing

### Manual Test Steps

1. **Test Edit**:
   ```
   - Send a message
   - Hover over it
   - Click edit icon
   - Modify text
   - Click Save
   - Verify message updates
   ```

2. **Test Cancel Edit**:
   ```
   - Start editing a message
   - Make changes
   - Click Cancel
   - Verify original message remains
   ```

3. **Test Delete**:
   ```
   - Send a message
   - Hover over it
   - Click delete icon
   - Confirm deletion
   - Verify message removed
   ```

4. **Test Permissions**:
   ```
   - Verify AI messages have no edit/delete buttons
   - Verify buttons only appear on your own messages
   ```

### API Testing

```python
# In Frappe console
import frappe

# Get a message ID
messages = frappe.get_all(
    "LMS Chat Message",
    filters={"role": "user"},
    fields=["name", "content"],
    limit=1
)
msg_id = messages[0].name

# Test edit
from lms.lms.api import edit_chat_message
result = edit_chat_message(msg_id, "Updated content")
print(f"Edited: {result.content}")

# Test delete
from lms.lms.api import delete_chat_message
delete_chat_message(msg_id)
print("Deleted successfully")
```

## Files Modified

### Backend (2 files):
- [lms/lms/api.py](lms/lms/api.py:1872-1925) - Added edit/delete API endpoints

### Frontend (3 files):
- [frontend/src/components/Chat/ChatMessage.vue](frontend/src/components/Chat/ChatMessage.vue:1) - Added edit UI and action buttons
- [frontend/src/stores/chat.js](frontend/src/stores/chat.js:52-163) - Added edit/delete methods and resources
- [frontend/src/pages/ProfileAIAssistant.vue](frontend/src/pages/ProfileAIAssistant.vue:286-302) - Added event handlers

## Troubleshooting

### Edit/Delete Buttons Not Appearing
- **Cause**: CSS hover state not triggering
- **Solution**: Check that message has class `group` and buttons have `group-hover:opacity-100`

### "Permission Denied" Error
- **Cause**: Trying to edit/delete someone else's message
- **Solution**: Verify the message belongs to current user

### Message Not Updating After Edit
- **Cause**: State not refreshing
- **Solution**: Check that `messages` array is reactive and being updated correctly

### Delete Confirmation Not Showing
- **Cause**: Browser blocking confirm dialog
- **Solution**: Check browser settings, or replace with custom modal

## Summary

✅ **Complete edit/delete functionality**
✅ **Inline editing interface**
✅ **Hover-to-reveal action buttons**
✅ **Permission checks**
✅ **Real-time UI updates**
✅ **User-friendly confirmations**

Users now have full control over their message history in the AI Assistant!
