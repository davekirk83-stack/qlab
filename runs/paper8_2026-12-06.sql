CREATE TABLE IF NOT EXISTS pb8_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb8_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT, sym TEXT, side TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT);
INSERT OR REPLACE INTO pb8_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-06', 1994.0888, 2005.5156, 0, 143, 710);
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-06', 'WALLST', 'L', '2026-12-04 03:00:00+00:00', '2026-12-04 06:45:00+00:00', -0.000342, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-06', 'DAX', 'L', '2026-12-04 04:45:00+00:00', '2026-12-04 07:00:00+00:00', 0.001457, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-06', 'DAX', 'S', '2026-12-04 11:30:00+00:00', '2026-12-04 11:45:00+00:00', -0.001099, 'regime');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-06', 'NQ', 'L', '2026-12-04 20:00:00+00:00', '2026-12-04 21:00:00+00:00', -0.000312, 'regime');
