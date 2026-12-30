CREATE TABLE IF NOT EXISTS pb12_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb12_trades (d TEXT, sym TEXT, kind TEXT, opened TEXT, closed TEXT, entry REAL, stop REAL, target REAL, r_mult REAL, how TEXT, shadow INTEGER);
INSERT OR REPLACE INTO pb12_equity VALUES ('2026-12-30', 1756.9497, 1752.9940, 18, 12, 12);
INSERT INTO pb12_trades VALUES ('2026-12-30', 'LINKUSD', 'coin', '2026-12-24', '2026-12-29', 7.922, 7.38893, 12.266, -1.0297, 'stop', 0);