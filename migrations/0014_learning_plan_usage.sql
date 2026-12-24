-- Shared skills, plan of the day, daily review and measured consumption. The Worker also creates them on first use.
CREATE TABLE IF NOT EXISTS agent_skills(
 id TEXT PRIMARY KEY,kind TEXT NOT NULL CHECK(kind IN ('good_search','weak_search','avoid_repo')),subject TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('trial','active','retired')),version INTEGER NOT NULL,author TEXT NOT NULL,
 samples INTEGER NOT NULL,good INTEGER NOT NULL,last_evidence INTEGER NOT NULL,uses INTEGER NOT NULL DEFAULT 0,
 used_by TEXT NOT NULL DEFAULT '[]',history TEXT NOT NULL DEFAULT '[]',created_at INTEGER NOT NULL,updated_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS day_goals(
 day TEXT NOT NULL,agent TEXT NOT NULL,kind TEXT NOT NULL,target INTEGER NOT NULL CHECK(target>0),done INTEGER NOT NULL DEFAULT 0,
 status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open','met','missed')),helper TEXT,extra INTEGER NOT NULL DEFAULT 0,reason TEXT,
 updated_at INTEGER NOT NULL,PRIMARY KEY(day,agent,kind)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS system_reviews(
 day TEXT PRIMARY KEY,status TEXT NOT NULL,metrics TEXT NOT NULL,proposals TEXT NOT NULL DEFAULT '[]',dropped INTEGER NOT NULL DEFAULT 0,
 engines TEXT NOT NULL DEFAULT '[]',attempts INTEGER NOT NULL DEFAULT 1,created_at INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS usage_daily(
 day TEXT NOT NULL,job TEXT NOT NULL,runs INTEGER NOT NULL,queries INTEGER NOT NULL,max_queries INTEGER NOT NULL,
 rows_read INTEGER NOT NULL,rows_written INTEGER NOT NULL,PRIMARY KEY(day,job)) WITHOUT ROWID;
