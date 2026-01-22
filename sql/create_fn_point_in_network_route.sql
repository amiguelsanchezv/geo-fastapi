CREATE OR REPLACE FUNCTION fn_wire_path(
    longitude double precision,
    latitude double precision,
    distance double precision,
    include_line boolean DEFAULT true
)
RETURNS TABLE (
    line geometry,
    point geometry
) AS
$$
DECLARE
    line_result geometry;
    line_final geometry;
    total_length double precision;
    number_of_points integer;
BEGIN
    WITH point AS (
        SELECT ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)::geometry AS geom
    ),
    start_node AS (
        SELECT id
        FROM network_vertices_pgr
        ORDER BY the_geom <-> (SELECT geom FROM point)
        LIMIT 1
    ),
    subNetwork AS (
        SELECT *
        FROM pgr_drivingDistance(
            'SELECT id, source, target, cost, reverse_cost FROM network',
            (SELECT id FROM start_node),
            distance,
            directed := false
        )
    )
    SELECT ST_LineMerge(ST_Union(r.geom)) AS geom
    INTO line_result
    FROM subNetwork s
    JOIN network r ON s.edge = r.id;
    
    IF line_result IS NULL THEN
        RETURN;
    END IF;

    IF GeometryType(line_result) = 'MULTILINESTRING' THEN
        line_final := ST_LineMerge(ST_GeometryN(line_result, 1));
    ELSE
        line_final := line_result;
    END IF;

    IF line_final IS NULL OR GeometryType(line_final) != 'LINESTRING' THEN
        RETURN;
    END IF;

    total_length := ST_Length(ST_Transform(line_final, 3857));
    IF total_length IS NULL OR total_length = 0 THEN
        RETURN;
    END IF;

    number_of_points := floor(total_length / distance);
    IF number_of_points < 1 THEN
        number_of_points := 1;
    END IF;

    FOR i IN 1..number_of_points LOOP
        RETURN QUERY SELECT 
            CASE WHEN include_line THEN line_final ELSE NULL END AS line,
            ST_LineInterpolatePoint(line_final, LEAST(1.0, (i * distance) / total_length)) AS point;
    END LOOP;

    IF (number_of_points * distance) < total_length THEN
        RETURN QUERY SELECT 
            CASE WHEN include_line THEN line_final ELSE NULL END AS line,
            ST_EndPoint(line_final) AS point;
    END IF;
END;
$$ LANGUAGE plpgsql;
