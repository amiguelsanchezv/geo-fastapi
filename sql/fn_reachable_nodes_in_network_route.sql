DROP FUNCTION IF EXISTS fn_reachable_nodes_in_network_route(double precision, double precision, double precision, double precision);

CREATE OR REPLACE FUNCTION fn_reachable_nodes_in_network_route(
    longitude double precision,
    latitude double precision,
    distance_meters double precision,
    margin_factor double precision DEFAULT 0.999
)
RETURNS TABLE (
    geom geometry,
    accumulated_distance double precision,
    is_closest integer,
    wire_name text
) AS
$$
BEGIN
    RETURN QUERY
    WITH origen AS (
        SELECT id AS node_id
        FROM network_vertices_pgr
        ORDER BY the_geom <-> ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)
        LIMIT 1
    ),
    reachability AS (
        SELECT 
            dd.node AS node_id,
            v.the_geom AS geom,
            dd.agg_cost AS accumulated_distance,
            r.name AS wire_name
        FROM 
            pgr_drivingdistance(
                'SELECT id, source, target, cost, reverse_cost FROM network'::text,
                CAST((SELECT node_id FROM origen) AS integer),
                distance_meters + (distance_meters * (1-margin_factor)),
                false
            ) AS dd
        JOIN network r ON dd.edge = r.id
        JOIN network_vertices_pgr AS v ON dd.node = v.id
    ),
    min_dist AS (
        SELECT MIN(ABS(reachability.accumulated_distance - distance_meters)) AS min_diff
        FROM reachability
        WHERE reachability.accumulated_distance >= (distance_meters * margin_factor)
    )
    SELECT 
        reachability.geom, 
        reachability.accumulated_distance,
        CASE WHEN ABS(reachability.accumulated_distance - distance_meters) = min_dist.min_diff THEN 1 ELSE 0 END AS is_closest,
        reachability.wire_name
    FROM reachability
    CROSS JOIN min_dist
    WHERE reachability.accumulated_distance >= (distance_meters * margin_factor)
    ORDER BY reachability.accumulated_distance;
END;
$$ LANGUAGE plpgsql;
