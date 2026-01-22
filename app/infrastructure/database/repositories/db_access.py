from fastapi import HTTPException
from ..connection import get_connection
import psycopg2
import geojson

RADIUS_ERROR_MESSAGE = "The inner radius cannot be greater than the outer radius"

def get_chambers_from_db(lat=None, lon=None, internal_radius=None, external_radius=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if lat is not None and lon is not None and internal_radius is not None and external_radius is not None:
                if internal_radius > external_radius:
                    raise HTTPException(status_code=400, detail=RADIUS_ERROR_MESSAGE)

                cur.execute("""
                    SELECT id, properties, ST_AsGeoJSON(geom) as geometry,
                           ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) AS distance
                    FROM chambers
                    WHERE (status != 'pending' OR status IS NULL OR status != 'rejected')
                    AND ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, %s)
                    AND ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) >= %s;
                """, (lon, lat, lon, lat, external_radius, lon, lat, internal_radius))
            else:
                cur.execute("""
                    SELECT id, properties, ST_AsGeoJSON(geom) as geometry
                    FROM chambers
                    WHERE status != 'pending' OR status IS NULL OR status != 'rejected'
                    LIMIT 100;
                """)
            
            features = []
            for row in cur.fetchall():
                geom = geojson.loads(row[2])
                props = row[1] if row[1] is not None else {}
                props["id"] = row[0]
                if len(row) > 3:
                    props["distance"] = row[3]
                
                feature = geojson.Feature(geometry=geom, properties=props)
                features.append(feature)
            return geojson.FeatureCollection(features)

def get_all_chambers_from_db():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, properties, ST_AsGeoJSON(geom) as geometry
                FROM chambers
                WHERE status != 'pending' OR status IS NULL OR status != 'rejected'
            """)
            features = []
            for row in cur.fetchall():
                geom = geojson.loads(row[2])
                props = row[1] if row[1] is not None else {}
                props["id"] = row[0]
                
                feature = geojson.Feature(geometry=geom, properties=props)
                features.append(feature)
            return geojson.FeatureCollection(features)

def get_chambers_in_failure_db(lon, lat, internal_radius, external_radius, chambers_in_radius_ids):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, properties, ST_AsGeoJSON(geom) as geometry,
                       ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) AS distance
                FROM chambers
                WHERE ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, %s)
                AND (status != 'pending' OR status IS NULL OR status != 'rejected');
                """,
                (lon, lat, lon, lat, internal_radius)
            )
            chambers_in_radius = []
            for row in cur.fetchall():
                geom = geojson.loads(row[2])
                props = row[1] if row[1] is not None else {}
                props["id"] = row[0]
                props["distance"] = row[3]
                
                feature = geojson.Feature(geometry=geom, properties=props)
                chambers_in_radius.append(feature)
                chambers_in_radius_ids.add(row[0])

            chambers_nearby = []
            if chambers_in_radius_ids:
                cur.execute(
                    """
                    SELECT id, properties, ST_AsGeoJSON(geom) as geometry,
                           ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) AS distance
                    FROM chambers
                    WHERE ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, %s + %s)
                      AND id NOT IN %s
                      AND (status != 'pending' OR status IS NULL OR status != 'rejected');
                    """,
                    (lon, lat, lon, lat, internal_radius, external_radius, tuple(chambers_in_radius_ids))
                )
                for row in cur.fetchall():
                    geom = geojson.loads(row[2])
                    props = row[1] if row[1] is not None else {}
                    props["id"] = row[0]
                    props["distance"] = row[3]
                    
                    feature = geojson.Feature(geometry=geom, properties=props)
                    chambers_nearby.append(feature)
            else:
                cur.execute(
                    """
                    SELECT id, properties, ST_AsGeoJSON(geom) as geometry,
                           ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) AS distance
                    FROM chambers
                    WHERE ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, %s + %s)
                    AND (status != 'pending' OR status IS NULL OR status != 'rejected');
                    """,
                    (lon, lat, lon, lat, internal_radius, external_radius)
                )
                for row in cur.fetchall():
                    geom = geojson.loads(row[2])
                    props = row[1] if row[1] is not None else {}
                    props["id"] = row[0]
                    props["distance"] = row[3]
                    
                    feature = geojson.Feature(geometry=geom, properties=props)
                    chambers_nearby.append(feature)
            
    return chambers_in_radius, chambers_nearby

def insert_chamber_db(chamber, username="system"):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                props = {
                    "type": chamber.type,
                    "opening_type": chamber.opening_type,
                    "id_text": chamber.id_text,
                    "location": chamber.location,
                    "construction": chamber.construction,
                    "state": chamber.state,
                    "name": chamber.name, 
                    "owner": chamber.owner,
                    "code": chamber.code
                }
                
                if chamber.geometry:
                    wkt_geometry = chamber.geometry
                else:
                    wkt_geometry = f"POINT({chamber.longitude} {chamber.latitude})"

                import json
                props_json = json.dumps(props)

                if chamber.id_text:
                    cur.execute(
                        "SELECT id FROM chambers WHERE properties->>'id_text' = %s",
                        (chamber.id_text,)
                    )
                    existing = cur.fetchone()
                    if existing:
                        raise HTTPException(
                            status_code=409, 
                            detail=f"There is already a chamber with id_text '{chamber.id_text}'"
                        )
                
                cur.execute(
                    """
                    INSERT INTO chambers (geom, properties, created_by, updated_by, status, is_initial_load)
                    VALUES (ST_GeomFromText(%s, 4326), %s::jsonb, %s, %s, 'pending'::registerstatus, false)
                    RETURNING id
                    """,
                    (wkt_geometry, props_json, username, username)
                )
                
                generated_id = cur.fetchone()[0]
                
                props["objectid"] = generated_id
                props_json = json.dumps(props)

                cur.execute(
                    """
                    UPDATE chambers 
                    SET properties = %s::jsonb 
                    WHERE id = %s
                    """,
                    (props_json, generated_id)
                )
                
                conn.commit()
                
        return {
            "message": "Chamber inserted successfully", 
            "id": generated_id, 
            "objectid": generated_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def insert_wire_db(wire, username="system"):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                props = {
                    "id_text": wire.id_text,
                    "name": wire.name,
                    "previous_name": wire.previous_name,
                    "special_name": wire.special_name, 
                    "placement": wire.placement,
                    "construction": wire.construction,
                    "loss_db": wire.loss_db,
                    "contractor": wire.contractor,
                    "segment": wire.segment,
                    "owner": wire.owner,
                    "calculated": wire.calculated,
                    "id_specification": wire.id_specification,
                    "measured_length": wire.measured_length
                }
                
                if wire.geometry:
                    wkt_geometry = wire.geometry
                else:
                    if len(wire.points) < 2:
                        raise HTTPException(status_code=400, detail="At least 2 points are required to create a wire (linestring)")
                    
                    coords = []
                    for point in wire.points:
                        coords.append(f"{point.longitude} {point.latitude}")
                    
                    wkt_geometry = f"LINESTRING({', '.join(coords)})"
                import json
                props_json = json.dumps(props)

                cur.execute(
                    """
                    INSERT INTO wires (geom, properties, created_by, updated_by, status, distance_meters, is_initial_load)
                    VALUES (
                        ST_GeomFromText(%s, 4326), 
                        %s::jsonb, 
                        %s, 
                        %s, 
                        'pending'::registerstatus,
                        ST_Length(ST_Transform(ST_GeomFromText(%s, 4326), 3857))::float,
                        false
                    )
                    RETURNING id
                    """,
                    (wkt_geometry, props_json, username, username, wkt_geometry)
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
                props["distance_meters"] = distance_meters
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
                
        return {
            "message": "Wire inserted successfully",
            "id": generated_id,
            "objectid": generated_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def insert_central_db(central, username="system"):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                props = {
                    "id_text": central.id_text,
                    "name": central.name,
                    "code": central.code,
                    "address": central.address,
                    "type": central.type
                }
                
                if central.geometry:
                    wkt_geometry = central.geometry
                else:
                    wkt_geometry = f"POINT({central.longitude} {central.latitude})"

                import json
                props_json = json.dumps(props)

                cur.execute(
                    """
                    INSERT INTO centrals (geom, properties, created_by, updated_by, status, is_initial_load)
                    VALUES (ST_GeomFromText(%s, 4326), %s::jsonb, %s, %s, 'pending'::registerstatus, false)
                    RETURNING id
                    """,
                    (wkt_geometry, props_json, username, username)
                )
                
                generated_id = cur.fetchone()[0]
                conn.commit()
                
        return {
            "message": "Central inserted successfully",
            "id": generated_id,
            "objectid": generated_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def insert_splice_db(splice, username="system"):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                props = {
                    "id_text": splice.id_text,
                    "name": splice.name,
                    "type": splice.type,
                    "x": splice.x,
                    "y": splice.y,
                    "bleed": splice.bleed,
                    "segment": splice.segment,
                    "location_x": splice.location_x,
                    "location_y": splice.location_y,
                    "owner": splice.owner,
                    "splice_type": splice.splice_type,
                    "count_mayorista": splice.count_mayorista,
                    "mayorista_gather": splice.mayorista_gather,
                    "symbol_annotation": splice.symbol_annotation,
                    "symbol_location_x": splice.symbol_location_x,
                    "symbol_location_y": splice.symbol_location_y,
                    "id_specification": splice.id_specification,
                    "construction_status": splice.construction_status,
                    "specification_name": splice.specification_name,
                    "location_splice_camera_x": splice.location_splice_camera_x,
                    "location_splice_camera_y": splice.location_splice_camera_y,
                    "location_splice_post_x": splice.location_splice_post_x,
                    "location_splice_post_y": splice.location_splice_post_y,
                    "location_splice_building_x": splice.location_splice_building_x,
                    "location_splice_building_y": splice.location_splice_building_y,
                    "location_splice_access_point_x": splice.location_splice_access_point_x,
                    "location_splice_access_point_y": splice.location_splice_access_point_y
                }
                
                if splice.geometry:
                    wkt_geometry = splice.geometry
                else:
                    wkt_geometry = f"POINT({splice.longitude} {splice.latitude})"

                import json
                props_json = json.dumps(props)

                if splice.id_text:
                    cur.execute(
                        "SELECT id FROM splices WHERE properties->>'id_text' = %s",
                        (splice.id_text,)
                    )
                    existing = cur.fetchone()
                    if existing:
                        raise HTTPException(
                            status_code=409, 
                            detail=f"There is already a splice with id_text '{splice.id_text}'"
                        )

                cur.execute(
                    """
                    INSERT INTO splices (geom, properties, created_by, updated_by, status, is_initial_load)
                    VALUES (ST_GeomFromText(%s, 4326), %s::jsonb, %s, %s, 'pending'::registerstatus, false)
                    RETURNING id
                    """,
                    (wkt_geometry, props_json, username, username)
                )
                
                generated_id = cur.fetchone()[0]
                
                props["objectid"] = generated_id
                props_json = json.dumps(props)
                
                cur.execute(
                    """
                    UPDATE splices 
                    SET properties = %s::jsonb 
                    WHERE id = %s
                    """,
                    (props_json, generated_id)
                )
                
                conn.commit()
                
        return {
            "message": "Splice inserted successfully",
            "id": generated_id,
            "objectid": generated_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def insert_loop_db(loop, username="system"):
    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                props = {
                    "id_text": loop.id_text,
                    "name": loop.name,
                    "type": loop.type,
                    "capacity": loop.capacity,
                    "location": loop.location
                }
                
                if loop.geometry:
                    wkt_geometry = loop.geometry
                else:
                    wkt_geometry = f"POINT({loop.longitude} {loop.latitude})"

                import json
                props_json = json.dumps(props)

                cur.execute(
                    """
                    INSERT INTO loops (geom, properties, created_by, updated_by, status, is_initial_load)
                    VALUES (ST_GeomFromText(%s, 4326), %s::jsonb, %s, %s, 'pending'::registerstatus, false)
                    RETURNING id
                    """,
                    (wkt_geometry, props_json, username, username)
                )
                
                generated_id = cur.fetchone()[0]
                conn.commit()
                
        return {
            "message": "Loop inserted successfully",
            "id": generated_id,
            "objectid": generated_id
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def get_wires_from_db(lat=None, lon=None, internal_radius=None, external_radius=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if lat is not None and lon is not None and internal_radius is not None and external_radius is not None:
                if internal_radius > external_radius:
                    raise HTTPException(status_code=400, detail=RADIUS_ERROR_MESSAGE)
                cur.execute("""
                    WITH points_wire AS (
                        SELECT id, 
                               properties, 
                               geom,
                               (ST_DumpPoints(geom)).geom as point,
                               distance_meters
                        FROM wires
                        WHERE status != 'pending' OR status IS NULL OR status != 'rejected'
                    )
                    SELECT DISTINCT ON (id) 
                           id, 
                           properties, 
                           ST_AsGeoJSON(geom) as geometry,
                           distance_meters,
                           LEAST(
                               MIN(ST_Distance(point::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography)) 
                               OVER (PARTITION BY id)
                           ) as distance_to_point
                    FROM points_wire
                    WHERE EXISTS (
                        SELECT 1 
                        FROM points_wire pc2 
                        WHERE pc2.id = points_wire.id
                        AND ST_DWithin(pc2.point::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, %s)
                        AND ST_Distance(pc2.point::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) >= %s
                    );
                """, (lon, lat, lon, lat, external_radius, lon, lat, internal_radius))
            else:
                cur.execute("""
                    SELECT id, properties, ST_AsGeoJSON(geom) as geometry, distance_meters
                    FROM wires
                    WHERE status != 'pending' OR status IS NULL OR status != 'rejected'
                    LIMIT 100;
                """)
            
            features = []
            for row in cur.fetchall():
                geom = geojson.loads(row[2])
                props = row[1] if row[1] is not None else {}
                props["id"] = row[0]
                props["distance_meters"] = row[3]
                if len(row) > 4:
                    props["distance_to_point"] = row[4]
                
                feature = geojson.Feature(geometry=geom, properties=props)
                features.append(feature)
            return geojson.FeatureCollection(features)

def get_all_wires_from_db():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                WITH props_grouped AS (
                    SELECT 
                        properties,
                        array_agg(id) as ids,
                        ST_AsGeoJSON(ST_Collect(geom)) as geometry,
                        SUM(distance_meters) as distance_total,
                        COUNT(*) as number_of_segments
                    FROM wires
                    WHERE status != 'pending' OR status IS NULL OR status != 'rejected'
                    GROUP BY properties
                )
                SELECT 
                    properties,
                    geometry,
                    ids,
                    distance_total,
                    number_of_segments
                FROM props_grouped;
            """)
            features = []
            for row in cur.fetchall():
                geom = geojson.loads(row[1])
                props = row[0] if row[0] is not None else {}
                props["ids"] = row[2]
                props["distance_total"] = row[3]
                props["number_of_segments"] = row[4]
                
                feature = geojson.Feature(geometry=geom, properties=props)
                features.append(feature)
            return geojson.FeatureCollection(features)

def get_centrals_from_db(lat=None, lon=None, internal_radius=None, external_radius=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if lat is not None and lon is not None and internal_radius is not None and external_radius is not None:
                if internal_radius > external_radius:
                    raise HTTPException(status_code=400, detail=RADIUS_ERROR_MESSAGE)

                cur.execute("""
                    SELECT id, properties, ST_AsGeoJSON(geom) as geometry,
                           ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) AS distance
                    FROM centrals
                    WHERE (status != 'pending' OR status IS NULL OR status != 'rejected')
                    AND ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, %s)
                    AND ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) >= %s;
                """, (lon, lat, lon, lat, external_radius, lon, lat, internal_radius))
            else:
                cur.execute("""
                    SELECT id, properties, ST_AsGeoJSON(geom) as geometry
                    FROM centrals
                    WHERE status != 'pending' OR status IS NULL OR status != 'rejected'
                    LIMIT 100;
                """)
            
            features = []
            for row in cur.fetchall():
                geom_json = row[2]
                props = row[1] if row[1] is not None else {}
                props["id"] = row[0]
                if len(row) > 3:
                    props["distance"] = row[3]
                
                feature = geojson.Feature(
                    geometry=geojson.loads(geom_json), 
                    properties=props
                )
                features.append(feature)
            return geojson.FeatureCollection(features)

def get_all_centrals_from_db():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, properties, ST_AsGeoJSON(geom) as geometry
                FROM centrals
                WHERE status != 'pending' OR status IS NULL OR status != 'rejected'
            """)
            features = []
            for row in cur.fetchall():
                geom_json = row[2]
                props = row[1] if row[1] is not None else {}
                props["id"] = row[0]
                
                feature = geojson.Feature(
                    geometry=geojson.loads(geom_json), 
                    properties=props
                )
                features.append(feature)
            return geojson.FeatureCollection(features)

def get_splices_from_db(lat=None, lon=None, internal_radius=None, external_radius=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if lat is not None and lon is not None and internal_radius is not None and external_radius is not None:
                if internal_radius > external_radius:
                    raise HTTPException(status_code=400, detail=RADIUS_ERROR_MESSAGE)

                cur.execute("""
                    SELECT id, properties, ST_AsGeoJSON(geom) as geometry,
                           ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) AS distance
                    FROM splices
                    WHERE (status != 'pending' OR status IS NULL OR status != 'rejected')
                    AND ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, %s)
                    AND ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) >= %s;
                """, (lon, lat, lon, lat, external_radius, lon, lat, internal_radius))
            else:
                cur.execute("""
                    SELECT id, properties, ST_AsGeoJSON(geom) as geometry
                    FROM splices
                    WHERE status != 'pending' OR status IS NULL OR status != 'rejected'
                    LIMIT 100;
                """)
            
            features = []
            for row in cur.fetchall():
                geom_json = row[2]
                props = row[1] if row[1] is not None else {}
                props["id"] = row[0]
                if len(row) > 3:
                    props["distance"] = row[3]
                
                feature = geojson.Feature(
                    geometry=geojson.loads(geom_json), 
                    properties=props
                )
                features.append(feature)
            return geojson.FeatureCollection(features)

def get_all_splices_from_db():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, properties, ST_AsGeoJSON(geom) as geometry
                FROM splices
                WHERE status != 'pending' OR status IS NULL OR status != 'rejected'
            """)
            features = []
            for row in cur.fetchall():
                geom_json = row[2]
                props = row[1] if row[1] is not None else {}
                props["id"] = row[0]
                
                feature = geojson.Feature(
                    geometry=geojson.loads(geom_json), 
                    properties=props
                )
                features.append(feature)
            return geojson.FeatureCollection(features)

def get_loops_from_db(lat=None, lon=None, internal_radius=None, external_radius=None):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if lat is not None and lon is not None and internal_radius is not None and external_radius is not None:
                if internal_radius > external_radius:
                    raise HTTPException(status_code=400, detail=RADIUS_ERROR_MESSAGE)

                cur.execute("""
                    SELECT id, properties, ST_AsGeoJSON(geom) as geometry,
                           ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) AS distance
                    FROM loops
                    WHERE (status != 'pending' OR status IS NULL OR status != 'rejected')
                    AND ST_DWithin(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography, %s)
                    AND ST_Distance(geom::geography, ST_SetSRID(ST_MakePoint(%s, %s), 4326)::geography) >= %s;
                """, (lon, lat, lon, lat, external_radius, lon, lat, internal_radius))
            else:
                cur.execute("""
                    SELECT id, properties, ST_AsGeoJSON(geom) as geometry
                    FROM loops
                    WHERE status != 'pending' OR status IS NULL OR status != 'rejected'
                    LIMIT 100;
                """)
            
            features = []
            for row in cur.fetchall():
                geom_json = row[2]
                props = row[1] if row[1] is not None else {}
                props["id"] = row[0]
                if len(row) > 3:
                    props["distance"] = row[3]
                
                feature = geojson.Feature(
                    geometry=geojson.loads(geom_json), 
                    properties=props
                )
                features.append(feature)
            return geojson.FeatureCollection(features)

def get_all_loops_from_db():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, properties, ST_AsGeoJSON(geom) as geometry
                FROM loops
                WHERE status != 'pending' OR status IS NULL OR status != 'rejected'
            """)
            features = []
            for row in cur.fetchall():
                geom_json = row[2]
                props = row[1] if row[1] is not None else {}
                props["id"] = row[0]
                
                feature = geojson.Feature(
                    geometry=geojson.loads(geom_json), 
                    properties=props
                )
                features.append(feature)
            return geojson.FeatureCollection(features)

def get_wires_nearby_from_db(lon=None, lat=None, distance=None, limit=100, include_troncals=False, wire_name=None, exact_search=True):
    with get_connection() as conn:
        with conn.cursor() as cur:
            if wire_name:
                cur.execute(
                    """
                    SELECT id, properties, ST_AsGeoJSON(geom) as geometry, distance_meters_calculated
                    FROM get_wires_nearby(%s, %s, %s, %s, %s, %s, %s) 
                    """,
                    (
                        lon,
                        lat,
                        distance,
                        limit,
                        include_troncals,
                        wire_name,
                        exact_search
                    )
                )
            else:
                cur.execute(
                    """
                    SELECT id, properties, ST_AsGeoJSON(geom) as geometry, distance_meters_calculated
                    FROM get_wires_nearby_simple(%s, %s, %s, %s, %s)
                    """,
                    (
                        lon,
                        lat,
                        distance,
                        limit,
                        include_troncals
                    )
                )
            features = []
            for row in cur.fetchall():
                geom = geojson.loads(row[2])
                props = row[1] if row[1] is not None else {}
                props["id"] = row[0]
                if len(row) > 3:
                    props["distance_meters"] = row[3]
                feature = geojson.Feature(geometry=geom, properties=props)
                features.append(feature)
            return geojson.FeatureCollection(features)