import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

def setup_database():
    """Creates the necessary tables in the Supabase database."""
    if not SUPABASE_URL or not SUPABASE_KEY:
        raise ValueError("Supabase URL and Key must be set in .env file")

    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

    # SQL statements to create tables
    sql_statements = [
        """
        -- Tabela de cotações históricas diárias
        CREATE TABLE IF NOT EXISTS cotacoes (
            id SERIAL PRIMARY KEY,
            symbol VARCHAR(20) NOT NULL,
            currency VARCHAR(10) NOT NULL,
            price DECIMAL(20, 8) NOT NULL,
            volume DECIMAL(20, 2),
            market_cap DECIMAL(20, 2),
            high_price DECIMAL(20, 8),
            low_price DECIMAL(20, 8),
            open_price DECIMAL(20, 8),
            close_price DECIMAL(20, 8),
            daily_change DECIMAL(10, 4),
            daily_change_percent DECIMAL(10, 4),
            date DATE NOT NULL,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            UNIQUE(symbol, currency, date)
        );
        """,
        """
        -- Tabela de previsões dos modelos (previsões diárias)
        CREATE TABLE IF NOT EXISTS previsoes (
            id SERIAL PRIMARY KEY,
            symbol VARCHAR(20) NOT NULL,
            model_name VARCHAR(50) NOT NULL,
            predicted_price DECIMAL(20, 8) NOT NULL,
            confidence_interval_lower DECIMAL(20, 8),
            confidence_interval_upper DECIMAL(20, 8),
            prediction_date DATE NOT NULL,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        );
        """,
        "-- Índices para otimização de consultas diárias",
        "CREATE INDEX IF NOT EXISTS idx_cotacoes_symbol_date ON cotacoes(symbol, date);",
        "CREATE INDEX IF NOT EXISTS idx_previsoes_symbol_date ON previsoes(symbol, prediction_date);",
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_cotacoes_unique_daily ON cotacoes(symbol, currency, date);"
    ]

    try:
        for statement in sql_statements:
            # Supabase Python library currently does not support arbitrary SQL execution directly.
            # You need to use the PostgREST interface or a direct PostgreSQL connection.
            # This is a placeholder for how you would ideally do it.
            # For now, you must run these SQL commands in the Supabase SQL Editor.
            print(f"Executing: {statement[:80]}...")
            # A direct execution method would be needed here.
            # For example, using psycopg2 or another postgres library.

        print("Database setup script executed. Please ensure you have run the SQL commands in your Supabase SQL Editor.")

    except Exception as e:
        print(f"An error occurred during database setup: {e}")

if __name__ == "__main__":
    print("Setting up the database...")
    print("IMPORTANT: This script generates the SQL commands. You need to run them in your Supabase project's SQL Editor.")
    setup_database()


