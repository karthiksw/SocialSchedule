import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

def create_test_database():
    """Create test database for running tests"""
    try:
        # Connect to default database
        conn = psycopg2.connect(
            host="localhost",
            port="5432",
            database="postgres",
            user="postgres",
            password="root"
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        
        # Create a cursor
        cur = conn.cursor()
        
        # Check if database exists
        cur.execute("SELECT 1 FROM pg_database WHERE datname = 'perfinsight_test'")
        exists = cur.fetchone()
        
        if not exists:
            # Create database
            cur.execute('CREATE DATABASE perfinsight_test')
            print("✅ Test database created successfully")
        else:
            print("ℹ️ Test database already exists")
        
        # Close cursor and connection
        cur.close()
        conn.close()
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating test database: {e}")
        return False

if __name__ == "__main__":
    create_test_database() 