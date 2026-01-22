#!/usr/bin/env python
"""
Test script to validate that the shape_length is being added correctly in the properties
of the records inserted in the wires table.
"""

import psycopg2
import os
from dotenv import load_dotenv
import json

load_dotenv()

DB_HOST = os.getenv("POSTGRES_HOST", "localhost")
DB_PORT = os.getenv("POSTGRES_PORT", "5432")
DB_NAME = os.getenv("POSTGRES_DB", "gis")
DB_USER = os.getenv("POSTGRES_USER", "postgres")
DB_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")

def get_connection():
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            port=DB_PORT,
            dbname=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        return conn
    except Exception as e:
        print(f"Error connecting to the database: {e}")
        raise

def insert_test_wire():
    """Insert a test wire to verify the shape_length"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            wkt_geometry = "LINESTRING(-74.0620 4.6740, -74.0621 4.6741, -74.0622 4.6742)"
            props = {
                "id_text": "TEST-SHAPE-LENGTH",
                "name": "Test wire shape_length",
                "placement": "Test"
            }
            props_json = json.dumps(props)
            
            cur.execute(
                """
                INSERT INTO wires (geom, properties, created_by, updated_by, status, distance_meters)
                VALUES (
                    ST_GeomFromText(%s, 4326), 
                    %s::jsonb, 
                    %s, 
                    %s, 
                    'pending',
                    ST_Length(ST_Transform(ST_GeomFromText(%s, 4326), 3857))::float
                )
                RETURNING id
                """,
                (wkt_geometry, props_json, "test_script", "test_script", wkt_geometry)
            )
            
            generated_id = cur.fetchone()[0]
            
            cur.execute(
                """
                SELECT distance_meters 
                FROM wires 
                WHERE id = %s
                """,
                (generated_id,)
            )
            distance_meters = cur.fetchone()[0]
            
            props["objectid"] = generated_id
            props["shape_length"] = distance_meters
            props_json = json.dumps(props)
            
            cur.execute(
                """
                UPDATE wires 
                SET properties = %s::jsonb 
                WHERE id = %s
                """,
                (props_json, generated_id)
            )
            
            conn.commit()
            
            return generated_id
    except Exception as e:
        conn.rollback()
        print(f"Error inserting test wire: {e}")
        raise
    finally:
        conn.close()

def verify_shape_length(wire_id):
    """Verify if the wire has shape_length in its properties"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT properties, distance_meters
                FROM wires
                WHERE id = %s
                """,
                (wire_id,)
            )
            result = cur.fetchone()
            if result:
                props = result[0]
                distance_meters = result[1]
                if "shape_length" in props:
                    shape_length = props["shape_length"]
                    print(f"shape_length found in properties: {shape_length}")
                    
                    if shape_length == distance_meters:
                        print(f"shape_length ({shape_length}) matches distance_meters ({distance_meters})")
                    else:
                        print(f"shape_length ({shape_length}) does not match distance_meters ({distance_meters})")
                else:
                    print("shape_length not found in properties")
            else:
                print(f"wire not found with ID {wire_id}")
    finally:
        conn.close()

def clean_test_wire(wire_id):
    """Delete the test wire"""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                DELETE FROM wires
                WHERE id = %s
                """,
                (wire_id,)
            )
            conn.commit()
            print(f"test wire with ID {wire_id} deleted")
    except Exception as e:
        conn.rollback()
        print(f"Error deleting test wire: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    print("Executing test of shape_length...")
    try:
        wire_id = insert_test_wire()
        print(f"Test wire inserted with ID: {wire_id}")
        
        verify_shape_length(wire_id)
        
        clean_test_wire(wire_id)
        
        print("Test completed.")
    except Exception as e:
        print(f"Error during the test: {e}")
