CREATE TABLE videos (
    video_id TEXT PRIMARY KEY,
    creator_id TEXT NOT NULL,

    title TEXT,
    description TEXT,
    upload_date DATE,
    duration_seconds INTEGER,
    views INTEGER,
    likes INTEGER
);

CREATE TABLE creators (
    creator_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    channel_url TEXT
);
