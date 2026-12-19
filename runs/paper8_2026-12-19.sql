CREATE TABLE IF NOT EXISTS pb8_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb8_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT, sym TEXT, side TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT);
INSERT OR REPLACE INTO pb8_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-19', 1997.1488, 1999.3418, 0, 195, 970);
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-19', 'WALLST', 'S', '2026-12-18 14:15:00+00:00', '2026-12-18 15:15:00+00:00', -0.006727, 'break');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-19', 'DAX', 'L', '2026-12-17 23:15:00+00:00', '2026-12-18 00:15:00+00:00', 0.001300, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-19', 'DAX', 'S', '2026-12-18 07:00:00+00:00', '2026-12-18 07:45:00+00:00', 0.001074, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-19', 'DAX', 'S', '2026-12-18 14:30:00+00:00', '2026-12-18 15:30:00+00:00', -0.001757, 'regime');
