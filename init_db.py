"""
Database initialization script.

Run this script to create all database tables.
Usage: python init_db.py
"""

import asyncio
from app.core.database import init_db, engine
from app.core.models import Base


async def main():
    """Initialize the database."""
    print("Initializing database...")

    async with engine.begin() as conn:
        # Drop all tables (comment out in production!)
        print("Dropping existing tables...")
        await conn.run_sync(Base.metadata.drop_all)

        # Create all tables
        print("Creating tables...")
        await conn.run_sync(Base.metadata.create_all)

    print("✓ Database initialized successfully!")
    print("\nCreated tables:")
    print("  - graphs")
    print("  - runs")
    print("  - logs")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
