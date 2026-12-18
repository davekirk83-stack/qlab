CREATE TABLE IF NOT EXISTS pb8_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb8_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT, sym TEXT, side TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT);
INSERT OR REPLACE INTO pb8_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-18', 2000.2038, 1998.9312, 1, 191, 950);
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-18', 'WALLST', 'S', '2026-12-17 08:00:00+00:00', '2026-12-17 13:30:00+00:00', 0.000043, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-18', 'DAX', 'S', '2026-12-16 19:00:00+00:00', '2026-12-17 01:15:00+00:00', 0.001553, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-18', 'DAX', 'S', '2026-12-17 07:15:00+00:00', '2026-12-17 08:00:00+00:00', 0.001269, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-18', 'DAX', 'L', '2026-12-17 13:45:00+00:00', '2026-12-17 14:45:00+00:00', 0.002536, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-18', 'DAX', 'S', '2026-12-17 16:15:00+00:00', '2026-12-17 21:00:00+00:00', 0.000604, 'sold');
