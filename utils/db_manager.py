import psycopg2
import os
from psycopg2.extras import RealDictCursor
import json

class DatabaseManager:
    def __init__(self):
        self.database_url = os.environ.get('DATABASE_URL')
        if not self.database_url:
            raise ValueError("DATABASE_URL environment variable is not set")
        self.init_database()
    
    def get_connection(self):
        """Get database connection"""
        return psycopg2.connect(self.database_url)
    
    def init_database(self):
        """Initialize database tables"""
        conn = self.get_connection()
        try:
            with conn.cursor() as cur:
                # Tasks table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS tasks (
                        id TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        description TEXT,
                        priority TEXT DEFAULT 'medium',
                        status TEXT DEFAULT 'new',
                        deadline DATE,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Archives table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS archives (
                        id SERIAL PRIMARY KEY,
                        period_name TEXT NOT NULL,
                        archive_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        data JSONB NOT NULL,
                        tasks JSONB,
                        metadata JSONB
                    )
                """)
                
                # Change history table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS change_history (
                        id SERIAL PRIMARY KEY,
                        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        action TEXT NOT NULL,
                        details TEXT,
                        user_id TEXT
                    )
                """)
                
                # Periods table for period management
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS periods (
                        id SERIAL PRIMARY KEY,
                        period_name TEXT NOT NULL,
                        start_date DATE NOT NULL,
                        end_date DATE NOT NULL,
                        status TEXT DEFAULT 'active',
                        total_records INTEGER DEFAULT 0,
                        total_wet DECIMAL(10,2) DEFAULT 0,
                        total_dry DECIMAL(10,2) DEFAULT 0,
                        metadata JSONB,
                        closed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Archived production data table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS archived_production (
                        id SERIAL PRIMARY KEY,
                        period_id INTEGER REFERENCES periods(id) ON DELETE CASCADE,
                        nr INTEGER NOT NULL,
                        sekcja TEXT,
                        mokre_netto DECIMAL(10,2),
                        suche_netto DECIMAL(10,2),
                        kolor TEXT,
                        pojemnik TEXT,
                        archived_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                conn.commit()
        finally:
            conn.close()
    
    def execute_query(self, query, params=None, fetch=False):
        """Execute a database query"""
        conn = self.get_connection()
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(query, params)
                if fetch:
                    result = cur.fetchall()
                    return result
                conn.commit()
                return None
        finally:
            conn.close()
    
    def execute_many(self, query, params_list):
        """Execute a query with multiple parameter sets"""
        conn = self.get_connection()
        try:
            with conn.cursor() as cur:
                cur.executemany(query, params_list)
                conn.commit()
        finally:
            conn.close()
