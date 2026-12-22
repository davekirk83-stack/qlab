CREATE TABLE IF NOT EXISTS pb8_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb8_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT, sym TEXT, side TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT);
INSERT OR REPLACE INTO pb8_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-22', 2000.2408, 1999.7809, 0, 198, 985);
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-22', 'WALLST', 'S', '2026-12-21 08:45:00+00:00', '2026-12-21 09:15:00+00:00', 0.001206, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-22', 'NQ', 'S', '2026-12-21 14:30:00+00:00', '2026-12-21 14:45:00+00:00', 0.003516, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-22', 'NQ', 'L', '2026-12-21 14:30:00+00:00', '2026-12-21 17:45:00+00:00', 0.001471, 'sold');
