# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-06-04

### Added
- **Core RAG Engine**: Implemented hybrid search combining BM25 keyword matching and ChromaDB semantic vector search.
- **Reciprocal Rank Fusion (RRF)**: Added RRF to merge and optimize retrieval results.
- **Reranking**: Integrated Flashrank for late-interaction reranking of retrieved contexts.
- **API Backend**: Built a robust FastAPI backend with JWT authentication, document upload handling, and SSE streaming for chat responses.
- **Frontend Dashboard**: Created a modern, glassmorphic React/Vite dashboard for document management and chat interactions.
- **Document Processing**: Added support for parsing PDF, DOCX, TXT, and Markdown files with advanced recursive chunking and metadata prefixing.
- **Dockerization**: Included `Dockerfile`s and `docker-compose.yml` for simplified, containerized deployment.
- **Testing Suite**: Added Pytest suite covering ingestion boundaries and API health/RRF logic.

### Changed
- Migrated all Pydantic schemas to v2 `ConfigDict`.
- Updated FastAPI app initialization to use the modern `@asynccontextmanager` lifespan handler.
- Fixed SQLAlchemy 2.0 raw SQL execution in health checks.

### Fixed
- Addressed all deprecation warnings in the backend test suite.
