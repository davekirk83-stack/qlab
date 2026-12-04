CREATE TABLE IF NOT EXISTS pb8_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb8_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT, sym TEXT, side TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT);
INSERT OR REPLACE INTO pb8_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-04', 1994.2361, 2004.1905, 0, 139, 690);
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-04', 'DAX', 'S', '2026-12-03 07:45:00+00:00', '2026-12-03 08:00:00+00:00', -0.002538, 'break');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-04', 'DAX', 'L', '2026-12-03 12:30:00+00:00', '2026-12-03 13:30:00+00:00', 0.002533, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-04', 'DAX', 'S', '2026-12-03 19:00:00+00:00', '2026-12-03 23:00:00+00:00', 0.000904, 'sold');
