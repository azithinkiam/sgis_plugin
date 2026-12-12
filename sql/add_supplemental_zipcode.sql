-- Back up before applying. Save or discard QGIS edits, then reload the layer.
-- Existing rows remain unchanged; ZIPs are populated during future creation.
BEGIN;
ALTER TABLE public.supplementals ADD COLUMN IF NOT EXISTS zipcode text;
COMMIT;
