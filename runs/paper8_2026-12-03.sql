CREATE TABLE IF NOT EXISTS pb8_equity (d TEXT PRIMARY KEY, equity REAL, shadow_equity REAL, open_positions INTEGER, closed_total INTEGER, closed_shadow INTEGER);
CREATE TABLE IF NOT EXISTS pb8_trades (id INTEGER PRIMARY KEY AUTOINCREMENT, d TEXT, sym TEXT, side TEXT, opened TEXT, closed TEXT, ret REAL, how TEXT);
INSERT OR REPLACE INTO pb8_equity (d, equity, shadow_equity, open_positions, closed_total, closed_shadow) VALUES ('2026-12-03', 1993.7879, 2003.3825, 0, 136, 675);
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-03', 'WALLST', 'L', '2026-12-02 06:30:00+00:00', '2026-12-02 07:00:00+00:00', 0.000903, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-03', 'WALLST', 'S', '2026-12-02 08:00:00+00:00', '2026-12-02 11:45:00+00:00', -0.002174, 'regime');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-03', 'DAX', 'S', '2026-12-02 03:00:00+00:00', '2026-12-02 03:30:00+00:00', 0.000986, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-03', 'DAX', 'L', '2026-12-02 06:00:00+00:00', '2026-12-02 08:00:00+00:00', 0.001427, 'sold');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-03', 'DAX', 'S', '2026-12-02 11:00:00+00:00', '2026-12-02 12:15:00+00:00', -0.002152, 'regime');
INSERT INTO pb8_trades (d, sym, side, opened, closed, ret, how) VALUES ('2026-12-03', 'NQ', 'S', '2026-12-02 14:00:00+00:00', '2026-12-02 14:30:00+00:00', 0.002860, 'sold');
