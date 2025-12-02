#!/usr/bin/env python3
"""
Update Chat Conversation Script

This script allows you to update an entire chat conversation from the command line,
including both user and assistant messages.

Usage:
    # Interactive mode
    python update_conversation.py --session CHAT-0001

    # From JSON file
    python update_conversation.py --session CHAT-0001 --file conversation.json

    # List sessions
    python update_conversation.py --list

    # View conversation
    python update_conversation.py --session CHAT-0001 --view

Example JSON format:
[
    {"role": "user", "content": "What is Python?"},
    {"role": "assistant", "content": "Python is a programming language..."},
    {"role": "user", "content": "How do I learn it?"},
    {"role": "assistant", "content": "Start with the basics..."}
]
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path


def setup_frappe():
    """Initialize Frappe context."""
    # Add frappe-bench to path
    # Script is at: apps/lms/update_conversation.py
    # So: .parent = apps/lms/, .parent.parent = apps/, .parent.parent.parent = frappe-bench/
    bench_path = Path(__file__).parent.parent.parent

    # Change to bench directory (Frappe expects to run from there)
    import os
    os.chdir(str(bench_path))

    sys.path.insert(0, str(bench_path))
    sys.path.insert(0, str(bench_path / "apps" / "frappe"))

    import frappe

    # Get site name from current_site.txt or currentsite.txt
    sites_dir = bench_path / "sites"

    # Try different possible current site file names
    current_site_files = [
        sites_dir / "currentsite.txt",
        sites_dir / "current_site.txt",
    ]

    site = None
    for current_site_file in current_site_files:
        if current_site_file.exists():
            site = current_site_file.read_text().strip()
            break

    if not site:
        # Try to find site directories
        if not sites_dir.exists():
            print(f"Error: Sites directory not found at {sites_dir}")
            sys.exit(1)

        sites = [
            d.name
            for d in sites_dir.iterdir()
            if d.is_dir() and not d.name.startswith(".")
        ]
        # Filter out 'assets' directory
        sites = [s for s in sites if s != "assets"]

        if not sites:
            print("Error: Could not find any sites. Please specify with --site option")
            sys.exit(1)

        # Validate sites by checking for site_config.json
        valid_sites = []
        for s in sites:
            site_config = sites_dir / s / "site_config.json"
            if site_config.exists():
                valid_sites.append(s)

        if not valid_sites:
            print(f"Error: No valid sites found (checked: {', '.join(sites)})")
            print("Please specify with --site option")
            sys.exit(1)

        # Use the first valid site (alphabetically)
        # This will prefer 'agentic' over 'learning.agentic'
        valid_sites.sort()
        site = valid_sites[0]

        print(f"Using site: {site}")

    # Initialize frappe with both site name and sites path
    # Set up environment to avoid file logging issues
    import os
    os.environ.setdefault("FRAPPE_SITE", site)

    frappe.init(site=site, sites_path=str(sites_dir))

    # Suppress file logging to avoid permission issues
    frappe.conf.disable_file_logging = True

    frappe.connect()
    return frappe


def list_sessions(frappe, user=None):
    """List all chat sessions for a user."""
    filters = {}
    if user:
        filters["user"] = user
    else:
        # Default to current user if available
        if hasattr(frappe, "session") and frappe.session.user:
            filters["user"] = frappe.session.user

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


def view_conversation(frappe, session_id):
    """View messages in a conversation."""
    # Verify session exists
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


def export_conversation(frappe, session_id, output_file=None):
    """Export conversation to JSON file."""
    if not frappe.db.exists("LMS Chat Session", session_id):
        print(f"Error: Session '{session_id}' not found")
        return

    messages = frappe.get_all(
        "LMS Chat Message",
        filters={"session": session_id},
        fields=["role", "content", "timestamp"],
        order_by="timestamp asc",
    )

    # Convert to simple format
    conversation = [{"role": msg.role, "content": msg.content} for msg in messages]

    if output_file:
        output_path = Path(output_file)
        output_path.write_text(json.dumps(conversation, indent=2))
        print(f"Conversation exported to: {output_path}")
    else:
        print(json.dumps(conversation, indent=2))


def update_conversation(frappe, session_id, messages_data):
    """
    Update entire conversation with new messages.

    Args:
        frappe: Frappe instance
        session_id: Chat session ID
        messages_data: List of dicts with 'role' and 'content'
    """
    # Verify session exists
    if not frappe.db.exists("LMS Chat Session", session_id):
        print(f"Error: Session '{session_id}' not found")
        return False

    session = frappe.get_doc("LMS Chat Session", session_id)

    # Get existing messages
    existing_messages = frappe.get_all(
        "LMS Chat Message",
        filters={"session": session_id},
        fields=["name"],
    )

    print(f"\nUpdating session: {session_id}")
    print(f"Current messages: {len(existing_messages)}")
    print(f"New messages: {len(messages_data)}")

    # Confirm deletion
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

        # Validate role
        if msg_data["role"] not in ["user", "assistant", "system"]:
            print(
                f"Warning: Invalid role '{msg_data['role']}' at index {i}. Must be 'user', 'assistant', or 'system'"
            )
            continue

        # Create new message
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

    # Update session title if provided in metadata
    if messages_data and messages_data[0]["role"] == "user":
        # Use first user message as title if current title is generic
        if session.title in ["New Chat", ""] or len(session.title) < 5:
            first_message = messages_data[0]["content"]
            session.title = first_message[:50] + ("..." if len(first_message) > 50 else "")
            session.save()

    frappe.db.commit()

    print(f"Created {created_count} new messages")
    print(f"✓ Conversation updated successfully!\n")
    return True


def interactive_mode(frappe, session_id):
    """Interactive mode to build conversation."""
    print("\n" + "=" * 80)
    print("INTERACTIVE CONVERSATION BUILDER")
    print("=" * 80)
    print("Enter messages one by one. Type 'done' when finished.")
    print("Format: <role>: <content>")
    print("Roles: user, assistant, system")
    print("\nExample:")
    print("  user: What is Python?")
    print("  assistant: Python is a programming language...")
    print("=" * 80 + "\n")

    messages = []

    while True:
        try:
            line = input(f"Message {len(messages) + 1} (or 'done'): ").strip()

            if line.lower() == "done":
                break

            if ":" not in line:
                print("Error: Format must be '<role>: <content>'")
                continue

            role, content = line.split(":", 1)
            role = role.strip().lower()
            content = content.strip()

            if role not in ["user", "assistant", "system"]:
                print("Error: Role must be 'user', 'assistant', or 'system'")
                continue

            if not content:
                print("Error: Content cannot be empty")
                continue

            messages.append({"role": role, "content": content})
            print(f"  ✓ Added {role} message ({len(content)} chars)\n")

        except KeyboardInterrupt:
            print("\n\nCancelled.")
            return None

    if not messages:
        print("No messages entered.")
        return None

    # Show summary
    print("\n" + "=" * 80)
    print("SUMMARY")
    print("=" * 80)
    for i, msg in enumerate(messages, 1):
        content_preview = msg["content"][:60] + "..." if len(msg["content"]) > 60 else msg["content"]
        print(f"{i}. [{msg['role']}] {content_preview}")

    print("=" * 80 + "\n")

    return messages


def main():
    parser = argparse.ArgumentParser(
        description="Update chat conversations from command line",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List all sessions
  python update_conversation.py --list

  # View a conversation
  python update_conversation.py --session CHAT-0001 --view

  # Export conversation to JSON
  python update_conversation.py --session CHAT-0001 --export conversation.json

  # Update from JSON file
  python update_conversation.py --session CHAT-0001 --file conversation.json

  # Interactive mode
  python update_conversation.py --session CHAT-0001 --interactive

  # Specify site
  python update_conversation.py --site mysite.localhost --list
        """,
    )

    parser.add_argument("--site", help="Frappe site name (optional)")
    parser.add_argument("--session", help="Chat session ID (e.g., CHAT-0001)")
    parser.add_argument("--list", action="store_true", help="List all sessions")
    parser.add_argument("--user", help="Filter sessions by user (for --list)")
    parser.add_argument("--view", action="store_true", help="View conversation")
    parser.add_argument("--export", help="Export conversation to JSON file")
    parser.add_argument("--file", help="JSON file with conversation messages")
    parser.add_argument(
        "--interactive", "-i", action="store_true", help="Interactive mode"
    )

    args = parser.parse_args()

    # Initialize Frappe
    frappe = setup_frappe()

    # If site specified, reconnect
    if args.site:
        frappe.init(site=args.site)
        frappe.connect()

    try:
        # List sessions
        if args.list:
            list_sessions(frappe, args.user)
            return

        # Require session ID for other operations
        if not args.session:
            parser.print_help()
            print("\nError: --session required (unless using --list)")
            sys.exit(1)

        # View conversation
        if args.view:
            view_conversation(frappe, args.session)
            return

        # Export conversation
        if args.export:
            export_conversation(frappe, args.session, args.export)
            return

        # Interactive mode
        if args.interactive:
            messages = interactive_mode(frappe, args.session)
            if messages:
                update_conversation(frappe, args.session, messages)
            return

        # Update from file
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

                update_conversation(frappe, args.session, messages)
            except json.JSONDecodeError as e:
                print(f"Error: Invalid JSON in file: {e}")
                sys.exit(1)
            return

        # No action specified
        parser.print_help()
        print("\nError: Specify --view, --export, --file, or --interactive")

    finally:
        frappe.destroy()


if __name__ == "__main__":
    main()
