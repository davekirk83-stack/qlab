CREATE TABLE IF NOT EXISTS pb8_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb8_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT, sym TEXT, side TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT);
INSERT OR REPLACE INTO pb8_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-25', 2005.0494, 2000.5994, 0, 208, 1035);
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-25', 'DAX', 'S', '2026-12-24 05:45:00+00:00', '2026-12-24 06:45:00+00:00', 0.000488, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-25', 'DAX', 'S', '2026-12-24 14:15:00+00:00', '2026-12-24 14:30:00+00:00', 0.000313, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-25', 'NQ', 'S', '2026-12-24 14:30:00+00:00', '2026-12-24 17:30:00+00:00', -0.000009, 'sold');
