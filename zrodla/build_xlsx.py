from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

ORANGE = "EF7C00"
GREY = "F2F2F2"
DARK = "3F3F3F"

SPORTS = [
    ("B", "1. Bieganie w górach"),
    ("R", "2. Rower"),
    ("N", "3. Narty (skitury)"),
    ("P", "4. Basen / open water"),
    ("L", "5. Wspinanie latem"),
    ("Z", "6. Wspinanie zimą"),
    ("K", "7. Zawody rowerowe (Poland Bike)"),
    ("U", "8. Zawody ultra - bieganie"),
    ("V", "9. Zawody ultra - rower"),
    ("T", "10. Zawody ultra - triathlon"),
    ("M", "11. Multisport z rodziną"),
]
ALL = "BRNPLZKUVTM"
ZAW = "KUVT"

D = [
("Dokumenty i formalności", "Dowód osobisty / paszport", "w PL wystarczy mObywatel", ALL),
("Dokumenty i formalności", "Prawo jazdy", "w PL wystarczy mObywatel", ALL),
("Dokumenty i formalności", "Dowód rejestracyjny + polisa OC", "w PL wystarczy mObywatel", ALL),
("Dokumenty i formalności", "Karta EKUZ", "", "BRNLZUVTM"),
("Dokumenty i formalności", "Alpenverein / ubezpieczenie z ratownictwem górskim", "sprawdzić datę ważności", "BNLZUM"),
("Dokumenty i formalności", "Karta płatnicza EUR", "reszta kart w telefonie", ALL),
("Dokumenty i formalności", "Gotówka (PLN, za granicą EUR)", "schroniska często bez terminala", ALL),
("Dokumenty i formalności", "Winieta / opłaty drogowe (SK, AT, SI)", "", ALL),
("Dokumenty i formalności", "Potwierdzenie zapisów / numer startowy", "", ZAW),

("Elektronika", "Telefon + wodoodporne etui", "", ALL),
("Elektronika", "Powerbank 10-20 Ah", "", "BRNLZKUVTM"),
("Elektronika", "Ładowarka USB wieloportowa + kable USB-C i micro", "", ALL),
("Elektronika", "Zegarek sportowy GPS + ładowarka", "", ALL),
("Elektronika", "Czołówka (główna)", "", "BNLZUVTM"),
("Elektronika", "Czołówka zapasowa / mała latarka", "", "BNLZUVT"),
("Elektronika", "Baterie litowe AA/AAA - 3 komplety", "litowe: mróz i waga", "BNLZUVT"),
("Elektronika", "Słuchawki", "", "BRNKUVTM"),
("Elektronika", "Odtwarzacz wodoodporny (przewodnictwo kostne)", "", "P"),
("Elektronika", "Kamera DJI Osmo 360", "", "BRNLZUVTM"),
("Elektronika", "Kamera DJI Osmo Action 5", "", "BRNLZUVTM"),
("Elektronika", "Do kamer: akumulatory + selfie stick długi i krótki + mocowanie na kask", "", "BRNLZUVTM"),
("Elektronika", "Dron + akumulatory + kontroler", "sprawdzić strefy lotów", "BNLZM"),
("Elektronika", "Radia PMR + ładowarki", "", "NLZ"),
("Elektronika", "Mapy offline pobrane na telefon i zegarek", "przed wyjazdem, nie na miejscu", "BRNLZUVTM"),

("Bezpieczeństwo i apteczka", "Apteczka: opatrunki jałowe, plastry", "", ALL),
("Bezpieczeństwo i apteczka", "Bandaż elastyczny", "", ZAW),
("Bezpieczeństwo i apteczka", "Folia NRC 140x200 cm", "", "BRNLZKUVTM"),
("Bezpieczeństwo i apteczka", "Gwizdek", "", "BNLZ" + ZAW),
("Bezpieczeństwo i apteczka", "Krem z filtrem SPF 50 + sztyft na usta", "kat. lodowiec/śnieg", "NPZM"),
("Bezpieczeństwo i apteczka", "Środek na kleszcze i owady", "", "LM"),
("Bezpieczeństwo i apteczka", "Elektrolity / tabletki musujące", "", "BRZ" + ZAW),
("Bezpieczeństwo i apteczka", "Nóż / multitool", "", "BRNLZUVTM"),
("Bezpieczeństwo i apteczka", "Zapalniczka + zapałki wodoodporne", "", "NLZ"),
("Bezpieczeństwo i apteczka", "ABC lawinowe: detektor + sonda + łopata", "sprawdzić baterie detektora", "NZ"),
("Bezpieczeństwo i apteczka", "Plecak lawinowy airbag (elektryczny)", "naładować przed wyjazdem", "NZ"),
("Bezpieczeństwo i apteczka", "Kask wspinaczkowy", "", "LZ"),
("Bezpieczeństwo i apteczka", "Kask rowerowy", "", "RKVTM"),
("Bezpieczeństwo i apteczka", "Kask full face", "", "BNU"),
("Bezpieczeństwo i apteczka", "Okulary przeciwsłoneczne kat. 3-4", "kat. 4 na lodowiec", ALL),
("Bezpieczeństwo i apteczka", "Gogle + zapasowa szyba", "", "NZ"),
("Bezpieczeństwo i apteczka", "Zapasowe okulary / soczewki", "", "BNLZUVT"),

("Odzież", "Bielizna termoaktywna - góra", "", "BNLZUM"),
("Odzież", "Kalesony / legginsy termo", "", "NZ"),
("Odzież", "Polar / midlayer", "", "BNLZUM"),
("Odzież", "Softshell", "", "BRNLZM"),
("Odzież", "Kurtka hardshell Gore-Tex", "", "BRNLZKUVTM"),
("Odzież", "Kurtka puchowa / primaloft", "", "NLZ"),
("Odzież", "Spodnie narciarskie (skiturowe)", "mają zintegrowane stuptuty", "NZ"),
("Odzież", "Szelki do spodni", "", "NZ"),
("Odzież", "Spodnie hardshell", "", "LZ"),
("Odzież", "Spodnie trekkingowe / softshell", "", "LZM"),
("Odzież", "Spodnie do biegania długie", "", "BUM"),
("Odzież", "Spodnie do biegania z ochraniaczami", "", "BU"),
("Odzież", "Ochraniacze na nadgarstki", "", "BU"),
("Odzież", "Ochraniacze na kostki", "", "BU"),
("Odzież", "Spodenki do biegania krótkie", "", "BUM"),
("Odzież", "Koszulka techniczna x2", "", "BNLZUM"),
("Odzież", "Spodenki rowerowe z wkładką", "", "RKVTM"),
("Odzież", "Koszulka rowerowa", "", "RKVT"),
("Odzież", "Bluza / kurtka rowerowa", "", "RKVT"),
("Odzież", "Rękawki i nogawki", "", "RKVT"),
("Odzież", "Kamizelka odblaskowa", "", "RVM"),
("Odzież", "Rękawiczki rowerowe", "", "RKVTM"),
("Odzież", "Rękawice zimowe + cienkie pod spód", "", "NLZ"),
("Odzież", "Czapka ciepła", "", "BNLZUM"),
("Odzież", "Opaska na głowę / czapka z daszkiem", "", "BRNKUVTM"),
("Odzież", "Buff / komin x2", "", "BRNLZKUVTM"),
("Odzież", "Skarpety biegowe x2", "", "BUT"),
("Odzież", "Skarpety rowerowe x2", "", "RKVT"),
("Odzież", "Skarpety narciarskie x2", "", "N"),
("Odzież", "Skarpetki ogrzewane na baterię", "naładować", "NZ"),
("Odzież", "Skarpety trekkingowe wełniane x2", "", "LZM"),
("Odzież", "Bielizna zapasowa", "", ALL),
("Odzież", "Ubranie na zmianę po wysiłku", "", ALL),
("Odzież", "Stuptuty / getry", "", "BZU"),

("Obuwie", "Buty trailowe", "", "BUTM"),
("Obuwie", "Buty rowerowe SPD", "", "RKVT"),
("Obuwie", "Buty skiturowe", "", "N"),
("Obuwie", "Buty wysokogórskie pod raki automat", "", "Z"),
("Obuwie", "Buty wspinaczkowe", "", "L"),
("Obuwie", "Kroksy", "", ALL),
("Obuwie", "Suszarka do butów", "", "BNLZM"),

("Plecaki i transport", "Plecak biegowy 12-20 l (kamizelka)", "", "BUVT"),
("Plecaki i transport", "Plecak Mammut 45 l", "", "LZ"),
("Plecaki i transport", "Lekki plecak wspinaczkowy (letni)", "", "L"),
("Plecaki i transport", "Sakwy / torby bikepacking", "", "V"),
("Plecaki i transport", "Worki wodoszczelne (dry bag)", "", "PLZM"),
("Plecaki i transport", "Pokrowiec przeciwdeszczowy na plecak", "", "BLZUM"),
("Plecaki i transport", "Torba na basen", "", "P"),
("Plecaki i transport", "Uchwyt / pokrowiec na telefon do roweru", "", "RKVT"),

("Bieganie", "Kije biegowe składane", "", "BU"),
("Bieganie", "Miękkie flaski / bidony x2", "", "BUT"),
("Bieganie", "Pas biegowy", "", "UT"),
("Bieganie", "Żele i batony energetyczne", "", "BRZ" + ZAW),
("Bieganie", "Krem / balsam przeciw otarciom", "", "BR" + ZAW),

("Rower", "Rower - przegląd przed wyjazdem", "hamulce, przerzutki, momenty", "RKVTM"),
("Rower", "Bidony x2 + koszyki", "", "RKVTM"),
("Rower", "Licznik + uchwyt + ładowarka", "", "RKVT"),
("Rower", "Światła przód i tył + ładowarka", "", "RVM"),
("Rower", "Zapięcie do roweru", "", "RM"),
("Rower", "Pompka podłogowa (duża)", "zostaje w aucie", "RKVT"),
("Rower", "Pompka mała / CO2 + naboje", "", "RKVTM"),
("Rower", "Dętki nowe x2", "", "RKVTM"),
("Rower", "Stare dętki (na łatki i podkładki)", "", "RKVT"),
("Rower", "Łyżki do opon", "", "RKVTM"),
("Rower", "Zestaw łatek / knoty tubeless", "", "RKVT"),
("Rower", "Opona zapasowa", "tylko z supportem", "T"),
("Rower", "Klucze imbusowe / multitool rowerowy", "", "RKVTM"),
("Rower", "Kombinerki + trytytki", "", "RKVT"),
("Rower", "Smar do łańcucha + szmata", "", "RKVT"),
("Rower", "Numer startowy + mocowania (opaski, agrafki)", "", ZAW),

("Narty i lód", "Narty + wiązania", "", "N"),
("Narty i lód", "Foki + zapasowy klej", "", "N"),
("Narty i lód", "Kije z dużymi talerzykami", "", "N"),
("Narty i lód", "Harszle", "", "N"),
("Narty i lód", "Raki", "dopasować do butów PRZED wyjazdem", "NZ"),
("Narty i lód", "Czekan", "", "NZ"),
("Narty i lód", "Dziaby (narzędzia lodowe)", "", "Z"),
("Narty i lód", "Śruby lodowe", "", "Z"),
("Narty i lód", "Wosk", "", "N"),
("Narty i lód", "Zestaw naprawczy: śruby, imbusy, opaski, drut", "", "N"),

("Pływanie", "Kąpielówki", "", "PT"),
("Pływanie", "Czepek", "", "PT"),
("Pływanie", "Okulary basenowe + zapasowe", "", "P"),
("Pływanie", "Okulary open water (szerokie pole, lustrzanki)", "", "PT"),
("Pływanie", "Pianka do pływania", "", "PT"),
("Pływanie", "Wazelina / lubrykant pod piankę", "kark i pachy", "PT"),
("Pływanie", "Bojka asekuracyjna z suchą kieszenią", "", "P"),
("Pływanie", "Płetwy", "", "P"),
("Pływanie", "Łapki (paddles)", "", "P"),
("Pływanie", "Rurka czołowa", "", "P"),
("Pływanie", "Deska + pull buoy", "", "P"),
("Pływanie", "Neopren: czepek, skarpetki, rękawiczki", "woda poniżej 16 °C", "P"),

("Wspinanie", "Uprząż x2", "", "L"),
("Wspinanie", "Uprząż lekka (lodowcowa)", "", "Z"),
("Wspinanie", "Zestaw ferratowy z absorberem x2", "sprawdzić datę produkcji taśm", "L"),
("Wspinanie", "Rękawiczki ferratowe", "", "BLU"),
("Wspinanie", "Lina dynamiczna", "", "L"),
("Wspinanie", "Lina statyczna", "", "L"),
("Wspinanie", "Lina lodowcowa 30-50 m", "", "Z"),
("Wspinanie", "Repsznur / lina pomocnicza 10 m", "", "LZ"),
("Wspinanie", "Taśmy i pętle x4", "", "LZ"),
("Wspinanie", "Ekspresy x9", "", "L"),
("Wspinanie", "Karabinki HMS x4", "", "LZ"),
("Wspinanie", "Karabinki stalowe", "", "L"),
("Wspinanie", "Reverso / przyrząd asekuracyjny", "", "LZ"),
("Wspinanie", "Przyrządy zaciskowe (Tibloc, Micro Traxion)", "wyciąganie ze szczeliny", "LZ"),
("Wspinanie", "Bloczek + rolki do wyciągania", "", "Z"),
("Wspinanie", "Magnezja + woreczek", "", "L"),

("Camping i biwak", "Namiot + śledzie + odciągi", "", "LZM"),
("Camping i biwak", "Śpiwór", "temperatura komfortu do warunków", "LZM"),
("Camping i biwak", "Karimata / materac", "", "LZM"),
("Camping i biwak", "Płachta biwakowa / kokon awaryjny", "", "LZUVT"),
("Camping i biwak", "Kuchenka gazowa / Jetboil", "", "LZM"),
("Camping i biwak", "Kartusze gazowe x2", "nie przewieziesz samolotem", "LZM"),
("Camping i biwak", "Menażki + sztućce + kubek", "", "LZM"),
("Camping i biwak", "Ostry nóż + mała deska", "", "LZM"),
("Camping i biwak", "Zmywak + płyn + ręczniki papierowe", "", "LZM"),
("Camping i biwak", "Siedzisko / kawałek karimaty", "", "LZM"),
("Camping i biwak", "Worki / butelki na wodę 2 l", "na lodowcu nie ma kranu", "LZM"),
("Camping i biwak", "Papier toaletowy + worek na śmieci", "", "BLZUM"),
("Camping i biwak", "Karty, kości, gry planszowe", "", "LZM"),

("Higiena i różne", "Ręcznik szybkoschnący", "", ALL),
("Higiena i różne", "Kosmetyczka: szczoteczka, pasta, żel, dezodorant", "", ALL),
("Higiena i różne", "Chusteczki nawilżane", "", ALL),
("Higiena i różne", "Krem ochronny do twarzy", "mróz i wiatr", "NZ"),
("Higiena i różne", "Perfumy", "", "P"),
("Higiena i różne", "Worki na mokre i brudne rzeczy", "", ALL),
("Higiena i różne", "Taśma naprawcza (duct tape)", "", "RNLZKVT"),
("Higiena i różne", "Igła, nitka, agrafki", "", "LZ" + ZAW),
]

ZAGRANICA = {
 "Dowód osobisty / paszport", "Prawo jazdy", "Dowód rejestracyjny + polisa OC",
 "Karta EKUZ", "Karta płatnicza EUR", "Winieta / opłaty drogowe (SK, AT, SI)",
 "Alpenverein / ubezpieczenie z ratownictwem górskim",
}
# K = kwatera/pensjonat, C = camping, D = dziko pod namiotem; brak wpisu = niezależne od noclegu
NOCLEG = {
 "Namiot + śledzie + odciągi": "CD",
 "Śpiwór": "CD",
 "Karimata / materac": "CD",
 "Kuchenka gazowa / Jetboil": "CD",
 "Kartusze gazowe x2": "CD",
 "Menażki + sztućce + kubek": "CD",
 "Ostry nóż + mała deska": "CD",
 "Zmywak + płyn + ręczniki papierowe": "CD",
 "Siedzisko / kawałek karimaty": "CD",
 "Worki / butelki na wodę 2 l": "D",
 "Papier toaletowy + worek na śmieci": "D",
 "Suszarka do butów": "KC",
 "Perfumy": "K",
}
NOCLEG_HDR = [("K", "Kwatera / pensjonat"), ("C", "Camping"), ("D", "Dziko (namiot)")]

NS = len(SPORTS)
FIRST = 4                      # kolumna D - pierwszy sport
LASTC = FIRST + NS - 1         # ostatni sport
ZCOL = LASTC + 1               # "Tylko zagranica"
NFIRST = ZCOL + 1              # pierwsza kolumna noclegu
NLAST = NFIRST + 2
HELP = NLAST + 2
FL, LL = get_column_letter(FIRST), get_column_letter(LASTC)
ZL = get_column_letter(ZCOL)
NF, NL2 = get_column_letter(NFIRST), get_column_letter(NLAST)
HL = get_column_letter(HELP)

wb = Workbook()
ws = wb.active
ws.title = "Matryca"

hdr = ["Kategoria", "Pozycja", "Uwagi"] + [n for _, n in SPORTS] + ["Tylko zagranica"] + [n for _, n in NOCLEG_HDR]
for c, v in enumerate(hdr, 1):
    cell = ws.cell(row=1, column=c, value=v)
    cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    cell.fill = PatternFill("solid", fgColor=ORANGE if c <= LASTC else "1F6FB5")
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
ws.row_dimensions[1].height = 52

thin = Side(style="thin", color="BFBFBF")
border = Border(left=thin, right=thin, top=thin, bottom=thin)

prev = None
r = 2
for kat, poz, uw, sp in D:
    ws.cell(row=r, column=1, value=kat)
    ws.cell(row=r, column=2, value=poz)
    ws.cell(row=r, column=3, value=uw)
    for i, (code, _) in enumerate(SPORTS):
        v = "x" if code in sp else ""
        c = ws.cell(row=r, column=FIRST + i, value=v)
        c.alignment = Alignment(horizontal="center")
        if v:
            c.fill = PatternFill("solid", fgColor="FDE9D0")
    v = "x" if poz in ZAGRANICA else ""
    c = ws.cell(row=r, column=ZCOL, value=v)
    c.alignment = Alignment(horizontal="center")
    if v:
        c.fill = PatternFill("solid", fgColor="D9E7F5")
    noc = NOCLEG.get(poz, "")
    for i, (code, _) in enumerate(NOCLEG_HDR):
        v = "x" if code in noc else ""
        c = ws.cell(row=r, column=NFIRST + i, value=v)
        c.alignment = Alignment(horizontal="center")
        if v:
            c.fill = PatternFill("solid", fgColor="D9E7F5")
    for col in range(1, NLAST + 1):
        cc = ws.cell(row=r, column=col)
        cc.font = Font(name="Arial", size=10)
        cc.border = border
    ws.cell(row=r, column=3).font = Font(name="Arial", size=9, italic=True, color="808080")
    if kat != prev:
        ws.cell(row=r, column=1).font = Font(name="Arial", size=10, bold=True, color=DARK)
    prev = kat
    r += 1
LAST = r - 1

ws.cell(row=1, column=HELP, value=0).font = Font(name="Arial", size=8, color="C0C0C0")
for row in range(2, LAST + 1):
    f = ('=IF(AND(INDEX(${f}{r}:${l}{r},MATCH(Pakowanie!$B$2,${f}$1:${l}$1,0))="x",'
         'OR(${z}{r}<>"x",Pakowanie!$B$3="Zagranica"),'
         'OR(COUNTIF(${nf}{r}:${nl}{r},"x")=0,INDEX(${nf}{r}:${nl}{r},MATCH(Pakowanie!$B$4,${nf}$1:${nl}$1,0))="x")),'
         'MAX(${h}$1:{h}{p})+1,"")'
         .format(f=FL, l=LL, z=ZL, nf=NF, nl=NL2, h=HL, r=row, p=row - 1))
    ws.cell(row=row, column=HELP, value=f).font = Font(name="Arial", size=8, color="C0C0C0")
ws.column_dimensions[HL].hidden = True

ws.auto_filter.ref = "A1:{}{}".format(NL2, LAST)
ws.freeze_panes = "D2"
ws.column_dimensions["A"].width = 24
ws.column_dimensions["B"].width = 50
ws.column_dimensions["C"].width = 32
for i in range(NS):
    ws.column_dimensions[get_column_letter(FIRST + i)].width = 10
ws.column_dimensions[ZL].width = 11
for i in range(3):
    ws.column_dimensions[get_column_letter(NFIRST + i)].width = 11

# ---------- PAKOWANIE ----------
p = wb.create_sheet("Pakowanie")
p["A1"] = "LISTA PAKOWANIA"
p["A1"].font = Font(name="Arial", size=14, bold=True, color=ORANGE)
p["A2"] = "Sport:"
p["A2"].font = Font(name="Arial", size=11, bold=True)
p["B2"] = SPORTS[0][1]
p["B2"].font = Font(name="Arial", size=11, bold=True, color="0000FF")
p["B2"].fill = PatternFill("solid", fgColor="FFFF00")
p["B2"].border = border
p["A3"] = "Wyjazd:"
p["A3"].font = Font(name="Arial", size=11, bold=True)
p["B3"] = "Polska"
p["A4"] = "Nocleg:"
p["A4"].font = Font(name="Arial", size=11, bold=True)
p["B4"] = NOCLEG_HDR[0][1]
for cellref in ("B3", "B4"):
    p[cellref].font = Font(name="Arial", size=11, bold=True, color="0000FF")
    p[cellref].fill = PatternFill("solid", fgColor="FFFF00")
    p[cellref].border = border

p["C2"] = '="pozycji: "&MAX(Matryca!${h}:${h})'.format(h=HL)
p["C2"].font = Font(name="Arial", size=10, italic=True)

dv = DataValidation(type="list", formula1='"{}"'.format(",".join(n for _, n in SPORTS)), allow_blank=False)
p.add_data_validation(dv)
dv.add(p["B2"])
dv2 = DataValidation(type="list", formula1='"Polska,Zagranica"', allow_blank=False)
p.add_data_validation(dv2)
dv2.add(p["B3"])
dv3 = DataValidation(type="list", formula1='"{}"'.format(",".join(n for _, n in NOCLEG_HDR)), allow_blank=False)
p.add_data_validation(dv3)
dv3.add(p["B4"])

for c, v in enumerate(["OK", "Kategoria", "Pozycja", "Uwagi"], 1):
    cell = p.cell(row=6, column=c, value=v)
    cell.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    cell.fill = PatternFill("solid", fgColor=ORANGE)
    cell.alignment = Alignment(horizontal="center")

for i in range(LAST - 1):
    row = 7 + i
    p.cell(row=row, column=1, value="").fill = PatternFill("solid", fgColor=GREY)
    for col, src in ((2, "A"), (3, "B"), (4, "C")):
        f = '=IFERROR(INDEX(Matryca!${s}:${s},MATCH(ROW()-6,Matryca!${h}:${h},0))&"","")'.format(s=src, h=HL)
        p.cell(row=row, column=col, value=f).font = Font(name="Arial", size=10)
    p.cell(row=row, column=4).font = Font(name="Arial", size=9, italic=True, color="808080")
    for col in range(1, 5):
        p.cell(row=row, column=col).border = border

p.freeze_panes = "A7"
p.column_dimensions["A"].width = 5
p.column_dimensions["B"].width = 24
p.column_dimensions["C"].width = 50
p.column_dimensions["D"].width = 32
p.print_title_rows = "6:6"

# ---------- LEGENDA ----------
l = wb.create_sheet("Legenda")
l["A1"] = "JAK TEGO UŻYWAĆ"
l["A1"].font = Font(name="Arial", size=14, bold=True, color=ORANGE)
lines = [
    ("Matryca", "Jedyne miejsce do edycji. Wiersz = pozycja, kolumna = sport, 'x' = brać."),
    ("", "Nowy sprzęt dopisujesz w dowolnym wierszu i stawiasz 'x' - reszta liczy się sama."),
    ("Pakowanie", "Trzy żółte komórki: B2 sport, B3 Polska/Zagranica, B4 rodzaj noclegu. Lista przebudowuje się sama."),
    ("", "Kolumna 'Tylko zagranica' - pozycja pojawia się wyłącznie przy wyjeździe zagranicznym."),
    ("", "Kolumny Kwatera / Camping / Dziko - pusty wiersz = pozycja niezależna od noclegu, widoczna zawsze."),
    ("", "Kolumna OK - do odhaczania po wydruku."),
    ("Uwaga", "Nie usuwaj ukrytej kolumny {} w Matrycy - na niej stoi filtrowanie.".format(HL)),
    ("Jedzenie", "Świadomie pominięte."),
]
r = 3
for a, b in lines:
    l.cell(row=r, column=1, value=a).font = Font(name="Arial", size=10, bold=True)
    l.cell(row=r, column=2, value=b).font = Font(name="Arial", size=10)
    r += 1
r += 1
l.cell(row=r, column=1, value="Liczba pozycji wg sportu (maksimum, bez filtra kraju i noclegu):").font = Font(name="Arial", size=10, bold=True)
r += 1
for i, (code, name) in enumerate(SPORTS):
    l.cell(row=r, column=1, value=name).font = Font(name="Arial", size=10)
    col = get_column_letter(FIRST + i)
    c = l.cell(row=r, column=2, value='=COUNTIF(Matryca!${c}$2:${c}${n},"x")'.format(c=col, n=LAST))
    c.font = Font(name="Arial", size=10, bold=True)
    r += 1
l.column_dimensions["A"].width = 34
l.column_dimensions["B"].width = 100

wb.save("/mnt/user-data/outputs/checklista_wyjazdowa.xlsx")
print('pozycji:', len(D), 'ostatni wiersz:', LAST)
