#!/usr/bin/env python3
"""Script to build the vector database from downloaded articles."""

import sys
from pathlib import Path

from rag import RAGSystem
from rag.config import ARTICLES_DIR


def main():
    print("=== Building Vector Database ===\n")

    # Check if articles directory exists and has files
    if not ARTICLES_DIR.exists():
        print(f"Error: Articles directory not found: {ARTICLES_DIR}")
        print("Please download articles first using download_articles.py")
        sys.exit(1)

    md_files = list(ARTICLES_DIR.glob("*.md"))
    if not md_files:
        print(f"Error: No markdown files found in {ARTICLES_DIR}")
        print("Please download articles first using download_articles.py")
        sys.exit(1)

    print(f"Found {len(md_files)} articles to process")

    # Initialize RAG system
    print("\nInitializing RAG system...")
    try:
        rag = RAGSystem()
    except Exception as e:
        print(f"Error connecting to database: {e}")
        print("\nMake sure pgvector is running. You can start it with:")
        print("  docker compose -f docker/docker-compose.yml up -d")
        sys.exit(1)

    # Check if database already has documents
    doc_count = rag.vector_store.get_document_count()
    if doc_count > 0:
        response = input(
            f"\nDatabase already contains {doc_count} documents. Clear and rebuild? (y/n): "
        )
        if response.lower() == "y":
            print("Clearing existing documents...")
            rag.clear()
        else:
            print("Keeping existing documents. Adding new articles...")

    # Ingest articles
    print("\nIngesting articles...")
    try:
        num_chunks = rag.ingest_directory(ARTICLES_DIR)

        if num_chunks > 0:
            print("\n=== Vector database built successfully! ===")

            # Show system stats
            stats = rag.get_stats()
            print("\nSystem Statistics:")
            print(f"  Total documents: {stats['total_documents']}")
            print(f"  Embedding model: {stats['embedding_model']}")
            print(f"  Embedding dimensions: {stats['embedding_dimensions']}")
            print(f"  Chat model: {stats['chat_model']}")

    except Exception as e:
        print(f"\nError building vector database: {e}")
        sys.exit(1)
    finally:
        rag.close()


if __name__ == "__main__":
    main()

