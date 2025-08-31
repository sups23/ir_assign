CREATE TABLE IF NOT EXISTS publications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    authors TEXT,
    date TEXT,
    year INTEGER,
    publication_url TEXT,
    journal TEXT,
    volume TEXT,
    issue TEXT,
    pages TEXT,
    number_of_pages TEXT,
    publication_type_family TEXT,
    publication_type_parent TEXT,
    publication_type_classification TEXT,
    peer_reviewed BOOLEAN,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create a separate table for concepts to allow for many-to-many relationship
CREATE TABLE IF NOT EXISTS concepts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create a join table to link publications with concepts
CREATE TABLE IF NOT EXISTS publication_concepts (
    publication_id INTEGER,
    concept_id INTEGER,
    PRIMARY KEY (publication_id, concept_id),
    FOREIGN KEY (publication_id) REFERENCES publications(id) ON DELETE CASCADE,
    FOREIGN KEY (concept_id) REFERENCES concepts(id) ON DELETE CASCADE
);

-- Add indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_pub_year ON publications(year);
CREATE INDEX IF NOT EXISTS idx_pub_type ON publications(publication_type_classification);
CREATE INDEX IF NOT EXISTS idx_concept_name ON concepts(name);
