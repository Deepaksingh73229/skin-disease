import os
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from dotenv import load_dotenv

load_dotenv()

DB_NAME = os.getenv("MONGODB_DB_NAME", "skin_disease_db")


class _Cache:
    client: AsyncIOMotorClient | None = None

_cache = _Cache()


async def connect_db() -> AsyncIOMotorClient:
    """Connect (or return cached connection) to MongoDB."""
    if _cache.client is not None:
        return _cache.client

    uri = os.getenv("MONGODB_URI")
    if not uri:
        raise ValueError("MONGODB_URI is not set in environment variables.")

    try:
        _cache.client = AsyncIOMotorClient(uri)
        await _cache.client.admin.command("ping")
        print("🎉 MongoDB connected successfully!")
        return _cache.client
    except Exception as e:
        _cache.client = None
        print(f"❌ MongoDB connection failed: {e}")
        raise


async def close_db() -> None:
    """Cleanly close the MongoDB connection."""
    if _cache.client is not None:
        _cache.client.close()
        _cache.client = None
        print("MongoDB connection closed.")


# ---------------------------------------------------------------------------
# FastAPI dependency — inject db into routes
# ---------------------------------------------------------------------------

async def get_db() -> AsyncIOMotorDatabase:
    """
    FastAPI dependency that returns the Motor database instance.

    Usage:
        @router.get("/something")
        async def handler(db=Depends(get_db)):
            doc = await db["collection"].find_one({})
    """
    client = await connect_db()
    return client[DB_NAME]