CREATE TABLE IF NOT EXISTS pb12_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb12_trades (d TEXT, sym TEXT, kind TEXT, opened TEXT, closed TEXT, entry REAL, stop REAL, target REAL, r_mult REAL, how TEXT, shadow INTEGER);
INSERT OR REPLACE INTO pb12_equity VALUES ('2026-12-23', 1793.5736, 1770.8605, 14, 10, 11);
INSERT INTO pb12_trades VALUES ('2026-12-23', 'NEARUSD', 'coin', '2026-12-19', '2026-12-22', 2.4253, 2.07829, 5.448, -1.0140, 'stop', 1);