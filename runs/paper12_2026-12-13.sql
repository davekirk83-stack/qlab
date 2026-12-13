CREATE TABLE IF NOT EXISTS pb12_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb12_trades (d TEXT, sym TEXT, kind TEXT, opened TEXT, closed TEXT, entry REAL, stop REAL, target REAL, r_mult REAL, how TEXT, shadow INTEGER);
INSERT OR REPLACE INTO pb12_equity VALUES ('2026-12-13', 1812.0526, 1834.8387, 6, 9, 8);
INSERT INTO pb12_trades VALUES ('2026-12-13', 'DBA', 'etf', '2026-12-04', '2026-12-11', 26.48, 26.0694, 29.32, -1.0645, 'stop', 1);