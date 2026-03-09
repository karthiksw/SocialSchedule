-- Add username column to configurations table
ALTER TABLE configurations ADD COLUMN IF NOT EXISTS username VARCHAR(100);
ALTER TABLE configurations ADD COLUMN IF NOT EXISTS project_key VARCHAR(100); 