CREATE TABLE IF NOT EXISTS pb12_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb12_trades (d TEXT, sym TEXT, kind TEXT, opened TEXT, closed TEXT, entry REAL, stop REAL, target REAL, r_mult REAL, how TEXT, shadow INTEGER);
INSERT OR REPLACE INTO pb12_equity VALUES ('2026-12-04', 1868.8447, 1873.7257, 4, 6, 6);
INSERT INTO pb12_trades VALUES ('2026-12-04', 'IEF', 'etf', '2026-11-19', '2026-12-03', 90.82, 90.3154, 93.54, -1.1800, 'stop', 0);