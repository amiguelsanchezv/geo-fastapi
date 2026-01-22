CREATE OR REPLACE FUNCTION get_wires_nearby_simple(
    IN p_longitude DOUBLE PRECISION,
    IN p_latitude DOUBLE PRECISION,
    IN p_search_distance_meters DOUBLE PRECISION,
    IN p_limit INTEGER DEFAULT 100,
    IN p_include_troncals BOOLEAN DEFAULT FALSE
)
RETURNS TABLE (
    id INTEGER,
    geom GEOMETRY,
    distance_meters DOUBLE PRECISION,
    properties JSONB,
    distance_meters_calculated DOUBLE PRECISION,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ,
    created_by VARCHAR,
    updated_by VARCHAR,
    status VARCHAR,
    is_initial_load BOOLEAN
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        w.id,
        w.geom,
        w.distance_meters,
        w.properties,
        ST_Distance(
            w.geom::geography,
            ST_SetSRID(ST_MakePoint(p_longitude, p_latitude), 4326)::geography
        ) AS distance_meters_calculated,
        w.created_at,
        w.updated_at,
        w.created_by,
        w.updated_by,
        w.status::VARCHAR,
        w.is_initial_load
    FROM 
        wires w
    WHERE
        (p_include_troncals OR w.properties ->> 'placement' NOT LIKE 'Trunk%')
        AND ST_DWithin(
            w.geom::geography,
            ST_SetSRID(ST_MakePoint(p_longitude, p_latitude), 4326)::geography,
            p_search_distance_meters
        )
    ORDER BY
        ST_Distance(
            w.geom::geography,
            ST_SetSRID(ST_MakePoint(p_longitude, p_latitude), 4326)::geography
        ) ASC
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE FUNCTION get_wires_nearby(
    IN p_longitude DOUBLE PRECISION,
    IN p_latitude DOUBLE PRECISION,
    IN p_search_distance_meters DOUBLE PRECISION,
    IN p_limit INTEGER DEFAULT 100,
    IN p_include_troncals BOOLEAN DEFAULT FALSE,
    IN p_wire_name TEXT DEFAULT NULL,
    IN p_exact_search BOOLEAN DEFAULT FALSE
)
RETURNS TABLE (
    id INTEGER,
    geom GEOMETRY,
    distance_meters DOUBLE PRECISION,
    properties JSONB,
    distance_meters_calculated DOUBLE PRECISION,
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ,
    created_by VARCHAR,
    updated_by VARCHAR,
    status VARCHAR,
    is_initial_load BOOLEAN
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        w.id,
        w.geom,
        w.distance_meters,
        w.properties,
        ST_Distance(
            w.geom::geography,
            ST_SetSRID(ST_MakePoint(p_longitude, p_latitude), 4326)::geography
        ) AS distance_meters_calculated,
        w.created_at,
        w.updated_at,
        w.created_by,
        w.updated_by,
        w.status::VARCHAR,
        w.is_initial_load
    FROM 
        wires w
    WHERE
        (p_include_troncals OR w.properties ->> 'placement' NOT LIKE 'Trunk%')
        AND ST_DWithin(
            w.geom::geography,
            ST_SetSRID(ST_MakePoint(p_longitude, p_latitude), 4326)::geography,
            p_search_distance_meters
        )
        AND (
            p_wire_name IS NULL
            OR (p_exact_search = TRUE AND w.properties ->> 'name' = p_wire_name)
            OR (p_exact_search = FALSE AND w.properties ->> 'name' ILIKE '%' || p_wire_name || '%')
        )
    ORDER BY
        ST_Distance(
            w.geom::geography,
            ST_SetSRID(ST_MakePoint(p_longitude, p_latitude), 4326)::geography
        ) ASC
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;
