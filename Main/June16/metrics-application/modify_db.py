"""
Script to modify database schema directly.
"""

import os
from dotenv import load_dotenv
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

# Load environment variables
load_dotenv()

# Database connection parameters
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'perfinsi')
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'root')

def modify_github_commits():
    """Add team_id and repository columns to github_commits table."""
    try:
        # Connect to the database
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()

        # Add team_id and repository_name columns if they don't exist
        print("Adding columns if they don't exist...")
        cur.execute("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 
                    FROM information_schema.columns 
                    WHERE table_name = 'github_commits' 
                    AND column_name = 'team_id'
                ) THEN
                    ALTER TABLE github_commits ADD COLUMN team_id INTEGER;
                END IF;

                IF NOT EXISTS (
                    SELECT 1 
                    FROM information_schema.columns 
                    WHERE table_name = 'github_commits' 
                    AND column_name = 'repository_name'
                ) THEN
                    ALTER TABLE github_commits ADD COLUMN repository_name VARCHAR(255);
                END IF;
            END $$;
        """)

        # Update team_id and repository_name from repositories table
        print("Updating team_id and repository_name from repositories table...")
        cur.execute("""
            UPDATE github_commits gc
            SET team_id = r.team_id,
                repository_name = r.name || '/' || r.name
            FROM repositories r
            WHERE gc.repo_id = r.id
            AND (gc.team_id IS NULL OR gc.repository_name IS NULL);
        """)

        # Drop foreign key if it exists
        print("Dropping foreign key if it exists...")
        cur.execute("""
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 
                    FROM information_schema.table_constraints 
                    WHERE constraint_name = 'fk_github_commits_team_id'
                ) THEN
                    ALTER TABLE github_commits DROP CONSTRAINT fk_github_commits_team_id;
                END IF;
            END $$;
        """)

        # Add foreign key constraint
        print("Adding foreign key constraint...")
        cur.execute("""
            ALTER TABLE github_commits
            ADD CONSTRAINT fk_github_commits_team_id
            FOREIGN KEY (team_id)
            REFERENCES teams(id)
            ON DELETE CASCADE;
        """)

        # Make columns not nullable
        print("Making columns not nullable...")
        cur.execute("""
            ALTER TABLE github_commits
            ALTER COLUMN team_id SET NOT NULL,
            ALTER COLUMN repository_name SET NOT NULL;
        """)

        # Create index if it doesn't exist
        print("Creating index if it doesn't exist...")
        cur.execute("""
            CREATE INDEX IF NOT EXISTS ix_github_commits_team_id
            ON github_commits(team_id);
        """)

        # Drop old repository column if it exists
        print("Dropping old repository column if it exists...")
        cur.execute("""
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 
                    FROM information_schema.columns 
                    WHERE table_name = 'github_commits' 
                    AND column_name = 'repository'
                ) THEN
                    ALTER TABLE github_commits DROP COLUMN repository;
                END IF;
            END $$;
        """)

        print("✅ Successfully modified github_commits table")

    except Exception as e:
        print(f"❌ Error modifying database: {str(e)}")
        raise
    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()

def create_github_contributors():
    """Create github_contributors table."""
    try:
        # Connect to the database
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()

        # Check if table exists
        cur.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'github_contributors'
            );
        """)
        table_exists = cur.fetchone()[0]

        if not table_exists:
            # Create table
            cur.execute("""
                CREATE TABLE github_contributors (
                    id SERIAL PRIMARY KEY,
                    team_id INTEGER NOT NULL,
                    repo_id INTEGER NOT NULL,
                    repository VARCHAR(255) NOT NULL,
                    username VARCHAR(255) NOT NULL,
                    contributions INTEGER NOT NULL,
                    batch_id VARCHAR(100) NOT NULL,
                    created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP WITHOUT TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (team_id) REFERENCES teams (id) ON DELETE CASCADE,
                    FOREIGN KEY (repo_id) REFERENCES repositories (id) ON DELETE CASCADE,
                    CONSTRAINT uq_github_contributor_repo_user UNIQUE (repo_id, username)
                );

                CREATE INDEX ix_github_contributor_repo ON github_contributors (repo_id);
                CREATE INDEX ix_github_contributor_team ON github_contributors (team_id);
            """)
            print("✅ Created github_contributors table")
        else:
            print("ℹ️ github_contributors table already exists")

        # Close database connection
        cur.close()
        conn.close()

    except Exception as e:
        print(f"❌ Error creating github_contributors table: {str(e)}")
        raise

if __name__ == "__main__":
    modify_github_commits()
    create_github_contributors() 