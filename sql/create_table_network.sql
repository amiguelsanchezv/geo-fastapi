DROP TABLE IF EXISTS network;

CREATE TABLE network AS
SELECT
    row_number() OVER () AS id,
    geom,
    ST_Length(geom::geography) AS cost,
    ST_Length(geom::geography) AS reverse_cost,
    properties ->> 'name' AS name
FROM wires
WHERE ST_NPoints(geom) >= 2;

ALTER TABLE network ADD COLUMN IF NOT EXISTS source integer;
ALTER TABLE network ADD COLUMN IF NOT EXISTS target integer;

SELECT pgr_createTopology('network', 0.0001, 'geom', 'id');
