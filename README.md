# Måleservice til vindmøller

En klient sender en temperaturmåling til API’et. Måleservicen gemmer målingen i MySQL. Ved temperaturer over 80 °C opretter den også en alarm. Grænsen er valgt til demonstrationen.

## Følg én måling i koden

Åbn først api.py. Flask sender en POST-besked til funktionen modtag_maaling.
Funktionen læser JSON fra Postman. vurder_maaling kontrollerer felterne og bruger
alarmregel.py til at afgøre, om der skal oprettes en alarm. Til sidst gemmer
database.py resultatet i MySQL, og Flask sender svaret tilbage til Postman.

## Test på din Mac

Kør følgende fra denne mappe i VS Code med Python 3.12 eller nyere.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -v
```

## Start på servercomputeren

Start Docker Desktop. Åbn en terminal i mappen med compose.yaml. Ved første start vælger du en lokal adgangskode til MySQL-brugeren. Brug samme adgangskode ved senere starter med det eksisterende datavolumen. På Mac med zsh kan du skrive den skjult med følgende kommandoer.

```zsh
read -rs 'MYSQL_PASSWORD?MySQL-adgangskode: '
echo
export MYSQL_PASSWORD
docker compose up --build -d --wait
docker compose ps
```

Find servercomputerens lokale IP-adresse under netværksindstillinger. Den anden computer skal kunne nå serveren på port 8000. Stop containerne med `docker compose stop`. Data gemmes i Docker-volumenet.

## Send en måling

Importér `demo/maaling.postman_collection.json` i Postman på klientcomputeren. Vælg samlingen, åbn Variables, og sæt baseUrl til servercomputerens adresse, fx `http://192.168.1.25:8000`. Gem værdien og vælg **Send 85 °C**. Samlingen indsætter et nyt tidspunkt ved hver afsendelse.

`POST /measurements` · Content-Type: `application/json`

| Felt | Betydning |
|---|---|
| turbine_id | Møllens ID, 1–255 tegn efter fjernelse af indledende og afsluttende mellemrum. |
| measured_at | Måletidspunkt med tidszone, fx 2026-11-25T10:15:00Z. |
| temperature_c | Temperaturen i grader Celsius, angivet som et tal. |

Ved succes returnerer API’et HTTP 200 samt turbine_id, measured_at i UTC, temperature_c, alarm_required og measurement_id. Ved 85 °C er alarm_required lig med true. Brug measurement_id til at finde præcis denne måling i databasen.

Ugyldigt input giver 400. Samme mølle og tidspunkt med en anden temperatur giver 409. Forkert indholdstype giver 415. Hvis databasen ikke kan bekræfte registreringen, svarer API’et med 503.

## Find målingen i MySQL Workbench

På servercomputeren forbindes Workbench til 127.0.0.1 på port 3308 med brugeren maaleservice og den lokale adgangskode. Åbn `demo/find-alarm.sql`, erstat INDSAET-ID-HER med measurement_id fra svaret og kør hele scriptet. Første resultattabel viser målingen og alarmens status. Den anden viser hændelserne. For 85 °C forventes status open og to hændelser. For 65 °C forventes en tom alarmstatus (NULL) og én hændelse.
