## Overview

This project downloads YouTube transcripts, chunks them into manageable pieces, and uses local LLM and embedding models to create a searchable vector database. Users can query the database with brand-safety questions to retrieve relevant claims from transcripts along with negativity scores.

## Key Features

- **Automated Transcript Processing**: Downloads transcripts via YouTube API and segments them into chunks
- **Intelligent Extraction**: Uses LLM to extract claims and assign negativity scores (0-1)
- **Vector Search**: Semantic search using sentence transformers for finding relevant transcript sections
- **Brand Safety Scoring**: Analyzes content for potential brand risk, profanity, political content, and sensitive topics
- **Local Processing**: Uses local embedding models and LLM API for privacy

## Tech Stack

- **Vector DB**: Chroma (persistent SQLite backend)
- **Embeddings**: Sentence Transformers (all-MiniLM-L6-v2)
- **LLM**: Custom LLM client via HTTP API
- **Database**: SQLite for metadata (videos, creators)
- **Lexing**: Custom tokenizer for transcript chunking

## Usage

```bash
python src/app.py
```

Processes configured videos, then enters interactive query mode for brand-safety analysis.

## Configuration

Edit pyproject.toml:
- `LLM_API_URL`: Your local LLM server endpoint
- `PATH_TO_LOCAL_EMBEDDING_MODEL`: Path to embedding model
- `VIDEO_IDS`: YouTube video IDs to process
