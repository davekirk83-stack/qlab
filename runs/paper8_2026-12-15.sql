CREATE TABLE IF NOT EXISTS pb8_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb8_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT, sym TEXT, side TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT);
INSERT OR REPLACE INTO pb8_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-15', 1992.0918, 1997.0999, 0, 177, 880);
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-15', 'WALLST', 'S', '2026-12-14 06:45:00+00:00', '2026-12-14 08:15:00+00:00', 0.000679, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-15', 'WALLST', 'L', '2026-12-14 12:00:00+00:00', '2026-12-14 13:30:00+00:00', 0.001159, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-15', 'DAX', 'S', '2026-12-13 23:00:00+00:00', '2026-12-14 00:15:00+00:00', 0.001230, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-15', 'DAX', 'S', '2026-12-14 06:30:00+00:00', '2026-12-14 07:00:00+00:00', -0.002547, 'break');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-15', 'NQ', 'S', '2026-12-14 14:30:00+00:00', '2026-12-14 16:30:00+00:00', 0.002449, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-15', 'NQ', 'L', '2026-12-14 16:45:00+00:00', '2026-12-14 20:45:00+00:00', -0.007105, 'regime');
