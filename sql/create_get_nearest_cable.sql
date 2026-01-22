CREATE OR REPLACE FUNCTION public.get_nearest_wire(latitude double precision, longitude double precision, search_distance_meters double precision)
 RETURNS TABLE(id integer, distance_meters double precision, properties jsonb, geom geometry)
 LANGUAGE plpgsql
AS $function$
BEGIN
    RETURN QUERY
    SELECT 
        w.id,
        ST_Distance(
            ST_Transform(w.geom, 3857),
            ST_Transform(ST_SetSRID(ST_MakePoint(longitude, latitude), 4326), 3857)
        ) as distance_meters,
        w.properties,
        w.geom
    FROM wires w
    WHERE ST_DWithin(
        ST_Transform(w.geom, 3857),
        ST_Transform(ST_SetSRID(ST_MakePoint(longitude, latitude), 4326), 3857),
        search_distance_meters
    )
    ORDER BY distance_meters ASC
    LIMIT 1;
END;
$function$
