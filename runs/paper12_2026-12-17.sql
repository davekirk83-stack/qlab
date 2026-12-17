CREATE TABLE IF NOT EXISTS pb12_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb12_trades (d TEXT, sym TEXT, kind TEXT, opened TEXT, closed TEXT, entry REAL, stop REAL, target REAL, r_mult REAL, how TEXT, shadow INTEGER);
INSERT OR REPLACE INTO pb12_equity VALUES ('2026-12-17', 1793.5736, 1834.8387, 6, 10, 8);
INSERT INTO pb12_trades VALUES ('2026-12-17', 'EWY', 'etf', '2026-12-08', '2026-12-15', 146.53, 139.121, 193.93, -1.0198, 'stop', 0);