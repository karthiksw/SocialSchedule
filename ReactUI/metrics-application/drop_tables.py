from sqlalchemy import create_engine, text
from config import get_config

def drop_all_tables():
    # Get the configuration using the get_config function
    config = get_config()
    
    # Create engine using the database URL from config
    engine = create_engine(config.SQLALCHEMY_DATABASE_URI)
    
    # Connect to the database
    with engine.connect() as connection:
        # Start a transaction
        with connection.begin():
            # Disable foreign key checks temporarily
            connection.execute(text('SET CONSTRAINTS ALL DEFERRED'))
            
            # Get all table names
            result = connection.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public'
            """))
            tables = [row[0] for row in result]
            
            # Drop each table
            for table in tables:
                try:
                    connection.execute(text(f'DROP TABLE IF EXISTS "{table}" CASCADE'))
                    print(f'Dropped table: {table}')
                except Exception as e:
                    print(f'Error dropping table {table}: {str(e)}')
            
            # Re-enable foreign key checks
            connection.execute(text('SET CONSTRAINTS ALL IMMEDIATE'))
            
            print("\nAll tables have been dropped successfully!")
            print("You can now restart your application to recreate the tables.")

if __name__ == '__main__':
    try:
        drop_all_tables()
    except Exception as e:
        print(f"An error occurred: {str(e)}") 