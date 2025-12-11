"""Markdown processor for cleaning and chunking downloaded articles."""

import re
from pathlib import Path
from typing import Any

import tiktoken

from .config import ARTICLES_DIR, EMBEDDING_MODEL, MAX_TOKENS_PER_CHUNK


class MarkdownProcessor:
    """Process markdown files by cleaning Medium noise and chunking content."""

    # Patterns to remove Medium UI noise
    NOISE_PATTERNS = [
        r"\[Sitemap\]\([^)]+\)",  # Sitemap links
        r"\[Open in app\]\([^)]+\)",  # Open in app links
        r"\[Sign in\]\([^)]+\)",  # Sign in links
        r"\[Sign up\]\([^)]+\)",  # Sign up links
        r"\[Listen\]\([^)]+\)",  # Listen links
        r"\[Share\]\([^)]+\)",  # Share links
        r"\[Medium Logo\]\([^)]+\)",  # Medium logo
        r"\[Search\]\([^)]+\)",  # Search links
        r"!\[\]\(https://miro\.medium\.com[^)]+\)",  # Medium images without alt text
        r"\[\]\(https://medium\.com/m/signin[^)]+\)",  # Empty signin links
        r"\[\]\(https://rsci\.app\.link[^)]+\)",  # App links
        r"Sign up\nSign in",  # Duplicate nav text
        r"Member-only story",  # Member-only label
        r"--\n--",  # Clap separators
        r"Press enter or click to view image in full size",  # Image instructions
        r"\d+K? followers",  # Follower counts
        r"·\d+ following",  # Following counts
        r"\d+ min read",  # Read time
        r"·\n\d+ day[s]? ago",  # Date posted
    ]

    def __init__(self):
        self.tokenizer = tiktoken.encoding_for_model(EMBEDDING_MODEL)
        self.max_tokens = MAX_TOKENS_PER_CHUNK

    def _count_tokens(self, text: str) -> int:
        """Count tokens, allowing special tokens that may appear in articles."""
        # Disable special token check - articles may contain tokens like <|endoftext|>
        return len(self.tokenizer.encode(text, disallowed_special=()))

    def clean_markdown(self, content: str) -> str:
        """Remove Medium UI noise from markdown content."""
        cleaned = content

        # Apply noise patterns
        for pattern in self.NOISE_PATTERNS:
            cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)

        # Remove excessive newlines
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

        # Remove lines that are just dashes or underscores
        cleaned = re.sub(r"^[-_]{2,}$", "", cleaned, flags=re.MULTILINE)

        # Remove empty markdown links []()
        cleaned = re.sub(r"\[\]\([^)]*\)", "", cleaned)

        # Remove standalone image markdown with tracking URLs
        cleaned = re.sub(
            r"!\[[^\]]*\]\(https://miro\.medium\.com[^)]+\)\n*", "", cleaned
        )

        # Clean up author info sections (repeated author names/links)
        cleaned = re.sub(r"(\[!\[[^\]]*\]\([^)]+\)\]\([^)]+\)\n*){2,}", "", cleaned)

        # Remove "Written by" duplicate sections
        cleaned = re.sub(r"## \[Written by [^\]]+\]\([^)]+\)", "", cleaned)

        return cleaned.strip()

    def extract_metadata(self, content: str, filepath: Path) -> dict[str, Any]:
        """Extract metadata from markdown content."""
        metadata = {
            "source_file": filepath.name,
            "source_path": str(filepath),
        }

        # Extract title (first H1)
        title_match = re.search(r"^# (.+)$", content, re.MULTILINE)
        if title_match:
            metadata["title"] = title_match.group(1).strip()

        # Extract source URL
        source_match = re.search(r"\*\*Source:\*\* (https?://[^\s\n]+)", content)
        if source_match:
            metadata["source_url"] = source_match.group(1).strip()

        return metadata

    def chunk_by_sections(
        self, content: str, metadata: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Split content into chunks by sections/headers."""
        chunks = []

        # Split by headers (## or ###)
        sections = re.split(r"(?=^##+ )", content, flags=re.MULTILINE)

        current_chunk = ""
        current_tokens = 0

        for section in sections:
            section = section.strip()
            if not section:
                continue

            section_tokens = self._count_tokens(section)

            # If section fits in current chunk, add it
            if current_tokens + section_tokens <= self.max_tokens:
                current_chunk += "\n\n" + section if current_chunk else section
                current_tokens += section_tokens
            else:
                # Save current chunk if not empty
                if current_chunk:
                    chunks.append(
                        self._create_chunk(current_chunk, metadata, len(chunks))
                    )

                # If section is too large, split it further
                if section_tokens > self.max_tokens:
                    sub_chunks = self._split_large_section(
                        section, metadata, len(chunks)
                    )
                    chunks.extend(sub_chunks)
                    current_chunk = ""
                    current_tokens = 0
                else:
                    current_chunk = section
                    current_tokens = section_tokens

        # Don't forget the last chunk
        if current_chunk:
            chunks.append(self._create_chunk(current_chunk, metadata, len(chunks)))

        # Update total_chunks in metadata
        for i, chunk in enumerate(chunks):
            chunk["metadata"]["total_chunks"] = len(chunks)
            chunk["metadata"]["chunk_index"] = i

        return chunks

    def _split_large_section(
        self, section: str, metadata: dict[str, Any], start_index: int
    ) -> list[dict[str, Any]]:
        """Split a large section into smaller chunks by paragraphs."""
        chunks = []
        paragraphs = section.split("\n\n")

        current_chunk = ""
        current_tokens = 0

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            para_tokens = self._count_tokens(para)

            # If a single paragraph is too large, split it by sentences
            if para_tokens > self.max_tokens:
                if current_chunk:
                    chunks.append(
                        self._create_chunk(
                            current_chunk, metadata, start_index + len(chunks)
                        )
                    )
                    current_chunk = ""
                    current_tokens = 0
                # Split oversized paragraph
                sub_chunks = self._split_oversized_text(
                    para, metadata, start_index + len(chunks)
                )
                chunks.extend(sub_chunks)
                continue

            if current_tokens + para_tokens <= self.max_tokens:
                current_chunk += "\n\n" + para if current_chunk else para
                current_tokens += para_tokens
            else:
                if current_chunk:
                    chunks.append(
                        self._create_chunk(
                            current_chunk, metadata, start_index + len(chunks)
                        )
                    )
                current_chunk = para
                current_tokens = para_tokens

        if current_chunk:
            chunks.append(
                self._create_chunk(current_chunk, metadata, start_index + len(chunks))
            )

        return chunks

    def _split_oversized_text(
        self, text: str, metadata: dict[str, Any], start_index: int
    ) -> list[dict[str, Any]]:
        """Split oversized text by sentences or character limit as last resort."""
        chunks = []

        # Try splitting by sentences first
        sentences = re.split(r"(?<=[.!?])\s+", text)

        current_chunk = ""
        current_tokens = 0

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue

            sent_tokens = self._count_tokens(sentence)

            # If single sentence is still too large, split by character limit
            if sent_tokens > self.max_tokens:
                if current_chunk:
                    chunks.append(
                        self._create_chunk(
                            current_chunk, metadata, start_index + len(chunks)
                        )
                    )
                    current_chunk = ""
                    current_tokens = 0
                # Force split by approximate character count
                char_limit = self.max_tokens * 3  # Rough estimate: 3 chars per token
                for i in range(0, len(sentence), char_limit):
                    chunk_text = sentence[i : i + char_limit]
                    if chunk_text.strip():
                        chunks.append(
                            self._create_chunk(
                                chunk_text.strip(), metadata, start_index + len(chunks)
                            )
                        )
                continue

            if current_tokens + sent_tokens <= self.max_tokens:
                current_chunk += " " + sentence if current_chunk else sentence
                current_tokens += sent_tokens
            else:
                if current_chunk:
                    chunks.append(
                        self._create_chunk(
                            current_chunk, metadata, start_index + len(chunks)
                        )
                    )
                current_chunk = sentence
                current_tokens = sent_tokens

        if current_chunk:
            chunks.append(
                self._create_chunk(current_chunk, metadata, start_index + len(chunks))
            )

        return chunks

    def _create_chunk(
        self, content: str, metadata: dict[str, Any], index: int
    ) -> dict[str, Any]:
        """Create a chunk dictionary with content and metadata."""
        chunk_metadata = metadata.copy()
        chunk_metadata["chunk_index"] = index
        chunk_metadata["token_count"] = self._count_tokens(content)

        return {"content": content, "metadata": chunk_metadata}

    def process_file(self, filepath: Path) -> list[dict[str, Any]]:
        """Process a single markdown file into chunks."""
        print(f"Processing: {filepath.name}")

        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        # Extract metadata before cleaning
        metadata = self.extract_metadata(content, filepath)

        # Clean the content
        cleaned = self.clean_markdown(content)

        # Chunk the content
        chunks = self.chunk_by_sections(cleaned, metadata)

        print(f"  Created {len(chunks)} chunks")
        return chunks

    def process_directory(self, directory: Path | None = None) -> list[dict[str, Any]]:
        """Process all markdown files in a directory."""
        directory = directory or ARTICLES_DIR

        if not directory.exists():
            raise FileNotFoundError(f"Directory not found: {directory}")

        all_chunks = []
        md_files = list(directory.glob("*.md"))

        print(f"Found {len(md_files)} markdown files in {directory}")

        for filepath in md_files:
            chunks = self.process_file(filepath)
            all_chunks.extend(chunks)

        print(f"\nTotal chunks created: {len(all_chunks)}")
        return all_chunks

    def get_stats(self, chunks: list[dict[str, Any]]) -> dict[str, Any]:
        """Get statistics about processed chunks."""
        if not chunks:
            return {"total_chunks": 0, "total_tokens": 0, "avg_tokens_per_chunk": 0}

        total_tokens = sum(c["metadata"].get("token_count", 0) for c in chunks)

        return {
            "total_chunks": len(chunks),
            "total_tokens": total_tokens,
            "avg_tokens_per_chunk": total_tokens / len(chunks),
        }
