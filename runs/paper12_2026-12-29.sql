CREATE TABLE IF NOT EXISTS pb12_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb12_trades (d TEXT, sym TEXT, kind TEXT, opened TEXT, closed TEXT, entry REAL, stop REAL, target REAL, r_mult REAL, how TEXT, shadow INTEGER);
INSERT OR REPLACE INTO pb12_equity VALUES ('2026-12-29', 1775.2297, 1752.9940, 19, 11, 12);
INSERT INTO pb12_trades VALUES ('2026-12-29', 'FETUSD', 'coin', '2026-12-22', '2026-12-28', 0.08241, 0.0751686, 0.20302, -1.0228, 'stop', 0);
INSERT INTO pb12_trades VALUES ('2026-12-29', 'VXX', 'etf', '2026-12-09', '2026-12-28', 20.21, 17.943, 28.2, -1.0089, 'stop', 1);