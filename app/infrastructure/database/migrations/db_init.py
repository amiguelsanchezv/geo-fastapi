import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.infrastructure.config.settings import DATABASE_URL, DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
from app.domain.entities.models import Base, RegisterStatus
import subprocess

def init_db():
    print("Connecting to the database...\n")
    engine = create_engine(DATABASE_URL)
    
    try:
        with engine.connect() as connection:
            print("Cleaning previous temporary tables...")
            connection.execute(text("""
                DO $$ 
                DECLARE 
                    r RECORD;
                BEGIN
                    FOR r IN (SELECT tablename FROM pg_tables WHERE tablename LIKE '%_temp') LOOP
                        EXECUTE 'DROP TABLE IF EXISTS ' || quote_ident(r.tablename) || ' CASCADE';
                    END LOOP;
                END $$;
            """))
            
            print("Configuring PostGIS extension...")
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS postgis;"))
            connection.commit()
            
            print("Deleting existing tables and types...\n")
            Base.metadata.drop_all(engine)
            connection.execute(text("DROP TYPE IF EXISTS registerstatus CASCADE;"))
            connection.execute(text("DROP TYPE IF EXISTS register_status CASCADE;"))
            connection.commit()
            
            print("Creating enum type for statuses...")
            connection.execute(text("""
                CREATE TYPE registerstatus AS ENUM ('initial', 'pending', 'approved', 'rejected');
            """))
            connection.commit()
            
            print("Creating tables...")
            Base.metadata.create_all(engine)
            connection.commit()
            
            print("Database initialized correctly.\n")
            
    except Exception as e:
        print(f"Error during database initialization: {str(e)}")
        raise
    
    return engine

def check_ogr2ogr():
    """Checks if ogr2ogr is installed and accessible"""
    try:
        subprocess.run(['ogr2ogr', '--version'], 
                              stdout=subprocess.DEVNULL,
                              stderr=subprocess.PIPE,
                              text=True,
                              check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        import platform
        is_wsl_or_linux = platform.system() == 'Linux' or 'microsoft' in platform.release().lower()
        
        if is_wsl_or_linux:
            print("""
            ERROR: ogr2ogr not found. To install it on WSL/Linux, run:

            sudo apt update
            sudo apt install -y gdal-bin

            After installation, run this script again.
            """)
        else:
            print("""
            ERROR: ogr2ogr not found. Please follow these steps to install it:

            1. Download OSGeo4W Network Installer (32 or 64 bits) from:
            https://trac.osgeo.org/osgeo4w/

            2. Run the installer and select:
            - Express Desktop Install
            - GDAL

            3. Once installed, add the path to the PATH system:
            - Search for "Environment Variables" in Windows
            - In System Variables, edit "Path"
            - Add: C:\\OSGeo4W64\\bin (or C:\\OSGeo4W\\bin for 32 bits)
            
            4. Restart your terminal/PowerShell

            After completing these steps, run this script again.
            """)
        return False

def load_geojson_to_postgres():
    print("\nStarting loading of GeoJSON files...")
    if not check_ogr2ogr():
        print("Error: ogr2ogr is not installed or not accessible.")
        return

    current_dir = os.path.dirname(__file__)  # migrations/
    database_dir = os.path.dirname(current_dir)  # database/
    infrastructure_dir = os.path.dirname(database_dir)  # infrastructure/
    app_dir = os.path.dirname(infrastructure_dir)  # app/
    project_root = os.path.dirname(app_dir)  # project root/
    data_dir = os.path.join(project_root, 'data')
    
    file_table_mapping = {
        'wires': 'wires',
        'chambers': 'chambers',
        'centrals': 'centrals',
        'splices': 'splices',
        'loops': 'loops'
    }
    
    engine = create_engine(DATABASE_URL)
    temp_tables = []
    
    try:
        for file_base, table_name in file_table_mapping.items():
            geojson_file = f"{file_base}.geojson"
            example_file = f"{file_base}_example.geojson"
            
            file_path = os.path.join(data_dir, geojson_file)
            example_path = os.path.join(data_dir, example_file)
            
            if os.path.exists(file_path):
                actual_file = geojson_file
                actual_path = file_path
            elif os.path.exists(example_path):
                actual_file = example_file
                actual_path = example_path
            else:
                print(f"Warning: {geojson_file} or {example_file} not found")
                continue
                
            print(f"\nProcessing {actual_file}...")
            geometry_type = 'MULTILINESTRING' if table_name == 'wires' else 'POINT'
            temp_table = f"{table_name}_temp"
            temp_tables.append(temp_table)
            
            cmd = [
                'ogr2ogr',
                '-f', 'PostgreSQL',
                f'PG:dbname={DB_NAME} user={DB_USER} password={DB_PASSWORD} host={DB_HOST} port={DB_PORT}',
                actual_path,
                '-nln', temp_table,
                '-overwrite',
                '-lco', 'GEOMETRY_NAME=geom',
                '-lco', 'PRECISION=NO',
                '-nlt', geometry_type,
                '-t_srs', 'EPSG:4326'
            ]
            
            try:
                print("- Loading data into temporary table...")
                result = subprocess.run(cmd, 
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.PIPE,
                             text=True)
                if result.returncode != 0:
                    print(f"Error executing ogr2ogr: {result.stderr}")
                    continue
                print("- Data loaded into temporary table.")
                
                with engine.connect() as connection:
                    print("- Analyzing data structure...")
                    json_columns_query = text("""
                        SELECT column_name 
                        FROM information_schema.columns 
                        WHERE table_name = :table_name 
                        AND column_name NOT IN ('id', 'geom', 'ogc_fid');
                    """)
                    
                    result = connection.execute(json_columns_query, {"table_name": temp_table}).fetchall()
                    columns = [row[0] for row in result]
                    
                    if not columns:
                        print("  Warning: No columns found for properties")
                        continue
                        
                    print(f"  Found {len(columns)} columns for properties")
                    json_build_object = ", ".join([f"'{col}', {col}" for col in columns])
                    
                    print("- Transferring data to final table...")
                    if table_name == 'wires':
                        insert_query = text(f"""
                            WITH RECURSIVE geometry_parts AS (
                                SELECT 
                                    ogc_fid,
                                    (ST_Dump(geom)).path[1] as part_id,
                                    (ST_Dump(geom)).geom as single_geom,
                                    {', '.join(columns)}
                                FROM {temp_table}
                            )
                            INSERT INTO {table_name} (id, geom, properties, created_by, updated_by, status, is_initial_load, distance_meters)
                            SELECT 
                                (ogc_fid * 1000) + part_id as id,
                                single_geom as geom,
                                jsonb_build_object({json_build_object}) as properties,
                                'system' as created_by,
                                'system' as updated_by,
                                'initial'::registerstatus as status,
                                true as is_initial_load,
                                ST_Length(ST_Transform(single_geom::geometry, 3857))::float as distance_meters
                            FROM geometry_parts;
                        """)
                    else:
                        insert_query = text(f"""
                            INSERT INTO {table_name} (id, geom, properties, created_by, updated_by, status, is_initial_load)
                            SELECT 
                                ogc_fid as id,
                                geom,
                                jsonb_build_object({json_build_object}) as properties,
                                'system' as created_by,
                                'system' as updated_by,
                                'initial'::registerstatus as status,
                                true as is_initial_load
                            FROM {temp_table};
                        """)
                    
                    connection.execute(insert_query)
                    connection.commit()
                    print(f"✓ {actual_file} loaded successfully")
                    
            except subprocess.CalledProcessError as e:
                print(f"Error executing ogr2ogr for {actual_file}: {str(e)}")
            except Exception as e:
                print(f"Error processing {actual_file}: {str(e)}")
                if 'connection' in locals():
                    connection.rollback()
                
    finally:
        print("\nCleaning temporary tables...")
        with engine.connect() as connection:
            for temp_table in temp_tables:
                try:
                    connection.execute(text(f"DROP TABLE IF EXISTS {temp_table};"))
                    connection.commit()
                    print(f"- Temporary table {temp_table} deleted")
                except Exception as e:
                    print(f"Error deleting temporary table {temp_table}: {str(e)}")
            print("Temporary tables cleaning completed")

def reset_sequences():
    """Updates all sequences in tables to start from the maximum ID + 1"""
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

if __name__ == "__main__":
    try:
        init_db()
        load_geojson_to_postgres()
        reset_sequences()
        print("\nProcess completed successfully!")
    except Exception as e:
        print(f"\nError during execution: {str(e)}")
        exit(1)
