"""
test_groq_key.py

Standalone check: does GROQ_API_KEY work at all?
Makes ONE minimal, cheap call directly to Groq — bypasses LangGraph,
the agent loop, and ArXiv entirely, so a failure here means the problem
is the key/network to Groq specifically, not the rest of the app.

Usage:
    python test_groq_key.py
"""
import os
import sys
from dotenv import load_dotenv

load_dotenv()


def main():
    api_key = os.getenv("GROQ_API_KEY")

    print("=" * 60)
    print("Groq API key check")
    print("=" * 60)

    if not api_key or api_key.strip() in ("", "your_groq_api_key_here"):
        print("FAILED: GROQ_API_KEY is missing or still the placeholder.")
        print("        Open .env and paste your real key from console.groq.com")
        sys.exit(1)

    print(f"[1/2] Found GROQ_API_KEY in environment (starts with "
          f"{api_key[:7]}..., length {len(api_key)})")

    print("[2/2] Sending a minimal test request to Groq ...")
    try:
        from langchain_groq import ChatGroq
        from langchain_core.messages import HumanMessage

        llm = ChatGroq(
            model="llama-3.3-70b-versatile",
            api_key=api_key,
            temperature=0,
            timeout=15,   # fail fast instead of hanging
        )
        response = llm.invoke([HumanMessage(content="Reply with exactly: OK")])

        print(f"      Response: {response.content!r}")
        print("\nRESULT: Groq API key is valid and reachable.")
        sys.exit(0)

    except Exception as exc:
        print(f"      FAILED: {exc}")
        print("\nRESULT: Groq API call failed. Common causes:")
        print("  - Invalid/expired API key -> check console.groq.com")
        print("  - Network/proxy blocking api.groq.com -> see RUN_AND_TEST.md Section 5")
        print("  - Model name deprecated/renamed -> check console.groq.com for current model IDs")
        sys.exit(1)


if __name__ == "__main__":
    main()
