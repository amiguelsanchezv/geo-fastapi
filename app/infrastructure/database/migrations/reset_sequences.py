"""
Script to reset PostgreSQL sequences after inserting data with explicit IDs.
This ensures that automatic insertions use IDs that do not conflict.
"""

import os
from sqlalchemy import create_engine, text
from app.infrastructure.config.settings import DATABASE_URL

def reset_sequences():
    """Update all sequences in tables to start from the maximum ID + 1"""
    print("\nUpdating sequences in tables to start from the maximum ID + 1...")
    engine = create_engine(DATABASE_URL)
    
    tables = ['wires', 'chambers', 'centrals', 'splices', 'loops']
    
    try:
        with engine.connect() as connection:
            for table in tables:
                sequence_name = f"{table}_id_seq"
                
                max_id_query = text(f"SELECT COALESCE(MAX(id), 0) + 1 FROM {table}")
                max_id = connection.execute(max_id_query).scalar()
                
                reset_query = text(f"ALTER SEQUENCE {sequence_name} RESTART WITH {max_id}")
                connection.execute(reset_query)
                connection.commit()
                
                print(f"✓ Sequence of {table} updated to start from {max_id}")
        
        print("All sequences have been updated correctly")
    except Exception as e:
        print(f"Error updating sequences: {str(e)}")
        raise

if __name__ == "__main__":
    try:
        reset_sequences()
        print("\nAll sequences have been updated successfully!")
    except Exception as e:
        print(f"\nError updating sequences: {str(e)}")
        exit(1)
