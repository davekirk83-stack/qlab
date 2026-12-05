CREATE TABLE IF NOT EXISTS pb12_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb12_trades (d TEXT, sym TEXT, kind TEXT, opened TEXT, closed TEXT, entry REAL, stop REAL, target REAL, r_mult REAL, how TEXT, shadow INTEGER);
INSERT OR REPLACE INTO pb12_equity VALUES ('2026-12-05', 1849.9205, 1854.5806, 4, 7, 7);
INSERT INTO pb12_trades VALUES ('2026-12-05', 'NEARUSD', 'coin', '2026-12-03', '2026-12-04', 3.4832, 2.93112, 5.9939, -1.0126, 'stop', 0);
INSERT INTO pb12_trades VALUES ('2026-12-05', 'QNTUSD', 'coin', '2026-12-03', '2026-12-04', 136.32, 123.792, 278.25, -1.0218, 'stop', 1);