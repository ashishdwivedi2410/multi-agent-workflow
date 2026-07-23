"""
CLI entrypoint.

Usage:
    python main.py "I want a refund for order ORD-1001, it arrived broken."
    python main.py --email alice@example.com "I forgot my password, can you reset it?"
"""

from __future__ import annotations

import argparse

from src.service import resolve_ticket


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-agent customer support resolver")
    parser.add_argument("ticket_text", help="The customer's support ticket text")
    parser.add_argument("--email", default="alice@example.com", help="Customer email")
    args = parser.parse_args()

    result = resolve_ticket(args.ticket_text, args.email)

    print("\n" + "=" * 60)
    print("AGENT TRACE")
    print("=" * 60)
    for step in result.get("trace", []):
        print(f"  {step}")

    if result.get("tool_calls_made"):
        print("\n" + "=" * 60)
        print("TOOLS INVOKED")
        print("=" * 60)
        for call in result["tool_calls_made"]:
            print(f"  {call}")

    print("\n" + "=" * 60)
    print("FINAL RESPONSE TO CUSTOMER")
    print("=" * 60)
    print(result.get("final_response", "(no response generated)"))
    print()


if __name__ == "__main__":
    main()