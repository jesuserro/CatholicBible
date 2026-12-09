# 0002. Domain-first monolith

Accepted. Keep one codebase and database, with boundaries around text,
passages, editorial structure, relationships, and publication as those
domains appear. Define interfaces when a concrete caller needs them. Use
transactions for consistent changes across related records while the domains
share PostgreSQL.
