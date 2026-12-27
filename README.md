# Sumak

Sumak is een Nederlandstalig kookboek dat je zelf host. Deel recepten, plan een weekmenu en maak een boodschappenlijst. Pas de porties aan en zie de hoeveelheden direct terug in de bereidingsstappen.

## Installatie

Gebruik een Linux-host met Docker en de Compose-plug-in. De container gebruikt het hostnetwerk en luistert op de lokale interface op poort 18791. Je hebt geen AI-provider nodig voor handmatig invoeren, plannen en koken.

```sh
git clone https://github.com/JvWageningen/Sumak.git
cd Sumak
cp .env.example .env
docker compose up -d --build
```

Open [Sumak](http://127.0.0.1:18791/) en maak een profiel aan. Het eerste profiel beheert de drie voorbeeldrecepten. De voorbeeldfoto’s zijn niet opgenomen. Je kunt zelf foto’s uploaden of bij een recept via **Bewerken** een foto zoeken.

Gebruik voor toegang op je telefoon een besloten HTTPS-proxy zoals Tailscale Serve. Voeg de website aan het beginscherm toe. Houd de dienst binnen een vertrouwd netwerk. Iedereen die de webapp kan bereiken mag een profiel aanmaken, gedeelde recepten wijzigen en de lokale AI aanspreken.

## Configuratie en gegevens

- Vul in `.env` de URL van een OpenAI-compatibele server inclusief `/v1` en de modelnaam in. Kies voor lokale AI een model dat gestructureerde JSON-uitvoer ondersteunt. Foto-import vereist ook beeldherkenning.
- Voor Wake-on-LAN vul je zowel het MAC-adres van de modelcomputer als het broadcastadres van het lokale netwerk in. Zet Wake-on-LAN ook op de computer aan.
- Na een configuratiewijziging gebruik je `docker compose up -d`. Bewaar het Docker-volume `sumak-public_library`. Hierin staan de recepten, foto’s, profielen en instellingen. Maak vóór updates een back-up van dit volume. Verwijder het niet bij het stoppen van de app.
- Bij online zoeken worden zoektermen naar externe websites gestuurd. Voor de automatische fotofunctie kan dit ook gebeuren bij het opslaan van een recept. Upload een eigen foto als je dit wilt voorkomen.
- De toegang tot je netwerk en je back-ups beheer je zelf. Publiceer nooit je .env-bestand of de inhoud van je Docker-volume.

## Profielen en huishoudens

Iedereen met toegang tot de webapp kan een profiel aanmaken. Profielnamen zijn zichtbaar op het aanmeldscherm. Met een wachtwoord bescherm je ook je persoonlijke notities en eventueel ingestelde betaalde AI-diensten. Zonder wachtwoord kan iedereen die de app bereikt je profiel gebruiken en wijzigen. Klik op je initiaal om van profiel te wisselen, je naam of wachtwoord te wijzigen en een huishouden te maken.

Deel je eenmalige uitnodigingscode met een huisgenoot. Die kiest het eigen profiel, opent **Huishouden koppelen** en vult de code in. Na aansluiting verschijnt bij de eigenaar een nieuwe code. De geschiedenis van gedeelde recepten telt mee voor iedereen in je huishouden, inclusief eerdere kookbeurten. Notities, boodschappen, agenda en AI-instellingen blijven per persoon gescheiden. Ontkoppelen verwijdert de kookbeurten niet.

Alle recepten en bewerkingen zijn zichtbaar voor alle profielen. Ook eerder als privé bewaarde recepten worden bij deze update gedeeld en automatisch gemarkeerd als favoriet van de oorspronkelijke eigenaar. Onder **Van mij** zie je recepten die je een hartje gaf. Alleen de maker kan een recept verwijderen. Kies bij de ingrediënten met plus of min het aantal personen en bewaar je standaard. Bij een geplande maaltijd heeft het gekozen aantal voor die maaltijd voorrang.

### Migratie vanaf één gebruiker

Maak een SQLite-back-up voordat je een bestaande bibliotheek voor het eerst met deze versie opent. De bestaande recepten blijven gedeeld. Het profiel Owner krijgt bij de migratie de bestaande persoonlijke gegevens. Kies eventueel vooraf een andere naam via SUMAK_OWNER. Genereer de activatiecode lokaal met `docker compose exec -T sumak python -c 'import accounts; accounts.bootstrap()'`. Dit werkt alleen vóór activering en vervangt een eerder uitgegeven code. Kies Owner in de app, vul de eenmalige code in en kies eventueel een wachtwoord. Voor een volledig nieuwe installatie is er geen activatiecode nodig.

## Ontdek met AI

Omschrijf een gerecht en kies **Zoek op het web**. De ingestelde AI kan Nederlandse en Engelse zoektermen voorstellen. Zonder deze optie gaat de ingevoerde tekst rechtstreeks naar drie websites. Sumak doorzoekt Lekker en Simpel, RecipeTin Eats en The Woks of Life. Open de bron of maak een voorbeeld in het Nederlands, eventueel aangepast aan je wensen. De bronlink blijft bij het recept. Sommige pagina’s hebben geen bruikbare receptgegevens. Met **Bedenk zelf een recept** maakt AI een nieuw recept zonder online zoekopdracht. Controleer het voorstel en kies zelf of je het opslaat.

## Import en foto’s

Bij een webimport en bij herkenbare lijsten onder een kop als Bereiding controleert Sumak of voor iedere bronstap een resultaat aanwezig is. In het voorbeeld kun je de bronstappen uitklappen. Controleer vertaling, tijden en hoeveelheden voordat je opslaat.

Bij het opslaan van een nieuw recept zonder eigen foto probeert Sumak eerst de gepubliceerde receptfoto. Anders worden zoekwoorden uit de titel naar receptsites gestuurd. Bij een bruikbare overeenkomst bewaart Sumak de foto lokaal en toont het de bron. Sumak genereert geen foto’s. Bij een ontbrekende match kun je via Bewerken opnieuw zoeken of zelf een foto kiezen. Een upload krijgt altijd voorrang.

## AI-instellingen

Klik bovenin op AI. Stel je lokale modelserver in via de omgevingsvariabelen. Bij OpenAI, Mistral en OpenRouter kies je een model-ID en voer je een eigen sleutel in. Kies een model met JSON-ondersteuning en voor foto's ook beeldherkenning. Er is geen automatische overstap naar een clouddienst. Bij cloudgebruik gaan de gegevens uit een AI-verzoek naar die aanbieder en kunnen er kosten zijn. Deze instellingen en eventuele API-sleutels horen bij je profiel.

De sleutel wordt per aanbieder in de lokale SQLite-database opgeslagen, zonder afzonderlijke versleuteling. De browser ontvangt na het opslaan alleen de status. Bescherm het volume en back-ups. Kies de aanbieder en klik op Sleutel wissen om de toegang te verwijderen. De server moet bereikbaar zijn om Sumak te gebruiken.

## Recepten plannen

Kies Tijd om te filteren op bereiding, actieve tijd en wachttijd. Actieve tijd telt hier alle fasen behalve Wachten. Verplaats en wijzig fasen via Bewerken. Tel overlappende taken één keer. Plan kookmoment rekent terug vanaf de gewenste etenstijd. Importeer het .ics-bestand in je agenda voor een melding tien minuten vóór elke actieve fase. Dubbel importeren kan dubbele afspraken geven.

AI-conversies zijn schattingen. Een Amerikaanse cup vloeistof is ongeveer 237 ml, in de keuken meestal afgerond naar 240 ml. Controleer bij verse kruiden, bakrecepten en bijzondere maten altijd het voorstel. Bronfoto's worden niet bewaard. Een aparte foto van je gerecht kun je in de editor toevoegen.

## Boodschappen

Bij het toevoegen vanuit een recept kun je direct supermarktproducten zoeken of alleen ingrediënten overnemen. Kraanwater wordt overgeslagen. De voorraadoptie onthoudt de keuze op dit apparaat. Voor een bestaande lijst kies je Zoek producten. Kies Albert Heijn, Jumbo of PLUS. Alleen wanneer je extra AI-zoektermen aanvinkt, worden de gekozen regels ook door het ingestelde model verwerkt.

Sumak haalt de openbare [Checkjebon-prijslijst](https://github.com/supermarkt/checkjebon) maximaal eenmaal per dag op en zoekt lokaal. De datum in het scherm hoort bij de bron. Aanbiedingen, prijswijzigingen en voorraad in jouw filiaal kunnen afwijken.

Per regel kiest Sumak de laagste totaalprijs van passende producten met vergelijkbare maten. Het aantal verpakkingen van hetzelfde product wordt naar boven afgerond. Er is geen optimalisatie over meerdere ingrediënten of verschillende verpakkingsformaten samen. Controleer maten en dieetwensen zelf. Via Zelf zoeken kun je een alternatief opzoeken. Bij twijfel blijft een ingrediënt ongekoppeld.

De lijst bewaart de originele regel, het gekozen artikel, de prijs en de datum. Met Wijzig of Ontkoppel kun je dit aanpassen. Wis hele lijst verwijdert na bevestiging alle boodschappen, ook afgevinkte en verborgen regels. Recepten en kookgeschiedenis blijven bewaard.

## Recepten aanpassen en herstellen

Met **Pas aan met AI** krijg je gerichte voorstellen per ingrediënt of stap. Vink aan wat je wilt overnemen. Controleer het recept en kies daarna **Recept opslaan**. Bewerk tijden en de volgorde van fasen zelf via **Bewerken**. Elke stap heeft een eigen tekstvak. Een nieuwe regel in dat vak blijft deel van dezelfde stap.

Bij het opslaan bewaart Sumak de vorige recepttekst in de lokale database. Kies onderaan het recept **Vorige versies** om een versie te bekijken en terug te zetten. De huidige foto, favoriet en kookgeschiedenis blijven behouden. Verwijder je het recept zelf, dan verwijder je ook alle opgeslagen versies. De versiegeschiedenis begint bij de eerste wijziging na deze update.

## Weekmenu

Kies bij een recept het aantal personen en open **Plan kookmoment**. Sla de etenstijd op in het weekmenu. Je kunt ook direct bij een dag een of meer gerechten plannen. De begintijd is een schatting op basis van de totale receptduur. Open het gerecht vanuit het weekmenu om de geplande porties te gebruiken en eventueel een agendabestand met meldingen te downloaden.

Kies **Boodschappen** bovenaan het weekmenu en vink de gewenste gerechten aan. Sumak telt gelijknamige ingrediënten met passende eenheden op. Controleer de hoeveelheden, laat voorraadproducten weg en kies eventueel supermarktproducten. De lijst wordt aangevuld bij elke keer toevoegen. Wijzigingen in het weekmenu veranderen eerder toegevoegde boodschappen niet.

## Kookmodus

Ga stap voor stap door het recept. Onder Ingrediënten zie je de hoeveelheden voor het gekozen aantal personen. Controleer het voorgestelde aantal minuten voordat je een timer start. Bij een tijdsbereik kiest Sumak de kortste tijd. Er kunnen meerdere timers tegelijk lopen. Ze blijven op dit apparaat staan totdat je ze sluit. Houd de pagina op de voorgrond voor geluid. Na opnieuw laden wordt geluid pas actief na een tik. Gebruik voor betrouwbare achtergrondmeldingen de klok van je telefoon. Scherm aanhouden is alleen beschikbaar in ondersteunde browsers op localhost of via HTTPS.

De huidige stap wordt per receptversie in deze browser onthouden tot je de kookbeurt opslaat. Je kunt bij elke kookbeurt een persoonlijke notitie opslaan en later aanpassen in de geschiedenis. De nieuwste ingevulde notitie verschijnt bij het recept. De planning en notities staan samen met je recepten in het Docker-volume.

## Alleen voor nu

Open **Alleen voor nu** op het recept of in de kookmodus. Vraag bijvoorbeeld “Ik heb geen tahin, kan ik pindakaas gebruiken?” of “Hoe maak ik deze saus dikker?” De ingestelde AI krijgt de vraag en het recept met de gekozen porties. Het antwoord is tijdelijk advies. Het verandert het gedeelde recept en de boodschappenlijst niet. Je kunt het advies wissen of een nieuwe vraag stellen. Sumak wist het advies bij herladen of zodra je de kookbeurt opslaat.

## Zilvervliesrijst

Bij het inlezen of genereren van recepten gebruikt Sumak voor los geserveerde rijst standaard zilvervliesrijst uit de rijstkoker. Controleer het voorstel vóór het opslaan. Als de droge hoeveelheid ontbreekt, rekent Sumak met een schatting van 75 g per persoon. Gebruik voor het water de aanwijzingen voor zilvervliesrijst van je eigen rijstkoker. Gerechten als risotto, paella en sushi behouden hun eigen bereiding.

Het programma duurt 45–50 minuten. Sumak reserveert 50 minuten en plant het einde bij het begin van de laatste afwerking. Bij een snel gerecht zie je hoeveel eerder de rijstkoker aan moet. Bij een langer gerecht start de rijstkoker tijdens een andere fase. In de kookmodus kun je daarvoor een aparte herinnering starten. De agendadownload bevat een melding op het startmoment van de rijstkoker. De planning wordt na wijzigingen aan de fasetijden opnieuw berekend.

## Hoeveelheden bij de stappen

De bereiding, kookmodus en het kookplan tonen de hoeveelheden bij herkende ingrediënten. Kies het aantal personen met plus of min. Sumak berekent de hoeveelheden uit de ingrediëntenlijst zonder de opgeslagen tekst te wijzigen. Bij verdeelde hoeveelheden zoals 2 el olie en daarna de resterende 1 el schaalt elk deel apart. Gebruik bij het schrijven herkenbare namen zoals lichte sojasaus en donkere sojasaus. Bij een onduidelijke verwijzing of een ingrediënt zonder hoeveelheid kan een aanduiding ontbreken.

## Tests

Gebruik Python 3.12 en Node.js 20 of nieuwer. Voer de Python-tests uit in een virtuele omgeving.

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 tests.py
node quantities.test.cjs
```

## Licentie

Sumak valt onder de [GNU Affero General Public License, uitsluitend versie 3](LICENSE) (`AGPL-3.0-only`).

Je mag Sumak gebruiken, aanpassen en verspreiden, ook voor commerciële doeleinden. Als je een aangepaste versie via een netwerk aanbiedt, moet je alle gebruikers die er via dat netwerk mee werken duidelijk de mogelijkheid bieden om de bijbehorende broncode gratis te downloaden. De volledige voorwaarden staan in het licentiebestand.

Rechten op externe recepten, afbeeldingen, productgegevens en software van derden blijven bij hun respectieve rechthebbenden.

## Developer verification

Run `bash scripts/verify.sh` from a Git checkout with Python 3.12 and Node.js.
Git Bash works on Windows. The offline check reads release metadata and compiles
tracked Python sources without starting the application.

After setting up the development environment, `bash scripts/verify.sh --full` also runs

```bash
python -m unittest tests
node quantities.test.cjs
```

Identify builds by Git commit and tag stable releases with a semantic version. Record user-visible changes in CHANGELOG.md.

Test concurrent edits using separate temporary accounts. Check recipe isolation and serving conversions. Keep model calls mocked and test migrations on a disposable library.
