#!/usr/bin/env python3
"""Seed CyberGuard AI with 30 days of demo data."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.database import init_db
from app.services.data_seeder import get_data_stats, seed_demo_data


async def main():
    clear = "--clear" in sys.argv
    days = 30
    for arg in sys.argv[1:]:
        if arg.isdigit():
            days = int(arg)
    await init_db()
    print(f"Seeding {days} days of data (clear={clear})...")
    result = await seed_demo_data(days=days, clear_existing=clear)
    stats = await get_data_stats()
    print("Done:", result)
    print("Total counts:", stats)


if __name__ == "__main__":
    asyncio.run(main())
