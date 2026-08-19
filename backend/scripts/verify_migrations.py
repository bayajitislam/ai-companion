import asyncio
import sys
from pathlib import Path
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

# Ensure backend folder is on python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.config import settings


async def async_verify_migration_state() -> bool:
    """Verify database migration status against Alembic head revisions using async engine."""
    print("[INFO] Checking Alembic Database Migration Status...")
    ini_path = Path(__file__).parent.parent / "alembic.ini"
    if not ini_path.exists():
        print(f"[FAIL] alembic.ini not found at {ini_path}", file=sys.stderr)
        return False

    alembic_cfg = Config(str(ini_path))

    try:
        script = ScriptDirectory.from_config(alembic_cfg)
        head_revision = script.get_current_head()

        engine = create_async_engine(str(settings.DATABASE_URL))
        async with engine.connect() as conn:
            res = await conn.execute(text("SELECT version_num FROM alembic_version;"))
            current_revision = res.scalar()

        await engine.dispose()

        print(f"Current DB Revision : {current_revision}")
        print(f"Alembic Head Revision: {head_revision}")

        if current_revision == head_revision or (current_revision is None and head_revision is None):
            print("MIGRATION STATUS: VERIFIED (UP-TO-DATE)")
            return True
        else:
            print(f"MIGRATION STATUS: OUTDATED (DB: {current_revision}, HEAD: {head_revision})", file=sys.stderr)
            return False
    except Exception as e:
        print(f"[FAIL] Migration verification error: {e}", file=sys.stderr)
        return False


def verify_migration_state() -> bool:
    try:
        loop = asyncio.get_running_loop()
        future = asyncio.run_coroutine_threadsafe(async_verify_migration_state(), loop)
        return future.result()
    except RuntimeError:
        return asyncio.run(async_verify_migration_state())


if __name__ == "__main__":
    success = verify_migration_state()
    sys.exit(0 if success else 1)
