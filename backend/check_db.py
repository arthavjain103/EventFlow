"""Quick database connection check"""
import asyncio
from sqlalchemy import text
from app.core.database import engine
from app.core.config import settings

async def check_database():
    print(f"Checking database connection...")
    print(f"DATABASE_URL: {settings.DATABASE_URL.replace('eventflow_dev_password', '***')}")
    
    try:
        async with engine.connect() as conn:
            result = await conn.execute(text("SELECT 1"))
            print("✅ Database connection successful!")
            
            # Check if tables exist
            result = await conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
                ORDER BY table_name
            """))
            tables = result.fetchall()
            
            if tables:
                print(f"\n✅ Found {len(tables)} tables:")
                for table in tables:
                    print(f"  - {table[0]}")
            else:
                print("\n⚠️  No tables found! You need to run migrations:")
                print("   cd backend && alembic upgrade head")
            
            return True
    except Exception as e:
        print(f"\n❌ Database connection failed!")
        print(f"Error: {e}")
        print("\nPossible solutions:")
        print("1. Start Docker: docker-compose up -d postgres")
        print("2. Wait for PostgreSQL to be ready (check: docker ps)")
        print("3. Verify DATABASE_URL in backend/.env")
        return False

if __name__ == "__main__":
    asyncio.run(check_database())
