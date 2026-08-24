#!/usr/bin/env python3
"""Interactive query CLI for the RAG system."""

import argparse
import sys

from rag import RAGSystem


def interactive_mode(rag: RAGSystem, show_context: bool = False):
    """Run interactive query mode."""
    print("\n=== RAG Query Interface ===")
    print("Type your questions to search the knowledge base.")
    print("Commands: 'quit' to exit, 'stats' for system stats, 'clear' to clear screen")
    print("-" * 50)

    while True:
        try:
            question = input("\nQuestion: ").strip()

            if not question:
                continue

            if question.lower() in ("quit", "exit", "q"):
                print("Goodbye!")
                break

            if question.lower() == "stats":
                stats = rag.get_stats()
                print("\nSystem Statistics:")
                for key, value in stats.items():
                    print(f"  {key}: {value}")
                continue

            if question.lower() == "clear":
                print("\033[H\033[J", end="")  # Clear screen
                continue

            # Query the RAG system
            response = rag.query(question, show_context=show_context)
            print(f"\nAnswer:\n{response}")

        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\nError: {e}")


def search_mode(rag: RAGSystem, query: str, k: int = 5):
    """Search for relevant chunks without generating a response."""
    print(f"\nSearching for: {query}")
    print("-" * 50)

    results = rag.search(query, k=k)

    if not results:
        print("No relevant documents found.")
        return

    for i, doc in enumerate(results, 1):
        title = doc["metadata"].get(
            "title", doc["metadata"].get("source_file", "Unknown")
        )
        print(f"\n[{i}] {title}")
        print(f"    Similarity: {doc['similarity']:.3f}")
        print(f"    Content: {doc['content'][:300]}...")


def main():
    parser = argparse.ArgumentParser(
        description="Query the RAG knowledge base",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python query.py                          # Interactive mode
  python query.py -q "What is RAG?"        # Single query with response
  python query.py -s "chunking strategies" # Search only (no LLM response)
  python query.py -c                       # Interactive mode with context shown
        """,
    )
    parser.add_argument(
        "-q", "--query", type=str, help="Single query to run (non-interactive)"
    )
    parser.add_argument(
        "-s", "--search", type=str, help="Search only (no LLM response)"
    )
    parser.add_argument(
        "-k", type=int, default=5, help="Number of results to retrieve (default: 5)"
    )
    parser.add_argument(
        "-c", "--context", action="store_true", help="Show retrieved context"
    )

    args = parser.parse_args()

    # Initialize RAG system
    print("Connecting to RAG system...")
    try:
        rag = RAGSystem()
    except Exception as e:
        print(f"Error connecting to database: {e}")
        print("\nMake sure pgvector is running and the database is built.")
        print("Run: python build_vectordb.py")
        sys.exit(1)

    # Check if database has documents
    doc_count = rag.vector_store.get_document_count()
    if doc_count == 0:
        print("\nWarning: Database is empty. Please run build_vectordb.py first.")
        rag.close()
        sys.exit(1)

    print(f"Connected. {doc_count} documents in database.")

    try:
        if args.search:
            # Search mode
            search_mode(rag, args.search, k=args.k)
        elif args.query:
            # Single query mode
            response = rag.query(args.query, k=args.k, show_context=args.context)
            print(f"\nAnswer:\n{response}")
        else:
            # Interactive mode
            interactive_mode(rag, show_context=args.context)
    finally:
        rag.close()


if __name__ == "__main__":
    main()
