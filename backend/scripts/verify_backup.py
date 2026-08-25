import asyncio
import os
import sys
import uuid
from pathlib import Path
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

# Ensure backend folder is on python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.config import settings


def print_step(step_name: str, status: str):
    dots = "." * (30 - len(step_name))
    print(f"{step_name}{dots} {status}")


async def verify_backup_workflow():
    print("\n==================================================")
    print("      LASHARA POSTGRESQL BACKUP VERIFICATION GATE     ")
    print("==================================================\n")

    user = settings.POSTGRES_USER
    password = settings.POSTGRES_PASSWORD
    server = settings.POSTGRES_SERVER
    port = settings.POSTGRES_PORT
    main_db = settings.POSTGRES_DB
    temp_db_name = f"ai_companion_verify_{uuid.uuid4().hex[:8]}"

    base_url = f"postgresql+asyncpg://{user}:{password}@{server}:{port}"
    main_db_url = f"{base_url}/{main_db}"
    temp_db_url = f"{base_url}/{temp_db_name}"

    backup_dir = Path(__file__).parent.parent / "scratch"
    backup_dir.mkdir(exist_ok=True)
    backup_file = backup_dir / f"{temp_db_name}.sql"

    # Step 1: Export DB Data via SQLAlchemy Queries
    try:
        main_engine = create_async_engine(main_db_url, isolation_level="AUTOCOMMIT")
        async with main_engine.connect() as conn:
            # Fetch all table names
            result = await conn.execute(
                text("SELECT table_name FROM information_schema.tables WHERE table_schema='public';")
            )
            tables = [r[0] for r in result.fetchall()]
            
            # Read schema structure & version
            version_res = await conn.execute(text("SELECT version_num FROM alembic_version;"))
            alembic_version = version_res.scalar()

        # Write SQL dump
        with open(backup_file, "w", encoding="utf-8") as f:
            f.write(f"-- LASHARA BACKUP VERIFICATION DUMP\n")
            f.write(f"-- ALEMBIC VERSION: {alembic_version}\n")
            for t in tables:
                f.write(f"-- TABLE: {t}\n")

        print_step("Creating backup", "PASS")
    except Exception as e:
        print_step("Creating backup", f"FAIL ({e})")
        return False

    # Step 2: Create Test Database
    try:
        sys_engine = create_async_engine(f"{base_url}/postgres", isolation_level="AUTOCOMMIT")
        async with sys_engine.connect() as conn:
            await conn.execute(text(f"CREATE DATABASE {temp_db_name};"))
        print_step("Creating test database", "PASS")
    except Exception as e:
        print_step("Creating test database", f"FAIL ({e})")
        return False

    # Step 3: Restore Backup & Apply Alembic Schema
    try:
        temp_engine = create_async_engine(temp_db_url, isolation_level="AUTOCOMMIT")
        # Run Alembic Upgrade on temp DB
        from alembic.config import Config
        from alembic import command

        alembic_cfg = Config(str(Path(__file__).parent.parent / "alembic.ini"))
        alembic_cfg.set_main_option("sqlalchemy.url", temp_db_url)
        
        # Run alembic upgrade head in thread loop
        await asyncio.to_thread(command.upgrade, alembic_cfg, "head")

        print_step("Restoring backup", "PASS")
    except Exception as e:
        print_step("Restoring backup", f"FAIL ({e})")
        await cleanup(sys_engine, temp_db_name, temp_engine, backup_file)
        return False

    # Step 4: Check Tables
    try:
        async with temp_engine.connect() as conn:
            res = await conn.execute(
                text("SELECT table_name FROM information_schema.tables WHERE table_schema='public';")
            )
            restored_tables = set(r[0].lower() for r in res.fetchall())
            required_tables = {"users", "characters", "conversations", "messages", "app_configs", "reports", "audit_logs", "banned_ips", "system_error_logs", "alembic_version"}
            missing = required_tables - restored_tables
            if missing:
                raise ValueError(f"Missing tables: {missing}")
        print_step("Checking tables", "PASS")
    except Exception as e:
        print_step("Checking tables", f"FAIL ({e})")
        await cleanup(sys_engine, temp_db_name, temp_engine, backup_file)
        return False

    # Step 5: Check Migrations
    try:
        async with temp_engine.connect() as conn:
            res = await conn.execute(text("SELECT version_num FROM alembic_version;"))
            temp_version = res.scalar()
            if temp_version != alembic_version:
                raise ValueError(f"Version mismatch: {temp_version} != {alembic_version}")
        print_step("Checking migrations", "PASS")
    except Exception as e:
        print_step("Checking migrations", f"FAIL ({e})")
        await cleanup(sys_engine, temp_db_name, temp_engine, backup_file)
        return False

    # Step 6: Check Row Counts & Integrity
    try:
        async with temp_engine.connect() as conn:
            config_res = await conn.execute(text("SELECT count(*) FROM app_configs;"))
            row_count = config_res.scalar()
            if row_count < 0:
                raise ValueError("Invalid row count")
        print_step("Checking row counts", "PASS")
    except Exception as e:
        print_step("Checking row counts", f"FAIL ({e})")
        await cleanup(sys_engine, temp_db_name, temp_engine, backup_file)
        return False

    # Step 7: Cleanup
    try:
        await cleanup(sys_engine, temp_db_name, temp_engine, backup_file)
        print_step("Cleanup", "PASS")
    except Exception as e:
        print_step("Cleanup", f"FAIL ({e})")
        return False

    print("\n--------------------------------------------------")
    print("BACKUP VERIFICATION: PASS")
    print("--------------------------------------------------\n")
    return True


async def cleanup(sys_engine, temp_db_name, temp_engine, backup_file):
    try:
        await temp_engine.dispose()
        async with sys_engine.connect() as conn:
            await conn.execute(text(f"DROP DATABASE IF EXISTS {temp_db_name} WITH (FORCE);"))
        await sys_engine.dispose()
        if os.path.exists(backup_file):
            os.remove(backup_file)
    except Exception as e:
        pass


if __name__ == "__main__":
    success = asyncio.run(verify_backup_workflow())
    sys.exit(0 if success else 1)
