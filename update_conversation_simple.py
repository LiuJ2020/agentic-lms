#!/usr/bin/env python3
"""
Simple conversation update script that works with bench.

Usage:
    bench --site SITENAME run-script apps/lms/update_conversation_simple.py --list
    bench --site SITENAME run-script apps/lms/update_conversation_simple.py --session CHAT-0001 --view
    bench --site SITENAME run-script apps/lms/update_conversation_simple.py --session CHAT-0001 --export file.json
    bench --site SITENAME run-script apps/lms/update_conversation_simple.py --session CHAT-0001 --file file.json

Or simpler - from bench directory:
    python apps/lms/update_conversation_simple.py --list
    python apps/lms/update_conversation_simple.py --session CHAT-0001 --view
"""

import argparse
import json
import sys
from pathlib import Path

# Import frappe (assumes we're in bench context)
import frappe


def list_sessions(user=None):
    """List all chat sessions."""
    filters = {}
    if user:
        filters["user"] = user

    sessions = frappe.get_all(
        "LMS Chat Session",
        filters=filters,
        fields=["name", "title", "user", "creation", "modified"],
        order_by="creation desc",
    )

    if not sessions:
        print("No chat sessions found.")
        return

    print("\n" + "=" * 80)
    print(f"{'Session ID':<15} {'Title':<30} {'User':<20} {'Created':<15}")
    print("=" * 80)

    for session in sessions:
        created = session.creation.strftime("%Y-%m-%d %H:%M") if session.creation else "N/A"
        title = session.title[:28] + "..." if len(session.title) > 30 else session.title
        print(f"{session.name:<15} {title:<30} {session.user:<20} {created:<15}")

    print("=" * 80 + "\n")


def view_conversation(session_id):
    """View messages in a conversation."""
    if not frappe.db.exists("LMS Chat Session", session_id):
        print(f"Error: Session '{session_id}' not found")
        return

    session = frappe.get_doc("LMS Chat Session", session_id)
    messages = frappe.get_all(
        "LMS Chat Message",
        filters={"session": session_id},
        fields=["name", "role", "content", "timestamp"],
        order_by="timestamp asc",
    )

    print("\n" + "=" * 80)
    print(f"Session: {session_id}")
    print(f"Title: {session.title}")
    print(f"User: {session.user}")
    print(f"Messages: {len(messages)}")
    print("=" * 80 + "\n")

    for i, msg in enumerate(messages, 1):
        role = msg.role.upper()
        timestamp = msg.timestamp.strftime("%Y-%m-%d %H:%M:%S") if msg.timestamp else "N/A"
        content = msg.content[:200] + "..." if len(msg.content) > 200 else msg.content

        print(f"[{i}] {role} ({msg.name}) - {timestamp}")
        print(f"    {content}")
        print()

    print("=" * 80 + "\n")


def export_conversation(session_id, output_file=None):
    """Export conversation to JSON."""
    if not frappe.db.exists("LMS Chat Session", session_id):
        print(f"Error: Session '{session_id}' not found")
        return

    messages = frappe.get_all(
        "LMS Chat Message",
        filters={"session": session_id},
        fields=["role", "content", "timestamp"],
        order_by="timestamp asc",
    )

    conversation = [{"role": msg.role, "content": msg.content} for msg in messages]

    if output_file:
        Path(output_file).write_text(json.dumps(conversation, indent=2))
        print(f"Conversation exported to: {output_file}")
    else:
        print(json.dumps(conversation, indent=2))


def update_conversation(session_id, messages_data):
    """Update entire conversation."""
    if not frappe.db.exists("LMS Chat Session", session_id):
        print(f"Error: Session '{session_id}' not found")
        return False

    session = frappe.get_doc("LMS Chat Session", session_id)

    existing_messages = frappe.get_all(
        "LMS Chat Message",
        filters={"session": session_id},
        fields=["name"],
    )

    print(f"\nUpdating session: {session_id}")
    print(f"Current messages: {len(existing_messages)}")
    print(f"New messages: {len(messages_data)}")

    if existing_messages:
        response = input(
            f"\nThis will DELETE {len(existing_messages)} existing messages and replace with {len(messages_data)} new ones.\nContinue? [y/N]: "
        )
        if response.lower() != "y":
            print("Cancelled.")
            return False

    # Delete existing messages
    for msg in existing_messages:
        frappe.delete_doc("LMS Chat Message", msg.name, force=1)

    print(f"Deleted {len(existing_messages)} existing messages")

    # Create new messages
    created_count = 0
    for i, msg_data in enumerate(messages_data):
        if "role" not in msg_data or "content" not in msg_data:
            print(f"Warning: Skipping invalid message at index {i}: {msg_data}")
            continue

        if msg_data["role"] not in ["user", "assistant", "system"]:
            print(f"Warning: Invalid role '{msg_data['role']}' at index {i}")
            continue

        new_msg = frappe.get_doc(
            {
                "doctype": "LMS Chat Message",
                "session": session_id,
                "role": msg_data["role"],
                "content": msg_data["content"],
            }
        )
        new_msg.insert()
        created_count += 1

    # Update session title if needed
    if messages_data and messages_data[0]["role"] == "user":
        if session.title in ["New Chat", ""] or len(session.title) < 5:
            first_message = messages_data[0]["content"]
            session.title = first_message[:50] + ("..." if len(first_message) > 50 else "")
            session.save()

    frappe.db.commit()

    print(f"Created {created_count} new messages")
    print(f"✓ Conversation updated successfully!\n")
    return True


def main():
    parser = argparse.ArgumentParser(description="Update chat conversations")

    parser.add_argument("--session", help="Chat session ID")
    parser.add_argument("--list", action="store_true", help="List all sessions")
    parser.add_argument("--user", help="Filter sessions by user")
    parser.add_argument("--view", action="store_true", help="View conversation")
    parser.add_argument("--export", help="Export to JSON file")
    parser.add_argument("--file", help="Update from JSON file")

    args = parser.parse_args()

    # Initialize frappe if not already initialized
    if not frappe.local.site:
        print("Error: Frappe not initialized. Use: bench --site SITENAME run-script ...")
        sys.exit(1)

    try:
        if args.list:
            list_sessions(args.user)
            return

        if not args.session:
            print("Error: --session required (unless using --list)")
            parser.print_help()
            sys.exit(1)

        if args.view:
            view_conversation(args.session)
            return

        if args.export:
            export_conversation(args.session, args.export)
            return

        if args.file:
            file_path = Path(args.file)
            if not file_path.exists():
                print(f"Error: File not found: {args.file}")
                sys.exit(1)

            try:
                messages = json.loads(file_path.read_text())
                if not isinstance(messages, list):
                    print("Error: JSON must be a list of messages")
                    sys.exit(1)

                update_conversation(args.session, messages)
            except json.JSONDecodeError as e:
                print(f"Error: Invalid JSON: {e}")
                sys.exit(1)
            return

        parser.print_help()

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
