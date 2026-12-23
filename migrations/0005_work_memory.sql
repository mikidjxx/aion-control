CREATE TABLE IF NOT EXISTS work_item_memory (
 job_id TEXT NOT NULL, item_id TEXT NOT NULL, status TEXT NOT NULL
 CHECK(status IN ('checking','no_match','error','prepared','submission_attempted')),
 attempts INTEGER NOT NULL DEFAULT 0, next_check_at INTEGER NOT NULL,
 updated_at INTEGER NOT NULL, PRIMARY KEY(job_id,item_id)
);
