CREATE TABLE IF NOT EXISTS pb12_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb12_trades (d TEXT, sym TEXT, kind TEXT, opened TEXT, closed TEXT, entry REAL, stop REAL, target REAL, r_mult REAL, how TEXT, shadow INTEGER);
INSERT OR REPLACE INTO pb12_equity VALUES ('2026-12-22', 1793.5736, 1789.0006, 10, 10, 10);
INSERT INTO pb12_trades VALUES ('2026-12-22', 'SHY', 'etf', '2026-12-08', '2026-12-21', 81.24, 81.0741, 81.74, -1.4898, 'stop', 1);