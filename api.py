"""HTTP-indgang til måleservicens alarmregel."""

from datetime import datetime, timezone
from flask import Flask, request
from werkzeug.exceptions import RequestEntityTooLarge

from alarmregel import skal_oprette_alarm
from database import DatabaseUtilgaengelig, Maalekonflikt, gem_i_mysql


app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 65536


def vurder_maaling(data):
    if not isinstance(data, dict):
        raise ValueError("Send målingen som et JSON-objekt.")
    turbine_id = data.get("turbine_id")
    if not isinstance(turbine_id, str) or not turbine_id.strip():
        raise ValueError("turbine_id skal være en tekst med møllens ID.")
    if len(turbine_id.strip()) > 255:
        raise ValueError("turbine_id må højst indeholde 255 tegn.")
    tidspunkt = data.get("measured_at")
    try:
        maaletid = datetime.fromisoformat(tidspunkt)
        if maaletid.tzinfo is None:
            raise ValueError
    except (ValueError, TypeError):
        raise ValueError("measured_at skal være et ISO-tidspunkt med tidszone.") from None
    alarm = skal_oprette_alarm(data.get("temperature_c"))
    return {
        "turbine_id": turbine_id.strip(),
        "measured_at": maaletid.astimezone(timezone.utc).isoformat(),
        "temperature_c": data["temperature_c"],
        "alarm_required": alarm,
    }


@app.post("/measurements")
def modtag_maaling():
    if not request.is_json:
        return {"error": "Brug application/json."}, 415

    try:
        maaling = vurder_maaling(request.get_json(silent=True))
        maaling["measurement_id"] = gem_i_mysql(maaling)
    except RequestEntityTooLarge:
        return {"error": "Send en JSON-besked på højst 64 KiB."}, 413
    except ValueError as fejl:
        return {"error": str(fejl)}, 400
    except Maalekonflikt as fejl:
        return {"error": str(fejl)}, 409
    except DatabaseUtilgaengelig:
        app.logger.error("Databasen kunne ikke bekræfte målingen.")
        return {"error": "Databasen kunne ikke bekræfte målingen."}, 503

    return maaling, 200


@app.errorhandler(404)
def ukendt_endpoint(fejl):
    return {"error": "Ukendt endpoint."}, 404


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
