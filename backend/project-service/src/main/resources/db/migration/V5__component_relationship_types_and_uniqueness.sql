-- Relationship types move to the upper-case names accepted by the API, the same way
-- architecture_type moved in V2. Only depends_on and publishes_to have an exact equivalent;
-- rows using http, grpc or other must be reclassified by a person, so they block the migration
-- instead of being rewritten or deleted here.
DO $$
DECLARE
    unmappable_count BIGINT;
    duplicate_count  BIGINT;
BEGIN
    SELECT count(*)
    INTO unmappable_count
    FROM component_relationships
    WHERE relationship_type NOT IN ('depends_on', 'publishes_to');

    IF unmappable_count > 0 THEN
        RAISE EXCEPTION
            'component_relationships has % row(s) whose relationship_type (http, grpc or other) '
            'has no equivalent in CALLS, DEPENDS_ON, READS_FROM, WRITES_TO, PUBLISHES_TO, '
            'SUBSCRIBES_TO. Reclassify them before applying this migration.',
            unmappable_count;
    END IF;

    SELECT count(*)
    INTO duplicate_count
    FROM (
        SELECT 1
        FROM component_relationships
        GROUP BY project_id, source_component_id, target_component_id, UPPER(relationship_type)
        HAVING count(*) > 1
    ) duplicates;

    IF duplicate_count > 0 THEN
        RAISE EXCEPTION
            'component_relationships has % duplicated (project_id, source_component_id, '
            'target_component_id, relationship_type) group(s). Resolve them before applying '
            'this migration.',
            duplicate_count;
    END IF;
END $$;

ALTER TABLE component_relationships
    DROP CONSTRAINT component_relationships_relationship_type_check,
    DROP CONSTRAINT uq_component_relationships_edge;

UPDATE component_relationships
SET relationship_type = UPPER(relationship_type);

ALTER TABLE component_relationships
    ADD CONSTRAINT component_relationships_relationship_type_check
        CHECK (relationship_type IN (
            'CALLS', 'DEPENDS_ON', 'READS_FROM', 'WRITES_TO', 'PUBLISHES_TO', 'SUBSCRIBES_TO')),
    ADD CONSTRAINT uq_component_relationships_edge
        UNIQUE (project_id, source_component_id, target_component_id, relationship_type);
