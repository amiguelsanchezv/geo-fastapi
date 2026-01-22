WITH origin AS (
  SELECT id AS node_id
  FROM network_vertices_pgr
  ORDER BY the_geom <-> ST_SetSRID(ST_MakePoint(-74.126022, 4.57189), 4326)
  LIMIT 1
),

reachability AS (
  SELECT 
    dd.node AS node_id,
    v.the_geom AS geom,
    dd.agg_cost AS accumulated_distance
  FROM 
    pgr_drivingDistance(
      'SELECT id, source, target, cost, reverse_cost FROM network',
      (SELECT node_id FROM origin),
      (2632 + (2632*(1-0.999))),
      false
    ) AS dd
  JOIN 
    network_vertices_pgr AS v ON dd.node = v.id
)

SELECT * FROM reachability
WHERE accumulated_distance >= (2632*0.999)
ORDER BY accumulated_distance;