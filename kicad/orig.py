"""Wymiary oryginalnej płytki MC004 (../analysis/POMIARY_oryginalu.md): obrys i RJ12 z suwmiarki, reszta ze zdjęć płytki
wyprostowanych do tego obrysu (±0,3 mm).

Widok od strony układów scalonych, krawędź z gniazdami na dole. Płytka bierze stąd położenie otworów, gniazd
i złączy kabli, żeby pasowała do pokrywy i do istniejących kabli.
"""
W, H = 63.8, 53.3                    # obrys oryginału
HOLE_DX, HOLE_DY = 55.9, 45.6        # rozstaw otworów montażowych
HOLE_EDGE_X, HOLE_EDGE_Y = (W - HOLE_DX) / 2, (H - HOLE_DY) / 2      # środek otworu od krawędzi
# środki gniazd od LEWEGO otworu (strona gniazda DC)
JACK_DX = {'J2': 11.05, 'J5': 28.0, 'J4': 43.2}
# wysunięcie obrysu montażowego (courtyard, ok. 0,5 mm większy od obudowy) poza dolną krawędź: obudowy RJ równo z krawędzią
JACK_OVERHANG = {'J2': 0.65, 'J5': 0.5, 'J4': 0.5}
# środki złączy kabli względem lewego górnego rogu oryginału (krawędź: góra / lewa / prawa)
CONN = {'J10': (17.2, 0.0), 'J3': (0.0, 37.5), 'J11': (W, 13.4), 'J12': (W, 28.45)}
SIZE_TEXT = f'{W} x {H} mm'
SIZE_TEXT_PL = SIZE_TEXT.replace('.', ',')


def frame(BW, BH):
    """Położenie oryginału w płytce BW x BH: wspólna dolna krawędź, wyśrodkowany w poziomie.
    Zwraca (x lewego otworu, lista 4 otworów, lewa krawędź oryginału, górna krawędź oryginału)."""
    x0 = (BW - HOLE_DX) / 2
    holes = [(x0, BH - HOLE_EDGE_Y - HOLE_DY), (x0 + HOLE_DX, BH - HOLE_EDGE_Y - HOLE_DY),
             (x0, BH - HOLE_EDGE_Y), (x0 + HOLE_DX, BH - HOLE_EDGE_Y)]
    return x0, holes, x0 - HOLE_EDGE_X, BH - H


def jacks(BW, BH):
    x0 = (BW - HOLE_DX) / 2
    return {ref: (x0 + dx, JACK_OVERHANG[ref]) for ref, dx in JACK_DX.items()}
